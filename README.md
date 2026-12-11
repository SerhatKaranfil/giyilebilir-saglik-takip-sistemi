Giyilebilir Sağlık Takip Sistemi  


Ekip Adı: Fil ile Kurbağa 


Proje Konusu: Akıllı saat, akıllı bileklik ve akıllı yüzük gibi giyilebilir cihazların, sağlık ölçümlerinin ve kişisel hedeflerin yönetilmesi    


Ekip Modül Dağılımı
 244210028 | Serhat Karanfil     | module_1 
 234210089 | Cemil Kuruçay       | module_2 
 244210068 | Faik Yiğit Uludoğan | module_3
 
 
Gereksinimler ve Bağımlılıklar 

Python Sürümü: Python 3.12 veya üzeri
Harici Kütüphaneler: Yoktur
Kullanılan Standart Kütüphaneler: `abc`, `collections`, `contextlib`, `datetime`, `io`, `json`, `math`, `pathlib`, `re`, `sys`, `tempfile`, `typing`, `unittest`.


Çalıştırma

Ana Uygulama 
```bash
python main.py
```
Açılan ana menüde:
`7` seçilerek otomatik uçtan uca entegrasyon senaryosu (Modül 1 → Modül 2 → Modül 3) tek adımda çalıştırılır.
`6` seçilerek 5 kısa girdiyle hızlı etkileşimli entegrasyon akışı denenebilir.
`1–5` seçenekleriyle aynı ortak oturumda cihaz, ölçüm, hedef aktarımı ve bütünsel sağlık özeti yönetilebilir.
`8` seçilerek üç modülün bağımsız demoları doğrudan başlatılabilir.


Bağımsız Modül Demoları
```bash
# Modül 1 — Cihaz Yönetimi 
python -m app.modules.module_1.demo

# Modül 2 — Ölçüm Yönetimi 
python -m app.modules.module_2.demo

# Modül 3 — Hedef Yönetimi 
python -m app.modules.module_3.demo
python -m app.modules.module_3.menu
```

Birim Testleri

```bash
# Tüm modüllerin birim testlerini çalıştır
python -m unittest discover -s tests -v

# Modül bazlı test çalıştırma
python -m unittest discover -s tests -p "test_module_1.py" -v
python -m unittest discover -s tests -p "test_module_2.py" -v
python -m unittest discover -s tests -p "test_module_3.py" -v
```

Modüller Arası Entegrasyon Akışı

`main.py` üç modülü ortak bir oturumda uçtan uca bağlar:

1. Cihaz Eşleştirme (`module_1`):** Kullanıcıya ait giyilebilir cihazlar oluşturulur; `paired`, `syncing`, `offline` ve `retired` durum geçişleri ile pil yönetimi yürütülür.
2. Ölçüm Kabulü ve Senkronizasyon (`module_2` → `module_1`):** Sağlık ölçümleri (`StepMeasurement`, `HeartRateMeasurement`, `SleepMeasurement`) yalnızca `paired` durumundaki cihazlardan kabul edilir; geçerli ölçümler kaydedilip cihaz senkronize edilir, çevrimdışı veya kullanımdan kaldırılmış cihazlardan gelen ölçümler reddedilir.
3. Atomik Hedef Güncelleme ve Bütünsel Rapor (`module_2` → `module_3`):** Doğrulanan adım ve uyku ölçümleri kullanıcı eşleşmesi ve tür kontrolünden geçerek ilgili hedefleri günceller; 3 modülün verileri tek kullanıcı özetinde raporlanır.



Üyelerin Yazdığı Dosya ve Sınıflar

Serhat Karanfil module_1:
  - `app/modules/module_1/__init__.py`: Paket dışa aktarımları (`__all__`).
  - `app/modules/module_1/base.py`: `WearableDeviceBase` soyut temel sınıfı.
  - `app/modules/module_1/implementations.py`: `SmartWatch`, `FitnessBand`, `SmartRing` alt sınıfları ve `DeviceService` servis sınıfı.
  - `app/modules/module_1/repository.py`: `DeviceRepository` depo ve atomik JSON kalıcılık sınıfı.
  - `app/modules/module_1/exceptions.py`: `DeviceModuleError`, `InvalidDeviceDataError`, `InvalidStatusTransitionError`, `DeviceRetiredError`, `DeviceNotFoundError`, `DuplicateDeviceError` özel istisna sınıfları.
  - `app/modules/module_1/demo.py`: Bağımsız otomatik senaryo (`run_automated_demo`) ve etkileşimli terminal menüsü (`run_module_1_demo`).
  - `tests/test_module_1.py`: `TestDeviceCreationAndValidation`, `TestBatteryValidationAndOperations`, `TestStatusTransitions`, `TestDeviceRepository`, `TestDeviceServiceAndPolymorphism` birim test sınıfları.
  - `main.py` katkısı: Ortak oturumda Modül 1 menü bağlantısı (`run_module_1_demo`), cihaz eşleştirme/durum doğrulama ve senkronizasyon akışı (`record_measurement_for_device` cihaz kontrolleri), `run_integrated_scenario` 1. adım (cihaz eşleştirme ve filo hazırlığı) ile 5. adımdaki filo sağlık/pil özeti.

Cemil Kuruçay module_2:
  - `app/modules/module_2/__init__.py`: Paket dışa aktarımları (`__all__`).
  - `app/modules/module_2/base.py`: `MeasurementBase` soyut temel sınıfı.
  - `app/modules/module_2/implementations.py`: `StepMeasurement`, `HeartRateMeasurement`, `SleepMeasurement` alt sınıfları.
  - `app/modules/module_2/repository.py`: `MeasurementRepository` depo, filtreleme, günlük/haftalık özet ve JSON sınıfı.
  - `app/modules/module_2/exceptions.py`: `MeasurementError`, `InvalidMeasurementValueError`, `InvalidStatusTransitionError`, `MeasurementNotFoundError` özel istisna sınıfları.
  - `app/modules/module_2/demo.py`: Bağımsız Modül 2 demo senaryosu (`run_demo`).
  - `tests/test_module_2.py`: `TestModule2Measurements` ve `TestModule2RepositoryAndReporting` birim test sınıfları.
  - `main.py` katkısı: Ortak oturum Modül 2 menüsü (`_run_module_2_menu`), `record_measurement_for_device` içindeki ölçüm doğrulama/kayıt akışı, `run_integrated_scenario` 3. ve 4. adımlardaki ölçüm senaryoları ile 5. adımdaki günlük özet ve genel istatistik raporlaması.

Faik Yiğit Uludoğan module_3:
  - `app/modules/module_3/base.py`: `GoalBase` soyut temel sınıfı.
  - `app/modules/module_3/implementations.py`: `DailyStepGoal`, `SleepDurationGoal`, `ActiveMinutesGoal` alt sınıfları ve `GoalService` servis sınıfı.
  - `app/modules/module_3/repository.py`: `GoalRepository` depo ve filtreleme sınıfı.
  - `app/modules/module_3/reporting.py`: `WeeklyGoalReport` 7 günlük hedef raporlama sınıfı.
  - `app/modules/module_3/demo.py`: Bağımsız Modül 3 demo senaryosu (`adim_ornegi`, `servis_ornegi`, `main`).
  - `app/modules/module_3/menu.py`: Modül 3 etkileşimli terminal menüsü (`menu_goster`, `islem_yap`, `main`).
  - `tests/test_module_3.py`: `TestGoalBase`, `TestHedefTurleri`, `TestRepository`, `TestGoalService`, `TestWeeklyGoalReport`, `TestDemo` birim test sınıfları.
  - `main.py` katkısı: Ortak oturum Modül 3 menü bağlantısı (`_run_module_3_menu`), `apply_measurement_to_goal` ve `record_measurement_for_device` içindeki atomik hedef ilerleme aktarımı (`olcumden_ilerleme`), `run_integrated_scenario` 2. adım (kullanıcı hedeflerinin tanımlanması) ile 5. adımdaki haftalık hedef raporu.

Ortak Entegrasyon Bölümleri:
  - `main.py` içindeki ana menü (`main`), hızlı etkileşimli akış (`run_quick_interactive_flow`), kullanıcı bütünsel özeti (`_show_user_unified_report`) ve `README.md` dokümantasyonu ekip ortak çalışmasıyla birleştirilmiştir.