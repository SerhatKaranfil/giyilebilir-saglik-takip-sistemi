from datetime import datetime, timedelta
from .exceptions import InvalidMeasurementValueError, InvalidStatusTransitionError
from .implementations import HeartRateMeasurement, SleepMeasurement, StepMeasurement
from .repository import MeasurementRepository


def run_demo() -> None:
    """Modül 2 ölçüm, doğrulama, durum geçişi ve raporlama senaryosunu çalıştırır."""
    repo = MeasurementRepository()
    base_time = datetime(2026, 12, 10, 9, 0)

    measurements = [
        StepMeasurement(
            measurement_id="step-01",
            device_id="watch-01",
            value=8500,
            recorded_at=base_time - timedelta(days=2),
            daily_goal=10000,
        ),
        StepMeasurement(
            measurement_id="step-02",
            device_id="watch-01",
            value=11200,
            recorded_at=base_time,
            daily_goal=10000,
        ),
        HeartRateMeasurement(
            measurement_id="hr-01",
            device_id="watch-01",
            value=76,
            recorded_at=base_time,
            resting_hr=66,
        ),
        SleepMeasurement(
            measurement_id="sleep-01",
            device_id="watch-02",
            value=7.5,
            recorded_at=base_time - timedelta(days=1),
            sleep_goal_hours=8.0,
        ),
    ]

    for item in measurements:
        repo.add(item)
        is_valid = item.validate_reading()
        if is_valid:
            item.mark_validated()
        print(f"[{item.measurement_id}] geçerli={is_valid} | durum={item.status} | {item.summarize_impact()}")

    print("\n--- 10 Aralık 2026 Günlük Özet (watch-01) ---")
    daily = repo.get_daily_summary(target_date=base_time, device_id="watch-01")
    print(daily)

    print("\n--- Son 7 Gün Ortalamaları ---")
    weekly = repo.get_weekly_average(reference_date=base_time + timedelta(hours=1))
    print(weekly)

    try:
        measurements[2].mark_rejected()
    except InvalidStatusTransitionError as exc:
        print(f"\nBeklenen geçiş uyarısı: {exc}")

    try:
        StepMeasurement(
            measurement_id="step-err",
            device_id="watch-01",
            value=500,
            recorded_at=base_time,
            daily_goal=0,
        )
    except InvalidMeasurementValueError as exc:
        print(f"Beklenen doğrulama uyarısı: {exc}")


if __name__ == "__main__":
    run_demo()