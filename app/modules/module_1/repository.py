import json
from pathlib import Path

from app.modules.module_1.base import WearableDeviceBase
from app.modules.module_1.exceptions import (
    DeviceNotFoundError,
    DuplicateDeviceError,
    InvalidDeviceDataError,
)

# Cihaz nesnelerini bellekte saklayan depo sınıfı
class DeviceRepository:
    
    # Boş bir bellek içi cihaz sözlüğü ile depoyu başlatır
    def __init__(self) -> None:
        self._devices: dict[str, WearableDeviceBase] = {}

    # Yeni bir cihazı kimlik benzersizliğini denetleyerek depoya ekler
    def add(self, device: WearableDeviceBase) -> WearableDeviceBase:
        validated = self._ensure_device(device)
        if validated.device_id in self._devices:
            raise DuplicateDeviceError(validated.device_id)
        self._devices[validated.device_id] = validated
        return validated

    # Verilen kimliğe sahip cihazı depodan siler ve silinen nesneyi döndürür
    def delete(self, device_id: str) -> WearableDeviceBase:
        clean_id = WearableDeviceBase.validate_non_empty_text(device_id, "device_id")
        if clean_id not in self._devices:
            raise DeviceNotFoundError(clean_id)
        return self._devices.pop(clean_id)

    # Depoda kayıtlı bir cihazın referansını günceller yoksa DeviceNotFoundError fırlatır
    def update(self, device: WearableDeviceBase) -> WearableDeviceBase:
        validated = self._ensure_device(device)
        if validated.device_id not in self._devices:
            raise DeviceNotFoundError(validated.device_id)
        self._devices[validated.device_id] = validated
        return validated

    # Kimliğe göre cihaz arar; kayıt yoksa None döndürür
    def find_by_id(self, device_id: str) -> WearableDeviceBase | None:
        return self._devices.get(device_id.strip()) if isinstance(device_id, str) and device_id.strip() else None

    # Kimliğe göre cihazı getirir kayıt yoksa DeviceNotFoundError fırlatır
    def get_by_id(self, device_id: str) -> WearableDeviceBase:
        clean_id = WearableDeviceBase.validate_non_empty_text(device_id, "device_id")
        if clean_id not in self._devices:
            raise DeviceNotFoundError(clean_id)
        return self._devices[clean_id]

    # Verilen kimliğe sahip cihazın depoda bulunup bulunmadığını döndürür
    def exists(self, device_id: str) -> bool:
        return self.find_by_id(device_id) is not None

    # Depoda kayıtlı toplam cihaz sayısını döndürür
    def count(self) -> int:
        return len(self._devices)

    # Depodaki tüm cihazları liste olarak döndürür
    def list_all(self) -> list[WearableDeviceBase]:
        return list(self._devices.values())

    # Kullanıcı adına göre büyük-küçük harf duyarsız cihaz listesi döndürür
    def filter_by_owner(self, owner_name: str) -> list[WearableDeviceBase]:
        target_key = WearableDeviceBase.normalize_search_key(owner_name, "owner_name")
        return [
            d for d in self._devices.values()
            if WearableDeviceBase.normalize_search_key(d.owner_name, "owner_name") == target_key
        ]

    # Durum değerini doğrulayarak belirtilen durumdaki cihazları listeler
    def filter_by_status(self, status: str) -> list[WearableDeviceBase]:
        valid_status = WearableDeviceBase.validate_status_value(status)
        return [d for d in self._devices.values() if d.status == valid_status]

    # Pil seviyesi eşik değerinin altında veya eşit olan cihazları artan sırayla döndürür
    def filter_by_battery_below(
        self,
        threshold: int | float,
        include_retired: bool = False,
        inclusive: bool = True,
    ) -> list[WearableDeviceBase]:
        limit = WearableDeviceBase.validate_battery_value(threshold, field_name="threshold")
        include_retired = WearableDeviceBase.validate_bool_flag(include_retired, "include_retired")
        inclusive = WearableDeviceBase.validate_bool_flag(inclusive, "inclusive")
        matched: list[WearableDeviceBase] = []
        for device in self._devices.values():
            if not include_retired and device.is_retired():
                continue
            if inclusive:
                if device.battery_level <= limit:
                    matched.append(device)
            elif device.battery_level < limit:
                matched.append(device)
        return sorted(matched, key=lambda item: (item.battery_level, item.device_id))

    # Cihaz sınıf türü adına göre büyük-küçük harf duyarsız filtreleme yapar
    def filter_by_device_type(self, device_type: str) -> list[WearableDeviceBase]:
        target = WearableDeviceBase.validate_non_empty_text(device_type, "device_type").lower()
        return [d for d in self._devices.values() if d.device_type.lower() == target]

    # Her cihaz sahibinin kayıtlı cihaz sayısını sözlük olarak döndürür
    def count_by_owner(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        labels: dict[str, str] = {}
        for device in self._devices.values():
            key = WearableDeviceBase.normalize_search_key(device.owner_name, "owner_name")
            label = labels.setdefault(key, device.owner_name)
            counts[label] = counts.get(label, 0) + 1
        return counts

    # Desteklenen her durum için kayıtlı cihaz sayısını döndürür
    def count_by_status(self) -> dict[str, int]:
        counts = {name: 0 for name in WearableDeviceBase.SUPPORTED_STATUSES}
        for device in self._devices.values():
            counts[device.status] += 1
        return counts

    # Her cihaz türü için kayıtlı cihaz sayısını döndürür
    def count_by_device_type(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for device in self._devices.values():
            counts[device.device_type] = counts.get(device.device_type, 0) + 1
        return counts

    # Depodaki tüm cihazları belirtilen JSON dosyasına yazar ve dosya yolunu döndürür
    def save_to_json(self, file_path: str | Path) -> Path:
        target = Path(file_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = [device.to_dict() for device in self._devices.values()]
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return target

    # JSON dosyasındaki cihazları doğrulayarak atomik şekilde depoya yükler
    def load_from_json(self, file_path: str | Path, replace: bool = True) -> list[WearableDeviceBase]:
        replace = WearableDeviceBase.validate_bool_flag(replace, "replace")
        target = Path(file_path)
        try:
            raw_data = json.loads(target.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise InvalidDeviceDataError(f"Geçersiz JSON biçimi: {exc.msg}.", field_name="file_path") from exc
        if not isinstance(raw_data, list):
            raise InvalidDeviceDataError("JSON kök verisi cihaz sözlüklerinden oluşan bir liste olmalıdır.", field_name="data")
        staged: dict[str, WearableDeviceBase] = {}
        for item in raw_data:
            device = WearableDeviceBase.from_dict(item)
            if device.device_id in staged:
                raise DuplicateDeviceError(device.device_id)
            if not replace and device.device_id in self._devices:
                raise DuplicateDeviceError(device.device_id)
            staged[device.device_id] = device
        if replace:
            self._devices.clear()
        self._devices.update(staged)
        return list(staged.values())

    # Depodaki tüm cihaz kayıtlarını temizler
    def clear(self) -> None:
        self._devices.clear()

    # len(repo) kullanımı için kayıtlı cihaz sayısını döndürür
    def __len__(self) -> int:
        return len(self._devices)

    # "id" in repo kullanımı için cihaz kimliğinin varlığını kontrol eder
    def __contains__(self, device_id: object) -> bool:
        return isinstance(device_id, str) and self.exists(device_id)

    # Verilen nesnenin WearableDeviceBase alt sınıfı olduğunu doğrular
    @staticmethod
    def _ensure_device(device: object) -> WearableDeviceBase:
        if not isinstance(device, WearableDeviceBase):
            raise InvalidDeviceDataError("Depoya yalnızca WearableDeviceBase türevi nesneler eklenebilir.", field_name="device")
        return device