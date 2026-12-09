from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, TypeVar
from .exceptions import InvalidMeasurementValueError, InvalidStatusTransitionError

T = TypeVar("T", bound="MeasurementBase")


class MeasurementBase(ABC):
    """Tüm giyilebilir sağlık ölçümleri için soyut temel sınıf."""

    VALID_STATUSES = ("raw", "validated", "rejected", "archived")
    ALLOWED_TRANSITIONS = {
        "raw": {"validated", "rejected", "archived"},
        "validated": {"archived"},
        "rejected": {"archived"},
        "archived": set(),
    }

    def __init__(
        self,
        measurement_id: str,
        device_id: str,
        value: float,
        recorded_at: datetime,
        status: str = "raw",
    ) -> None:
        """Temel ölçüm alanlarını doğrulayıp ilk duruma atar."""
        self._measurement_id = ""
        self._device_id = ""
        self._value = 0.0
        self._recorded_at = recorded_at
        self._status = "raw"
        self.measurement_id = measurement_id
        self.device_id = device_id
        self.value = value
        self.recorded_at = recorded_at
        self.status = status

    @property
    def measurement_id(self) -> str:
        """Ölçüm kimliğini döndürür."""
        return self._measurement_id

    @measurement_id.setter
    def measurement_id(self, val: str) -> None:
        """Ölçüm kimliğinin boş olmamasını doğrular."""
        if not isinstance(val, str) or not val.strip():
            raise InvalidMeasurementValueError("Ölçüm kimliği boş olamaz.")
        self._measurement_id = val.strip()

    @property
    def device_id(self) -> str:
        """Kaynağı olan cihaz kimliğini döndürür."""
        return self._device_id

    @device_id.setter
    def device_id(self, val: str) -> None:
        """Cihaz kimliğinin geçerli metin olmasını doğrular."""
        if not isinstance(val, str) or not val.strip():
            raise InvalidMeasurementValueError("Cihaz kimliği boş olamaz.")
        self._device_id = val.strip()

    @property
    def value(self) -> float:
        """Ölçüm değerini döndürür."""
        return self._value

    @value.setter
    def value(self, val: float) -> None:
        """Ölçüm değerinin sayısal olmasını doğrular."""
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            raise InvalidMeasurementValueError("Ölçüm değeri sayısal olmalıdır.")
        self._value = float(val)

    @property
    def recorded_at(self) -> datetime:
        """Ölçüm zaman damgasını döndürür."""
        return self._recorded_at

    @recorded_at.setter
    def recorded_at(self, val: datetime) -> None:
        """Ölçüm zamanının datetime nesnesi olduğunu doğrular."""
        if not isinstance(val, datetime):
            raise InvalidMeasurementValueError("Kayıt zamanı datetime olmalıdır.")
        self._recorded_at = val

    @property
    def status(self) -> str:
        """Mevcut ölçüm durumunu döndürür."""
        return self._status

    @status.setter
    def status(self, new_status: str) -> None:
        """Durum geçişinin tanımlı kurallara uygunluğunu denetler."""
        if new_status not in self.VALID_STATUSES:
            raise InvalidMeasurementValueError(f"Geçersiz ölçüm durumu: {new_status}")
        if hasattr(self, "_status_initialized") and new_status != self._status:
            allowed = self.ALLOWED_TRANSITIONS.get(self._status, set())
            if new_status not in allowed:
                raise InvalidStatusTransitionError(
                    f"{self._status} durumundan {new_status} durumuna geçiş yapılamaz."
                )
        self._status = new_status
        self._status_initialized = True

    @abstractmethod
    def validate_reading(self) -> bool:
        """Ölçümün iş kurallarına göre doğrulanıp doğrulanmayacağını belirler."""
        pass

    @abstractmethod
    def summarize_impact(self) -> str:
        """Ölçümün kullanıcı ve hedef açısından özet etkisini üretir."""
        pass

    def mark_validated(self) -> None:
        """Ölçümü doğrulanmış duruma geçirir."""
        self.status = "validated"

    def mark_rejected(self) -> None:
        """Ölçümü reddedilmiş duruma geçirir."""
        self.status = "rejected"

    @classmethod
    def from_dict(cls: type[T], data: dict[str, Any]) -> T:
        """Sözlük verisinden sınıf örneği üretir."""
        return cls(
            measurement_id=data["measurement_id"],
            device_id=data["device_id"],
            value=data["value"],
            recorded_at=data["recorded_at"],
            status=data.get("status", "raw"),
        )

    @staticmethod
    def is_in_range(amount: float, min_val: float, max_val: float) -> bool:
        """Belirtilen sayının verilen alt ve üst sınır içinde olup olmadığını kontrol eder."""
        return min_val <= amount <= max_val