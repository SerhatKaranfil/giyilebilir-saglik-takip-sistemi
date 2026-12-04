from abc import ABC, abstractmethod
from datetime import datetime
from .exceptions import InvalidMeasurementValueError, InvalidStatusTransitionError


# Tüm giyilebilir sağlık ölçümleri için soyut temel sınıf.
class MeasurementBase(ABC):
    VALID_STATUSES = ("raw", "validated", "rejected", "archived")
    ALLOWED_TRANSITIONS = {
        "raw": {"validated", "rejected", "archived"},
        "validated": {"archived"},
        "rejected": {"archived"},
        "archived": set(),
    }

    # Temel ölçüm alanlarını doğrulayıp ilk duruma atar.
    def __init__(
        self,
        measurement_id: str,
        device_id: str,
        value: float,
        recorded_at: datetime,
        status: str = "raw",
    ) -> None:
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

    # Ölçüm kimliğini döndürür.
    @property
    def measurement_id(self) -> str:
        return self._measurement_id

    # Ölçüm kimliğinin boş olmamasını doğrular.
    @measurement_id.setter
    def measurement_id(self, val: str) -> None:
        if not isinstance(val, str) or not val.strip():
            raise InvalidMeasurementValueError("Ölçüm kimliği boş olamaz.")
        self._measurement_id = val.strip()

    # Kaynağı olan cihaz kimliğini döndürür.
    @property
    def device_id(self) -> str:
        return self._device_id

    # Cihaz kimliğinin geçerli metin olmasını doğrular.
    @device_id.setter
    def device_id(self, val: str) -> None:
        if not isinstance(val, str) or not val.strip():
            raise InvalidMeasurementValueError("Cihaz kimliği boş olamaz.")
        self._device_id = val.strip()

    # Ölçüm değerini döndürür.
    @property
    def value(self) -> float:
        return self._value

    # Ölçüm değerinin sayısal olmasını doğrular.
    @value.setter
    def value(self, val: float) -> None:
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            raise InvalidMeasurementValueError("Ölçüm değeri sayısal olmalıdır.")
        self._value = float(val)

    # Ölçüm zaman damgasını döndürür.
    @property
    def recorded_at(self) -> datetime:
        return self._recorded_at

    # Ölçüm zamanının datetime nesnesi olduğunu doğrular.
    @recorded_at.setter
    def recorded_at(self, val: datetime) -> None:
        if not isinstance(val, datetime):
            raise InvalidMeasurementValueError("Kayıt zamanı datetime olmalıdır.")
        self._recorded_at = val

    # Mevcut ölçüm durumunu döndürür.
    @property
    def status(self) -> str:
        return self._status

    # Durum geçişinin tanımlı kurallara uygunluğunu denetler.
    @status.setter
    def status(self, new_status: str) -> None:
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

    # Ölçümün iş kurallarına göre doğrulanıp doğrulanmayacağını belirler.
    @abstractmethod
    def validate_reading(self) -> bool:
        pass

    # Ölçümün kullanıcı ve hedef açısından özet etkisini üretir.
    @abstractmethod
    def summarize_impact(self) -> str:
        pass

    # Ölçümü doğrulanmış duruma geçirir.
    def mark_validated(self) -> None:
        self.status = "validated"

    # Ölçümü reddedilmiş duruma geçirir.
    def mark_rejected(self) -> None:
        self.status = "rejected"

    # Sözlük verisinden sınıf örneği üretir.
    @classmethod
    def from_dict(cls, data: dict):
        return cls(
            measurement_id=data["measurement_id"],
            device_id=data["device_id"],
            value=data["value"],
            recorded_at=data["recorded_at"],
            status=data.get("status", "raw"),
        )

    # Belirtilen sayının verilen alt ve üst sınır içinde olup olmadığını kontrol eder.
    @staticmethod
    def is_in_range(amount: float, min_val: float, max_val: float) -> bool:
        return min_val <= amount <= max_val