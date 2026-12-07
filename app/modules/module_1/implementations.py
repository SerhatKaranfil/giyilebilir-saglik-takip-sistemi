from app.modules.module_1.base import JsonValue, WearableDeviceBase
from app.modules.module_1.exceptions import (
    DuplicateDeviceError,
    InvalidDeviceDataError,
    InvalidStatusTransitionError,
)
from app.modules.module_1.repository import DeviceRepository
import math

# Ekran, GPS ve sürekli açık ekran özelliklerine sahip akıllı saat sınıfı
class SmartWatch(WearableDeviceBase):
    DEVICE_TYPE: str = "SmartWatch"
    SUPPORTED_SCREEN_TYPES: tuple[str, ...] = ("AMOLED", "OLED", "LCD", "MIP")
    SCREEN_POWER_FACTORS: dict[str, float] = {"AMOLED": 1.0, "OLED": 1.05, "LCD": 1.25, "MIP": 0.7}
    BASE_FULL_CHARGE_HOURS: float = 48.0
    AOD_WARNING_BATTERY_THRESHOLD: int = 30
    GPS_WARNING_BATTERY_THRESHOLD: int = 20

    # Akıllı saati temel ve ekran GPS özellikleriyle doğrulayarak başlatır
    def __init__(
        self, device_id: str, owner_name: str, model: str, battery_level: int | float = 100,
        status: str = "paired", firmware_version: str = "1.0.0", screen_type: str = "AMOLED",
        always_on_display: bool = False, has_gps: bool = True,
    ):
        super().__init__(device_id, owner_name, model, battery_level, status, firmware_version)
        self._screen_type = self.validate_screen_type(screen_type)
        self._always_on_display = self.validate_bool_flag(always_on_display, "always_on_display")
        self._has_gps = self.validate_bool_flag(has_gps, "has_gps")

    @property
    def screen_type(self):
        return self._screen_type

    # Ekran panel türünü doğrulayarak günceller
    @screen_type.setter
    def screen_type(self, value: str):
        self.ensure_not_retired("ekran türü güncelleme")
        self._screen_type = self.validate_screen_type(value)

    @property
    def always_on_display(self):
        return self._always_on_display

    # Sürekli açık ekran özelliğini doğrulayarak günceller
    @always_on_display.setter
    def always_on_display(self, value: bool):
        self.ensure_not_retired("sürekli açık ekran ayarı")
        self._always_on_display = self.validate_bool_flag(value, "always_on_display")

    @property
    def has_gps(self):
        return self._has_gps

    # Dahili GPS modülü bilgisini doğrulayarak günceller
    @has_gps.setter
    def has_gps(self, value: bool):
        self.ensure_not_retired("GPS ayarı güncelleme")
        self._has_gps = self.validate_bool_flag(value, "has_gps")

    # Sürekli açık ekran özelliğini açıp kapatarak yeni durumu döndürür
    def toggle_always_on_display(self):
        self.ensure_not_retired("sürekli açık ekran değiştirme")
        self._always_on_display = not self._always_on_display
        return self._always_on_display

    # Ekran türü, sürekli açık ekran ve GPS yüküne göre güç tüketim katsayısını hesaplar
    def calculate_screen_power_factor(self):
        factor = self.SCREEN_POWER_FACTORS[self._screen_type]
        factor += (0.35 if self._always_on_display else 0.0) + (0.2 if self._has_gps else 0.0)
        return round(factor, 2)

    # Pil yüzdesi, güç katsayısı ve çalışma durumuna göre kalan kullanım süresini tahmin eder
    def estimate_remaining_hours(self):
        if self.is_retired() or self.battery_level == 0:
            return 0.0
        if self.status == "syncing":
            status_multiplier = 0.85
        elif self.status == "offline":
            status_multiplier = 1.25
        else:
            status_multiplier = 1.0
        hours = (self.BASE_FULL_CHARGE_HOURS / self.calculate_screen_power_factor()) * (self.battery_level / 100.0)
        return round(hours * status_multiplier, 2)

    # Akıllı saatin desteklediği sağlık ve konum sensörlerini listeler
    def get_sensor_capabilities(self):
        sensors = ["heart_rate", "spo2", "accelerometer", "gyroscope", "ecg", "barometer"]
        if self._has_gps:
            sensors.append("gps")
        return sensors

    # Akıllı saate özgü ekran, GPS ve enerji tüketimi tanılama raporunu üretir
    def run_diagnostics(self) -> dict[str, JsonValue]:
        report = self._base_diagnostics()
        recommendations: list[JsonValue] = []
        if not self.is_retired():
            if self._always_on_display and self.battery_level <= self.AOD_WARNING_BATTERY_THRESHOLD:
                recommendations.append("Pil ömrünü uzatmak için sürekli açık ekran özelliğini kapatın.")
            if self._has_gps and self.battery_level <= self.GPS_WARNING_BATTERY_THRESHOLD:
                recommendations.append("Düşük pilde kesintisiz GPS takibini durdurun.")
            if self._screen_type == "LCD" and self._always_on_display:
                recommendations.append("LCD panelde sürekli açık ekran yüksek enerji tüketimine yol açar.")
        report["device_specific_checks"] = {
            "screen_type": self._screen_type,
            "always_on_display": self._always_on_display,
            "has_gps": self._has_gps,
            "screen_power_factor": self.calculate_screen_power_factor(),
        }
        report["recommendations"] = recommendations
        return report

    # Akıllı saat nesnesini JSON uyumlu sözlüğe dönüştürür
    def to_dict(self) -> dict[str, JsonValue]:
        data = self._base_to_dict()
        data.update(
            {
                "screen_type": self._screen_type,
                "always_on_display": self._always_on_display,
                "has_gps": self._has_gps,
            }
        )
        return data

    # Sözlük verisinden doğrulanmış bir SmartWatch örneği oluşturur
    @classmethod
    def from_dict(cls, data: dict[str, JsonValue]) -> "SmartWatch":
        device = cls(
            **cls._extract_base_kwargs(data),
            screen_type=data.get("screen_type", "AMOLED"),
            always_on_display=data.get("always_on_display", False),
            has_gps=data.get("has_gps", True),
        )
        device._restore_metadata(data)
        return device

    # Ekran türünün desteklenen panel listesinde olduğunu doğrular
    @classmethod
    def validate_screen_type(cls, screen_type: object) -> str:
        cleaned = cls.validate_non_empty_text(screen_type, "screen_type").upper()
        if cleaned not in cls.SUPPORTED_SCREEN_TYPES:
            allowed = ", ".join(cls.SUPPORTED_SCREEN_TYPES)
            raise InvalidDeviceDataError(
                f"Desteklenmeyen ekran türü: '{screen_type}'. İzin verilenler: {allowed}.",
                field_name="screen_type",
            )
        return cleaned

# Uzun pil ömürlü, suya dayanıklı ve uyku takipli akıllı bileklik sınıfı
class FitnessBand(WearableDeviceBase):
    DEVICE_TYPE: str = "FitnessBand"
    SUPPORTED_STRAP_MATERIALS: tuple[str, ...] = ("silicone", "fluoroelastomer", "nylon", "leather", "metal")
    SWIM_SAFE_MIN_ATM: float = 5.0
    MAX_WATER_RESISTANCE_ATM: float = 20.0
    BASE_DAILY_DRAIN_PERCENT: float = 14.0
    SLEEP_TRACKING_LOW_BATTERY_THRESHOLD: int = 15

    # Akıllı bilekliği temel ve su koruma özellikleriyle doğrulayarak başlatır
    def __init__(
        self, device_id: str, owner_name: str, model: str, battery_level: int | float = 100,
        status: str = "paired", firmware_version: str = "1.0.0", water_resistance_atm: int | float = 5.0,
        strap_material: str = "silicone", sleep_tracking_enabled: bool = True,
    ):
        super().__init__(device_id, owner_name, model, battery_level, status, firmware_version)
        self._water_resistance_atm = self.validate_water_resistance(water_resistance_atm)
        self._strap_material = self.validate_strap_material(strap_material)
        self._sleep_tracking_enabled = self.validate_bool_flag(sleep_tracking_enabled, "sleep_tracking_enabled")

    @property
    def water_resistance_atm(self):
        return self._water_resistance_atm

    # Su geçirmezlik derecesini doğrulayarak günceller
    @water_resistance_atm.setter
    def water_resistance_atm(self, value: int | float):
        self.ensure_not_retired("su geçirmezlik güncelleme")
        self._water_resistance_atm = self.validate_water_resistance(value)

    @property
    def strap_material(self):
        return self._strap_material

    # Bileklik kayış malzemesini doğrulayarak günceller
    @strap_material.setter
    def strap_material(self, value: str):
        self.ensure_not_retired("kayış malzemesi güncelleme")
        self._strap_material = self.validate_strap_material(value)

    @property
    def sleep_tracking_enabled(self):
        return self._sleep_tracking_enabled

    # Uyku takibi özelliğini doğrulayarak günceller
    @sleep_tracking_enabled.setter
    def sleep_tracking_enabled(self, value: bool):
        self.ensure_not_retired("uyku takibi ayarı")
        self._sleep_tracking_enabled = self.validate_bool_flag(value, "sleep_tracking_enabled")

    # Bilekliğin yüzme için yeterli su korumasına sahip olup olmadığını döndürür
    def is_swim_safe(self):
        return self._water_resistance_atm >= self.SWIM_SAFE_MIN_ATM

    # Uyku takibi özelliğini açıp kapatarak yeni durumu döndürür
    def toggle_sleep_tracking(self):
        self.ensure_not_retired("uyku takibi değiştirme")
        self._sleep_tracking_enabled = not self._sleep_tracking_enabled
        return self._sleep_tracking_enabled

    # Bilekliğin mevcut ayarlarına göre günlük tahmini pil tüketim yüzdesini hesaplar
    def calculate_daily_drain_percent(self):
        drain = self.BASE_DAILY_DRAIN_PERCENT
        if self._sleep_tracking_enabled:
            drain += 2.5
        if self.status == "syncing":
            drain += 1.5
        elif self.status == "offline":
            drain -= 3.0
        return round(max(4.0, drain), 2)

    # Günlük tüketim oranına göre kalan pil süresini hesaplar
    def estimate_remaining_hours(self):
        if self.is_retired() or self.battery_level == 0:
            return 0.0
        return round((self.battery_level / self.calculate_daily_drain_percent()) * 24.0, 2)

    # Akıllı bilekliğin desteklediği aktivite ve sağlık sensörlerini listeler
    def get_sensor_capabilities(self):
        sensors = ["heart_rate", "spo2", "accelerometer", "step_counter"]
        if self._sleep_tracking_enabled:
            sensors.append("sleep_stage_tracker")
        if self.is_swim_safe():
            sensors.append("swim_stroke_detector")
        return sensors

    # Akıllı bilekliğe özgü su koruma, kayış ve uyku takibi raporu üretir
    def run_diagnostics(self) -> dict[str, JsonValue]:
        report = self._base_diagnostics()
        recommendations: list[JsonValue] = []
        if not self.is_retired():
            if not self.is_swim_safe():
                recommendations.append("Cihaz 5 ATM altındadır; yüzme ve derin su teması önerilmez.")
            if self.is_swim_safe() and self._strap_material == "leather":
                recommendations.append("Su sporları öncesinde deri kayış yerine silikon kayış kullanın.")
            if self._sleep_tracking_enabled and self.battery_level <= self.SLEEP_TRACKING_LOW_BATTERY_THRESHOLD:
                recommendations.append("Gece pil bitmesini önlemek için uyku takibini geçici olarak kapatabilirsiniz.")
        report["device_specific_checks"] = {
            "water_resistance_atm": self._water_resistance_atm,
            "is_swim_safe": self.is_swim_safe(),
            "strap_material": self._strap_material,
            "sleep_tracking_enabled": self._sleep_tracking_enabled,
            "daily_drain_percent": self.calculate_daily_drain_percent(),
        }
        report["recommendations"] = recommendations
        return report

    # Akıllı bileklik nesnesini JSON uyumlu sözlüğe dönüştürür
    def to_dict(self) -> dict[str, JsonValue]:
        data = self._base_to_dict()
        data.update(
            {
                "water_resistance_atm": self._water_resistance_atm,
                "strap_material": self._strap_material,
                "sleep_tracking_enabled": self._sleep_tracking_enabled,
            }
        )
        return data

    # Sözlük verisinden doğrulanmış bir FitnessBand örneği oluşturur
    @classmethod
    def from_dict(cls, data: dict[str, JsonValue]) -> "FitnessBand":
        device = cls(
            **cls._extract_base_kwargs(data),
            water_resistance_atm=data.get("water_resistance_atm", 5.0),
            strap_material=data.get("strap_material", "silicone"),
            sleep_tracking_enabled=data.get("sleep_tracking_enabled", True),
        )
        device._restore_metadata(data)
        return device

    # Su geçirmezlik değerinin 0 ile 20 ATM arasında geçerli sayı olduğunu doğrular
    @classmethod
    def validate_water_resistance(cls, value: object) -> float:
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or value < 0
            or value > cls.MAX_WATER_RESISTANCE_ATM
        ):
            raise InvalidDeviceDataError(
                f"Su geçirmezlik değeri 0 ile {cls.MAX_WATER_RESISTANCE_ATM:g} ATM arasında geçerli bir sayı olmalıdır.",
                field_name="water_resistance_atm",
            )
        return round(float(value), 2)

    # Kayış malzemesinin desteklenen malzeme listesinde olduğunu doğrular
    @classmethod
    def validate_strap_material(cls, material: object) -> str:
        cleaned = cls.validate_non_empty_text(material, "strap_material").lower()
        if cleaned not in cls.SUPPORTED_STRAP_MATERIALS:
            allowed = ", ".join(cls.SUPPORTED_STRAP_MATERIALS)
            raise InvalidDeviceDataError(
                f"Desteklenmeyen kayış malzemesi: '{material}'. İzin verilenler: {allowed}.",
                field_name="strap_material",
            )
        return cleaned


# Kompakt tasarımlı ve sıcaklık sensörlü akıllı yüzük sınıfı
class SmartRing(WearableDeviceBase):
    DEVICE_TYPE: str = "SmartRing"
    SUPPORTED_MATERIALS: tuple[str, ...] = ("titanium", "ceramic", "stainless_steel", "tungsten")
    MATERIAL_BASE_WEIGHT_GRAMS: dict[str, float] = {"titanium": 3.0, "ceramic": 3.4, "stainless_steel": 4.2, "tungsten": 5.5}
    MIN_RING_SIZE: int = 4
    MAX_RING_SIZE: int = 15
    STANDARD_SIZE_RANGE: tuple[int, int] = (6, 13)
    BASE_FULL_CHARGE_HOURS: float = 120.0

    # Akıllı yüzüğü temel ve malzeme özellikleriyle doğrulayarak başlatır
    def __init__(
        self, device_id: str, owner_name: str, model: str, battery_level: int | float = 100,
        status: str = "paired", firmware_version: str = "1.0.0", ring_size: int = 9,
        material: str = "titanium", skin_temp_sensor: bool = True,
    ):
        super().__init__(device_id, owner_name, model, battery_level, status, firmware_version)
        self._ring_size = self.validate_ring_size(ring_size)
        self._material = self.validate_material(material)
        self._skin_temp_sensor = self.validate_bool_flag(skin_temp_sensor, "skin_temp_sensor")

    @property
    def ring_size(self):
        return self._ring_size

    # Yüzük numarasını doğrulayarak günceller
    @ring_size.setter
    def ring_size(self, value: int):
        self.ensure_not_retired("yüzük ölçüsü güncelleme")
        self._ring_size = self.validate_ring_size(value)

    @property
    def material(self):
        return self._material

    # Yüzüğün gövde malzemesini doğrulayarak günceller
    @material.setter
    def material(self, value: str):
        self.ensure_not_retired("malzeme güncelleme")
        self._material = self.validate_material(value)

    @property
    def skin_temp_sensor(self):
        return self._skin_temp_sensor

    # Sıcaklık sensörü bilgisini doğrulayarak günceller
    @skin_temp_sensor.setter
    def skin_temp_sensor(self, value: bool):
        self.ensure_not_retired("sıcaklık sensörü ayarı")
        self._skin_temp_sensor = self.validate_bool_flag(value, "skin_temp_sensor")

    # Yüzük ölçüsünün standart üretim aralığında (6-13) olup olmadığını döndürür
    def is_standard_size(self):
        return self.STANDARD_SIZE_RANGE[0] <= self._ring_size <= self.STANDARD_SIZE_RANGE[1]

    # Malzeme yoğunluğu ve yüzük ölçüsüne göre tahmini ağırlığı gram cinsinden hesaplar
    def calculate_estimated_weight_grams(self):
        return round(max(2.0, self.MATERIAL_BASE_WEIGHT_GRAMS[self._material] + (self._ring_size - 6) * 0.15), 2)

    # Yüzük pil kapasitesi ve sıcaklık sensörü yüküne göre kalan süreyi saat cinsinden hesaplar
    def estimate_remaining_hours(self):
        if self.is_retired() or self.battery_level == 0:
            return 0.0
        size_factor = 1.0 + (self._ring_size - 9) * 0.02
        temp_divisor = 1.12 if self._skin_temp_sensor else 1.0
        if self.status == "syncing":
            status_multiplier = 0.9
        elif self.status == "offline":
            status_multiplier = 1.2
        else:
            status_multiplier = 1.0
        hours = (self.BASE_FULL_CHARGE_HOURS * size_factor / temp_divisor) * (self.battery_level / 100.0)
        return round(hours * status_multiplier, 2)

    # Akıllı yüzüğün desteklediği biyometrik sensörleri listeler
    def get_sensor_capabilities(self):
        sensors = ["heart_rate", "hrv", "spo2", "accelerometer", "sleep_stage_tracker"]
        if self._skin_temp_sensor:
            sensors.append("skin_temperature")
        return sensors

    # Akıllı yüzüğe özgü ölçü uyumu, malzeme ve sıcaklık sensörü tanılama raporunu üretir
    def run_diagnostics(self) -> dict[str, JsonValue]:
        report = self._base_diagnostics()
        recommendations: list[JsonValue] = []
        if not self.is_retired():
            if not self.is_standard_size():
                recommendations.append("Özel yüzük ölçüsü nedeniyle optik sensör temas kalibrasyonu kontrol edilmelidir.")
            if not self._skin_temp_sensor:
                recommendations.append("Sıcaklık sensörü olmadığından ateş ve döngü trendi takibi devre dışıdır.")
            if self._material == "tungsten":
                recommendations.append("Tungsten gövde sert darbelere karşı kırılgan olabilir; yüksek darbelerden kaçının.")
        report["device_specific_checks"] = {
            "ring_size": self._ring_size,
            "is_standard_size": self.is_standard_size(),
            "material": self._material,
            "estimated_weight_grams": self.calculate_estimated_weight_grams(),
            "skin_temp_sensor": self._skin_temp_sensor,
        }
        report["recommendations"] = recommendations
        return report

    # Akıllı yüzük nesnesini JSON uyumlu sözlüğe dönüştürür
    def to_dict(self) -> dict[str, JsonValue]:
        data = self._base_to_dict()
        data.update(
            {
                "ring_size": self._ring_size,
                "material": self._material,
                "skin_temp_sensor": self._skin_temp_sensor,
            }
        )
        return data

    # Sözlük verisinden doğrulanmış bir SmartRing örneği oluşturur
    @classmethod
    def from_dict(cls, data: dict[str, JsonValue]) -> "SmartRing":
        device = cls(
            **cls._extract_base_kwargs(data),
            ring_size=data.get("ring_size", 9),
            material=data.get("material", "titanium"),
            skin_temp_sensor=data.get("skin_temp_sensor", True),
        )
        device._restore_metadata(data)
        return device

    #Yüzük numarasının desteklenen aralıkta tam sayı olduğunu doğrular
    @classmethod
    def validate_ring_size(cls, size: object) -> int:
        if (
            isinstance(size, bool)
            or not isinstance(size, int)
            or size < cls.MIN_RING_SIZE
            or size > cls.MAX_RING_SIZE
        ):
            msg = f"Yüzük ölçüsü {cls.MIN_RING_SIZE} ile {cls.MAX_RING_SIZE} arasında tam sayı olmalıdır."
            raise InvalidDeviceDataError(msg, field_name="ring_size")
        return size
    
    #Yüzük gövde malzemesinin desteklenen malzemelerden biri olduğunu doğrular.
    @classmethod
    def validate_material(cls, material: object) -> str:
        
        cleaned = cls.validate_non_empty_text(material, "material").lower()
        if cleaned not in cls.SUPPORTED_MATERIALS:
            allowed = ", ".join(cls.SUPPORTED_MATERIALS)
            raise InvalidDeviceDataError(
                f"Desteklenmeyen yüzük malzemesi: '{material}'. İzin verilenler: {allowed}.",
                field_name="material",
            )
        return cleaned


# Cihaz yönetimi iş kurallarını yürüten servis sınıfı
class DeviceService:
    def __init__(self, repository: DeviceRepository):
        if not isinstance(repository, DeviceRepository):
            raise InvalidDeviceDataError(
                "DeviceService geçerli bir DeviceRepository örneği ile başlatılmalıdır.",
                field_name="repository",
            )
        self._repository = repository

    @property
    def repository(self) -> DeviceRepository:
        return self._repository

    # Hazır bir cihaz nesnesini doğrulayarak depoya kaydeder
    def register_device(self, device: WearableDeviceBase) -> WearableDeviceBase:
        return self._repository.add(device)

    # Cihaz türü adına göre kayıtlı alt sınıfı oluşturur ve depoya kaydeder
    def create_and_register_device(self, device_type: str, **kwargs: object) -> WearableDeviceBase:
        device_class = WearableDeviceBase.get_subclass(device_type)
        if device_class is None:
            available = ", ".join(WearableDeviceBase.registered_device_types())
            raise InvalidDeviceDataError(
                f"Bilinmeyen cihaz türü: '{device_type}'. Desteklenen türler: {available}.",
                field_name="device_type",
            )
        try:
            device = device_class(**kwargs)
        except TypeError as exc:
            raise InvalidDeviceDataError(
                f"'{device_class.DEVICE_TYPE}' için geçersiz veya eksik parametre: {exc}",
                field_name="kwargs",
            ) from exc
        return self._repository.add(device)

    # Yeni bir cihazı eşleştirip kaydeder veya kayıtlı cihazı yeniden eşleştirir
    def pair_device(self, device_or_id: WearableDeviceBase | str) -> WearableDeviceBase:
        if isinstance(device_or_id, str):
            device = self._repository.get_by_id(device_or_id)
            device.ensure_not_retired("eşleştirme")
            if device.status != "paired":
                device.update_status("paired")
                self._repository.update(device)
            return device
        if isinstance(device_or_id, WearableDeviceBase):
            device_or_id.ensure_not_retired("eşleştirme")
            if self._repository.exists(device_or_id.device_id):
                raise DuplicateDeviceError(device_or_id.device_id)
            if device_or_id.status != "paired":
                device_or_id.update_status("paired")
            return self._repository.add(device_or_id)
        raise InvalidDeviceDataError(
            "Eşleştirme için cihaz nesnesi veya cihaz kimliği verilmelidir.",
            field_name="device_or_id",
        )

    # Kimliğe göre kayıtlı cihazı getirir
    def get_device(self, device_id: str) -> WearableDeviceBase:
        return self._repository.get_by_id(device_id)

    # Kimliğe göre cihazı siler
    def remove_device(self, device_id: str) -> WearableDeviceBase:
        return self._repository.delete(device_id)

    # Cihazın durumunu geçiş kurallarını uygulayarak günceller
    def update_device_status(self, device_id: str, new_status: str) -> WearableDeviceBase:
        device = self._repository.get_by_id(device_id)
        device.update_status(new_status)
        return self._repository.update(device)

    # Pil yeterliyse cihazı senkronizasyon durumuna geçirir
    def start_sync(self, device_id: str) -> WearableDeviceBase:
        device = self._repository.get_by_id(device_id)
        device.ensure_not_retired("senkronizasyon başlatma")
        if device.battery_level <= 0:
            raise InvalidDeviceDataError(
                "Pili tamamen bitmiş (%0) bir cihaz senkronizasyon başlatamaz.",
                field_name="battery_level",
                device_id=device.device_id,
            )
        device.update_status("syncing")
        return self._repository.update(device)

    # Devam eden senkronizasyonu tamamlar, sayacı artırır ve cihazı paired durumuna döndürür
    def complete_sync(
        self,
        device_id: str,
        battery_cost: int | float = 1,
        sync_time: str | None = None,
    ) -> dict[str, JsonValue]:
        device = self._repository.get_by_id(device_id)
        device.ensure_not_retired("senkronizasyon tamamlama")
        if device.status != "syncing":
            raise InvalidStatusTransitionError(
                device.status,
                "paired",
                device_id=device.device_id,
                message="Senkronizasyonu tamamlamak için cihaz 'syncing' durumunda olmalıdır.",
            )
        sync_info = device.record_sync(battery_cost=battery_cost, sync_time=sync_time)
        device.update_status("paired")
        self._repository.update(device)
        sync_info["status"] = device.status
        return sync_info

    # Cihazı çevrimdışı durumuna geçirir
    def set_device_offline(self, device_id: str) -> WearableDeviceBase:
        return self.update_device_status(device_id, "offline")

    # Cihazı kalıcı olarak kullanımdan kaldırır
    def retire_device(self, device_id: str) -> WearableDeviceBase:
        device = self._repository.get_by_id(device_id)
        device.retire()
        return self._repository.update(device)

    # Cihazın pil seviyesini doğrudan yeni bir değere ayarlar
    def update_battery_level(self, device_id: str, battery_level: int | float) -> WearableDeviceBase:
        device = self._repository.get_by_id(device_id)
        device.battery_level = battery_level
        return self._repository.update(device)

    # Cihazın pilini belirtilen miktarda şarj eder
    def charge_device(self, device_id: str, amount: int | float) -> WearableDeviceBase:
        device = self._repository.get_by_id(device_id)
        device.charge_battery(amount)
        return self._repository.update(device)

    # Cihazın pilinden belirtilen miktarda azaltır
    def drain_device_battery(self, device_id: str, amount: int | float) -> WearableDeviceBase:
        device = self._repository.get_by_id(device_id)
        device.consume_battery(amount)
        return self._repository.update(device)

    # Sistemdeki tüm kayıtlı cihazları döndürür
    def list_all_devices(self) -> list[WearableDeviceBase]:
        return self._repository.list_all()

    # Belirli bir kullanıcıya ait cihazları isteğe bağlı kullanımdan kaldırılmış cihazları listeler
    def list_devices_by_owner(self, owner_name: str, include_retired: bool = True) -> list[WearableDeviceBase]:
        include_retired = WearableDeviceBase.validate_bool_flag(include_retired, "include_retired")
        devices = self._repository.filter_by_owner(owner_name)
        return devices if include_retired else [d for d in devices if not d.is_retired()]

    # Belirli bir çalışma durumundaki cihazları listeler
    def list_devices_by_status(self, status: str) -> list[WearableDeviceBase]:
        return self._repository.filter_by_status(status)

    # Pili eşik değerinde veya altında olan aktif/çevrimdışı cihazları artan pil sırasıyla listeler
    def list_low_battery_devices(
        self,
        threshold: int | float = WearableDeviceBase.DEFAULT_LOW_BATTERY_THRESHOLD,
        owner_name: str | None = None,
    ) -> list[WearableDeviceBase]:
        low_devices = self._repository.filter_by_battery_below(threshold, include_retired=False, inclusive=True)
        if owner_name is None:
            return low_devices
        owner_key = WearableDeviceBase.normalize_search_key(owner_name, "owner_name")
        return [
            d for d in low_devices
            if WearableDeviceBase.normalize_search_key(d.owner_name, "owner_name") == owner_key
        ]

    # Düşük pilli tüm uygun cihazları toplu olarak şarj eder
    def charge_all_low_battery_devices(
        self,
        amount: int | float,
        threshold: int | float = WearableDeviceBase.DEFAULT_LOW_BATTERY_THRESHOLD,
        owner_name: str | None = None,
    ) -> list[WearableDeviceBase]:
        WearableDeviceBase.validate_battery_value(amount, positive_only=True, field_name="amount")
        charged: list[WearableDeviceBase] = []
        for device in self.list_low_battery_devices(threshold=threshold, owner_name=owner_name):
            device.charge_battery(amount)
            self._repository.update(device)
            charged.append(device)
        return charged

   # Tüm cihaz türlerinde run_diagnostics() metodunu ortak arayüzden çalıştırır
    def run_fleet_diagnostics(self, owner_name: str | None = None) -> dict[str, JsonValue]:
        devices = (
            self.list_devices_by_owner(owner_name, include_retired=True)
            if owner_name is not None
            else self._repository.list_all()
        )
        health_counts: dict[str, int] = {"healthy": 0, "warning": 0, "critical": 0, "retired": 0}
        reports: list[JsonValue] = []
        for device in devices:
            report = device.run_diagnostics()
            health_status = str(report["health_status"])
            health_counts[health_status] = health_counts.get(health_status, 0) + 1
            reports.append(report)
        health_summary: dict[str, JsonValue] = {key: count for key, count in health_counts.items()}
        return {
            "total_devices": len(devices),
            "health_summary": health_summary,
            "reports": reports,
        }

    # Tüm cihaz türlerinde pil süresi ve sensör yeteneklerini özetler
    def calculate_fleet_battery_summary(self, owner_name: str | None = None) -> dict[str, JsonValue]:
        devices = (
            self.list_devices_by_owner(owner_name, include_retired=False)
            if owner_name is not None
            else [d for d in self._repository.list_all() if not d.is_retired()]
        )
        if not devices:
            return {
                "active_device_count": 0,
                "average_battery_level": 0.0,
                "total_remaining_hours": 0.0,
                "average_remaining_hours": 0.0,
                "supported_sensors": [],
            }
        total_battery = sum(device.battery_level for device in devices)
        total_hours = sum(device.estimate_remaining_hours() for device in devices)
        supported_sensors: list[JsonValue] = list(
            sorted({sensor for device in devices for sensor in device.get_sensor_capabilities()})
        )
        return {
            "active_device_count": len(devices),
            "average_battery_level": round(total_battery / len(devices), 2),
            "total_remaining_hours": round(total_hours, 2),
            "average_remaining_hours": round(total_hours / len(devices), 2),
            "supported_sensors": supported_sensors,
        }