from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

from irrigation_engine import (
    IRRIGATION_EFFICIENCIES,
    SOIL_GUIDANCE,
    estimate_irrigation,
    load_crop_coefficients,
)


st.set_page_config(
    page_title="Agriculture Water Optimizer",
    page_icon="💧",
    layout="wide",
)

st.title("💧 Agriculture Water Consumption Optimizer")
st.caption(
    "A practical decision-support prototype to estimate crop water demand, "
    "plan irrigation, and compare water-use efficiency."
)

with st.sidebar:
    st.header("Farm and crop details")
    crop_data = load_crop_coefficients()
    crop = st.selectbox("Crop", list(crop_data.keys()), index=0)
    stage = st.selectbox("Crop growth stage", ["Initial", "Mid-season", "Late-season"], index=1)
    area = st.number_input("Cultivated area (hectares)", min_value=0.01, value=1.0, step=0.1)
    soil = st.selectbox("Soil type", ["Sandy", "Loamy", "Clay"], index=1)
    method = st.selectbox("Irrigation method", list(IRRIGATION_EFFICIENCIES.keys()), index=0)

    st.header("Weather inputs")
    selected_date = st.date_input("Calculation date", value=date.today())
    latitude = st.number_input("Farm latitude (degrees)", min_value=-90.0, max_value=90.0, value=28.6, step=0.1)
    t_max = st.number_input("Maximum temperature (°C)", min_value=-20.0, max_value=60.0, value=32.0, step=0.5)
    t_min = st.number_input("Minimum temperature (°C)", min_value=-30.0, max_value=50.0, value=20.0, step=0.5)
    rainfall = st.number_input("Rainfall today (mm)", min_value=0.0, max_value=500.0, value=0.0, step=0.5)

    st.caption("Use local weather observations where possible. The default latitude is only a sample value.")

if t_max < t_min:
    st.error("Maximum temperature must be greater than or equal to minimum temperature.")
    st.stop()

try:
    result = estimate_irrigation(
        crop=crop,
        stage=stage,
        latitude_degrees=latitude,
        calculation_date=selected_date,
        t_max_c=t_max,
        t_min_c=t_min,
        rainfall_mm=rainfall,
        area_hectares=area,
        irrigation_method=method,
    )
except (ValueError, FileNotFoundError) as error:
    st.error(str(error))
    st.stop()

st.subheader("Today's water requirement")
metric1, metric2, metric3, metric4 = st.columns(4)
metric1.metric("Reference ET₀", f"{result['et0_mm_day']:.2f} mm/day")
metric2.metric("Crop water use (ETc)", f"{result['crop_et_mm_day']:.2f} mm/day")
metric3.metric("Net irrigation need", f"{result['net_irrigation_mm_day']:.2f} mm/day")
metric4.metric("Water to apply", f"{result['selected_volume_litres_day']:,.0f} L/day")

left, right = st.columns([1.3, 1])
with left:
    st.subheader("Irrigation recommendation")
    st.write(result["recommendation"])
    st.info(SOIL_GUIDANCE[soil])
    st.caption(
        f"Modelled application efficiency for {method.lower()} irrigation: "
        f"{result['efficiency_percent']:.0f}%."
    )

with right:
    st.subheader("Potential water saving")
    st.metric(
        "Compared with surface / flood irrigation",
        f"{result['potential_saving_litres_day']:,.0f} L/day",
        delta=f"{result['potential_saving_percent']:.1f}%",
        help="Comparison uses assumed efficiencies: drip 90%, sprinkler 75%, surface/flood 60%.",
    )
    st.metric("7-day estimate at the same conditions", f"{result['seven_day_volume_litres']:,.0f} L")

st.divider()
st.subheader("Compare irrigation methods")
comparison = pd.DataFrame(
    {
        "Method": ["Drip", "Sprinkler", "Surface / flood"],
        "Estimated water (litres/day)": [
            result["drip_volume_litres_day"],
            result["sprinkler_volume_litres_day"],
            result["flood_volume_comparison_litres_day"],
        ],
    }
).set_index("Method")
st.bar_chart(comparison)
st.dataframe(comparison.style.format("{:.0f}"), use_container_width=True)

st.subheader("Water-balance details")
water_balance = pd.DataFrame(
    {
        "Component": ["Crop water use (ETc)", "Effective rainfall", "Net irrigation requirement", "Gross application depth"],
        "Depth (mm/day)": [
            result["crop_et_mm_day"],
            result["effective_rainfall_mm_day"],
            result["net_irrigation_mm_day"],
            result["gross_irrigation_mm_day"],
        ],
    }
).set_index("Component")
st.bar_chart(water_balance)
st.dataframe(water_balance.style.format("{:.2f}"), use_container_width=True)

report = {
    "calculation_date": selected_date.isoformat(),
    "crop": crop,
    "growth_stage": stage,
    "area_hectares": area,
    "soil_type": soil,
    "irrigation_method": method,
    "latitude_degrees": latitude,
    "maximum_temperature_c": t_max,
    "minimum_temperature_c": t_min,
    "rainfall_mm_day": rainfall,
    **result,
}
report_frame = pd.DataFrame([report])
st.download_button(
    label="⬇️ Download this calculation as CSV",
    data=report_frame.to_csv(index=False).encode("utf-8"),
    file_name="agriculture_water_optimization_report.csv",
    mime="text/csv",
)

with st.expander("How the calculation works and its assumptions"):
    st.markdown(
        """
        1. **Reference evapotranspiration (ET₀):** estimated with the Hargreaves–Samani """
    )
    st.latex(r"ET_0 = 0.0023\,(T_{mean}+17.8)\sqrt{T_{max}-T_{min}}\,R_a")
    st.markdown(
        """
        2. **Crop water use:** `ETc = ET₀ × Kc`, where `Kc` depends on crop and growth stage.
        3. **Effective rainfall:** this prototype counts 80% of entered rainfall as effective.
        4. **Net irrigation:** `max(ETc − effective rainfall, 0)`.
        5. **Gross irrigation:** `net irrigation ÷ application efficiency`.
        6. **Water volume:** `gross depth (mm) × area (ha) × 10,000 litres`.

        **Important limitations:** This is a transparent planning estimate, not a sensor-based
        irrigation controller. It does not model root depth, soil water storage, runoff,
        percolation, salinity, irrigation scheduling intervals, or crop-specific paddy flooding.
        Crop coefficients and method efficiencies are indicative example values and should be
        replaced with locally validated values before operational use. Hargreaves–Samani ET₀
        is an estimate; a locally calibrated Penman–Monteith calculation is preferred when
        complete weather data are available.
        """
    )

with st.expander("Crop coefficient reference table"):
    coefficient_rows = []
    for crop_name, values in crop_data.items():
        coefficient_rows.append(
            {
                "Crop": crop_name,
                "Initial Kc": values["Initial"],
                "Mid-season Kc": values["Mid-season"],
                "Late-season Kc": values["Late-season"],
            }
        )
    st.dataframe(pd.DataFrame(coefficient_rows).set_index("Crop"), use_container_width=True)

st.caption(
    "Prototype for academic demonstration. Validate inputs and coefficients with local agriculture experts before field deployment."
)
