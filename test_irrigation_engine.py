import unittest
from datetime import date

from irrigation_engine import estimate_irrigation, estimate_reference_et0_mm_day


class IrrigationEngineTests(unittest.TestCase):
    def test_reference_et_is_non_negative(self):
        et0 = estimate_reference_et0_mm_day(32, 20, 28.6, 180)
        self.assertGreaterEqual(et0, 0)

    def test_more_efficient_method_uses_less_gross_water(self):
        common = dict(
            crop="Wheat",
            stage="Mid-season",
            latitude_degrees=28.6,
            calculation_date=date(2026, 6, 29),
            t_max_c=32,
            t_min_c=20,
            rainfall_mm=0,
            area_hectares=1,
        )
        drip = estimate_irrigation(**common, irrigation_method="Drip")
        flood = estimate_irrigation(**common, irrigation_method="Surface / flood")
        self.assertLess(drip["selected_volume_litres_day"], flood["selected_volume_litres_day"])
        self.assertGreater(drip["potential_saving_litres_day"], 0)

    def test_sufficient_rainfall_zeroes_net_irrigation(self):
        result = estimate_irrigation(
            crop="Wheat",
            stage="Initial",
            latitude_degrees=28.6,
            calculation_date=date(2026, 6, 29),
            t_max_c=25,
            t_min_c=15,
            rainfall_mm=100,
            area_hectares=1,
            irrigation_method="Drip",
        )
        self.assertEqual(result["net_irrigation_mm_day"], 0)
        self.assertEqual(result["selected_volume_litres_day"], 0)

    def test_invalid_temperature_order_is_rejected(self):
        with self.assertRaises(ValueError):
            estimate_reference_et0_mm_day(15, 25, 28.6, 180)


if __name__ == "__main__":
    unittest.main()
