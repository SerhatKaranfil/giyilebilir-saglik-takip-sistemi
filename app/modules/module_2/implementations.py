from datetime import datetime
from .base import MeasurementBase
from .exceptions import InvalidMeasurementValueError


class StepMeasurement(MeasurementBase):
    """Günlük adım sayısını temsil eden ölçüm sınıfı."""

    DEFAULT_DAILY_GOAL = 10000

    def __init__(
        self,
        measurement_id: str,
        device_id: str,
        value: float,
        recorded_at: datetime,
        status: str = "raw",
        daily_goal: int = DEFAULT_DAILY_GOAL,
    ) -> None:
        """Adım ölçümü nesnesini ve günlük adım hedefini başlatır."""
        super().__init__(
            measurement_id=measurement_id,
            device_id=device_id,
            value=value,
            recorded_at=recorded_at,
            status=status,
        )
        self.daily_goal = daily_goal

    @property
    def daily_goal(self) -> int:
        """Günlük adım hedefini döndürür."""
        return self._daily_goal

    @daily_goal.setter
    def daily_goal(self, goal: int) -> None:
        """Günlük adım hedefinin pozitif tam sayı olmasını doğrular."""
        if isinstance(goal, bool) or not isinstance(goal, int) or goal <= 0:
            raise InvalidMeasurementValueError("Günlük adım hedefi pozitif tam sayı olmalıdır.")
        self._daily_goal = goal

    def validate_reading(self) -> bool:
        """Adım sayısının geçerli sınırlar içinde olup olmadığını kontrol eder."""
        return self.is_in_range(self.value, 0, 100000)

    def summarize_impact(self) -> str:
        """Günlük adım hedefi gerçekleşme yüzdesini özetler."""
        percentage = (self.value / self.daily_goal) * 100
        return f"Adım: {int(self.value)} / {self.daily_goal} (hedefin %{percentage:.1f}'i)."


class HeartRateMeasurement(MeasurementBase):
    """Dakikadaki kalp atış hızını (BPM) temsil eden ölçüm sınıfı."""

    DEFAULT_RESTING_HR = 70

    def __init__(
        self,
        measurement_id: str,
        device_id: str,
        value: float,
        recorded_at: datetime,
        status: str = "raw",
        resting_hr: int = DEFAULT_RESTING_HR,
    ) -> None:
        """Nabız ölçümü nesnesini ve dinlenme nabız değerini başlatır."""
        super().__init__(
            measurement_id=measurement_id,
            device_id=device_id,
            value=value,
            recorded_at=recorded_at,
            status=status,
        )
        self.resting_hr = resting_hr

    @property
    def resting_hr(self) -> int:
        """Dinlenme kalp atış hızını (BPM) döndürür."""
        return self._resting_hr

    @resting_hr.setter
    def resting_hr(self, hr: int) -> None:
        """Dinlenme nabzının 35-130 BPM aralığında tam sayı olmasını doğrular."""
        if isinstance(hr, bool) or not isinstance(hr, int) or not self.is_in_range(hr, 35, 130):
            raise InvalidMeasurementValueError("Dinlenme nabzı 35-130 BPM aralığında tam sayı olmalıdır.")
        self._resting_hr = hr

    def validate_reading(self) -> bool:
        """Nabız değerinin 30-240 BPM aralığında olup olmadığını kontrol eder."""
        return self.is_in_range(self.value, 30, 240)

    def summarize_impact(self) -> str:
        """Nabız seviyesini ve dinlenme nabzına göre farkı özetler."""
        diff = self.value - self.resting_hr
        if self.value < 60:
            zone = "düşük/dinlenme seviyesi"
        elif self.value <= 100:
            zone = "normal seviye"
        else:
            zone = "yüksek/aktif seviye"
        return f"Nabız: {self.value:.0f} BPM ({zone}, dinlenme bazına göre {diff:+.0f} BPM)."


class SleepMeasurement(MeasurementBase):
    """Uyku süresini (saat cinsinden) temsil eden ölçüm sınıfı."""

    DEFAULT_SLEEP_GOAL_HOURS = 8.0

    def __init__(
        self,
        measurement_id: str,
        device_id: str,
        value: float,
        recorded_at: datetime,
        status: str = "raw",
        sleep_goal_hours: float = DEFAULT_SLEEP_GOAL_HOURS,
    ) -> None:
        """Uyku ölçümü nesnesini ve hedef uyku süresini başlatır."""
        super().__init__(
            measurement_id=measurement_id,
            device_id=device_id,
            value=value,
            recorded_at=recorded_at,
            status=status,
        )
        self.sleep_goal_hours = sleep_goal_hours

    @property
    def sleep_goal_hours(self) -> float:
        """Hedef uyku süresini (saat) döndürür."""
        return self._sleep_goal_hours

    @sleep_goal_hours.setter
    def sleep_goal_hours(self, goal: float) -> None:
        """Hedef uyku süresinin 0-24 saat arasında geçerli bir sayı olmasını doğrular."""
        if isinstance(goal, bool) or not isinstance(goal, (int, float)) or goal <= 0 or goal > 24:
            raise InvalidMeasurementValueError("Uyku hedefi 0 ile 24 saat arasında geçerli bir sayı olmalıdır.")
        self._sleep_goal_hours = float(goal)

    def validate_reading(self) -> bool:
        """Uyku süresinin 0-24 saat sınırında olup olmadığını kontrol eder."""
        return self.is_in_range(self.value, 0, 24)

    def summarize_impact(self) -> str:
        """Gerçekleşen uyku süresinin hedefe göre farkını özetler."""
        diff = self.value - self.sleep_goal_hours
        return f"Uyku: {self.value:.1f} saat / {self.sleep_goal_hours:.1f} saat hedef ({diff:+.1f} saat)."