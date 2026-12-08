from datetime import datetime
import unittest

from app.modules.module_2.exceptions import (
    InvalidMeasurementValueError,
    InvalidStatusTransitionError,
)
from app.modules.module_2.implementations import (
    HeartRateMeasurement,
    SleepMeasurement,
    StepMeasurement,
)


class TestModule2Measurements(unittest.TestCase):
    def test_step_measurement_valid_and_summary(self):
        now = datetime(2026, 12, 6, 22, 0)
        step = StepMeasurement(
            measurement_id="m-1",
            device_id="watch-01",
            value=7500,
            recorded_at=now,
            daily_goal=10000,
        )
        self.assertTrue(step.validate_reading())
        self.assertIn("7500 / 10000", step.summarize_impact())
        self.assertIn("%75.0", step.summarize_impact())

    def test_heart_rate_measurement_summary_and_validation(self):
        now = datetime(2026, 12, 6, 22, 15)
        hr = HeartRateMeasurement(
            measurement_id="m-2",
            device_id="watch-01",
            value=88,
            recorded_at=now,
            resting_hr=68,
        )
        self.assertTrue(hr.validate_reading())
        self.assertIn("88 BPM", hr.summarize_impact())
        self.assertIn("+20 BPM", hr.summarize_impact())

    def test_sleep_measurement_from_dict_and_status(self):
        data = {
            "measurement_id": "m-3",
            "device_id": "watch-01",
            "value": 7.5,
            "recorded_at": datetime(2026, 12, 6, 7, 30),
            "status": "raw",
        }
        sleep = SleepMeasurement.from_dict(data)
        self.assertTrue(sleep.validate_reading())
        self.assertIn("-0.5 saat", sleep.summarize_impact())

        sleep.mark_validated()
        self.assertEqual(sleep.status, "validated")

        with self.assertRaises(InvalidStatusTransitionError):
            sleep.mark_rejected()

    def test_invalid_values_raise_error(self):
        now = datetime(2026, 12, 6, 22, 30)
        with self.assertRaises(InvalidMeasurementValueError):
            StepMeasurement(
                measurement_id="m-4",
                device_id="watch-01",
                value=1000,
                recorded_at=now,
                daily_goal=-5,
            )

    def test_rejected_status_blocks_validation(self):
        now = datetime(2026, 12, 7, 12, 0)
        step = StepMeasurement(
            measurement_id="m-5",
            device_id="watch-01",
            value=5000,
            recorded_at=now,
            daily_goal=8000,
        )
        step.mark_rejected()
        self.assertEqual(step.status, "rejected")

        with self.assertRaises(InvalidStatusTransitionError):
            step.mark_validated()

    def test_heart_rate_validation_checks_reading(self):
        now = datetime(2026, 12, 7, 12, 10)
        hr = HeartRateMeasurement(
            measurement_id="m-6",
            device_id="watch-01",
            value=72,
            recorded_at=now,
            resting_hr=65,
        )
        self.assertTrue(hr.validate_reading())
        self.assertIn("72 BPM", hr.summarize_impact())

    def test_sleep_validation_and_status(self):
        now = datetime(2026, 12, 7, 12, 20)
        sleep = SleepMeasurement(
            measurement_id="m-7",
            device_id="watch-01",
            value=8.0,
            recorded_at=now,
        )
        self.assertTrue(sleep.validate_reading())
        self.assertEqual(sleep.status, "raw")

    def test_step_measurement_from_dict_and_validate(self):
        data = {
            "measurement_id": "m-8",
            "device_id": "watch-02",
            "value": 10000,
            "recorded_at": datetime(2026, 12, 8, 20, 0),
            "daily_goal": 10000,
        }
        step = StepMeasurement.from_dict(data)
        self.assertTrue(step.validate_reading())
        self.assertIn("%100.0", step.summarize_impact())

    def test_heart_rate_mark_validated_transition(self):
        now = datetime(2026, 12, 8, 20, 15)
        hr = HeartRateMeasurement(
            measurement_id="m-9",
            device_id="watch-02",
            value=70,
            recorded_at=now,
            resting_hr=64,
        )
        hr.mark_validated()
        self.assertEqual(hr.status, "validated")

        with self.assertRaises(InvalidStatusTransitionError):
            hr.mark_rejected()

    def test_sleep_rejected_blocks_validation(self):
        now = datetime(2026, 12, 8, 20, 30)
        sleep = SleepMeasurement(
            measurement_id="m-10",
            device_id="watch-02",
            value=6.5,
            recorded_at=now,
        )
        sleep.mark_rejected()
        self.assertEqual(sleep.status, "rejected")

        with self.assertRaises(InvalidStatusTransitionError):
            sleep.mark_validated()
if __name__ == "__main__":
    unittest.main()