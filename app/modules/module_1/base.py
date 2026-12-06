from abc import ABC, abstractmethod
from datetime import datetime, timezone
import math
import re
from app.modules.module_1.exceptions import (
    DeviceRetiredError,
    InvalidDeviceDataError,
    InvalidStatusTransitionError,
    DeviceModuleError,
)

type JsonValue = str | int | float | bool | None | list["JsonValue"] | dict[str, "JsonValue"]

# Tüm giyilebilir sağlık cihazları için soyut sınıf
class WearableDeviceBase(ABC):
    DEVICE_TYPE: str = "WearableDeviceBase"
    SUPPORTED_STATUSES: tuple[str, ...] = ("paired", "syncing", "offline", "retired")
    DEVICE_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{2,31}$")
    FIRMWARE_PATTERN = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
    ALLOWED_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "paired": ("syncing", "offline", "retired"),
    "syncing": ("paired", "offline", "retired"),
    "offline": ("paired", "retired"),
    "retired": (),
    }
    DEFAULT_LOW_BATTERY_THRESHOLD: int = 20
    CRITICAL_BATTERY_THRESHOLD: int = 10
    _SUBCLASS_REGISTRY: dict[str, type["WearableDeviceBase"]] = {}


    # Alt sınıfları tanımlandığı anda doğrular ve kayıt defterine otomatik ekler
    def __init_subclass__(cls, **kwargs: object):
        super().__init_subclass__(**kwargs)
        if ABC in cls.__bases__ or "DEVICE_TYPE" not in cls.__dict__:
            return
        clean_type = cls.validate_non_empty_text(cls.DEVICE_TYPE, "DEVICE_TYPE")
        normalized_key = clean_type.lower()
        if normalized_key == WearableDeviceBase.DEVICE_TYPE.lower():
            raise InvalidDeviceDataError(
                "Alt sınıfın 'DEVICE_TYPE' değeri temel sınıftan farklı olmalıdır.",
                field_name="DEVICE_TYPE",
            )
        existing = cls._SUBCLASS_REGISTRY.get(normalized_key)
        if existing is not None and existing is not cls:
            raise InvalidDeviceDataError(
                f"'{clean_type}' cihaz türü zaten '{existing.__name__}' sınıfı için kayıtlı.",
                field_name="DEVICE_TYPE",
            )
        cls._SUBCLASS_REGISTRY[normalized_key] = cls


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
        self.ensure_not_retired("sahip güncelleme")
        self._owner_name = self.normalize_owner_name(value)

    @property
    def model(self):
        return self._model

    # Cihaz model adını doğrular
    @model.setter
    def model(self, value: str):
        self.ensure_not_retired("model güncelleme")
        self._model = self.validate_non_empty_text(value, "model")

    @property
    def battery_level(self):
        return self._battery_level

    # Pil yüzdesini 0-100 aralığında ve bool olmayan sayısal değer olarak doğrular
    @battery_level.setter
    def battery_level(self, value: int | float):
        self.ensure_not_retired("pil seviyesi güncelleme")
        self._battery_level = self.validate_battery_value(value)

    @property
    def status(self):
        return self._status

    # Cihaz durumunu doğrular
    @status.setter
    def status(self, new_status: str):
        self.update_status(new_status)

    @property
    def firmware_version(self):
        return self._firmware_version

    # Yazılım sürümünü yalnızca daha güncel bir sürüme yükselterek günceller
    @firmware_version.setter
    def firmware_version(self, value: str):
        self.update_firmware(value)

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

    # Durum geçiş kurallarına göre cihaz durumunu günceller
    def update_status(self, new_status: str):
        self.ensure_not_retired("Durum güncelleme")
        target = self.validate_status_value(new_status)
        if target == self._status:
            raise InvalidStatusTransitionError(
                self._status,
                target,
                device_id=self._device_id,
                message=f"Cihaz zaten '{self._status}' durumunda.")
        if not self.can_transition(self._status, target):
            raise InvalidStatusTransitionError(self._status, target, device_id=self._device_id)
        self._status = target
        return self._status

    # Pili tüketir ve değeri sıfırın altına düşürmeden günceller
    def consume_battery(self, amount: int | float):
        self.ensure_not_retired("pil tüketimi")
        delta = self.validate_battery_value(amount, positive_only=True, field_name="amount")
        updated = max(0, self._battery_level - delta)
        self._battery_level = round(updated, 2) if isinstance(updated, float) else updated
        return self._battery_level

    # Pili şarj eder ve değeri yüzün üzerine çıkarmadan günceller
    def charge_battery(self, amount: int | float):
        self.ensure_not_retired("şarj etme")
        delta = self.validate_battery_value(amount, positive_only=True, field_name="amount")
        updated = min(100, self._battery_level + delta)
        self._battery_level = round(updated, 2) if isinstance(updated, float) else updated
        return self._battery_level

    # Başarılı senkronizasyonu kaydeder ve isteğe bağlı pil maliyetini düşer
    def record_sync(self, battery_cost: int | float = 0, sync_time: str | None = None) -> dict[str, JsonValue]:
        self.ensure_not_retired("senkronizasyon kaydı")
        if self._status == "offline":
            raise DeviceModuleError(
                "Çevrimdışı (offline) durumdaki cihaz senkronize edilemez.",
                device_id=self._device_id,
            )
        valid_cost = self.validate_battery_value(battery_cost, field_name="battery_cost")
        resolved_time = (
            self.validate_timestamp(sync_time, "sync_time")
            if sync_time is not None
            else self.current_timestamp()
        )
        if valid_cost > 0:
            self.consume_battery(valid_cost)
        self._sync_count += 1
        self._last_synced_at = resolved_time
        return {
            "device_id": self._device_id,
            "sync_count": self._sync_count,
            "last_synced_at": self._last_synced_at,
            "battery_level": self._battery_level,
        }

    # Cihazın durumunu retired yapar
    def retire(self) -> None:
        self.update_status("retired")

    # Cihaz pilinin verilen eşik değerinin altında veya eşit olup olmadığını kontrol eder
    def is_low_battery(self, threshold: int | float = DEFAULT_LOW_BATTERY_THRESHOLD):
        return self._battery_level <= self.validate_battery_value(threshold, field_name="threshold")

    # Cihazın aktif çalışma durumlarından birinde olup olmadığını döndürür
    def is_active(self):
        return self._status in ("paired", "syncing")

    # Cihazın kullanımdan kaldırılıp kaldırılmadığını döndürür
    def is_retired(self):
        return self._status == "retired"

    # Cihaz kullanımdan kaldırılmışsa değişiklik yapılmasını engellemek için hata fırlatır
    def ensure_not_retired(self, operation: str = "güncelleme"):
        if self._status == "retired":
            raise DeviceRetiredError(self._device_id, operation=operation)

    # Cihazın belirli bir sensörü destekleyip desteklemediğini denetler
    def has_sensor(self, sensor_name: str):
        clean_name = self.validate_non_empty_text(sensor_name, "sensor_name").lower()
        return any(sensor.lower() == clean_name for sensor in self.get_sensor_capabilities())

    # Yazılım sürümünü daha yeni bir sürüme yükseltir eski ve yeni sürümü döndürür
    def update_firmware(self, new_version: str):
        self.ensure_not_retired("yazılım güncelleme")
        target = self.validate_firmware_version(new_version)
        if self.compare_firmware_versions(self._firmware_version, target) >= 0:
            msg = f"Yeni yazılım sürümü ({target}) mevcut sürümden ({self._firmware_version}) güncel olmalıdır."
            raise InvalidDeviceDataError(msg, field_name="firmware_version", device_id=self._device_id) 
        previous = self._firmware_version
        self._firmware_version = target
        return previous, self._firmware_version

    # Alt sınıfların to_dict() çıktısına ekleyeceği ortak alanları döndürür
    def _base_to_dict(self) -> dict[str, JsonValue]:
        return {
            "device_type": self.device_type,
            "device_id": self._device_id,
            "owner_name": self._owner_name,
            "model": self._model,
            "battery_level": self._battery_level,
            "status": self._status,
            "firmware_version": self._firmware_version,
            "created_at": self._created_at,
            "last_synced_at": self._last_synced_at,
            "sync_count": self._sync_count,
            "estimated_remaining_hours": self.estimate_remaining_hours(),
            "sensor_count": len(self.get_sensor_capabilities()),
        }

    # Alt sınıfların raporlarına temel pil, bağlantı ve senkronizasyon kontrollerini ekler
    def _base_diagnostics(self) -> dict[str, JsonValue]:
        warnings: list[JsonValue] = []
        if self.is_retired():
            health_status = "retired"
            warnings.append("Cihaz kullanımdan kaldırılmış durumda.")
        else:
            if self._battery_level <= self.CRITICAL_BATTERY_THRESHOLD:
                health_status = "critical"
                warnings.append("Pil seviyesi kritik düzeyde.")
            elif self._battery_level <= self.DEFAULT_LOW_BATTERY_THRESHOLD or self._status == "offline":
                health_status = "warning"
                if self._battery_level <= self.DEFAULT_LOW_BATTERY_THRESHOLD:
                    warnings.append("Pil seviyesi düşük.")
            else:
                health_status = "healthy"

            if self._status == "offline":
                warnings.append("Cihaz çevrimdışı; yeniden eşleştirme gerekir.")
            if self._sync_count == 0:
                warnings.append("Cihaz henüz hiç senkronize edilmedi.")

        return {
            "device_id": self._device_id,
            "device_type": self.device_type,
            "status": self._status,
            "battery_level": self._battery_level,
            "estimated_remaining_hours": self.estimate_remaining_hours(),
            "health_status": health_status,
            "warnings": warnings,
        }

    # JSON verisinden geri yüklenen zaman damgalarını ve senkronizasyon sayısını doğrular
    def _restore_metadata(self, data: dict[str, JsonValue]) -> None:
        created_at = (
            self.validate_timestamp(data["created_at"], "created_at")
            if data.get("created_at") is not None
            else self._created_at
        )
        last_synced_at = (
            self.validate_timestamp(data["last_synced_at"], "last_synced_at")
            if data.get("last_synced_at") is not None
            else None
        )
        sync_count = self._sync_count
        if data.get("sync_count") is not None:
            raw = data["sync_count"]
            if isinstance(raw, bool) or not isinstance(raw, int) or raw < 0:
                raise InvalidDeviceDataError(
                    "Senkronizasyon sayısı negatif olmayan tam sayı olmalıdır.",
                    field_name="sync_count",
                    device_id=self._device_id,
                )
            sync_count = raw

        if sync_count > 0 and last_synced_at is None:
            raise InvalidDeviceDataError(
                "Senkronizasyon sayısı 0'dan büyükken 'last_synced_at' alanı boş olamaz.",
                field_name="last_synced_at",
                device_id=self._device_id,
            )
        if sync_count == 0 and last_synced_at is not None:
            raise InvalidDeviceDataError(
                "Senkronizasyon sayısı 0 iken 'last_synced_at' alanı dolu olamaz.",
                field_name="sync_count",
                device_id=self._device_id,
            )
        self._created_at = created_at
        self._last_synced_at = last_synced_at
        self._sync_count = sync_count

    # İki durum arasındaki geçişin izin verilip verilmediğini kontrol eder
    @classmethod
    def can_transition(cls, current_status: str, target_status: str):
        return cls.validate_status_value(target_status) in cls.ALLOWED_TRANSITIONS[cls.validate_status_value(current_status)]

    # Kayıtlı tüm cihaz alt sınıf adlarını döndürür
    @classmethod
    def registered_device_types(cls) -> tuple[str, ...]:
        return tuple(subclass.DEVICE_TYPE for subclass in cls._SUBCLASS_REGISTRY.values())

    # Verilen cihaz türü adına karşılık gelen kayıtlı alt sınıfı döndürür
    @classmethod
    def get_subclass(cls, device_type: str) -> type["WearableDeviceBase"] | None:
        clean_type = cls.validate_non_empty_text(device_type, "device_type").lower()
        return cls._SUBCLASS_REGISTRY.get(clean_type)

    
    # Alt sınıfların from_dict() metotlarında ortak temel alanları tek noktadan ayıklar
    @classmethod
    def _extract_base_kwargs(cls, data: dict[str, JsonValue]) -> dict[str, JsonValue]:
        if not isinstance(data, dict):
            raise InvalidDeviceDataError(f"{cls.DEVICE_TYPE} verisi sözlük olmalıdır.", field_name="data")
        if "device_type" in data and str(data["device_type"]).strip().lower() != cls.DEVICE_TYPE.lower():
            raise InvalidDeviceDataError(
                f"Beklenen cihaz türü '{cls.DEVICE_TYPE}', gelen: '{data['device_type']}'.",
                field_name="device_type")
        for field in ("device_id", "owner_name", "model"):
            if field not in data:
                raise InvalidDeviceDataError(
                    f"{cls.DEVICE_TYPE} verisinde '{field}' alanı zorunludur.",
                    field_name=field)
        return {
            "device_id": data["device_id"],
            "owner_name": data["owner_name"],
            "model": data["model"],
            "battery_level": data.get("battery_level", 100),
            "status": data.get("status", "paired"),
            "firmware_version": data.get("firmware_version", "1.0.0"),
        }

    # Sözlük verisindeki cihaz türüne göre ilgili alt sınıf örneğini oluşturur
    @classmethod
    def from_dict(cls, data: dict[str, JsonValue]) -> "WearableDeviceBase":
        if not isinstance(data, dict):
            raise InvalidDeviceDataError("Cihaz verisi sözlük biçiminde olmalıdır.", field_name="data")  
        clean_type = cls.validate_non_empty_text(data.get("device_type"), "device_type")
        subclass = cls._SUBCLASS_REGISTRY.get(clean_type.lower())
        if subclass is None:
            raise InvalidDeviceDataError(f"Desteklenmeyen cihaz türü: '{clean_type}'.", field_name="device_type")  
        if subclass.from_dict.__func__ is WearableDeviceBase.from_dict.__func__:
            raise NotImplementedError(f"'{subclass.__name__}' sınıfı 'from_dict' metodunu uygulamalıdır.")
        return subclass.from_dict(data)
    
    # Cihaz kimliğinin biçimini ve uzunluğunu doğrular
    @classmethod
    def validate_device_id(cls, device_id: object) -> str:
        if not isinstance(device_id, str) or not device_id.strip():
            raise InvalidDeviceDataError("Cihaz kimliği boş olmayan bir metin olmalıdır.", field_name="device_id")
        cleaned = device_id.strip()
        if not cls.DEVICE_ID_PATTERN.match(cleaned):
            msg = "Cihaz kimliği 3-32 karakter olmalı; harf/rakamla başlayıp yalnızca harf, rakam, '-' ve '_' içermelidir."
            raise InvalidDeviceDataError(msg, field_name="device_id")
        return cleaned

    #Yazılım sürümünün (X.Y.Z) biçimine uyduğunu doğrular
    @classmethod
    def validate_firmware_version(cls, version: object) -> str:
        cleaned = cls.validate_non_empty_text(version, "firmware_version")
        if not cls.FIRMWARE_PATTERN.match(cleaned):
            raise InvalidDeviceDataError(
                "Yazılım sürümü 'X.Y.Z' biçiminde olmalıdır (ör. 1.2.0).",
                field_name="firmware_version",
            )
        return cleaned

    # İki yazılım sürümünü karşılaştırarak -1, 0 veya 1 döndürür
    @classmethod
    def compare_firmware_versions(cls, current: str, target: str) -> int:
        c_parts = tuple(int(p) for p in cls.validate_firmware_version(current).split("."))
        t_parts = tuple(int(p) for p in cls.validate_firmware_version(target).split("."))
        return -1 if c_parts < t_parts else (1 if c_parts > t_parts else 0)

    #Durum değerinin desteklenen durumlardan biri olduğunu doğrular
    @classmethod
    def validate_status_value(cls, status: object) -> str:
        if not isinstance(status, str) or not status.strip():
            raise InvalidDeviceDataError("Cihaz durumu boş olmayan bir metin olmalıdır.", field_name="status")
        normalized = status.strip().lower()
        if normalized not in cls.SUPPORTED_STATUSES:
            allowed = ", ".join(cls.SUPPORTED_STATUSES)
            raise InvalidDeviceDataError(
                f"Geçersiz cihaz durumu: '{status}'. İzin verilenler: {allowed}.",
                field_name="status",
            )
        return normalized

    # Pil yüzdesinin bool olmayan ve 0-100 aralığında sonlu bir değer olup olmadığını doğrular
    @staticmethod
    def validate_battery_value(value: object, positive_only: bool = False, field_name: str = "battery_level") -> int | float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise InvalidDeviceDataError(
                "Pil seviyesi bool olmayan sayısal bir değer olmalıdır.",
                field_name="battery_level")
        if not math.isfinite(value) or value < 0 or value > 100:
            raise InvalidDeviceDataError(
                "Pil seviyesi 0 ile 100 arasında sonlu bir sayı olmalıdır.",
                field_name="battery_level")
        normalized = round(value, 2) if isinstance(value, float) else int(value)
        if positive_only and normalized <= 0:
            raise InvalidDeviceDataError(
                "Pil işlem miktarı 0'dan büyük olmalıdır.",
                field_name="battery_level")
        return normalized

    # Cihaz sahibi adını temizler, fazla boşlukları kaldırır ve en az 2 karakter olup olmadığını doğrular
    @staticmethod
    def normalize_owner_name(owner_name: object) -> str:
        normalized = WearableDeviceBase.validate_non_empty_text(owner_name, "owner_name")
        if len(normalized) < 2:
            raise InvalidDeviceDataError("Cihaz sahibi adı en az 2 karakter olmalıdır.", field_name="owner_name") 
        return normalized

    # Metin alanının boş olmayan bir string olduğunu doğrular
    @staticmethod
    def validate_non_empty_text(value: object, field_name: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise InvalidDeviceDataError(f"'{field_name}' alanı boş olmayan bir metin olmalıdır.", field_name=field_name)  
        return " ".join(value.strip().split())

    # UTC tabanlı geçerli ISO-8601 zaman damgasını üretir
    @staticmethod
    def current_timestamp() -> str:
        return datetime.now(timezone.utc).replace(microsecond=0).isoformat()

    # Mantıksal bayrak alanının kesinlikle bool tipinde olduğunu doğrular
    @staticmethod
    def validate_bool_flag(value: object, field_name: str):
        if not isinstance(value, bool):
            raise InvalidDeviceDataError(f"'{field_name}' alanı (True/False) olmalıdır.", field_name=field_name)
        return value

    # Türkçe ve İngilizce harfler için büyük-küçük harf duyarsız arama anahtarı üretir
    @staticmethod
    def normalize_search_key(text: object, field_name: str = "search_text") -> str:
        collapsed = WearableDeviceBase.validate_non_empty_text(text, field_name)
        return collapsed.replace("İ", "i").replace("I", "i").replace("ı", "i").casefold()

    #Zaman damgasının geçerli bir ISO-8601 tarih-saat metni olduğunu doğrular
    @staticmethod
    def validate_timestamp(value: object, field_name: str = "timestamp") -> str:
        cleaned = WearableDeviceBase.validate_non_empty_text(value, field_name)
        try:
            datetime.fromisoformat(cleaned)
        except ValueError as exc:
            raise InvalidDeviceDataError(
                f"'{field_name}' alanı geçerli bir ISO-8601 zaman damgası olmalıdır.",
                field_name=field_name,
            ) from exc
        return cleaned

    # Cihazın geliştirici odaklı metnini döndürür
    def __repr__(self):
        return (
            f"{self.device_type}(device_id={self._device_id!r}, owner_name={self._owner_name!r}, "
            f"battery_level={self._battery_level!r}, status={self._status!r})" )

    # Cihazın kullanıcıya yönelik metnini döndürür
    def __str__(self):
        return (
            f"{self.device_type} [{self._device_id}] {self._model} | "
            f"Sahip: {self._owner_name} | Pil: %{self._battery_level} | Durum: {self._status}")

    #İki cihaz nesnesinin aynı tür ve aynı device_id değerine sahip olup olmadığını kontrol eder
    def __eq__(self, other: object) -> bool:
        if type(self) is not type(other):
            return NotImplemented
        return self._device_id == other._device_id

    #Sözlük ve küme kullanımı için değişmeyen özetini döndürür
    def __hash__(self) -> int:
        return hash((type(self), self._device_id))             