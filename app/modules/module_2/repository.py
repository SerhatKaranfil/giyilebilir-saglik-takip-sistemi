from collections import defaultdict
from datetime import datetime, timedelta
import json
from pathlib import Path
from typing import Any, Callable, Optional, Type
from .base import MeasurementBase
from .exceptions import InvalidMeasurementValueError, MeasurementNotFoundError
from .implementations import HeartRateMeasurement, SleepMeasurement, StepMeasurement


class MeasurementRepository:
    """Ölçüm kayıtlarını yöneten, filtreleyen ve özetleyen depo sınıfı."""

    MEASUREMENT_CLASS_MAP: dict[str, Type[MeasurementBase]] = {
        "StepMeasurement": StepMeasurement,
        "HeartRateMeasurement": HeartRateMeasurement,
        "SleepMeasurement": SleepMeasurement,
    }

    def __init__(self, storage_path: Optional[str] = None) -> None:
        """Depo yapısını ve isteğe bağlı JSON kayıt dosya yolunu başlatır."""
        self._items: list[MeasurementBase] = []
        self._storage_path: Optional[Path] = Path(storage_path) if storage_path else None

    @property
    def count(self) -> int:
        """Depodaki toplam ölçüm kaydı sayısını döndürür."""
        return len(self._items)

    def add(self, measurement: MeasurementBase) -> None:
        """Yeni bir ölçüm kaydını ekler; aynı kimlik varsa hata fırlatır."""
        if not isinstance(measurement, MeasurementBase):
            raise InvalidMeasurementValueError("Geçerli bir ölçüm nesnesi verilmelidir.")
        if self.exists(measurement.measurement_id):
            raise InvalidMeasurementValueError(
                f"'{measurement.measurement_id}' kimlikli ölçüm zaten mevcut."
            )
        self._items.append(measurement)

    def remove(self, measurement_id: str) -> bool:
        """Verilen kimliğe sahip ölçümü siler; kayıt yoksa hata fırlatır."""
        target = self.get_by_id(measurement_id)
        self._items = [item for item in self._items if item.measurement_id != target.measurement_id]
        return True

    def clear(self) -> None:
        """Depodaki tüm ölçüm kayıtlarını temizler."""
        self._items.clear()

    def get_by_id(self, measurement_id: str) -> MeasurementBase:
        """Kimliğe göre ölçüm kaydını döndürür; bulunamazsa istisna fırlatır."""
        clean_id = measurement_id.strip()
        for item in self._items:
            if item.measurement_id == clean_id:
                return item
        raise MeasurementNotFoundError(f"'{measurement_id}' kimlikli ölçüm bulunamadı.")

    def exists(self, measurement_id: str) -> bool:
        """Belirtilen ölçüm kimliğinin depoda olup olmadığını döndürür."""
        clean_id = measurement_id.strip()
        return any(item.measurement_id == clean_id for item in self._items)

    def list_all(self) -> list[MeasurementBase]:
        """Depodaki tüm ölçüm kayıtlarının kopyasını döndürür."""
        return list(self._items)

    def filter_by_device(self, device_id: str) -> list[MeasurementBase]:
        """Belirtilen cihaza ait tüm ölçümleri listeler."""
        clean_device = device_id.strip()
        return [item for item in self._items if item.device_id == clean_device]

    def filter_by_status(self, status: str) -> list[MeasurementBase]:
        """Belirtilen durumdaki tüm ölçümleri listeler."""
        clean_status = status.strip().lower()
        return [item for item in self._items if item.status.lower() == clean_status]

    def filter_by_date_range(
        self,
        start_at: datetime,
        end_at: datetime,
        inclusive: bool = True,
    ) -> list[MeasurementBase]:
        """Başlangıç ve bitiş zamanı arasındaki ölçümleri filtreler."""
        if start_at > end_at:
            raise InvalidMeasurementValueError("Başlangıç tarihi bitiş tarihinden büyük olamaz.")
        if inclusive:
            return [
                item for item in self._items
                if start_at <= item.recorded_at <= end_at
            ]
        return [
            item for item in self._items
            if start_at < item.recorded_at < end_at
        ]

    def filter_by_predicate(self, predicate: Callable[[MeasurementBase], bool]) -> list[MeasurementBase]:
        """Verilen koşul fonksiyonuna uyan ölçümleri döndürür."""
        return [item for item in self._items if predicate(item)]

    def get_peak_value(
        self,
        measurement_cls: Type[MeasurementBase],
        device_id: Optional[str] = None,
    ) -> Optional[MeasurementBase]:
        """Belirtilen ölçüm türü için en yüksek değere sahip kaydı döndürür."""
        candidates = [
            item for item in self._items
            if isinstance(item, measurement_cls)
            and (device_id is None or item.device_id == device_id.strip())
        ]
        if not candidates:
            return None
        return max(candidates, key=lambda item: item.value)

    def get_daily_summary(
        self,
        target_date: datetime,
        device_id: Optional[str] = None,
    ) -> dict[str, Any]:
        """Belirtilen gün için ölçüm sayısı, türe göre ortalama ve özetleri döndürür."""
        day_start = target_date.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1) - timedelta(microseconds=1)
        items = self.filter_by_date_range(start_at=day_start, end_at=day_end)
        if device_id:
            clean_device = device_id.strip()
            items = [item for item in items if item.device_id == clean_device]

        grouped_values: dict[str, list[float]] = defaultdict(list)
        summaries: list[str] = []
        for item in items:
            type_name = type(item).__name__
            grouped_values[type_name].append(item.value)
            summaries.append(item.summarize_impact())

        averages = {
            type_name: round(sum(vals) / len(vals), 2)
            for type_name, vals in grouped_values.items()
            if vals
        }
        return {
            "date": day_start.date().isoformat(),
            "device_id": device_id,
            "total_count": len(items),
            "averages_by_type": averages,
            "summaries": summaries,
        }

    def get_weekly_average(
        self,
        reference_date: datetime,
        measurement_cls: Optional[Type[MeasurementBase]] = None,
        device_id: Optional[str] = None,
    ) -> dict[str, float]:
        """Referans tarihten geriye son 7 günün türe göre ortalamalarını hesaplar."""
        week_start = reference_date - timedelta(days=7)
        items = self.filter_by_date_range(start_at=week_start, end_at=reference_date)
        if device_id:
            clean_device = device_id.strip()
            items = [item for item in items if item.device_id == clean_device]

        grouped: dict[str, list[float]] = defaultdict(list)
        for item in items:
            if measurement_cls is not None and not isinstance(item, measurement_cls):
                continue
            grouped[type(item).__name__].append(item.value)

        return {
            type_name: round(sum(vals) / len(vals), 2)
            for type_name, vals in grouped.items()
            if vals
        }

    def get_overview_stats(self) -> dict[str, Any]:
        """Depodaki kayıtların tür ve durum bazlı genel istatistiklerini döndürür."""
        by_type: dict[str, int] = defaultdict(int)
        by_status: dict[str, int] = defaultdict(int)
        for item in self._items:
            by_type[type(item).__name__] += 1
            by_status[item.status] += 1

        return {
            "total_records": len(self._items),
            "by_type": dict(by_type),
            "by_status": dict(by_status),
        }

    def to_records(self) -> list[dict[str, Any]]:
        """Ölçüm kayıtlarını sözlük listesine dönüştürür."""
        records: list[dict[str, Any]] = []
        for item in self._items:
            records.append(
                {
                    "measurement_type": type(item).__name__,
                    "measurement_id": item.measurement_id,
                    "device_id": item.device_id,
                    "value": item.value,
                    "recorded_at": item.recorded_at.isoformat(),
                    "status": item.status,
                }
            )
        return records

    def save_to_json(self, file_path: Optional[str] = None) -> Path:
        """Kayıtları JSON dosyasına yazar."""
        target_path = Path(file_path) if file_path else self._storage_path
        if target_path is None:
            raise InvalidMeasurementValueError("JSON kayıt yolu belirtilmedi.")
        target_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "saved_at": datetime.now().isoformat(),
            "count": len(self._items),
            "items": self.to_records(),
        }
        with target_path.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
        return target_path

    def load_from_json(self, file_path: Optional[str] = None, replace_existing: bool = False) -> int:
        """JSON dosyasındaki kayıtları okur ve depoya yükler."""
        target_path = Path(file_path) if file_path else self._storage_path
        if target_path is None or not target_path.exists():
            raise InvalidMeasurementValueError("Okunacak JSON dosyası bulunamadı.")

        with target_path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)

        raw_items = payload.get("items")
        if not isinstance(raw_items, list):
            raise InvalidMeasurementValueError("JSON verisi geçerli 'items' listesi içermiyor.")

        loaded_objects: list[MeasurementBase] = []
        for row in raw_items:
            type_name = row.get("measurement_type", "")
            cls = self.MEASUREMENT_CLASS_MAP.get(type_name)
            if cls is None:
                raise InvalidMeasurementValueError(f"Bilinmeyen ölçüm türü: {type_name}")

            obj = cls(
                measurement_id=row["measurement_id"],
                device_id=row["device_id"],
                value=row["value"],
                recorded_at=datetime.fromisoformat(row["recorded_at"]),
                status=row.get("status", "raw"),
            )
            loaded_objects.append(obj)

        if replace_existing:
            self.clear()

        for obj in loaded_objects:
            self.add(obj)

        return len(loaded_objects)

    @classmethod
    def from_measurements(cls, measurements: list[MeasurementBase]) -> "MeasurementRepository":
        """Hazır ölçüm listesinden yeni bir depo örneği oluşturur."""
        repo = cls()
        for item in measurements:
            repo.add(item)
        return repo

    @staticmethod
    def is_valid_date_window(start_at: datetime, end_at: datetime) -> bool:
        """Tarih aralığının geçerli sıralamada olup olmadığını kontrol eder."""
        return isinstance(start_at, datetime) and isinstance(end_at, datetime) and start_at <= end_at