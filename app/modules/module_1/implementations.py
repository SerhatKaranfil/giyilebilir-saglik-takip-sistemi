from app.modules.module_1.base import JsonValue, WearableDeviceBase
from app.modules.module_1.exceptions import InvalidDeviceDataError


# Ekran, GPS ve sürekli açık ekran özelliklerine sahip akıllı saat sınıfı
class SmartWatch(WearableDeviceBase):
    DEVICE_TYPE: str = "SmartWatch"
    SUPPORTED_SCREEN_TYPES: tuple[str, ...] = ("AMOLED", "OLED", "LCD", "MIP")
    SCREEN_POWER_FACTORS: dict[str, float] = {"AMOLED": 1.0, "OLED": 1.05, "LCD": 1.25, "MIP": 0.7}
    BASE_FULL_CHARGE_HOURS: float = 48.0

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
            if self._always_on_display and self.battery_level <= 30:
                recommendations.append("Pil ömrünü uzatmak için sürekli açık ekran özelliğini kapatın.")
            if self._has_gps and self.battery_level <= 20:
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
    @staticmethod
    def validate_screen_type(screen_type: object):
        cleaned = WearableDeviceBase.validate_non_empty_text(screen_type, "screen_type").upper()
        if cleaned not in SmartWatch.SUPPORTED_SCREEN_TYPES:
            allowed = ", ".join(SmartWatch.SUPPORTED_SCREEN_TYPES)
            raise InvalidDeviceDataError(
                f"Desteklenmeyen ekran türü: '{screen_type}'. İzin verilenler: {allowed}.",
                field_name="screen_type",
            )
        return cleaned