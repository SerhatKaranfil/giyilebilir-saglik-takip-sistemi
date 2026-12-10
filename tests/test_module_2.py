from datetime import datetime, timedelta
from pathlib import Path
import tempfile
import unittest
from app.modules.module_2 import (
    HeartRateMeasurement,
    InvalidMeasurementValueError,
    InvalidStatusTransitionError,
    MeasurementNotFoundError,
    MeasurementRepository,
    SleepMeasurement,
    StepMeasurement,
)


class TestModule2Measurements(unittest.TestCase):
    """StepMeasurement, HeartRateMeasurement ve SleepMeasurement davranışlarını test eder."""

    def setUp(self) -> None:
        """Ölçüm testleri için ortak başlangıç zamanı oluşturur."""
        self.recorded_at = datetime(2026, 12, 10, 8, 30)

    def test_step_measurement_valid_and_summary(self) -> None:
        """Geçerli adım ölçümünün doğrulama ve özet çıktısını kontrol eder."""
        step = StepMeasurement(
            measurement_id="step-101",
            device_id="band-01",
            value=9000,
            recorded_at=self.recorded_at,
            daily_goal=10000,
        )
        self.assertTrue(step.validate_reading())
        self.assertIn("9000", step.summarize_impact())
        self.assertIn("10000", step.summarize_impact())

    def test_step_measurement_from_dict_and_validate(self) -> None:
        """Sözlükten adım ölçümü üretme ve doğrulama geçişini test eder."""
        data = {
            "measurement_id": "step-102",
            "device_id": "band-01",
            "value": 10500,
            "recorded_at": self.recorded_at,
            "daily_goal": 10000,
        }
        step = StepMeasurement.from_dict(data)
        self.assertEqual(step.measurement_id, "step-102")
        self.assertTrue(step.validate_reading())
        step.mark_validated()
        self.assertEqual(step.status, "validated")

    def test_heart_rate_measurement_summary_and_validation(self) -> None:
        """Geçerli nabız ölçümünün doğrulamasını ve özet metnini kontrol eder."""
        hr = HeartRateMeasurement(
            measurement_id="hr-101",
            device_id="band-01",
            value=72,
            recorded_at=self.recorded_at,
            resting_hr=64,
        )
        self.assertTrue(hr.validate_reading())
        self.assertIn("72", hr.summarize_impact())

    def test_heart_rate_validation_checks_reading(self) -> None:
        """Nabız ölçümünün düşük/yüksek uç değerlerde doğrulama sonucunu kontrol eder."""
        low_hr = HeartRateMeasurement(
            measurement_id="hr-low",
            device_id="band-01",
            value=20,
            recorded_at=self.recorded_at,
            resting_hr=60,
        )
        normal_hr = HeartRateMeasurement(
            measurement_id="hr-norm",
            device_id="band-01",
            value=80,
            recorded_at=self.recorded_at,
            resting_hr=60,
        )
        self.assertFalse(low_hr.validate_reading())
        self.assertTrue(normal_hr.validate_reading())

    def test_heart_rate_mark_validated_transition(self) -> None:
        """Geçerli nabız ölçümünün validated durumuna geçişini doğrular."""
        hr = HeartRateMeasurement(
            measurement_id="hr-103",
            device_id="band-01",
            value=75,
            recorded_at=self.recorded_at,
            resting_hr=65,
        )
        self.assertTrue(hr.validate_reading())
        hr.mark_validated()
        self.assertEqual(hr.status, "validated")

    def test_sleep_validation_and_status(self) -> None:
        """Geçerli uyku süresinin doğrulamasını ve durum geçişini test eder."""
        sleep = SleepMeasurement(
            measurement_id="sleep-101",
            device_id="band-02",
            value=7.0,
            recorded_at=self.recorded_at,
            sleep_goal_hours=8.0,
        )
        self.assertTrue(sleep.validate_reading())
        sleep.mark_validated()
        self.assertEqual(sleep.status, "validated")
        self.assertIn("7.0", sleep.summarize_impact())

    def test_sleep_measurement_from_dict_and_status(self) -> None:
        """Sözlükten uyku ölçümü üretme ve durum kontrolünü doğrular."""
        data = {
            "measurement_id": "sleep-102",
            "device_id": "band-02",
            "value": 8.5,
            "recorded_at": self.recorded_at,
            "sleep_goal_hours": 8.0,
        }
        sleep = SleepMeasurement.from_dict(data)
        self.assertEqual(sleep.measurement_id, "sleep-102")
        self.assertTrue(sleep.validate_reading())
        sleep.mark_validated()
        self.assertEqual(sleep.status, "validated")

    def test_sleep_rejected_blocks_validation(self) -> None:
        """Reddedilmiş uyku ölçümünün sonradan doğrulanamayacağını kontrol eder."""
        sleep = SleepMeasurement(
            measurement_id="sleep-103",
            device_id="band-02",
            value=2.0,
            recorded_at=self.recorded_at,
            sleep_goal_hours=8.0,
        )
        sleep.mark_rejected()
        self.assertEqual(sleep.status, "rejected")
        with self.assertRaises(InvalidStatusTransitionError):
            sleep.mark_validated()

    def test_rejected_status_blocks_validation(self) -> None:
        """Reddedilmiş adım ölçümünün doğrulanamayacağını test eder."""
        step = StepMeasurement(
            measurement_id="step-rej",
            device_id="band-01",
            value=100,
            recorded_at=self.recorded_at,
            daily_goal=10000,
        )
        step.mark_rejected()
        with self.assertRaises(InvalidStatusTransitionError):
            step.mark_validated()

    def test_invalid_values_raise_error(self) -> None:
        """Geçersiz hedef veya parametre değerlerinin istisna fırlattığını doğrular."""
        with self.assertRaises(InvalidMeasurementValueError):
            StepMeasurement(
                measurement_id="step-bad-goal",
                device_id="band-01",
                value=1000,
                recorded_at=self.recorded_at,
                daily_goal=0,
            )

        with self.assertRaises(InvalidMeasurementValueError):
            SleepMeasurement(
                measurement_id="sleep-bad-goal",
                device_id="band-02",
                value=6.0,
                recorded_at=self.recorded_at,
                sleep_goal_hours=0,
            )


class TestModule2RepositoryAndReporting(unittest.TestCase):
    """MeasurementRepository, filtreleme, raporlama ve JSON akışlarını test eder."""

    def setUp(self) -> None:
        """Her test için örnek depo ve ölçüm kayıtları hazırlar."""
        self.repo = MeasurementRepository()
        self.base_time = datetime(2026, 12, 10, 10, 0)

        self.step_1 = StepMeasurement(
            measurement_id="m-step-1",
            device_id="watch-a",
            value=7500,
            recorded_at=self.base_time - timedelta(days=3),
            daily_goal=10000,
        )
        self.step_2 = StepMeasurement(
            measurement_id="m-step-2",
            device_id="watch-a",
            value=12500,
            recorded_at=self.base_time,
            daily_goal=10000,
        )
        self.hr_1 = HeartRateMeasurement(
            measurement_id="m-hr-1",
            device_id="watch-a",
            value=82,
            recorded_at=self.base_time,
            resting_hr=65,
        )
        self.sleep_1 = SleepMeasurement(
            measurement_id="m-sleep-1",
            device_id="watch-b",
            value=8.0,
            recorded_at=self.base_time - timedelta(days=1),
            sleep_goal_hours=8.0,
        )

        for item in (self.step_1, self.step_2, self.hr_1, self.sleep_1):
            if item.validate_reading():
                item.mark_validated()
            self.repo.add(item)

    def test_add_get_exists_and_remove(self) -> None:
        """Kayıt ekleme, kimlikle getirme, varlık kontrolü ve silme işlemlerini doğrular."""
        self.assertEqual(self.repo.count, 4)
        self.assertTrue(self.repo.exists("m-step-2"))
        fetched = self.repo.get_by_id("m-step-2")
        self.assertEqual(fetched.value, 12500)

        self.assertTrue(self.repo.remove("m-hr-1"))
        self.assertFalse(self.repo.exists("m-hr-1"))
        self.assertEqual(self.repo.count, 3)

        with self.assertRaises(MeasurementNotFoundError):
            self.repo.get_by_id("non-existent-id")

        with self.assertRaises(MeasurementNotFoundError):
            self.repo.remove("non-existent-id")

    def test_duplicate_id_raises_error(self) -> None:
        """Aynı kimliğe sahip ikinci ölçüm eklendiğinde hata fırlatıldığını doğrular."""
        duplicate = StepMeasurement(
            measurement_id="m-step-1",
            device_id="watch-a",
            value=5000,
            recorded_at=self.base_time,
            daily_goal=10000,
        )
        with self.assertRaises(InvalidMeasurementValueError):
            self.repo.add(duplicate)

    def test_filter_by_device_status_and_date_range(self) -> None:
        """Cihaz, durum ve tarih aralığı filtrelerinin beklenen kayıtları döndürdüğünü test eder."""
        watch_b_items = self.repo.filter_by_device("watch-b")
        self.assertEqual(len(watch_b_items), 1)
        self.assertEqual(watch_b_items[0].measurement_id, "m-sleep-1")

        validated_items = self.repo.filter_by_status("validated")
        self.assertEqual(len(validated_items), 4)

        ranged = self.repo.filter_by_date_range(
            start_at=self.base_time - timedelta(days=2),
            end_at=self.base_time + timedelta(hours=1),
        )
        ids = {item.measurement_id for item in ranged}
        self.assertEqual(ids, {"m-step-2", "m-hr-1", "m-sleep-1"})

        with self.assertRaises(InvalidMeasurementValueError):
            self.repo.filter_by_date_range(
                start_at=self.base_time + timedelta(days=1),
                end_at=self.base_time,
            )