import json
from pathlib import Path
import sys
import tempfile
import unittest

if __package__ in (None, ""):
    _PROJECT_ROOT = str(Path(__file__).resolve().parents[1])
    if _PROJECT_ROOT not in sys.path:
        sys.path.insert(0, _PROJECT_ROOT)

from app.modules.module_1 import (
    DeviceModuleError,
    DeviceNotFoundError,
    DeviceRepository,
    DeviceRetiredError,
    DeviceService,
    DuplicateDeviceError,
    InvalidDeviceDataError,
    InvalidStatusTransitionError,
    WearableDeviceBase,
    FitnessBand,
    SmartRing,
    SmartWatch,
)

# Cihaz oluşturma, alan doğrulama, kapsülleme, eşitlik ve serileştirme testleri
class TestDeviceCreationAndValidation(unittest.TestCase):

    # Soyut temel sınıfın doğrudan örneklenemediğini doğrular
    def test_abstract_base_cannot_be_instantiated(self):
        with self.assertRaises(TypeError):
            WearableDeviceBase("DEV-001", "Ali Yılmaz", "Generic")

    # Tüm somut alt sınıfların geçerli parametrelerle oluşturulduğunu doğrular
    def test_create_all_subclasses_with_valid_data(self):
        watch = SmartWatch("SW-001", "  Ali   Yılmaz ", "PulseWatch 4", 80, "paired", "2.0.1", "amoled", True, True)
        band = FitnessBand("FB-001", "Ayşe Demir", "FitTrack 6", 65, "paired", "1.0.0", 5, "SILICONE", True)
        ring = SmartRing("SR-001", "Can Kaya", "AuraRing 3", 90, "paired", "1.0.0", 10, "Titanium", True)
        self.assertEqual((watch.owner_name, watch.screen_type, watch.device_type), ("Ali Yılmaz", "AMOLED", "SmartWatch"))
        self.assertIn("gps", watch.get_sensor_capabilities())
        self.assertTrue(band.is_swim_safe() and band.strap_material == "silicone")
        self.assertTrue(ring.is_standard_size() and ring.skin_temp_sensor)
        self.assertIn("SW-001", repr(watch))
        self.assertIn("PulseWatch 4", str(watch))
        self.assertEqual(watch.to_dict()["sensor_count"], len(watch.get_sensor_capabilities()))

    # Geçersiz cihaz kimliği, sahip adı, model ve yazılım sürümünün reddedildiğini doğrular
    def test_invalid_core_fields_raise_error_and_value_error_compatibility(self):
        for bad_id in ("", "  ", "AB", "-SW01", "SW 001", "SW@001", "A" * 33, 123, None):
            with self.assertRaises(InvalidDeviceDataError) as ctx:
                SmartWatch(bad_id, "Ali Yılmaz", "Model X")
            self.assertIsInstance(ctx.exception, ValueError)
            self.assertEqual(ctx.exception.field_name, "device_id")

        for bad_owner in ("", " ", "A", 42, None):
            with self.assertRaises(InvalidDeviceDataError):
                SmartWatch("SW-010", bad_owner, "Model X")

        for bad_model in ("", "  ", 100, None):
            with self.assertRaises(InvalidDeviceDataError):
                FitnessBand("FB-010", "Deniz Ak", bad_model)

        for bad_fw in ("", "1.0", "v1.0.0", "01.2.3", "1.2.a", 120):
            with self.assertRaises(InvalidDeviceDataError):
                SmartRing("SR-010", "Deniz Ak", "Ring S1", firmware_version=bad_fw)

    # Alt sınıflara özgü özelliklerin, setter doğrulamalarının ve hesaplamaların çalıştığını doğrular
    def test_subclass_specific_properties_and_methods(self):
        watch = SmartWatch("SW-020", "Ece Arslan", "Watch Pro", screen_type="MIP", always_on_display=False, has_gps=False)
        self.assertEqual(watch.calculate_screen_power_factor(), 0.7)
        self.assertTrue(watch.toggle_always_on_display())
        self.assertEqual(watch.calculate_screen_power_factor(), 1.05)
        watch.screen_type = "lcd"
        watch.has_gps = True
        self.assertTrue(watch.has_sensor("GPS"))
        for attr, bad in (("screen_type", "CRT"), ("always_on_display", "yes"), ("has_gps", 1)):
            with self.assertRaises(InvalidDeviceDataError):
                setattr(watch, attr, bad)

        band = FitnessBand("FB-020", "Mert Şahin", "Band Air", water_resistance_atm=3, strap_material="nylon")
        self.assertFalse(band.is_swim_safe())
        self.assertFalse(band.toggle_sleep_tracking())
        band.water_resistance_atm = 5
        band.strap_material = "leather"
        self.assertTrue(band.is_swim_safe())
        for bad_atm in (-1, 21, True, "5", float("nan"), float("inf")):
            with self.assertRaises(InvalidDeviceDataError):
                band.water_resistance_atm = bad_atm
        with self.assertRaises(InvalidDeviceDataError):
            band.strap_material = "wood"

        ring = SmartRing("SR-020", "Selin Yıldız", "Ring Lite", ring_size=5, material="ceramic", skin_temp_sensor=False)
        self.assertFalse(ring.is_standard_size())
        self.assertGreater(ring.calculate_estimated_weight_grams(), 2.0)
        ring.ring_size = 11
        ring.material = "tungsten"
        ring.skin_temp_sensor = True
        self.assertTrue(ring.is_standard_size() and ring.has_sensor("skin_temperature"))
        for bad_size in (3, 16, 9.5, True, "10"):
            with self.assertRaises(InvalidDeviceDataError):
                ring.ring_size = bad_size
        with self.assertRaises(InvalidDeviceDataError):
            ring.material = "plastic"

    # Yazılım sürümünün yalnızca daha yüksek sürüme güncellenebildiğini doğrular
    def test_firmware_upgrade_and_downgrade_protection(self):
        watch = SmartWatch("SW-025", "Kerem Öz", "Watch S", firmware_version="1.2.0")
        old_fw, new_fw = watch.update_firmware("1.10.0")
        self.assertEqual((old_fw, new_fw), ("1.2.0", "1.10.0"))
        watch.firmware_version = "2.0.0"
        self.assertEqual(watch.firmware_version, "2.0.0")
        for non_upgrade in ("2.0.0", "1.9.9"):
            with self.assertRaises(InvalidDeviceDataError):
                watch.firmware_version = non_upgrade

    # Alt sınıf kayıt mekanizması, eşitlik/hash ve to_dict/from_dict dönüşümlerini doğrular
    def test_subclass_registry_equality_and_serialization(self):
        self.assertEqual(set(WearableDeviceBase.registered_device_types()), {"SmartWatch", "FitnessBand", "SmartRing"})
        self.assertIs(WearableDeviceBase.get_subclass("smartwatch"), SmartWatch)
        self.assertIsNone(WearableDeviceBase.get_subclass("UnknownGadget"))
        self.assertEqual(WearableDeviceBase.compare_firmware_versions("1.2.0", "1.10.0"), -1)

        with self.assertRaises(InvalidDeviceDataError):
            class DuplicateWatch(WearableDeviceBase):
                DEVICE_TYPE = "SmartWatch"
                def estimate_remaining_hours(self) -> float: return 0.0
                def get_sensor_capabilities(self) -> list[str]: return []
                def run_diagnostics(self) -> dict: return {}
                def to_dict(self) -> dict: return {}

        w1 = SmartWatch("SW-030", "Kerem Öz", "Watch A")
        w2 = SmartWatch("SW-030", "Başka Sahip", "Watch B")
        b1 = FitnessBand("SW-030", "Kerem Öz", "Band A")
        self.assertEqual(w1, w2)
        self.assertEqual(hash(w1), hash(w2))
        self.assertNotEqual(w1, b1)
        self.assertEqual(len({w1, w2, b1}), 2)

        samples = [
            SmartWatch("SW-031", "Kerem Öz", "Watch S", 72.5, "paired", "1.3.0", "OLED", True, False),
            FitnessBand("FB-031", "Kerem Öz", "Band S", 44, "offline", "1.0.0", 10.0, "fluoroelastomer", False),
            SmartRing("SR-031", "Kerem Öz", "Ring S", 15, "retired", "1.0.0", 13, "stainless_steel", True),
        ]
        samples[0].record_sync(battery_cost=2)
        for original in samples:
            restored = WearableDeviceBase.from_dict(original.to_dict())
            self.assertIs(type(restored), type(original))
            self.assertEqual(restored.to_dict(), original.to_dict())

        inconsistent = samples[0].to_dict()
        inconsistent["sync_count"] = 2
        inconsistent["last_synced_at"] = None
        with self.assertRaises(InvalidDeviceDataError):
            WearableDeviceBase.from_dict(inconsistent)

        for bad_payload in ("not-a-dict", {"device_type": "Unknown"}, {"device_type": "SmartWatch", "device_id": "SW-1"}):
            with self.assertRaises(InvalidDeviceDataError):
                WearableDeviceBase.from_dict(bad_payload)


# Pil seviyesi doğrulama, sınır değerler, şarj/tüketim ve senkronizasyon testleri
class TestBatteryValidationAndOperations(unittest.TestCase):

    # Her test öncesinde başlangıç cihazını oluşturur
    def setUp(self):
        self.watch = SmartWatch("SW-100", "Burak Çetin", "Pulse Pro", battery_level=50)

    # Geçerli pil sınırları ile geçersiz pil değerlerinin reddedilmesini doğrular
    def test_battery_boundaries_and_invalid_values(self):
        for valid, expected in ((0, 0), (100, 100), (37.456, 37.46)):
            self.watch.battery_level = valid
            self.assertEqual(self.watch.battery_level, expected)

        for bad_value in (-1, -0.01, 100.01, 150, True, False, "50", None, float("nan"), float("inf")):
            with self.assertRaises(InvalidDeviceDataError) as ctx:
                self.watch.battery_level = bad_value
            self.assertEqual(ctx.exception.field_name, "battery_level")

    # Şarj, tüketim sınır sıkıştırması, düşük pil kontrolü ve senkronizasyon kaydını doğrular
    def test_charge_drain_low_battery_and_record_sync(self):
        self.assertEqual(self.watch.consume_battery(30), 20)
        self.assertTrue(self.watch.is_low_battery())
        self.assertEqual(self.watch.consume_battery(50), 0)
        self.assertEqual(self.watch.charge_battery(75), 75)
        self.assertEqual(self.watch.charge_battery(60), 100)

        sync_info = self.watch.record_sync(battery_cost=4, sync_time="2026-10-15T12:00:00+00:00")
        self.assertEqual((sync_info["sync_count"], self.watch.battery_level), (1, 96))
        self.assertEqual(self.watch.last_synced_at, "2026-10-15T12:00:00+00:00")

        with self.assertRaises(InvalidDeviceDataError):
            self.watch.record_sync(battery_cost=1, sync_time="not-a-timestamp")

        for bad_delta in (0, -5, 101, True, False, "10", None):
            with self.assertRaises(InvalidDeviceDataError) as charge_ctx:
                self.watch.charge_battery(bad_delta)
            self.assertEqual(charge_ctx.exception.field_name, "amount")
            with self.assertRaises(InvalidDeviceDataError) as drain_ctx:
                self.watch.consume_battery(bad_delta)
            self.assertEqual(drain_ctx.exception.field_name, "amount")

        self.watch.update_status("offline")
        with self.assertRaises(DeviceModuleError):
            self.watch.record_sync(battery_cost=1)

    # Kalan pil süresi tahmininin cihaz türüne, piline ve çalışma durumuna göre değiştiğini doğrular
    def test_estimate_remaining_hours_by_type_and_status(self):
        watch = SmartWatch("SW-101", "Burak Çetin", "Watch", 50, always_on_display=True, has_gps=True)
        band = FitnessBand("FB-101", "Burak Çetin", "Band", 50, sleep_tracking_enabled=True)
        ring = SmartRing("SR-101", "Burak Çetin", "Ring", 50, ring_size=9, skin_temp_sensor=True)
        self.assertLess(watch.estimate_remaining_hours(), ring.estimate_remaining_hours())
        self.assertLess(ring.estimate_remaining_hours(), band.estimate_remaining_hours())

        paired_hours = watch.estimate_remaining_hours()
        watch.update_status("syncing")
        self.assertLess(watch.estimate_remaining_hours(), paired_hours)
        watch.update_status("offline")
        self.assertGreater(watch.estimate_remaining_hours(), paired_hours)
        watch.battery_level = 0
        self.assertEqual(watch.estimate_remaining_hours(), 0.0)
        band.retire()
        self.assertEqual(band.estimate_remaining_hours(), 0.0)


# Durum geçiş matrisi ve kullanımdan kaldırılmış cihaz koruması testleri
class TestStatusTransitions(unittest.TestCase):

    # Tüm geçerli ve geçersiz durum geçiş kurallarını doğrular
    def test_valid_and_invalid_status_transitions(self):
        self.assertTrue(WearableDeviceBase.can_transition("paired", "syncing"))
        self.assertFalse(WearableDeviceBase.can_transition("offline", "syncing"))
        self.assertEqual(WearableDeviceBase.ALLOWED_TRANSITIONS["retired"], ())

        band = FitnessBand("FB-300", "Elif Koç", "FitBand S")
        band.update_status("syncing")
        band.update_status("paired")
        band.status = "OFFLINE"
        self.assertEqual(band.status, "offline")
        self.assertFalse(band.is_active())

        for bad_target in ("syncing", "offline"):
            with self.assertRaises(InvalidStatusTransitionError):
                band.update_status(bad_target)

        for bad_status in ("active", "", " ", 99, None):
            with self.assertRaises(InvalidDeviceDataError):
                band.update_status(bad_status)

        band.update_status("paired")
        band.retire()
        self.assertTrue(band.is_retired())

    # Emekli (retired) cihazın tüm durum ve özellik değişikliklerini engellediğini doğrular
    def test_retired_device_blocks_all_mutations(self):
        watch = SmartWatch("SW-300", "Elif Koç", "Watch X", battery_level=40)
        watch.retire()
        for target_status in ("paired", "syncing", "offline", "retired"):
            with self.assertRaises(DeviceRetiredError):
                watch.update_status(target_status)

        mutations = (
            lambda: setattr(watch, "battery_level", 80),
            lambda: watch.charge_battery(10),
            lambda: watch.consume_battery(10),
            lambda: setattr(watch, "owner_name", "Yeni Sahip"),
            lambda: setattr(watch, "model", "Yeni Model"),
            lambda: watch.update_firmware("2.0.0"),
            watch.toggle_always_on_display,
        )
        for action in mutations:
            with self.assertRaises(DeviceRetiredError):
                action()


# Depo katmanı CRUD, filtreleme, sayım ve atomik JSON kalıcılık testleri
class TestDeviceRepository(unittest.TestCase):

    # Örnek cihazlarla dolu bir bellek içi depo hazırlar
    def setUp(self):
        self.repo = DeviceRepository()
        self.watch = SmartWatch("SW-401", "İrem Çelik", "Pulse Pro", battery_level=15, status="paired")
        self.band = FitnessBand("FB-402", "İrem Çelik", "Band Plus", battery_level=85, status="offline")
        self.ring = SmartRing("SR-403", "Okan Yılmaz", "Ring Air", battery_level=10, status="retired")
        for device in (self.watch, self.band, self.ring):
            self.repo.add(device)

    # Ekleme, bulma, güncelleme, silme, dunder metotları ve depo hatalarını doğrular
    def test_crud_dunders_and_errors(self):
        self.assertEqual((self.repo.count(), len(self.repo), "SW-401" in self.repo), (3, 3, True))
        self.assertNotIn("YOK-999", self.repo)
        self.assertIsNone(self.repo.find_by_id("YOK-999"))

        with self.assertRaises(DuplicateDeviceError):
            self.repo.add(SmartWatch("SW-401", "Başka Kişi", "Duplicate"))
        with self.assertRaises(InvalidDeviceDataError):
            self.repo.add("not-a-device")

        self.watch.battery_level = 30
        self.repo.update(self.watch)
        self.assertEqual(self.repo.get_by_id("SW-401").battery_level, 30)

        self.assertEqual(self.repo.delete("FB-402").device_id, "FB-402")
        with self.assertRaises(DeviceNotFoundError):
            self.repo.delete("FB-402")
        with self.assertRaises(DeviceNotFoundError):
            self.repo.update(self.band)

    # Türkçe harf duyarsız sahip araması, durum/pil/tür filtreleme ve sayımları doğrular
    def test_filtering_and_counts(self):
        self.assertEqual(len(self.repo.filter_by_owner("irem çelik")), 2)
        self.assertEqual(len(self.repo.filter_by_owner("İREM ÇELİK")), 2)
        self.assertEqual(len(self.repo.filter_by_owner("okan yilmaz")), 1)
        self.assertEqual(len(self.repo.filter_by_status("offline")), 1)
        with self.assertRaises(InvalidDeviceDataError):
            self.repo.filter_by_status("unknown")

        self.assertEqual([d.device_id for d in self.repo.filter_by_battery_below(20)], ["SW-401"])
        self.assertEqual(
            [d.device_id for d in self.repo.filter_by_battery_below(20, include_retired=True)],
            ["SR-403", "SW-401"],
        )
        self.assertEqual(self.repo.filter_by_battery_below(15, inclusive=False), [])
        self.assertEqual(len(self.repo.filter_by_device_type("smartwatch")), 1)
        self.assertEqual(self.repo.count_by_owner()["İrem Çelik"], 2)
        self.assertEqual(self.repo.count_by_status(), {"paired": 1, "syncing": 0, "offline": 1, "retired": 1})
        self.assertEqual(self.repo.count_by_device_type()["SmartRing"], 1)

        self.repo.clear()
        self.assertEqual(len(self.repo), 0)

    # JSON kaydetme, replace=True/False yükleme ve hatalı dosyalarda atomik korumayı doğrular
    def test_json_save_load_and_atomic_rollback(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            json_path = Path(temp_dir) / "devices.json"
            self.repo.save_to_json(json_path)

            target_repo = DeviceRepository()
            loaded = target_repo.load_from_json(json_path)
            self.assertEqual(len(loaded), 3)
            self.assertIsInstance(target_repo.get_by_id("SW-401"), SmartWatch)
            self.assertIsInstance(target_repo.get_by_id("FB-402"), FitnessBand)
            self.assertIsInstance(target_repo.get_by_id("SR-403"), SmartRing)
            self.assertTrue(target_repo.get_by_id("SR-403").is_retired())

            with self.assertRaises(DuplicateDeviceError):
                target_repo.load_from_json(json_path, replace=False)

            extra_path = Path(temp_dir) / "extra.json"
            extra_device = SmartWatch("SW-499", "Ege Ak", "ExtraWatch")
            extra_path.write_text(json.dumps([extra_device.to_dict()]), encoding="utf-8")
            merged = target_repo.load_from_json(extra_path, replace=False)
            self.assertEqual((len(merged), len(target_repo)), (1, 4))

            broken = Path(temp_dir) / "broken.json"
            broken.write_text("{invalid json", encoding="utf-8")
            with self.assertRaises(InvalidDeviceDataError):
                target_repo.load_from_json(broken)

            non_list = Path(temp_dir) / "non_list.json"
            non_list.write_text(json.dumps({"devices": []}), encoding="utf-8")
            with self.assertRaises(InvalidDeviceDataError):
                target_repo.load_from_json(non_list)

            dup = Path(temp_dir) / "duplicate.json"
            dup.write_text(json.dumps([self.watch.to_dict(), self.watch.to_dict()]), encoding="utf-8")
            with self.assertRaises(DuplicateDeviceError):
                target_repo.load_from_json(dup)

            self.assertEqual(len(target_repo), 4)


# Servis katmanı iş kuralları ve çok biçimlilik raporları testleri
class TestDeviceServiceAndPolymorphism(unittest.TestCase):
    
    # Farklı cihaz türleriyle dolu servis ve depo ortamı kurar
    def setUp(self):
        self.repo = DeviceRepository()
        self.service = DeviceService(self.repo)
        self.service.register_device(SmartWatch("SW-501", "Ayşe Yılmaz", "PulseWatch Pro", 14, "paired", "1.0.0", "LCD", True, True))
        self.service.register_device(FitnessBand("FB-502", "Ayşe Yılmaz", "FitTrack 5", 70, "paired", "1.1.0", 5, "leather", True))
        self.service.register_device(SmartRing("SR-503", "Mehmet Kaya", "AuraRing 2", 20, "paired", "1.0.0", 5, "tungsten", True))
        self.service.register_device(SmartWatch("SW-504", "Mehmet Kaya", "VitalWatch", 90, "offline", "2.0.0", "MIP", False, False))

    # Servis kayıt, eşleştirme, silme ve geçersiz bağımlılık/tür kontrollerini doğrular
    def test_service_registration_pairing_and_removal(self):
        with self.assertRaises(InvalidDeviceDataError):
            DeviceService(repository={})

        created = self.service.create_and_register_device(
            "SmartRing", device_id="SR-599", owner_name="Deniz Ak", model="MiniRing", battery_level=55
        )
        self.assertIsInstance(created, SmartRing)
        self.assertEqual(self.service.pair_device("SW-504").status, "paired")

        self.service.pair_device(FitnessBand("FB-598", "Deniz Ak", "Band Neo", status="offline"))
        self.assertEqual(self.service.get_device("FB-598").status, "paired")

        duplicate_offline = SmartWatch("SW-501", "Deniz Ak", "Duplicate Watch", status="offline")
        with self.assertRaises(DuplicateDeviceError):
            self.service.pair_device(duplicate_offline)
        self.assertEqual(duplicate_offline.status, "offline")

        self.service.remove_device("SR-599")
        self.assertNotIn("SR-599", self.repo)

        with self.assertRaises(InvalidDeviceDataError):
            self.service.create_and_register_device("SmartGlove", device_id="SG-1", owner_name="Ali", model="M")
        with self.assertRaises(InvalidDeviceDataError):
            self.service.create_and_register_device("SmartWatch", device_id="SW-600")

    # Senkronizasyon yaşam döngüsü, çevrimdışı/emekli geçişi ve pil işlemlerini doğrular
    def test_sync_lifecycle_and_battery_operations(self):
        self.service.start_sync("SW-501")
        result = self.service.complete_sync("SW-501", battery_cost=2)
        self.assertEqual((result["sync_count"], result["battery_level"], result["status"]), (1, 12, "paired"))

        with self.assertRaises(InvalidStatusTransitionError):
            self.service.complete_sync("SW-501")
        with self.assertRaises(InvalidStatusTransitionError):
            self.service.start_sync("SW-504")

        self.service.update_battery_level("FB-502", 0)
        with self.assertRaises(InvalidDeviceDataError):
            self.service.start_sync("FB-502")

        self.service.charge_device("FB-502", 60)
        self.service.drain_device_battery("FB-502", 10)
        self.assertEqual(self.service.get_device("FB-502").battery_level, 50)

        self.assertEqual([d.device_id for d in self.service.list_low_battery_devices(20)], ["SW-501", "SR-503"])
        self.assertEqual([d.device_id for d in self.service.list_low_battery_devices(20, owner_name="ayşe yılmaz")], ["SW-501"])
        recharged = self.service.charge_all_low_battery_devices(amount=30, threshold=20)
        self.assertEqual({d.device_id for d in recharged}, {"SW-501", "SR-503"})

        self.service.set_device_offline("FB-502")
        self.assertEqual(self.service.get_device("FB-502").status, "offline")
        self.service.retire_device("SR-503")
        self.assertEqual(len(self.service.list_devices_by_owner("Mehmet Kaya", include_retired=False)), 1)
        self.assertEqual(len(self.service.list_devices_by_status("retired")), 1)

    # Çok biçimli filo tanılama ve pil/sensör özeti raporlarını doğrular
    def test_polymorphic_fleet_reports(self):
        self.service.retire_device("SW-504")
        diagnostics = self.service.run_fleet_diagnostics()
        self.assertEqual(diagnostics["total_devices"], 4)
        self.assertEqual(diagnostics["health_summary"]["retired"], 1)

        by_id = {item["device_id"]: item for item in diagnostics["reports"]}
        self.assertIn("screen_power_factor", by_id["SW-501"]["device_specific_checks"])
        self.assertIn("water_resistance_atm", by_id["FB-502"]["device_specific_checks"])
        self.assertIn("estimated_weight_grams", by_id["SR-503"]["device_specific_checks"])
        self.assertTrue(by_id["SW-501"]["recommendations"] and by_id["FB-502"]["recommendations"] and by_id["SR-503"]["recommendations"])

        summary = self.service.calculate_fleet_battery_summary()
        self.assertEqual(summary["active_device_count"], 3)
        self.assertGreater(summary["total_remaining_hours"], 0.0)
        self.assertIn("gps", summary["supported_sensors"])
        self.assertIn("skin_temperature", summary["supported_sensors"])
        self.assertIn("swim_stroke_detector", summary["supported_sensors"])

        owner_summary = self.service.calculate_fleet_battery_summary(owner_name="ayşe yılmaz")
        self.assertEqual(owner_summary["active_device_count"], 2)
        self.assertNotIn("skin_temperature", owner_summary["supported_sensors"])

        empty_service = DeviceService(DeviceRepository())
        empty_summary = empty_service.calculate_fleet_battery_summary()
        self.assertEqual(empty_summary["active_device_count"], 0)
        self.assertEqual(empty_summary["supported_sensors"], [])

if __name__ == "__main__":
    unittest.main()