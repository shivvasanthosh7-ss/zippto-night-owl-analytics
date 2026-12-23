
from pathlib import Path
import unittest
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
OUTPUT = ROOT / "outputs"


class TestNightOwlPipeline(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.orders = pd.read_parquet(
            DATA / "cleaned_orders.parquet"
        )

        cls.economics = pd.read_parquet(
            DATA / "orders_with_economics.parquet"
        )

        cls.profit = pd.read_csv(
            OUTPUT / "day_night_profitability.csv"
        )

        cls.experiment = pd.read_csv(
            OUTPUT / "experiment_results.csv"
        )

        cls.forecast = pd.read_csv(
            OUTPUT / "forecast_business_summary.csv"
        )

        cls.answers = pd.read_csv(
            OUTPUT / "business_answers.csv"
        )

        cls.metrics = pd.read_csv(
            OUTPUT / "cleaning_metrics.csv"
        )

    def test_01_required_files(self):
        files = [
            DATA / "cleaned_orders.parquet",
            DATA / "cleaned_refunds.parquet",
            DATA / "orders_with_economics.parquet",
            DATA / "store_nights.parquet",
            OUTPUT / "business_answers.csv",
            OUTPUT / "experiment_results.csv",
            OUTPUT / "forecast_business_summary.csv",
            OUTPUT / "data_quality_audit.csv",
            ROOT / "app.py",
            ROOT / "src" / "ai_assistant.py",
            ROOT / "README.md",
            ROOT / "reports" / "executive_report.md"
        ]

        for file in files:
            self.assertTrue(file.exists(), str(file))

    def test_02_unique_orders(self):
        self.assertTrue(
            self.orders["order_id"].is_unique
        )

    def test_03_no_test_orders(self):
        self.assertFalse(
            self.orders["is_test"].any()
        )

    def test_04_delivered_orders_only(self):
        self.assertTrue(
            self.orders["status"].eq("DELIVERED").all()
        )

    def test_05_valid_cities(self):
        expected = {
            "Bengaluru",
            "Mumbai",
            "Hyderabad",
            "Gurugram"
        }

        self.assertEqual(
            set(self.orders["city"].unique()),
            expected
        )

    def test_06_valid_timestamps(self):
        self.assertTrue(
            self.orders["created_at_ist"].notna().all()
        )

    def test_07_nonnegative_gmv(self):
        self.assertTrue(
            self.orders["gmv"].ge(0).all()
        )

    def test_08_refund_calculation(self):
        expected = (
            self.orders["gmv"]
            - self.orders["refund_amount"]
        )

        self.assertTrue(
            np.allclose(
                self.orders["net_gmv"],
                expected
            )
        )

    def test_09_cleaning_reconciliation(self):
        expected = int(
            self.metrics.loc[
                0, "cleaned_delivered_orders"
            ]
        )

        self.assertEqual(len(self.orders), expected)

    def test_10_unmatched_refunds(self):
        self.assertEqual(
            int(
                self.metrics.loc[
                    0, "unmatched_refund_ids"
                ]
            ),
            0
        )

    def test_11_night_definition(self):
        expected = self.orders["hour"].between(0, 3)

        self.assertTrue(
            self.orders["is_night"].eq(expected).all()
        )

    def test_12_packaging_cost(self):
        self.assertTrue(
            np.allclose(
                self.economics["packaging_cost"],
                7.0
            )
        )

    def test_13_contribution_formula(self):
        expected = (
            self.economics["variable_margin"]
            - self.economics["allocated_night_cost"]
        )

        self.assertTrue(
            np.allclose(
                self.economics["contribution_margin"],
                expected
            )
        )

    def test_14_day_night_margin(self):
        profit = self.profit.set_index("hour_band")

        self.assertGreater(
            profit.loc["Day", "margin_per_order"],
            0
        )

        self.assertLess(
            profit.loc["Night", "margin_per_order"],
            0
        )

    def test_15_business_questions(self):
        self.assertEqual(len(self.answers), 12)

        self.assertTrue(
            self.answers["question_id"].is_unique
        )

        self.assertTrue(
            self.answers["answer"].notna().all()
        )

        self.assertTrue(
            self.answers["sql_query"].notna().all()
        )

    def test_16_experiment_confidence_intervals(self):
        self.assertTrue(
            (
                self.experiment["ci_95_lower"]
                <= self.experiment["ci_95_upper"]
            ).all()
        )

    def test_17_valid_p_values(self):
        p = self.experiment["p_value"].dropna()

        self.assertTrue(
            p.between(0, 1).all()
        )

    def test_18_forecast_nonnegative(self):
        self.assertTrue(
            self.forecast[
                "next_28_days_forecast"
            ].ge(0).all()
        )

    def test_19_forecast_city_reconciliation(self):
        cities = self.forecast.loc[
            self.forecast["city"] != "Overall"
        ]

        overall = self.forecast.loc[
            self.forecast["city"] == "Overall",
            "next_28_days_forecast"
        ].iloc[0]

        self.assertAlmostEqual(
            cities["next_28_days_forecast"].sum(),
            overall,
            places=2
        )

    def test_20_incremental_business_impact(self):
        impact = pd.read_csv(
            OUTPUT / "incremental_business_impact.csv"
        )

        self.assertLess(
            impact.loc[
                0,
                "estimated_incremental_total_variable_margin"
            ],
            0
        )


if __name__ == "__main__":
    print("=" * 65)
    print("ZIPPTO NIGHT OWL - AUTOMATED VALIDATION")
    print("=" * 65)

    unittest.main(verbosity=2)
