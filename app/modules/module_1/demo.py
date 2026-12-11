from pathlib import Path
import sys
import tempfile

if __package__ in (None, ""):
    _PROJECT_ROOT = str(Path(__file__).resolve().parents[3])
    if _PROJECT_ROOT not in sys.path:
        sys.path.insert(0, _PROJECT_ROOT)

from app.modules.module_1 import (
    DeviceModuleError,
    DeviceRepository,
    DeviceService,
    DuplicateDeviceError,
    FitnessBand,
    SmartRing,
    SmartWatch,
    WearableDeviceBase,
)


# Kullanıcıdan sayısal (int veya float) girdi alır ve boş bırakılırsa varsayılanı döndürür
def _read_number(prompt: str, default: int | float | None = None) -> int | float:
    raw = input(prompt).strip()
    if not raw and default is not None:
        return default
    raw = raw.replace(",", ".")
    try:
        return int(raw)
    except ValueError:
        try:
            return float(raw)
        except ValueError as exc:
            raise ValueError(f"Geçersiz sayısal giriş: '{raw}'.") from exc


# Kullanıcıdan tam sayı girdi alır ve boş bırakılırsa varsayılanı döndürür
def _read_int(prompt: str, default: int | None = None) -> int:
    raw = input(prompt).strip()
    if not raw and default is not None:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"Geçersiz tam sayı girişi: '{raw}'.") from exc


# Kullanıcıdan Türkçe karakter duyarsız evet/hayır girişi alarak bool değer döndürür
def _read_bool(prompt: str, default: bool = True) -> bool:
    hint = "E/h" if default else "e/H"
    raw = input(f"{prompt} ({hint}): ").strip()
    if not raw:
        return default
    normalized = WearableDeviceBase.normalize_search_key(raw, "bool_choice")
    if normalized in ("e", "evet", "y", "yes", "1", "true"):
        return True
    if normalized in ("h", "hayir", "n", "no", "0", "false"):
        return False
    raise ValueError(f"Geçersiz evet/hayır girişi: '{raw}'.")


# Demo ve hızlı oturum yüklemesi için dört örnek cihaz nesnesi üretir
def _build_sample_devices() -> list[WearableDeviceBase]:
    return [
        SmartWatch("SW-101", "Ayşe Özyurt", "PulseWatch Pro", 82, "paired", "2.1.0", "AMOLED", True, True),
        FitnessBand("FB-202", "Ayşe Özyurt", "FitTrack Lite", 18, "paired", "1.4.0", 5.0, "leather", True),
        SmartRing("SR-303", "Mehmet Engin", "AuraRing Gen3", 64, "paired", "1.2.0", 5, "tungsten", True),
        SmartWatch("SW-104", "Zeynep Çataltepe", "VitalWatch Ultra", 12, "offline", "2.0.0", "LCD", True, True),
    ]


# Örnek cihazları mevcut etkileşimli oturuma ekler ve zaten kayıtlı olanları atlar
def _load_sample_devices_into_session(service: DeviceService) -> None:
    added: list[WearableDeviceBase] = []
    skipped_ids: list[str] = []
    for device in _build_sample_devices():
        try:
            service.register_device(device)
            added.append(device)
        except DuplicateDeviceError:
            skipped_ids.append(device.device_id)
    print(f"Mevcut oturuma {len(added)} örnek cihaz yüklendi.")
    if skipped_ids:
        print(f"Zaten kayıtlı olduğu için atlananlar: {', '.join(skipped_ids)}")


# Etkileşimli menüden kullanıcı girişiyle yeni cihaz oluşturup eşleştirir
def _handle_add_device(service: DeviceService) -> None:
    print("\nCihaz Türleri: 1) SmartWatch  2) FitnessBand  3) SmartRing")
    choice = input("Tür seçimi (1/2/3): ").strip()
    type_map = {"1": "SmartWatch", "2": "FitnessBand", "3": "SmartRing"}
    device_type = type_map.get(choice)
    if device_type is None:
        raise ValueError("Geçersiz tür seçimi. 1, 2 veya 3 giriniz.")

    device_id = input("Cihaz ID (ör. SW-101): ").strip()
    owner_name = input("Sahip Adı (ör. Ayşe Özyurt): ").strip()
    model = input("Model (ör. PulseWatch Pro): ").strip()
    battery_level = _read_number("Pil Seviyesi [0-100, varsayılan 100]: ", default=100)
    firmware_version = input("Yazılım Sürümü [varsayılan 1.0.0]: ").strip() or "1.0.0"

    kwargs: dict[str, object] = {
        "device_id": device_id,
        "owner_name": owner_name,
        "model": model,
        "battery_level": battery_level,
        "firmware_version": firmware_version,
    }

    if device_type == "SmartWatch":
        screens = "/".join(SmartWatch.SUPPORTED_SCREEN_TYPES)
        kwargs["screen_type"] = input(f"Ekran Türü ({screens}) [AMOLED]: ").strip() or "AMOLED"
        kwargs["always_on_display"] = _read_bool("Sürekli açık ekran aktif mi?", default=False)
        kwargs["has_gps"] = _read_bool("Dahili GPS var mı?", default=True)
    elif device_type == "FitnessBand":
        straps = "/".join(FitnessBand.SUPPORTED_STRAP_MATERIALS)
        kwargs["water_resistance_atm"] = _read_number("Su geçirmezlik (ATM, 0-20) [5.0]: ", default=5.0)
        kwargs["strap_material"] = input(f"Kayış Malzemesi ({straps}) [silicone]: ").strip() or "silicone"
        kwargs["sleep_tracking_enabled"] = _read_bool("Uyku takibi aktif mi?", default=True)
    else:
        materials = "/".join(SmartRing.SUPPORTED_MATERIALS)
        kwargs["ring_size"] = _read_int("Yüzük Ölçüsü (4-15) [9]: ", default=9)
        kwargs["material"] = input(f"Malzeme ({materials}) [titanium]: ").strip() or "titanium"
        kwargs["skin_temp_sensor"] = _read_bool("Sıcaklık sensörü var mı?", default=True)

    device = service.create_and_register_device(device_type, **kwargs)
    print(f"Cihaz kaydedildi ve eşleştirildi: {device}")


# Kayıtlı cihaz listesini okunabilir biçimde ekrana yazdırır
def _print_devices(devices: list[WearableDeviceBase], title: str) -> None:
    print(f"\n--- {title} ({len(devices)} cihaz) ---")
    if not devices:
        print("Kayıtlı cihaz bulunamadı.")
        return
    for device in devices:
        print(f"  - {device} | Kalan: ~{device.estimate_remaining_hours()} saat | Senk: {device.sync_count}")


# Pil seviyesi ayarlama, şarj etme, tüketme ve toplu düşük pil şarjı alt menüsünü yürütür
def _handle_battery_menu(service: DeviceService) -> None:
    print("\nPil İşlemleri: 1) Seviye Ayarla  2) Şarj Et  3) Pil Tüket  4) Düşük Pillileri Toplu Şarj Et")
    action = input("Seçim: ").strip()
    if action not in ("1", "2", "3", "4"):
        raise ValueError("Geçersiz pil işlemi seçimi.")

    if action == "1":
        device_id = input("Cihaz ID: ").strip()
        level = _read_number("Yeni pil seviyesi (0-100): ")
        updated = service.update_battery_level(device_id, level)
        print(f"{updated.device_id} pil seviyesi güncellendi: %{updated.battery_level}")
    elif action == "2":
        device_id = input("Cihaz ID: ").strip()
        amount = _read_number("Şarj miktarı (1-100): ")
        updated = service.charge_device(device_id, amount)
        print(f"{updated.device_id} şarj edildi: %{updated.battery_level}")
    elif action == "3":
        device_id = input("Cihaz ID: ").strip()
        amount = _read_number("Tüketim miktarı (1-100): ")
        updated = service.drain_device_battery(device_id, amount)
        print(f"{updated.device_id} pil tüketildi: %{updated.battery_level}")
    else:
        threshold = _read_number("Düşük pil eşiği [20]: ", default=20)
        amount = _read_number("Edilecek şarj miktarı [25]: ", default=25)
        owner = input("Sahip filtresi (tümü için boş bırakın): ").strip() or None
        charged = service.charge_all_low_battery_devices(amount=amount, threshold=threshold, owner_name=owner)
        _print_devices(charged, "Toplu Şarj Edilen Cihazlar")


# Durum geçişi, senkronizasyon yaşam döngüsü ve kullanımdan kaldırma işlemlerini yürütür
def _handle_status_and_sync_menu(service: DeviceService) -> None:
    print("\nDurum & Senkronizasyon")
    print("  1) Senkronizasyon Başlat")
    print("  2) Senkronizasyon Tamamla")
    print("  3) Çevrimdışı Yap")
    print("  4) Yeniden Eşleştir")
    print("  5) Kullanımdan Kaldır")
    print("  6) Cihaz Sil")
    action = input("Seçim: ").strip()
    if action not in ("1", "2", "3", "4", "5", "6"):
        raise ValueError("Geçersiz durum işlemi seçimi.")

    device_id = input("Cihaz ID: ").strip()

    if action == "1":
        device = service.start_sync(device_id)
        print(f"{device.device_id} senkronizasyona başladı -> Durum: {device.status}")
    elif action == "2":
        cost = _read_number("Senkronizasyon pil maliyeti [1]: ", default=1)
        result = service.complete_sync(device_id, battery_cost=cost)
        print(
            f"Senkronizasyon tamamlandı -> Senk: {result['sync_count']}, "
            f"Pil: %{result['battery_level']}, Durum: {result['status']}"
        )
    elif action == "3":
        device = service.set_device_offline(device_id)
        print(f"{device.device_id} çevrimdışı yapıldı.")
    elif action == "4":
        device = service.pair_device(device_id)
        print(f"{device.device_id} yeniden eşleştirildi -> Durum: {device.status}")
    elif action == "5":
        device = service.retire_device(device_id)
        print(f"{device.device_id} kullanımdan kaldırıldı.")
    else:
        removed = service.remove_device(device_id)
        print(f"{removed.device_id} sistemden silindi.")


# Tanılama raporunu ekrana yazdırır
def _display_fleet_diagnostics(service: DeviceService, owner_name: str | None = None) -> None:
    diagnostics = service.run_fleet_diagnostics(owner_name=owner_name)
    print(f"\n--- Tanılama Raporu (Toplam: {diagnostics['total_devices']}) ---")
    print(f"Sağlık Dağılımı: {diagnostics['health_summary']}")
    reports = diagnostics["reports"]
    if not isinstance(reports, list) or not reports:
        print("Raporlanacak cihaz yok.")
        return
    for report in reports:
        if not isinstance(report, dict):
            continue
        recs = report.get("recommendations") or []
        warnings = report.get("warnings") or []
        rec_text = "; ".join(str(r) for r in recs) if isinstance(recs, list) and recs else "Öneri yok"
        warn_text = "; ".join(str(w) for w in warnings) if isinstance(warnings, list) and warnings else "Uyarı yok"
        print(
            f"  - {report['device_id']} ({report['device_type']}) | Sağlık: {report['health_status']} | "
            f"Pil: %{report['battery_level']} (~{report['estimated_remaining_hours']} saat)\n"
            f"    Uyarılar: {warn_text}\n"
            f"    Öneriler: {rec_text}"
        )


# Pil ve sensör özetini ekrana yazdırır
def _display_fleet_battery_summary(service: DeviceService, owner_name: str | None = None) -> None:
    summary = service.calculate_fleet_battery_summary(owner_name=owner_name)
    print("\n--- Pil ve Sensör Özeti ---")
    print(f"Aktif Cihaz: {summary['active_device_count']}")
    print(f"Ortalama Pil Seviyesi: %{summary['average_battery_level']}")
    print(f"Toplam Tahmini Kalan Süre: {summary['total_remaining_hours']} saat")
    print(f"Ortalama Tahmini Kalan Süre: {summary['average_remaining_hours']} saat")
    sensors = summary["supported_sensors"]
    sensor_text = ", ".join(str(s) for s in sensors) if isinstance(sensors, list) and sensors else "Yok"
    print(f"Desteklenen Sensörler: {sensor_text}")


# JSON dosyasına kaydetme ve JSON dosyasından geri yükleme işlemlerini yürütür
def _handle_json_menu(service: DeviceService) -> None:
    print("\nJSON İşlemleri: 1) Dosyaya Kaydet  2) Dosyadan Yükle")
    action = input("Seçim: ").strip()
    if action not in ("1", "2"):
        raise ValueError("Geçersiz JSON işlemi seçimi.")

    default_path = "data/module_1_devices.json"
    file_path = input(f"Dosya yolu [{default_path}]: ").strip() or default_path

    if action == "1":
        saved = service.repository.save_to_json(file_path)
        print(f"{service.repository.count()} cihaz '{saved}' dosyasına kaydedildi.")
    else:
        replace = _read_bool("Mevcut kayıtların üzerine yazılsın mı?", default=True)
        loaded = service.repository.load_from_json(file_path, replace=replace)
        print(f"'{file_path}' dosyasından {len(loaded)} cihaz yüklendi.")




#================ DEMO ================

# İzole bir depoda tüm modül yeteneklerini çalıştırır
def run_automated_demo() -> None:
    banner = "=" * 70
    service = DeviceService(DeviceRepository())

    print(f"\n{banner}\n1. Örnek Cihaz Oluşturma ve Eşleştirme\n{banner}")
    sample_devices = _build_sample_devices()
    service.pair_device(sample_devices[0])
    for device in sample_devices[1:]:
        service.register_device(device)
    _print_devices(service.list_all_devices(), "Kayıtlı Cihazlar")

    print(f"\n{banner}\n2. Cihaz Raporları\n{banner}")
    _display_fleet_diagnostics(service)
    _display_fleet_battery_summary(service)

    print(f"\n{banner}\n3. Senkronizasyon, Durum Geçişleri ve Pil Yönetimi\n{banner}")
    service.start_sync("SW-101")
    sync_res = service.complete_sync("SW-101", battery_cost=2)
    print(
        f"SW-101 senkronize edildi -> Senk: {sync_res['sync_count']}, "
        f"Pil: %{sync_res['battery_level']}, Durum: {sync_res['status']}"
    )
    service.pair_device("SW-104")
    service.set_device_offline("SR-303")
    _print_devices(service.list_devices_by_status("offline"), "Çevrimdışı Cihazlar")
    _print_devices(service.list_low_battery_devices(threshold=20), "Düşük Pilli Cihazlar")
    service.charge_all_low_battery_devices(amount=25, threshold=20)
    _print_devices(service.list_devices_by_owner("ayşe özyurt"), "Ayşe Özyurt Cihazları")

    print(f"\n{banner}\n4. Hata Yönetimi\n{banner}")
    service.retire_device("SW-104")
    error_cases = [
        ("Geçersiz pil değeri (150)", lambda: service.update_battery_level("SW-101", 150)),
        ("Geçersiz durum geçişi (offline -> syncing)", lambda: service.start_sync("SR-303")),
        ("Retired cihazda şarj denemesi", lambda: service.charge_device("SW-104", 15)),
        ("Tekrarlı cihaz kimliği", lambda: service.register_device(SmartWatch("SW-101", "Test Kullanıcı", "Dup"))),
    ]
    for label, action in error_cases:
        try:
            action()
        except DeviceModuleError as err:
            print(f"  [YAKALANDI] {label} -> {type(err).__name__}: {err}")

    print(f"\n{banner}\n5. JSON Kaydetme ve Yeni Depoya Geri Yükleme\n{banner}")
    with tempfile.TemporaryDirectory() as temp_dir:
        export_path = Path(temp_dir) / "devices_demo.json"
        service.repository.save_to_json(export_path)
        restored_repo = DeviceRepository()
        loaded = restored_repo.load_from_json(export_path)
        print(f"Geçici dosyadan {len(loaded)} cihaz başarıyla geri yüklendi:")
        for device in loaded:
            print(f"  - {device.device_id}: {type(device).__name__} (Durum: {device.status}, Pil: %{device.battery_level})")


# Modül 1 için etkileşimli terminal menüsünü başlatır
def run_module_1_demo(service: DeviceService | None = None) -> None:
    service = service or DeviceService(DeviceRepository())
    supported_statuses = " / ".join(WearableDeviceBase.SUPPORTED_STATUSES)
    menu = """
================ MODÜL 1: CİHAZ YÖNETİMİ ================
  1) Yeni Cihaz Ekle / Eşleştir
  2) Tüm Cihazları Listele
  3) Kullanıcıya Göre Listele
  4) Duruma Göre Listele
  5) Düşük Pilli Cihazları Listele
  6) Pil İşlemleri (Ayarla / Şarj / Tüket / Toplu Şarj)
  7) Durum ve Senkronizasyon İşlemleri
  8) Filo Tanılama Raporu 
  9) Filo Pil ve Sensör Özeti
 10) JSON Kaydet / Yükle
 11) Örnek Cihazları Mevcut Oturuma Yükle
 12) Hazır Demoyu Çalıştır 
  0) Çıkış
========================================================="""

    while True:
        print(menu)
        try:
            choice = input("Seçiminiz: ").strip()
            if choice == "0":
                print("Çıkış yapılıyor.")
                break
            if choice == "1":
                _handle_add_device(service)
            elif choice == "2":
                _print_devices(service.list_all_devices(), "Tüm Cihazlar")
            elif choice == "3":
                owner = input("Kullanıcı adı: ").strip()
                include_retired = _read_bool("Kullanımdan kaldırılanlar dahil edilsin mi?", default=True)
                _print_devices(service.list_devices_by_owner(owner, include_retired=include_retired), f"Sahip: {owner}")
            elif choice == "4":
                status = input(f"Durum ({supported_statuses}): ").strip()
                _print_devices(service.list_devices_by_status(status), f"Durum: {status}")
            elif choice == "5":
                threshold = _read_number("Pil eşik değeri [20]: ", default=20)
                owner = input("Sahip filtresi (tümü için boş bırakın): ").strip() or None
                _print_devices(service.list_low_battery_devices(threshold=threshold, owner_name=owner), f"Pil <= %{threshold}")
            elif choice == "6":
                _handle_battery_menu(service)
            elif choice == "7":
                _handle_status_and_sync_menu(service)
            elif choice == "8":
                owner = input("Sahip filtresi (tümü için boş bırakın): ").strip() or None
                _display_fleet_diagnostics(service, owner_name=owner)
            elif choice == "9":
                owner = input("Sahip filtresi (tümü için boş bırakın): ").strip() or None
                _display_fleet_battery_summary(service, owner_name=owner)
            elif choice == "10":
                _handle_json_menu(service)
            elif choice == "11":
                _load_sample_devices_into_session(service)
            elif choice == "12":
                run_automated_demo()
            else:
                print("[UYARI] Geçersiz seçim. 0-12 arası bir değer girin.")
        except (DeviceModuleError, ValueError, OSError) as error:
            print(f"[HATA] {type(error).__name__}: {error}")
        except (KeyboardInterrupt, EOFError):
            print("\nOturum sonlandırıldı.")
            break

if __name__ == "__main__":
    run_module_1_demo()