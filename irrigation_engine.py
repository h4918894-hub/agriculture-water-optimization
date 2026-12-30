"""Transparent water-demand estimation engine for the demo application.

This is an educational decision-support model, not a substitute for local
agronomic advice or calibrated field measurements.
"""

from __future__ import annotations

import csv
import math
from datetime import date
from pathlib import Path
from typing import Dict, Mapping


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_CROP_DATA = BASE_DIR / "data" / "crop_coefficients.csv"

IRRIGATION_EFFICIENCIES: Dict[str, float] = {
    "Drip": 0.90,
    "Sprinkler": 0.75,
    "Surface / flood": 0.60,
}

SOIL_GUIDANCE: Dict[str, str] = {
    "Sandy": (
        "Sandy soil drains quickly. Prefer drip irrigation and smaller, more "
        "frequent applications; check moisture near the root zone."
    ),
    "Loamy": (
        "Loamy soil generally stores and drains water reasonably well. Drip "
        "or a well-managed sprinkler system can work; avoid irrigating just "
        "before forecast heavy rain."
    ),
    "Clay": (
        "Clay soil drains slowly. Apply water at a low rate, avoid ponding and "
        "runoff, and allow enough time between applications for infiltration."
    ),
}


def load_crop_coefficients(path: Path | str = DEFAULT_CROP_DATA) -> Dict[str, Dict[str, float]]:
    """Load crop coefficient values from the bundled CSV file."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Crop coefficient data file not found: {path}")

    crops: Dict[str, Dict[str, float]] = {}
    with path.open("r", newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        required = {"crop", "kc_initial", "kc_mid", "kc_late"}
        if not required.issubset(reader.fieldnames or set()):
            raise ValueError(f"Crop data CSV must contain columns: {sorted(required)}")

        for row in reader:
            crop = row["crop"].strip()
            if not crop:
                continue
            crops[crop] = {
                "Initial": float(row["kc_initial"]),
                "Mid-season": float(row["kc_mid"]),
                "Late-season": float(row["kc_late"]),
            }

    if not crops:
        raise ValueError("Crop coefficient data file contains no crop records.")
    return crops


def extraterrestrial_radiation_mm(latitude_degrees: float, day_of_year: int) -> float:
    """Estimate extraterrestrial radiation (mm/day equivalent) using FAO-56 geometry."""
    if not -90 <= latitude_degrees <= 90:
        raise ValueError("Latitude must be between -90 and 90 degrees.")
    if not 1 <= day_of_year <= 366:
        raise ValueError("Day of year must be between 1 and 366.")

    latitude = math.radians(latitude_degrees)
    solar_constant = 0.0820  # MJ m-2 min-1
    inverse_distance = 1 + 0.033 * math.cos((2 * math.pi / 365) * day_of_year)
    solar_declination = 0.409 * math.sin((2 * math.pi / 365) * day_of_year - 1.39)
    sunset_angle_arg = -math.tan(latitude) * math.tan(solar_declination)
    sunset_angle = math.acos(max(-1.0, min(1.0, sunset_angle_arg)))

    radiation_mj = (
        (24 * 60 / math.pi)
        * solar_constant
        * inverse_distance
        * (
            sunset_angle * math.sin(latitude) * math.sin(solar_declination)
            + math.cos(latitude) * math.cos(solar_declination) * math.sin(sunset_angle)
        )
    )
    return max(0.0, radiation_mj * 0.408)


def estimate_reference_et0_mm_day(
    t_max_c: float,
    t_min_c: float,
    latitude_degrees: float,
    day_of_year: int,
) -> float:
    """Estimate reference evapotranspiration using Hargreaves-Samani (mm/day)."""
    if t_max_c < t_min_c:
        raise ValueError("Maximum temperature cannot be lower than minimum temperature.")
    if not all(math.isfinite(v) for v in (t_max_c, t_min_c, latitude_degrees)):
        raise ValueError("Temperature and latitude values must be finite numbers.")

    mean_temperature = (t_max_c + t_min_c) / 2
    radiation_mm = extraterrestrial_radiation_mm(latitude_degrees, day_of_year)
    et0 = 0.0023 * (mean_temperature + 17.8) * math.sqrt(max(t_max_c - t_min_c, 0.0)) * radiation_mm
    return max(0.0, et0)


def estimate_irrigation(
    *,
    crop: str,
    stage: str,
    latitude_degrees: float,
    calculation_date: date,
    t_max_c: float,
    t_min_c: float,
    rainfall_mm: float,
    area_hectares: float,
    irrigation_method: str,
    effective_rainfall_ratio: float = 0.80,
) -> Dict[str, float | str]:
    """Calculate daily crop water demand and gross irrigation requirement.

    One millimetre of water over one hectare is 10,000 litres.
    Effective rainfall is modelled as a configurable share of measured rainfall.
    """
    crop_data = load_crop_coefficients()
    if crop not in crop_data:
        raise ValueError(f"Unknown crop: {crop}")
    if stage not in crop_data[crop]:
        raise ValueError(f"Unknown crop stage: {stage}")
    if irrigation_method not in IRRIGATION_EFFICIENCIES:
        raise ValueError(f"Unknown irrigation method: {irrigation_method}")
    if area_hectares <= 0 or not math.isfinite(area_hectares):
        raise ValueError("Cultivated area must be a positive finite number of hectares.")
    if rainfall_mm < 0 or not math.isfinite(rainfall_mm):
        raise ValueError("Rainfall must be a non-negative finite number.")
    if not 0 <= effective_rainfall_ratio <= 1:
        raise ValueError("Effective rainfall ratio must be between 0 and 1.")

    day_of_year = calculation_date.timetuple().tm_yday
    et0 = estimate_reference_et0_mm_day(
        t_max_c=t_max_c,
        t_min_c=t_min_c,
        latitude_degrees=latitude_degrees,
        day_of_year=day_of_year,
    )
    kc = crop_data[crop][stage]
    crop_et = et0 * kc
    effective_rainfall = rainfall_mm * effective_rainfall_ratio
    net_irrigation = max(0.0, crop_et - effective_rainfall)

    selected_efficiency = IRRIGATION_EFFICIENCIES[irrigation_method]
    gross_depth = net_irrigation / selected_efficiency
    selected_volume_litres = gross_depth * area_hectares * 10_000

    flood_efficiency = IRRIGATION_EFFICIENCIES["Surface / flood"]
    flood_gross_depth = net_irrigation / flood_efficiency
    flood_volume_litres = flood_gross_depth * area_hectares * 10_000
    saved_litres = max(0.0, flood_volume_litres - selected_volume_litres)
    saving_percent = (saved_litres / flood_volume_litres * 100) if flood_volume_litres else 0.0

    method_volumes = {
        method: (net_irrigation / efficiency) * area_hectares * 10_000
        for method, efficiency in IRRIGATION_EFFICIENCIES.items()
    }

    if net_irrigation <= 0:
        recommendation = (
            "No irrigation is estimated for today from this simplified water balance. "
            "Check field moisture and local rainfall before deciding to irrigate."
        )
    else:
        recommendation = (
            f"Estimated gross application: {selected_volume_litres:,.0f} litres "
            f"for {area_hectares:g} hectare(s) using {irrigation_method.lower()} irrigation. "
            "Apply in a way that avoids runoff and deep percolation."
        )

    return {
        "crop": crop,
        "stage": stage,
        "irrigation_method": irrigation_method,
        "efficiency_percent": selected_efficiency * 100,
        "et0_mm_day": et0,
        "kc": kc,
        "crop_et_mm_day": crop_et,
        "rainfall_mm_day": rainfall_mm,
        "effective_rainfall_mm_day": effective_rainfall,
        "net_irrigation_mm_day": net_irrigation,
        "gross_irrigation_mm_day": gross_depth,
        "selected_volume_litres_day": selected_volume_litres,
        "flood_volume_litres_day": flood_volume_litres,
        "potential_saving_litres_day": saved_litres,
        "potential_saving_percent": saving_percent,
        "seven_day_volume_litres": selected_volume_litres * 7,
        "recommendation": recommendation,
        "drip_volume_litres_day": method_volumes["Drip"],
        "sprinkler_volume_litres_day": method_volumes["Sprinkler"],
        "flood_volume_comparison_litres_day": method_volumes["Surface / flood"],
    }
