from abc import ABC, abstractmethod
from datetime import datetime, timezone
import math
import re

type JsonValue = str | int | float | bool | None | list["JsonValue"] | dict[str, "JsonValue"]

# Tüm giyilebilir sağlık cihazları için soyut sınıf
class WearableDeviceBase(ABC):
    DEVICE_TYPE: str = "WearableDeviceBase"
    SUPPORTED_STATUSES: tuple[str, ...] = ("paired", "syncing", "offline", "retired")
    DEVICE_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{2,31}$")
    FIRMWARE_PATTERN = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")

    # Ortak cihaz özelliklerini doğrulayarak yeni bir cihaz nesnesi başlatır 
    def __init__(self, device_id: str, owner_name: str, model: str,
        battery_level: int | float = 100, status: str = "paired", firmware_version: str = "1.0.0",
    ):
        self._device_id = self.validate_device_id(device_id)
        self._owner_name = self.normalize_owner_name(owner_name)
        self._model = self.validate_non_empty_text(model, "model")
        self._battery_level = self.validate_battery_value(battery_level)
        self._firmware_version = self.validate_firmware_version(firmware_version)
        self._status = self.validate_status_value(status)
        self._created_at = self.current_timestamp()
        self._last_synced_at: str | None = None
        self._sync_count = 0

    @property
    def device_id(self):
        return self._device_id

    @property
    def device_type(self):
        return self.DEVICE_TYPE

    @property
    def owner_name(self):
        return self._owner_name

    # Cihaz sahibinin adını doğrular
    @owner_name.setter
    def owner_name(self, value: str):
        self._owner_name = self.normalize_owner_name(value)

    @property
    def model(self):
        return self._model

    # Cihaz model adını doğrular
    @model.setter
    def model(self, value: str):
        self._model = self.validate_non_empty_text(value, "model")

    @property
    def battery_level(self):
        return self._battery_level

    # Pil yüzdesini 0-100 aralığında ve bool olmayan sayısal değer olarak doğrular
    @battery_level.setter
    def battery_level(self, value: int | float):
        self._battery_level = self.validate_battery_value(value)

    @property
    def status(self):
        return self._status

    # Cihaz durumunu doğrular
    @status.setter
    def status(self, new_status: str):
        self._status = self.validate_status_value(new_status)

    @property
    def firmware_version(self):
        return self._firmware_version

    # Yazılım sürümünü semantik sürüm biçiminde doğrular
    @firmware_version.setter
    def firmware_version(self, value: str):
        self._firmware_version = self.validate_firmware_version(value)

    @property
    def created_at(self):
        return self._created_at

    @property
    def last_synced_at(self):
        return self._last_synced_at

    @property
    def sync_count(self):
        return self._sync_count

    # Cihaz türüne ve ayarlarına göre kalan pil süresini hesaplayan metod
    @abstractmethod
    def estimate_remaining_hours(self) -> float:
        raise NotImplementedError

    # Cihazın desteklediği sağlık ve hareket sensörlerinin listesini döndürür
    @abstractmethod
    def get_sensor_capabilities(self) -> list[str]:
        raise NotImplementedError

    # Cihaza özgü donanım ve çalışma sağlığı tanılama raporunu üretir
    @abstractmethod
    def run_diagnostics(self) -> dict[str, JsonValue]:
        raise NotImplementedError

    # Cihaz nesnesini JSON uyumlu sözlük biçimine dönüştürür
    @abstractmethod
    def to_dict(self) -> dict[str, JsonValue]:
        raise NotImplementedError

    # Cihaz kimliğinin biçimini ve uzunluğunu doğrular
    @staticmethod
    def validate_device_id(device_id: object) -> str:
        if not isinstance(device_id, str) or not device_id.strip():
            raise ValueError("Cihaz kimliği boş olmayan bir metin olmalıdır.")
        cleaned = device_id.strip()
        if not WearableDeviceBase.DEVICE_ID_PATTERN.match(cleaned):
            raise ValueError("Cihaz kimliği 3-32 karakter olmalı; harf/rakamla başlayıp yalnızca harf, rakam, '-' ve '_' içermelidir.")
        return cleaned

    # Pil yüzdesinin bool olmayan ve 0-100 aralığında sonlu bir değer olup olmadığını doğrular
    @staticmethod
    def validate_battery_value(value: object) -> int | float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("Pil seviyesi bool olmayan sayısal bir değer olmalıdır.")
        if math.isnan(value) or math.isinf(value) or value < 0 or value > 100:
            raise ValueError("Pil seviyesi 0 ile 100 arasında sonlu bir sayı olmalıdır.")
        return round(value, 2) if isinstance(value, float) else int(value)

    # Cihaz sahibi adını temizler, fazla boşlukları kaldırır ve en az 2 karakter olup olmadığını doğrular
    @staticmethod
    def normalize_owner_name(owner_name: object) -> str:
        normalized = WearableDeviceBase.validate_non_empty_text(owner_name, "owner_name")
        if len(normalized) < 2:
            raise ValueError("Cihaz sahibi adı en az 2 karakter olmalıdır.")
        return normalized

    # Metin alanının boş olmayan bir string olduğunu doğrular
    @staticmethod
    def validate_non_empty_text(value: object, field_name: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"'{field_name}' alanı boş olmayan bir metin olmalıdır.")
        return " ".join(value.strip().split())

    # Yazılım sürümünün (X.Y.Z) biçimine uyduğunu doğrular
    @staticmethod
    def validate_firmware_version(version: object) -> str:
        cleaned = WearableDeviceBase.validate_non_empty_text(version, "firmware_version")
        if not WearableDeviceBase.FIRMWARE_PATTERN.match(cleaned):
            raise ValueError("Yazılım sürümü 'X.Y.Z' biçiminde olmalıdır (ör. 1.2.0).")
        return cleaned

    # Durum değerinin desteklenen durumlardan biri olduğunu doğrular
    @staticmethod
    def validate_status_value(status: object) -> str:
        if not isinstance(status, str) or not status.strip():
            raise ValueError("Cihaz durumu boş olmayan bir metin olmalıdır.")
        normalized = status.strip().lower()
        if normalized not in WearableDeviceBase.SUPPORTED_STATUSES:
            allowed = ", ".join(WearableDeviceBase.SUPPORTED_STATUSES)
            raise ValueError(f"Geçersiz cihaz durumu: '{status}'. İzin verilenler: {allowed}.")
        return normalized

    # UTC tabanlı geçerli ISO-8601 zaman damgasını üretir
    @staticmethod
    def current_timestamp() -> str:
        return datetime.now(timezone.utc).replace(microsecond=0).isoformat()

    # Cihazın geliştirici odaklı metnini döndürür
    def __repr__(self) -> str:
        return f"{self.device_type}(device_id={self._device_id!r}, owner_name={self._owner_name!r}, battery_level={self._battery_level!r}, status={self._status!r})"

    # Cihazın kullanıcıya yönelik metnini döndürür
    def __str__(self) -> str:
        return f"{self.device_type} [{self._device_id}] {self._model} | Sahip: {self._owner_name} | Pil: %{self._battery_level} | Durum: {self._status}"