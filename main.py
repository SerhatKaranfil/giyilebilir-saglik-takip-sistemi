from datetime import date, datetime, time, timedelta

from app.modules.module_1 import (
    DeviceModuleError,
    DeviceRepository,
    DeviceService,
    FitnessBand,
    SmartRing,
    SmartWatch,
    WearableDeviceBase,
)
from app.modules.module_1.demo import run_automated_demo as run_module_1_auto_demo
from app.modules.module_1.demo import run_module_1_demo

from app.modules.module_2 import (
    HeartRateMeasurement,
    InvalidMeasurementValueError,
    MeasurementBase,
    MeasurementError,
    MeasurementRepository,
    SleepMeasurement,
    StepMeasurement,
    run_demo as run_module_2_demo,
)
from app.modules.module_3.demo import main as run_module_3_demo
from app.modules.module_3.implementations import GoalService
from app.modules.module_3.menu import islem_yap as run_module_3_action
from app.modules.module_3.menu import menu_goster as show_module_3_menu
from app.modules.module_3.repository import GoalRepository


# İki kullanıcı adını Türkçe harf duyarsız biçimde karşılaştırır
def _same_owner(left: str, right: str) -> bool:
    return WearableDeviceBase.normalize_search_key(left, "owner_name") == WearableDeviceBase.normalize_search_key(
        right, "owner_name"
    )


# Ölçüm nesnesini Modül 3 hedef türü anahtarına dönüştürür
def _resolve_goal_type(measurement: MeasurementBase) -> str | None:
    if isinstance(measurement, StepMeasurement):
        return "adim"
    if isinstance(measurement, SleepMeasurement):
        return "uyku"
    return None


# Ölçümü atomik biçimde doğrular, eşleşmiş cihazdan kaydeder, senkronize eder ve istenirse hedefe aktarır
def record_measurement_for_device(
    device_service: DeviceService,
    measurement_repo: MeasurementRepository,
    measurement: MeasurementBase,
    goal_service: GoalService | None = None,
    goal_id: int | None = None,
    sync_battery_cost: int | float = 1,
    applied_measurement_ids: set[str] | None = None,
) -> dict[str, object]:
    if not isinstance(measurement, MeasurementBase):
        raise InvalidMeasurementValueError("Geçerli bir ölçüm nesnesi verilmelidir.")
    valid_cost = WearableDeviceBase.validate_battery_value(sync_battery_cost, field_name="sync_battery_cost")

    device = device_service.get_device(measurement.device_id)
    device.ensure_not_retired("ölçüm kaydı")
    if device.status != "paired":
        raise DeviceModuleError(
            f"Cihaz eşleşmiş değil (durum: '{device.status}'). Ölçüm yalnızca 'paired' cihazdan alınabilir.",
            device_id=device.device_id,
        )
    if measurement_repo.exists(measurement.measurement_id):
        raise InvalidMeasurementValueError(f"'{measurement.measurement_id}' kimlikli ölçüm zaten mevcut.")
    if measurement.status != "raw":
        raise InvalidMeasurementValueError(
            f"Yeni kayıt için ölçüm 'raw' durumunda olmalıdır (mevcut: '{measurement.status}')."
        )

    is_valid = measurement.validate_reading()

    # Hedef aktarımı istenmişse depo kaydı ve pil tüketimi öncesinde tüm kontrolleri uygula
    goal_updated = None
    if goal_service is not None and goal_id is not None:
        if applied_measurement_ids is not None and measurement.measurement_id in applied_measurement_ids:
            raise ValueError(f"'{measurement.measurement_id}' kimlikli ölçüm daha önce bir hedefe aktarıldı.")
        goal = goal_service.hedef_bul(goal_id)
        if not _same_owner(device.owner_name, goal.owner_name):
            raise ValueError(
                f"Sahip uyuşmazlığı: cihaz '{device.owner_name}', hedef '{goal.owner_name}' kullanıcısına ait."
            )
        goal_type = _resolve_goal_type(measurement)
        if goal_type is None:
            raise ValueError(f"{type(measurement).__name__} türü Modül 3 hedefleriyle doğrudan eşleşmiyor.")
        progress_value = int(round(measurement.value)) if isinstance(measurement, StepMeasurement) else measurement.value
        goal_updated = goal_service.olcumden_ilerleme(
            goal_id=goal_id,
            tur=goal_type,
            deger=progress_value,
            tarih=measurement.recorded_at.date(),
            dogrulandi=is_valid,
        )

    if is_valid:
        measurement.mark_validated()
    else:
        measurement.mark_rejected()
    measurement_repo.add(measurement)

    if goal_updated is not None and applied_measurement_ids is not None:
        applied_measurement_ids.add(measurement.measurement_id)

    sync_info = None
    if is_valid and device.battery_level > 0 and device.battery_level >= valid_cost:
        device_service.start_sync(device.device_id)
        sync_info = device_service.complete_sync(device.device_id, battery_cost=valid_cost)

    return {
        "device_id": device.device_id,
        "owner_name": device.owner_name,
        "measurement_id": measurement.measurement_id,
        "is_valid": is_valid,
        "measurement_status": measurement.status,
        "sync_info": sync_info,
        "goal_summary": goal_updated.ozet() if goal_updated is not None else None,
        "goal_status": goal_updated.status if goal_updated is not None else None,
    }


# Depoda kayıtlı ve doğrulanmış bir ölçümü yalnızca bir kez olmak üzere Modül 3 hedef ilerlemesine aktarır
def apply_measurement_to_goal(
    device_service: DeviceService,
    measurement_repo: MeasurementRepository,
    goal_service: GoalService,
    measurement_id: str,
    goal_id: int,
    applied_measurement_ids: set[str] | None = None,
) -> dict[str, object]:
    measurement = measurement_repo.get_by_id(measurement_id)
    if applied_measurement_ids is not None and measurement.measurement_id in applied_measurement_ids:
        raise ValueError(f"'{measurement.measurement_id}' kimlikli ölçüm daha önce bir hedefe aktarıldı.")
    device = device_service.get_device(measurement.device_id)
    goal = goal_service.hedef_bul(goal_id)
    if not _same_owner(device.owner_name, goal.owner_name):
        raise ValueError(
            f"Sahip uyuşmazlığı: cihaz '{device.owner_name}', hedef '{goal.owner_name}' kullanıcısına ait."
        )
    goal_type = _resolve_goal_type(measurement)
    if goal_type is None:
        raise ValueError(f"{type(measurement).__name__} türü hedef ilerlemesine aktarılamaz (yalnızca adım/uyku).")
    progress_value = int(round(measurement.value)) if isinstance(measurement, StepMeasurement) else measurement.value
    updated_goal = goal_service.olcumden_ilerleme(
        goal_id=goal_id,
        tur=goal_type,
        deger=progress_value,
        tarih=measurement.recorded_at.date(),
        dogrulandi=(measurement.status == "validated"),
    )
    if applied_measurement_ids is not None:
        applied_measurement_ids.add(measurement.measurement_id)
    return {
        "measurement_id": measurement.measurement_id,
        "goal_id": updated_goal.goal_id,
        "summary": updated_goal.ozet(),
        "status": updated_goal.status,
    }


# Kullanıcıdan tarih-saat alır; boş bırakılırsa şimdiki zamanı döndürür
def _read_datetime(prompt: str) -> datetime:
    raw = input(prompt).strip()
    if not raw:
        return datetime.now().replace(microsecond=0)
    return datetime.fromisoformat(raw)


# Ortak depo üzerinde Modül 2 ölçüm yönetimi alt menüsünü çalıştırır
def _run_module_2_menu(
    device_service: DeviceService,
    measurement_repo: MeasurementRepository,
    goal_service: GoalService,
    applied_measurement_ids: set[str],
) -> None:
    menu = """
================ MODÜL 2: ÖLÇÜM YÖNETİMİ ================
  1) Eşleşmiş Cihazdan Yeni Ölçüm Ekle (Adım / Nabız / Uyku)
  2) Tüm Ölçümleri Listele
  3) Cihaza Göre Ölçümleri Listele
  4) Günlük Özet Göster
  5) Son 7 Gün Ortalamasını Göster
  6) Genel Ölçüm İstatistikleri
  0) Ana Menüye Dön
========================================================="""
    while True:
        print(menu)
        try:
            choice = input("Seçiminiz: ").strip()
            if choice == "0":
                break
            if choice == "1":
                print("Ölçüm Türleri: 1) Adım  2) Nabız  3) Uyku")
                m_type = input("Tür (1/2/3): ").strip()
                if m_type not in ("1", "2", "3"):
                    raise ValueError("Geçersiz ölçüm türü seçimi.")
                paired_devices = device_service.list_devices_by_status("paired")
                if paired_devices:
                    device_hints = ", ".join(f"{d.device_id} ({d.owner_name})" for d in paired_devices)
                    print(f"Eşleşmiş cihazlar: {device_hints}")
                else:
                    print("Bilgi: Şu an 'paired' durumunda kayıtlı cihaz yok.")
                measurement_id = input("Ölçüm ID (ör. step-01): ").strip()
                device_id = input("Kayıtlı Cihaz ID (ör. SW-101): ").strip()
                recorded_at = _read_datetime("Kayıt Zamanı (YYYY-AA-GG SS:DD, boş: şimdi): ")

                if m_type == "1":
                    value = int(input("Adım sayısı (tam sayı): ").strip())
                    goal_val = int(input("Günlük adım hedefi [10000]: ").strip() or "10000")
                    measurement: MeasurementBase = StepMeasurement(
                        measurement_id=measurement_id,
                        device_id=device_id,
                        value=value,
                        recorded_at=recorded_at,
                        daily_goal=goal_val,
                    )
                elif m_type == "2":
                    value = float(input("Nabız (BPM): ").replace(",", "."))
                    resting = int(input("Dinlenme nabzı [70]: ").strip() or "70")
                    measurement = HeartRateMeasurement(
                        measurement_id=measurement_id,
                        device_id=device_id,
                        value=value,
                        recorded_at=recorded_at,
                        resting_hr=resting,
                    )
                else:
                    value = float(input("Uyku süresi (saat): ").replace(",", "."))
                    sleep_goal = float((input("Uyku hedefi (saat) [8.0]: ").strip() or "8.0").replace(",", "."))
                    measurement = SleepMeasurement(
                        measurement_id=measurement_id,
                        device_id=device_id,
                        value=value,
                        recorded_at=recorded_at,
                        sleep_goal_hours=sleep_goal,
                    )

                goal_type = _resolve_goal_type(measurement)
                selected_device = device_service.repository.find_by_id(device_id)
                if selected_device is not None and goal_type is not None:
                    matching_goals = goal_service.kullanici_tur_hedefleri(selected_device.owner_name, goal_type)
                    if matching_goals:
                        goal_hints = ", ".join(f"ID {g.goal_id} ({g.ozet()}, {g.status})" for g in matching_goals)
                        print(f"Uyumlu hedefler: {goal_hints}")

                raw_goal_id = input("Otomatik aktarılacak Hedef ID (atlamak için boş bırakın): ").strip()
                target_goal_id = int(raw_goal_id) if raw_goal_id else None
                result = record_measurement_for_device(
                    device_service,
                    measurement_repo,
                    measurement,
                    goal_service=goal_service if target_goal_id is not None else None,
                    goal_id=target_goal_id,
                    applied_measurement_ids=applied_measurement_ids,
                )
                print(
                    f"Ölçüm kaydedildi: {result['measurement_id']} | "
                    f"Durum: {result['measurement_status']} | {measurement.summarize_impact()}"
                )
                sync_info = result["sync_info"]
                if isinstance(sync_info, dict):
                    print(
                        f"Cihaz senkronize edildi ({result['device_id']}): "
                        f"Senk={sync_info['sync_count']} | Pil=%{sync_info['battery_level']} | Durum={sync_info['status']}"
                    )
                if result["goal_summary"]:
                    print(f"Hedef güncellendi: {result['goal_summary']} ({result['goal_status']})")
            elif choice == "2":
                items = measurement_repo.list_all()
                print(f"\n--- Tüm Ölçümler ({len(items)}) ---")
                if not items:
                    print("Henüz ölçüm kaydı yok.")
                for item in items:
                    applied_tag = " [hedefe aktarıldı]" if item.measurement_id in applied_measurement_ids else ""
                    print(
                        f"  - [{item.measurement_id}] Cihaz: {item.device_id} | "
                        f"{item.status}{applied_tag} | {item.summarize_impact()}"
                    )
            elif choice == "3":
                known_ids = sorted({item.device_id for item in measurement_repo.list_all()})
                if known_ids:
                    print(f"Ölçümü bulunan cihazlar: {', '.join(known_ids)}")
                device_id = input("Cihaz ID: ").strip()
                items = measurement_repo.filter_by_device(device_id)
                print(f"\n--- {device_id} Ölçümleri ({len(items)}) ---")
                for item in items:
                    applied_tag = " [hedefe aktarıldı]" if item.measurement_id in applied_measurement_ids else ""
                    print(f"  - [{item.measurement_id}] {item.status}{applied_tag} | {item.summarize_impact()}")
            elif choice == "4":
                known_ids = sorted({item.device_id for item in measurement_repo.list_all()})
                if known_ids:
                    print(f"Ölçümü bulunan cihazlar: {', '.join(known_ids)}")
                target_dt = _read_datetime("Hedef Tarih (YYYY-AA-GG, boş: bugün): ")
                device_id = input("Cihaz ID filtresi (tümü için boş bırakın): ").strip() or None
                print(measurement_repo.get_daily_summary(target_dt, device_id=device_id))
            elif choice == "5":
                known_ids = sorted({item.device_id for item in measurement_repo.list_all()})
                if known_ids:
                    print(f"Ölçümü bulunan cihazlar: {', '.join(known_ids)}")
                ref_dt = _read_datetime("Referans Tarih (YYYY-AA-GG, boş: bugün): ")
                device_id = input("Cihaz ID filtresi (tümü için boş bırakın): ").strip() or None
                print(measurement_repo.get_weekly_average(ref_dt, device_id=device_id))
            elif choice == "6":
                print(measurement_repo.get_overview_stats())
            else:
                print("[UYARI] Geçersiz seçim.")
        except (DeviceModuleError, MeasurementError, ValueError, KeyError) as exc:
            print(f"[HATA] {type(exc).__name__}: {exc}")
        except (KeyboardInterrupt, EOFError):
            print("\nAna menüye dönülüyor.")
            break


# Ortak GoalService üzerinde Modül 3 etkileşimli menüsünü çalıştırır
def _run_module_3_menu(goal_service: GoalService) -> None:
    while True:
        try:
            show_module_3_menu()
            secim = input("Seçiminiz (0: Ana menü): ").strip()
            if secim == "0":
                break
            run_module_3_action(goal_service, secim)
        except (ValueError, KeyError, OverflowError) as exc:
            print(f"[HATA] {type(exc).__name__}: {exc}")
        except (KeyboardInterrupt, EOFError):
            print("\nAna menüye dönülüyor.")
            break


# Bir kullanıcının 3 modüldeki cihaz, ölçüm ve hedef verilerini tek ekranda özetler
def _show_user_unified_report(
    device_service: DeviceService,
    measurement_repo: MeasurementRepository,
    goal_service: GoalService,
) -> None:
    owner = input("Kullanıcı adı: ").strip()
    devices = device_service.list_devices_by_owner(owner, include_retired=True)
    device_ids = {d.device_id for d in devices}
    measurements = [m for m in measurement_repo.list_all() if m.device_id in device_ids]
    canonical_owner = devices[0].owner_name if devices else owner

    print(f"\n================ BÜTÜNSEL SAĞLIK ÖZETİ: {canonical_owner} ================")
    print(f"\n[Modül 1 - Cihazlar ({len(devices)})]")
    if not devices:
        print("  Kayıtlı cihaz yok.")
    else:
        for dev in devices:
            print(f"  - {dev}")
        battery_summary = device_service.calculate_fleet_battery_summary(owner_name=canonical_owner)
        print(
            f"  Ort. Pil: %{battery_summary['average_battery_level']} | "
            f"Toplam Kalan: {battery_summary['total_remaining_hours']} saat"
        )

    print(f"\n[Modül 2 - Ölçümler ({len(measurements)})]")
    if not measurements:
        print("  Kayıtlı ölçüm yok.")
    else:
        for m in measurements:
            print(f"  - [{m.measurement_id}] ({m.device_id}, {m.status}) {m.summarize_impact()}")

    print("\n[Modül 3 - Hedefler ve Haftalık Rapor]")
    goals = goal_service.kullanici_hedefleri(canonical_owner)
    if not goals:
        print("  Kayıtlı hedef yok.")
    else:
        print(goal_service.haftalik_rapor(canonical_owner, date.today()).metin())


# 5 kısa girdiyle 3 modülü tek akışta gösteren hızlı etkileşimli senaryo
def run_quick_interactive_flow() -> None:
    today = date.today()
    now = datetime.combine(today, time(12, 0))
    device_service = DeviceService(DeviceRepository())
    measurement_repo = MeasurementRepository()
    goal_service = GoalService(GoalRepository())
    applied_measurement_ids: set[str] = set()

    print("\n--- Hızlı Etkileşimli Entegrasyon (Modül 1 -> Modül 2 -> Modül 3) ---")
    owner_name = input("Kullanıcı adı [Ayşe Özyurt]: ").strip() or "Ayşe Özyurt"
    device_id = input("Cihaz ID [SW-500]: ").strip() or "SW-500"
    device_status = input("Cihaz durumu (paired/offline) [paired]: ").strip().lower() or "paired"
    target_steps = int(input("Günlük adım hedefi [10000]: ").strip() or "10000")
    measured_steps = int(input("Gönderilecek adım ölçümü [7500]: ").strip() or "7500")

    device = SmartWatch(device_id, owner_name, "PulseWatch Interactive", 80, device_status, "2.0.0")
    device_service.register_device(device)
    goal = goal_service.otomatik_hedef_olustur("adim", owner_name, target_steps, today, 0.75)
    measurement = StepMeasurement("step-cli-01", device_id, measured_steps, now, daily_goal=target_steps)

    try:
        res = record_measurement_for_device(
            device_service,
            measurement_repo,
            measurement,
            goal_service=goal_service,
            goal_id=goal.goal_id,
            applied_measurement_ids=applied_measurement_ids,
        )
        print(f"\nÖlçüm kabul edildi ve hedef güncellendi: {res['goal_summary']} ({res['goal_status']})")
        sync_info = res["sync_info"]
        if isinstance(sync_info, dict):
            print(
                f"Cihaz senkronize edildi ({res['device_id']}): "
                f"Senk={sync_info['sync_count']} | Pil=%{sync_info['battery_level']} | Durum={sync_info['status']}"
            )
    except (DeviceModuleError, MeasurementError, ValueError) as exc:
        print(f"\n[ENGELLENDİ] {type(exc).__name__}: {exc}")

    current_goal = goal_service.hedef_bul(goal.goal_id)
    print("Sonuç Özeti:")
    print(f"  - Cihaz: {device}")
    print(f"  - Kayıtlı Ölçüm Sayısı: {measurement_repo.count}")
    print(f"  - Hedef Durumu: {current_goal.ozet()} ({current_goal.status})")


# Üç modülü ortak verilerle uçtan uca çalıştıran otomatik entegrasyon senaryosu
def run_integrated_scenario() -> None:
    banner = "=" * 72
    device_service = DeviceService(DeviceRepository())
    measurement_repo = MeasurementRepository()
    goal_service = GoalService(GoalRepository())
    applied_measurement_ids: set[str] = set()

    today = date.today()
    yesterday = today - timedelta(days=1)
    now = datetime.now().replace(microsecond=0)
    yesterday_dt = now - timedelta(days=1)

    print(f"\n{banner}\n1. MODÜL 1 — Cihaz Eşleştirme ve Filo Hazırlığı\n{banner}")
    watch = SmartWatch("SW-101", "Ayşe Özyurt", "PulseWatch Pro", 85, "paired", "2.1.0", "AMOLED", True, True)
    band = FitnessBand("FB-202", "Ayşe Özyurt", "FitTrack Lite", 18, "paired", "1.4.0", 5.0, "silicone", True)
    ring = SmartRing("SR-303", "Mehmet Engin", "AuraRing Gen3", 70, "offline", "1.2.0", 9, "titanium", True)
    device_service.pair_device(watch)
    device_service.register_device(band)
    device_service.register_device(ring)
    for dev in device_service.list_all_devices():
        print(f"  - {dev}")

    print(f"\n{banner}\n2. MODÜL 3 — Kullanıcı Hedeflerinin Tanımlanması\n{banner}")
    step_goal = goal_service.otomatik_hedef_olustur("adim", "Ayşe Özyurt", 10000, yesterday, 0.75)
    sleep_goal = goal_service.otomatik_hedef_olustur("uyku", "Ayşe Özyurt", 8.0, yesterday, time(23, 0))
    active_goal = goal_service.otomatik_hedef_olustur("aktivite", "Ayşe Özyurt", 45, today, "yürüyüş")
    for ozet in goal_service.kullanici_ozetleri("Ayşe Özyurt"):
        print(f"  - {ozet}")

    print(f"\n{banner}\n3. MODÜL 1 -> MODÜL 2 -> MODÜL 3 — Ölçüm, Senkronizasyon ve Hedef Aktarımı\n{banner}")
    step_m1 = StepMeasurement("step-01", "SW-101", 4500, yesterday_dt, daily_goal=10000)
    step_m2 = StepMeasurement("step-02", "SW-101", 6200, now, daily_goal=10000)
    sleep_m1 = SleepMeasurement("sleep-01", "FB-202", 7.5, now, sleep_goal_hours=8.0)
    hr_m1 = HeartRateMeasurement("hr-01", "SW-101", 74, now, resting_hr=64)

    for measurement, target_goal_id in (
        (step_m1, step_goal.goal_id),
        (step_m2, step_goal.goal_id),
        (sleep_m1, sleep_goal.goal_id),
        (hr_m1, None),
    ):
        res = record_measurement_for_device(
            device_service,
            measurement_repo,
            measurement,
            goal_service=goal_service,
            goal_id=target_goal_id,
            applied_measurement_ids=applied_measurement_ids,
        )
        print(
            f"  [OK] {res['measurement_id']} ({res['device_id']}) -> durum={res['measurement_status']} | "
            f"{measurement.summarize_impact()}"
        )
        sync_info = res["sync_info"]
        if isinstance(sync_info, dict):
            print(
                f"       Cihaz senkronize edildi: Senk={sync_info['sync_count']} | "
                f"Pil=%{sync_info['battery_level']} | Durum={sync_info['status']}"
            )
        if res["goal_summary"]:
            print(f"       Hedef güncellendi: {res['goal_summary']} [{res['goal_status']}]")

    goal_service.ilerleme_guncelle(active_goal.goal_id, 45, today)

    print(f"\n{banner}\n4. Modüller Arası Hata Koruması (Çevrimdışı Cihaz, Atomik Kontrol & Mükerrer Aktarım)\n{banner}")
    try:
        offline_step = StepMeasurement("step-offline", "SR-303", 2000, now)
        record_measurement_for_device(device_service, measurement_repo, offline_step)
    except DeviceModuleError as exc:
        print(f"  [YAKALANDI] Çevrimdışı cihaz ölçümü -> {type(exc).__name__}: {exc}")

    invalid_hr = HeartRateMeasurement("hr-invalid", "SW-101", 15, now, resting_hr=64)
    res_bad = record_measurement_for_device(device_service, measurement_repo, invalid_hr)
    print(f"  [REDDEDİLDİ] {res_bad['measurement_id']} -> durum={res_bad['measurement_status']}")

    try:
        bad_step = StepMeasurement("step-invalid", "SW-101", 150000, now)
        record_measurement_for_device(
            device_service,
            measurement_repo,
            bad_step,
            goal_service=goal_service,
            goal_id=step_goal.goal_id,
            applied_measurement_ids=applied_measurement_ids,
        )
    except (ValueError, MeasurementError, DeviceModuleError) as exc:
        print(f"  [YAKALANDI] Geçersiz ölçümün hedefe aktarımı -> {type(exc).__name__}: {exc}")

    try:
        apply_measurement_to_goal(
            device_service,
            measurement_repo,
            goal_service,
            "step-01",
            step_goal.goal_id,
            applied_measurement_ids=applied_measurement_ids,
        )
    except ValueError as exc:
        print(f"  [YAKALANDI] Aynı ölçümün ikinci kez aktarımı -> {type(exc).__name__}: {exc}")

    print(f"\n{banner}\n5. Bütünsel Raporlar (Modül 1 Filo + Modül 2 Özet + Modül 3 Haftalık Rapor)\n{banner}")
    diagnostics = device_service.run_fleet_diagnostics(owner_name="Ayşe Özyurt")
    battery_summary = device_service.calculate_fleet_battery_summary(owner_name="Ayşe Özyurt")
    print(f"Modül 1 Filo Sağlık Özeti: {diagnostics['health_summary']} | Ort. Pil: %{battery_summary['average_battery_level']}")
    print(f"Modül 2 Günlük Özet (SW-101): {measurement_repo.get_daily_summary(now, device_id='SW-101')}")
    print(f"Modül 2 Genel İstatistik: {measurement_repo.get_overview_stats()}")
    print("Modül 3 Haftalık Hedef Raporu:")
    print(goal_service.haftalik_rapor("Ayşe Özyurt", today).metin())


# Ana proje uygulamasının etkileşimli menüsünü başlatır
def main() -> None:
    device_service = DeviceService(DeviceRepository())
    measurement_repo = MeasurementRepository()
    goal_service = GoalService(GoalRepository())
    applied_measurement_ids: set[str] = set()

    menu = """
============ GİYİLEBİLİR SAĞLIK TAKİP SİSTEMİ ============
  1) Modül 1 — Cihaz Yönetimi 
  2) Modül 2 — Sağlık Ölçümleri 
  3) Modül 3 — Hedef Yönetimi ve Raporlar 
  4) Kayıtlı Ölçümü Hedefe Aktar (Modül 2 -> Modül 3)
  5) Kullanıcı Bütünsel Sağlık Özeti (Modül 1 + 2 + 3)
  6) Hızlı Etkileşimli Entegrasyon Akışı 
  7) Uçtan Uca Entegrasyon Senaryosunu Çalıştır (Otomatik)
  8) Bağımsız Modül Demolarını Çalıştır (1 / 2 / 3)
  0) Çıkış
=========================================================="""

    while True:
        print(menu)
        try:
            choice = input("Seçiminiz: ").strip()
            if choice == "0":
                print("Program sonlandırıldı.")
                break
            if choice == "1":
                run_module_1_demo(device_service)
            elif choice == "2":
                _run_module_2_menu(device_service, measurement_repo, goal_service, applied_measurement_ids)
            elif choice == "3":
                _run_module_3_menu(goal_service)
            elif choice == "4":
                transferable = [
                    m for m in measurement_repo.filter_by_status("validated")
                    if _resolve_goal_type(m) is not None and m.measurement_id not in applied_measurement_ids
                ]
                if transferable:
                    m_hints = ", ".join(
                        f"{m.measurement_id} ({m.device_id}, {_resolve_goal_type(m)})" for m in transferable
                    )
                    print(f"Aktarılabilecek doğrulanmış ölçümler: {m_hints}")
                else:
                    print("Bilgi: Aktarılabilecek (henüz aktarılmamış) doğrulanmış adım/uyku ölçümü yok.")
                m_id = input("Doğrulanmış Ölçüm ID: ").strip()
                if measurement_repo.exists(m_id):
                    selected_m = measurement_repo.get_by_id(m_id)
                    selected_dev = device_service.repository.find_by_id(selected_m.device_id)
                    selected_goal_type = _resolve_goal_type(selected_m)
                    if selected_dev is not None and selected_goal_type is not None:
                        matching_goals = goal_service.kullanici_tur_hedefleri(selected_dev.owner_name, selected_goal_type)
                        if matching_goals:
                            g_hints = ", ".join(f"ID {g.goal_id} ({g.ozet()}, {g.status})" for g in matching_goals)
                            print(f"Uyumlu hedefler: {g_hints}")
                g_id = int(input("Hedef ID: ").strip())
                res = apply_measurement_to_goal(
                    device_service,
                    measurement_repo,
                    goal_service,
                    m_id,
                    g_id,
                    applied_measurement_ids=applied_measurement_ids,
                )
                print(f"[OK] {res['measurement_id']} -> Hedef {res['goal_id']} güncellendi: {res['summary']} ({res['status']})")
            elif choice == "5":
                _show_user_unified_report(device_service, measurement_repo, goal_service)
            elif choice == "6":
                run_quick_interactive_flow()
            elif choice == "7":
                run_integrated_scenario()
            elif choice == "8":
                sub = input("Hangi bağımsız demo çalıştırılsın? (1 / 2 / 3): ").strip()
                if sub == "1":
                    run_module_1_auto_demo()
                elif sub == "2":
                    run_module_2_demo()
                elif sub == "3":
                    run_module_3_demo()
                else:
                    print("[UYARI] 1, 2 veya 3 seçiniz.")
            else:
                print("[UYARI] Geçersiz seçim. 0-8 arası bir değer girin.")
        except (DeviceModuleError, MeasurementError, ValueError, KeyError, OSError) as exc:
            print(f"[HATA] {type(exc).__name__}: {exc}")
        except (KeyboardInterrupt, EOFError):
            print("\nProgram sonlandırıldı.")
            break


if __name__ == "__main__":
    main()
