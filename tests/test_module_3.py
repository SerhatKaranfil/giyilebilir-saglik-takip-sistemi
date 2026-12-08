import unittest
from datetime import date, time, timedelta, datetime, timezone
from contextlib import redirect_stdout
from io import StringIO
from app.modules.module_3.base import GoalBase
from app.modules.module_3.implementations import DailyStepGoal, SleepDurationGoal, ActiveMinutesGoal, GoalService
from app.modules.module_3.repository import GoalRepository
from app.modules.module_3.reporting import WeeklyGoalReport
from app.modules.module_3.demo import main


# Ortak hedef kurallarını test ettim.
class TestGoalBase(unittest.TestCase):
    # Testler için başlangıç hedefi oluşturdum.
    def setUp(self):
        self.bugun = date.today()
        self.hedef = DailyStepGoal(1, "Ali", 10000, self.bugun, 0.75)

    # Soyut sınıftan doğrudan nesne oluşturulamadığını kontrol ettim.
    def test_soyut_sinif(self):
        with self.assertRaises(TypeError):
            GoalBase(1, "Ali", 100, self.bugun)
        self.assertTrue(isinstance(self.hedef, GoalBase))
        self.assertEqual(GoalBase.__abstractmethods__, {"ilerleme_guncelle", "ozet"})

    # İlk durumun ve özelliklerin doğru olduğunu kontrol ettim.
    def test_baslangic(self):
        self.assertEqual(self.hedef.goal_id, 1)
        self.assertEqual(self.hedef.owner_name, "Ali")
        self.assertEqual(self.hedef.start_date, self.bugun)
        self.assertEqual(self.hedef.target_value, 10000)
        self.assertEqual(self.hedef.current_value, 0)
        self.assertEqual(self.hedef.status, "active")
        self.assertEqual(self.hedef.ilerleme_kayitlari, [])
        self.assertEqual(self.hedef.kalan_miktar(), 10000)

    # Geçersiz hedef numaralarını reddettim.
    def test_numara(self):
        for deger in (0, -1, 1.5, True, "1", None):
            with self.subTest(deger=deger):
                with self.assertRaises(ValueError):
                    DailyStepGoal(deger, "Ali", 100, self.bugun, 0.7)
        with self.assertRaises(ValueError):
            self.hedef.goal_id = 2
        self.assertEqual(self.hedef.goal_id, 1)

    # Kullanıcı adındaki boşlukları ve hatalı girişleri kontrol ettim.
    def test_kullanici_adi(self):
        self.hedef.owner_name = "  Ayşe  "
        self.assertEqual(self.hedef.owner_name, "Ayşe")
        for deger in ("", "  ", None, 42):
            with self.subTest(deger=deger):
                with self.assertRaises(ValueError):
                    self.hedef.owner_name = deger
        self.assertEqual(self.hedef.owner_name, "Ayşe")

    # Tarihin geçerli ve değişmez olduğunu kontrol ettim.
    def test_tarih(self):
        for deger in ("2026-11-30", None, datetime.now()):
            with self.subTest(deger=deger):
                with self.assertRaises(ValueError):
                    DailyStepGoal(2, "Ali", 100, deger, 0.7)
        with self.assertRaises(ValueError):
            self.hedef.start_date = self.bugun - timedelta(days=1)
        self.assertEqual(self.hedef.start_date, self.bugun)

    # Ortak pozitif sayı kontrolünü test ettim.
    def test_pozitif_sayi(self):
        for deger in (0, -1, float("inf"), float("nan"), True, "5", None):
            with self.subTest(deger=deger):
                with self.assertRaises(ValueError):
                    GoalBase.pozitif_sayi_kontrol(deger)
        for deger in (1, 0.5, 100):
            self.assertIsNone(GoalBase.pozitif_sayi_kontrol(deger))

    # İlerleme kontrolünün sıfırı kabul ettiğini test ettim.
    def test_ilerleme_kontrol(self):
        for deger in (-0.1, float("-inf"), float("nan"), False, [], "10"):
            with self.subTest(deger=deger):
                with self.assertRaises(ValueError):
                    GoalBase.ilerleme_kontrol(deger)
        self.assertIsNone(GoalBase.ilerleme_kontrol(0))
        self.assertIsNone(GoalBase.ilerleme_kontrol(2.5))

    # Durum ve ilerleme alanlarına doğrudan yazılamadığını kontrol ettim.
    def test_salt_okunur(self):
        with self.assertRaises(AttributeError):
            self.hedef.status = "achieved"
        with self.assertRaises(AttributeError):
            self.hedef.current_value = 10000
        self.assertEqual(self.hedef.status, "active")
        self.assertEqual(self.hedef.current_value, 0)

    # Bugün başlayan hedefin sınıf metoduyla oluşturulmasını test ettim.
    def test_bugun_baslat(self):
        hedef = DailyStepGoal.bugun_baslat(2, "Ali", 5000, 0.8)
        self.assertIsInstance(hedef, DailyStepGoal)
        self.assertEqual(hedef.start_date, self.bugun)
        self.assertEqual(hedef.step_length, 0.8)
        uyku = SleepDurationGoal.bugun_baslat(3, "Ali", 8, time(23))
        self.assertIsInstance(uyku, SleepDurationGoal)
        self.assertEqual(uyku.bedtime, time(23))

    # Sözlükten oluşturma metodunun farklı alt sınıflarda çalışmasını test ettim.
    def test_sozlukten_olustur(self):
        bilgiler = {"goal_id": 3, "owner_name": "Ali", "target_value": 30, "start_date": self.bugun, "activity_type": "koşu"}
        hedef = ActiveMinutesGoal.sozlukten_olustur(bilgiler)
        self.assertEqual(hedef.activity_type, "koşu")
        self.assertEqual(hedef.target_value, 30)
        with self.assertRaises(ValueError):
            ActiveMinutesGoal.sozlukten_olustur([])

    # Hedef değeri değişince kalan miktarın güncellendiğini test ettim.
    def test_hedef_degistirme(self):
        self.hedef.ilerleme_guncelle(6000)
        self.hedef.target_value = 8000
        self.assertEqual(self.hedef.kalan_miktar(), 2000)
        self.assertEqual(self.hedef.tamamlanma_yuzdesi(), 75)
        self.hedef.target_value = 6000
        self.assertEqual(self.hedef.status, "achieved")
        with self.assertRaises(ValueError):
            self.hedef.target_value = 9000

    # Duraklatma ve sürdürme sırasında ilerlemenin korunduğunu test ettim.
    def test_duraklat_surdur(self):
        self.hedef.ilerleme_guncelle(500)
        self.hedef.duraklat()
        self.assertEqual(self.hedef.status, "paused")
        with self.assertRaises(ValueError):
            self.hedef.ilerleme_guncelle(100)
        self.assertEqual(self.hedef.current_value, 500)
        self.hedef.surdur()
        self.hedef.ilerleme_guncelle(100)
        self.assertEqual(self.hedef.status, "active")
        self.assertEqual(self.hedef.current_value, 600)

    # Geçersiz durum geçişlerini test ettim.
    def test_gecersiz_gecis(self):
        with self.assertRaises(ValueError):
            self.hedef.surdur()
        self.hedef.duraklat()
        with self.assertRaises(ValueError):
            self.hedef.duraklat()
        with self.assertRaises(ValueError):
            self.hedef.target_value = 20000
        self.hedef.surdur()
        self.hedef.ilerleme_guncelle(10000)
        for metot in (self.hedef.duraklat, self.hedef.surdur, self.hedef.kacirildi):
            with self.assertRaises(ValueError):
                metot()
        self.assertEqual(self.hedef.status, "achieved")

    # Kaçırılmış hedefin yeniden aktif olmadığını test ettim.
    def test_kacirildi(self):
        self.hedef.duraklat()
        self.hedef.kacirildi()
        self.assertEqual(self.hedef.status, "missed")
        with self.assertRaises(ValueError):
            self.hedef.surdur()
        with self.assertRaises(ValueError):
            self.hedef.ilerleme_guncelle(5)
        with self.assertRaises(ValueError):
            self.hedef.kacirildi()

    # Geçersiz tarihli ilerlemenin kayıt oluşturmadığını test ettim.
    def test_ilerleme_tarihi(self):
        for tarih in (self.bugun - timedelta(days=1), self.bugun + timedelta(days=1), "bugün", datetime.now()):
            with self.subTest(tarih=tarih):
                with self.assertRaises(ValueError):
                    self.hedef.ilerleme_guncelle(100, tarih)
        self.assertEqual(self.hedef.ilerleme_kayitlari, [])
        self.assertEqual(self.hedef.current_value, 0)

    # Tarihli ilerlemeleri ve liste kopyasının korumasını test ettim.
    def test_ilerleme_gecmisi(self):
        dun = self.bugun - timedelta(days=1)
        hedef = DailyStepGoal(1, "Ali", 10000, dun, 0.75)
        hedef.ilerleme_guncelle(1000, dun)
        hedef.ilerleme_guncelle(2000, self.bugun)
        hedef.ilerleme_guncelle(500, self.bugun)
        self.assertEqual(hedef.tarih_araligi_ilerleme(dun, dun), 1000)
        self.assertEqual(hedef.tarih_araligi_ilerleme(self.bugun, self.bugun), 2500)
        self.assertEqual(hedef.tarih_araligi_ilerleme(dun, self.bugun), 3500)
        kayitlar = hedef.ilerleme_kayitlari
        kayitlar.clear()
        self.assertEqual(len(hedef.ilerleme_kayitlari), 3)
        with self.assertRaises(ValueError):
            hedef.tarih_araligi_ilerleme(self.bugun, dun)


# Üç hedef türünün kendi kurallarını test ettim.
class TestHedefTurleri(unittest.TestCase):
    # Üç farklı örnek hedef oluşturdum.
    def setUp(self):
        self.bugun = date.today()
        self.adim = DailyStepGoal(1, "Ali", 10000, self.bugun, 0.75)
        self.uyku = SleepDurationGoal(2, "Ali", 8, self.bugun, time(23, 30))
        self.aktivite = ActiveMinutesGoal(3, "Ali", 60, self.bugun, "yürüyüş")

    # İlk demo değerlerini doğruladım.
    def test_adim_demo(self):
        self.adim.ilerleme_guncelle(6000)
        self.assertEqual(self.adim.current_value, 6000)
        self.assertEqual(self.adim.tamamlanma_yuzdesi(), 60)
        self.assertEqual(self.adim.kalan_miktar(), 4000)
        self.assertEqual(self.adim.yurume_mesafesi(), 4500)
        self.assertEqual(self.adim.kalan_mesafe(), 3000)
        self.assertEqual(self.adim.ozet(), "Ali: 6000/10000 adım")
        self.assertEqual(self.adim.status, "active")

    # Hedefi aşan adım sayısının durumunu kontrol ettim.
    def test_adim_hedef_asimi(self):
        self.adim.ilerleme_guncelle(12000)
        self.assertEqual(self.adim.tamamlanma_yuzdesi(), 120)
        self.assertEqual(self.adim.kalan_miktar(), 0)
        self.assertEqual(self.adim.kalan_mesafe(), 0)
        self.assertEqual(self.adim.status, "achieved")
        with self.assertRaises(ValueError):
            self.adim.ilerleme_guncelle(1)

    # Adım hedefinin tam sayı olmasını kontrol ettim.
    def test_adim_hedef_degeri(self):
        for deger in (0, -1, 5.5, True, "100", None):
            with self.subTest(deger=deger):
                with self.assertRaises(ValueError):
                    self.adim.target_value = deger
        self.assertEqual(self.adim.target_value, 10000)

    # Adım ilerlemesinde hatalı değerlerin reddedildiğini kontrol ettim.
    def test_adim_ilerleme_degeri(self):
        for deger in (-1, 2.5, "3", False, None):
            with self.subTest(deger=deger):
                with self.assertRaises(ValueError):
                    self.adim.ilerleme_guncelle(deger)
        self.assertEqual(self.adim.current_value, 0)
        self.adim.ilerleme_guncelle(0)
        self.assertEqual(self.adim.status, "active")

    # Adım uzunluğu değişiminin mesafeye yansıdığını test ettim.
    def test_adim_uzunlugu(self):
        self.adim.ilerleme_guncelle(1000)
        self.adim.step_length = 0.8
        self.assertEqual(self.adim.yurume_mesafesi(), 800)
        for deger in (0, -1, "0.8", float("inf"), True):
            with self.subTest(deger=deger):
                with self.assertRaises(ValueError):
                    self.adim.step_length = deger
        self.assertEqual(self.adim.step_length, 0.8)

    # Uyku süresini saat ve dakika olarak kontrol ettim.
    def test_uyku_ilerleme(self):
        self.uyku.ilerleme_guncelle(6.5)
        self.assertEqual(self.uyku.current_value, 6.5)
        self.assertEqual(self.uyku.uyku_dakikasi(), 390)
        self.assertEqual(self.uyku.kalan_miktar(), 1.5)
        self.assertEqual(self.uyku.tamamlanma_yuzdesi(), 81.25)
        self.assertEqual(self.uyku.ozet(), "Ali: 6.5/8 saat uyku")
        self.uyku.ilerleme_guncelle(1.5)
        self.assertEqual(self.uyku.status, "achieved")

    # Yatış saatinden ertesi günün kalkış saatini kontrol ettim.
    def test_uyku_kalkis(self):
        self.assertEqual(self.uyku.planlanan_kalkis(), time(7, 30))
        self.uyku.target_value = 7.5
        self.assertEqual(self.uyku.planlanan_kalkis(), time(7))
        self.uyku.bedtime = time(20)
        self.assertEqual(self.uyku.planlanan_kalkis(), time(3, 30))
        self.uyku.bedtime = time(6)
        self.assertEqual(self.uyku.planlanan_kalkis(), time(13, 30))

    # Geçersiz yatış saati ve uyku hedeflerini kontrol ettim.
    def test_uyku_gecersiz_ozellik(self):
        for deger in ("23:00", 23, None, time(23, tzinfo=timezone.utc)):
            with self.subTest(deger=deger):
                with self.assertRaises(ValueError):
                    self.uyku.bedtime = deger
        for deger in (0, -1, 25, float("nan"), "8"):
            with self.subTest(deger=deger):
                with self.assertRaises(ValueError):
                    self.uyku.target_value = deger
        self.assertEqual(self.uyku.target_value, 8)

    # Günlük uyku üst sınırını kontrol ettim.
    def test_uyku_gunluk_sinir(self):
        self.uyku.target_value = 24
        self.uyku.ilerleme_guncelle(20)
        with self.assertRaises(ValueError):
            self.uyku.ilerleme_guncelle(5)
        self.assertEqual(self.uyku.current_value, 20)
        self.uyku.ilerleme_guncelle(4)
        self.assertEqual(self.uyku.current_value, 24)
        self.assertEqual(self.uyku.status, "achieved")

    # Aktivite ilerlemesini ve oturum planını kontrol ettim.
    def test_aktivite_ilerleme(self):
        self.aktivite.ilerleme_guncelle(25)
        self.assertEqual(self.aktivite.current_value, 25)
        self.assertAlmostEqual(self.aktivite.aktivite_saati(), 25 / 60)
        self.assertEqual(self.aktivite.kalan_miktar(), 35)
        self.assertEqual(self.aktivite.oturum_plani(15), 3)
        self.assertEqual(self.aktivite.oturum_plani(35), 1)
        self.assertEqual(self.aktivite.ozet(), "Ali: 25/60 dakika yürüyüş")
        self.aktivite.ilerleme_guncelle(35)
        self.assertEqual(self.aktivite.oturum_plani(15), 0)

    # Aktivite türünün boş bırakılamadığını kontrol ettim.
    def test_aktivite_turu(self):
        self.aktivite.activity_type = "  bisiklet  "
        self.assertEqual(self.aktivite.activity_type, "bisiklet")
        for deger in ("", " ", None, 10):
            with self.subTest(deger=deger):
                with self.assertRaises(ValueError):
                    self.aktivite.activity_type = deger
        self.assertEqual(self.aktivite.activity_type, "bisiklet")

    # Aktivite hedefi ve oturum süresinin sınırlarını kontrol ettim.
    def test_aktivite_sinirlar(self):
        for deger in (0, -1, 1441, 0.5, True, "60"):
            with self.subTest(deger=deger):
                with self.assertRaises(ValueError):
                    self.aktivite.target_value = deger
        for deger in (0, -2, 2.5, False):
            with self.subTest(deger=deger):
                with self.assertRaises(ValueError):
                    self.aktivite.oturum_plani(deger)
        self.aktivite.target_value = 1440
        self.aktivite.ilerleme_guncelle(1400)
        with self.assertRaises(ValueError):
            self.aktivite.ilerleme_guncelle(41)
        self.aktivite.ilerleme_guncelle(40)
        self.assertEqual(self.aktivite.status, "achieved")


# Repository işlemlerini test ettim.
class TestRepository(unittest.TestCase):
    # Farklı kullanıcılara ait kayıtlar oluşturdum.
    def setUp(self):
        self.bugun = date.today()
        self.depo = GoalRepository()
        self.adim = DailyStepGoal(1, "Ali", 100, self.bugun, 0.7)
        self.uyku = SleepDurationGoal(2, "Ali", 8, self.bugun, time(23))
        self.aktivite = ActiveMinutesGoal(3, "Ayşe", 30, self.bugun - timedelta(days=2), "koşu")
        for hedef in (self.adim, self.uyku, self.aktivite):
            self.depo.ekle(hedef)

    # Ekleme, bulma ve silme işlemlerini test ettim.
    def test_kayit_islemleri(self):
        self.assertEqual(self.depo.sayi(), 3)
        self.assertIs(self.depo.bul(1), self.adim)
        self.assertIs(self.depo.sil(2), self.uyku)
        self.assertEqual(self.depo.sayi(), 2)
        self.assertEqual(self.depo.tumu(), [self.adim, self.aktivite])
        with self.assertRaises(KeyError):
            self.depo.bul(2)
        with self.assertRaises(KeyError):
            self.depo.sil(2)
        self.assertIs(self.depo.ekle(self.uyku), self.uyku)
        self.assertEqual(self.depo.sayi(), 3)

    # Tekrarlanan numara ve hatalı kayıtları reddettim.
    def test_gecersiz_kayit(self):
        tekrar = DailyStepGoal(1, "Veli", 1000, self.bugun, 0.7)
        with self.assertRaises(ValueError):
            self.depo.ekle(tekrar)
        with self.assertRaises(ValueError):
            self.depo.ekle("hedef")
        for deger in (0, -1, True, "1", 1.0):
            with self.subTest(deger=deger):
                with self.assertRaises(ValueError):
                    self.depo.bul(deger)
        self.assertIs(self.depo.bul(1), self.adim)
        self.assertEqual(self.depo.sayi(), 3)

    # Kullanıcı ve durum filtrelerini kontrol ettim.
    def test_filtreler(self):
        self.adim.ilerleme_guncelle(100)
        self.uyku.duraklat()
        self.assertEqual(self.depo.kullaniciya_gore(" Ali "), [self.adim, self.uyku])
        self.assertEqual(self.depo.kullaniciya_gore("Ayşe"), [self.aktivite])
        self.assertEqual(self.depo.kullaniciya_gore("Veli"), [])
        self.assertEqual(self.depo.duruma_gore("achieved"), [self.adim])
        self.assertEqual(self.depo.duruma_gore("paused"), [self.uyku])
        self.assertEqual(self.depo.duruma_gore("active"), [self.aktivite])
        self.assertEqual(self.depo.duruma_gore("missed"), [])
        with self.assertRaises(ValueError):
            self.depo.duruma_gore("unknown")
        with self.assertRaises(ValueError):
            self.depo.kullaniciya_gore(" ")

    # Tarih ve sınıf filtrelerinin sonuçlarını test ettim.
    def test_tarih_tur(self):
        self.assertEqual(self.depo.tarihe_gore(self.bugun, self.bugun), [self.adim, self.uyku])
        once = self.bugun - timedelta(days=2)
        self.assertEqual(self.depo.tarihe_gore(once, once), [self.aktivite])
        self.assertEqual(self.depo.ture_gore(SleepDurationGoal), [self.uyku])
        self.assertEqual(self.depo.ture_gore(GoalBase), self.depo.tumu())
        with self.assertRaises(ValueError):
            self.depo.tarihe_gore(self.bugun, once)
        with self.assertRaises(ValueError):
            self.depo.ture_gore(str)
        with self.assertRaises(ValueError):
            self.depo.ture_gore("adim")

    # Liste kopyasını ve kullanılmayan numara hesabını test ettim.
    def test_liste_numara(self):
        liste = self.depo.tumu()
        liste.pop()
        self.assertEqual(self.depo.sayi(), 3)
        self.assertEqual(self.depo.yeni_numara(), 4)
        self.depo.sil(2)
        self.assertEqual(self.depo.yeni_numara(), 2)
        self.depo.sil(1)
        self.assertEqual(self.depo.yeni_numara(), 1)


# Hedef servisinin iş kurallarını test ettim.
class TestGoalService(unittest.TestCase):
    # Servis üzerinden farklı kullanıcılar için hedefler oluşturdum.
    def setUp(self):
        self.bugun = date.today()
        self.depo = GoalRepository()
        self.servis = GoalService(self.depo)
        self.adim = self.servis.hedef_olustur("adim", 1, "Ali", 1000, self.bugun, 0.7)
        self.uyku = self.servis.hedef_olustur("uyku", 2, "Ali", 8, self.bugun, time(23))
        self.aktivite = self.servis.hedef_olustur("aktivite", 3, "Ali", 60, self.bugun, "koşu")
        self.diger = self.servis.hedef_olustur("adim", 4, "Ayşe", 1000, self.bugun, 0.8)

    # Servisin geçerli depo kullanmasını kontrol ettim.
    def test_depo_kontrol(self):
        with self.assertRaises(ValueError):
            GoalService([])
        self.assertIs(self.servis.hedef_bul(1), self.adim)
        self.assertIsInstance(self.uyku, SleepDurationGoal)
        self.assertIsInstance(self.aktivite, ActiveMinutesGoal)
        self.assertEqual(self.depo.sayi(), 4)

    # Hatalı tür ve tekrarlanan hedef numarasını reddettim.
    def test_olusturma_hatalari(self):
        for tur in ("nabiz", "", None, []):
            with self.subTest(tur=tur):
                with self.assertRaises(ValueError):
                    self.servis.hedef_olustur(tur, 5, "Ali", 100, self.bugun, 0.7)
        with self.assertRaises(ValueError):
            self.servis.hedef_olustur("adim", 1, "Ali", 100, self.bugun, 0.7)
        with self.assertRaises(ValueError):
            self.servis.hedef_olustur("uyku", 5, "Ali", 0, self.bugun, time(22))
        self.assertEqual(self.depo.sayi(), 4)

    # Otomatik numarayla hedef oluşturmayı ve silmeyi test ettim.
    def test_otomatik_numara(self):
        yeni = self.servis.otomatik_hedef_olustur("aktivite", "Ali", 30, self.bugun, "yürüyüş")
        self.assertEqual(yeni.goal_id, 5)
        self.assertIs(self.servis.hedef_sil(2), self.uyku)
        with self.assertRaises(KeyError):
            self.servis.hedef_bul(2)
        ikinci = self.servis.otomatik_hedef_olustur("uyku", "Ali", 8, self.bugun, time(22))
        self.assertEqual(ikinci.goal_id, 2)

    # Servisin farklı sınıfların ilerleme metotlarını çağırmasını test ettim.
    def test_polimorfik_ilerleme(self):
        for numara, miktar in ((1, 500), (2, 6.5), (3, 30)):
            hedef = self.servis.ilerleme_guncelle(numara, miktar)
            self.assertEqual(hedef.current_value, miktar)
        self.assertEqual(self.servis.tamamlanma_yuzdesi(1), 50)
        self.assertEqual(self.servis.tamamlanma_yuzdesi(2), 81.25)
        self.assertEqual(self.servis.tamamlanma_yuzdesi(3), 50)
        self.assertEqual(self.diger.current_value, 0)
        with self.assertRaises(ValueError):
            self.servis.ilerleme_guncelle(1, 2.5)
        with self.assertRaises(KeyError):
            self.servis.ilerleme_guncelle(99, 10)

    # Farklı hedeflerin özetlerinin doğru çağrıldığını test ettim.
    def test_polimorfik_ozet(self):
        ozetler = self.servis.kullanici_ozetleri("Ali")
        self.assertEqual(len(ozetler), 3)
        self.assertIn("Ali: 0/1000 adım", ozetler)
        self.assertIn("Ali: 0/8 saat uyku", ozetler)
        self.assertIn("Ali: 0/60 dakika koşu", ozetler)
        self.assertEqual(self.servis.kullanici_ozetleri("Veli"), [])

    # Servis üzerinden durum geçişlerini test ettim.
    def test_servis_durum(self):
        self.assertIs(self.servis.hedef_duraklat(1), self.adim)
        self.assertEqual(self.adim.status, "paused")
        with self.assertRaises(ValueError):
            self.servis.ilerleme_guncelle(1, 100)
        self.assertIs(self.servis.hedef_surdur(1), self.adim)
        self.servis.ilerleme_guncelle(1, 1000)
        self.assertEqual(self.adim.status, "achieved")
        self.assertIs(self.servis.hedef_kacirildi(2), self.uyku)
        self.assertEqual(self.uyku.status, "missed")
        with self.assertRaises(ValueError):
            self.servis.hedef_surdur(2)
        with self.assertRaises(KeyError):
            self.servis.hedef_duraklat(99)

    # Hedef değeri değişimindeki iş kurallarını test ettim.
    def test_servis_hedef_degeri(self):
        self.servis.ilerleme_guncelle(3, 20)
        self.assertIs(self.servis.hedef_degeri_degistir(3, 40), self.aktivite)
        self.assertEqual(self.servis.tamamlanma_yuzdesi(3), 50)
        with self.assertRaises(ValueError):
            self.servis.hedef_degeri_degistir(3, 0)
        self.servis.hedef_degeri_degistir(3, 20)
        self.assertEqual(self.aktivite.status, "achieved")

    # Kullanıcı, durum ve tür filtrelerini birlikte test ettim.
    def test_servis_filtreler(self):
        self.servis.hedef_duraklat(2)
        self.assertEqual(self.servis.kullanici_hedefleri("Ali"), [self.adim, self.uyku, self.aktivite])
        self.assertEqual(self.servis.kullanici_tur_hedefleri("Ali", "adim"), [self.adim])
        self.assertEqual(self.servis.kullanici_durum_hedefleri("Ali", "paused"), [self.uyku])
        self.assertEqual(self.servis.kullanici_durum_hedefleri("Ayşe", "paused"), [])
        self.assertEqual(self.servis.ture_gore_grupla("Ali"), {"adim": [self.adim], "uyku": [self.uyku], "aktivite": [self.aktivite]})
        self.assertEqual(self.servis.tarih_araligi_hedefleri("Ayşe", self.bugun, self.bugun), [self.diger])
        with self.assertRaises(ValueError):
            self.servis.kullanici_tur_hedefleri("Ali", "nabiz")

    # Yüzdeye göre sıralama ve başarı oranını kontrol ettim.
    def test_servis_istatistik(self):
        self.servis.ilerleme_guncelle(1, 1000)
        self.servis.ilerleme_guncelle(2, 6)
        self.servis.hedef_duraklat(3)
        self.assertEqual(self.servis.ilerlemeye_gore_sirala("Ali"), [self.adim, self.uyku, self.aktivite])
        self.assertEqual(self.servis.durum_sayilari("Ali"), {"active": 1, "achieved": 1, "missed": 0, "paused": 1})
        self.assertAlmostEqual(self.servis.basari_orani("Ali"), 100 / 3)
        self.assertEqual(self.servis.basari_orani("Veli"), 0)
        self.assertEqual(self.servis.ilerlemeye_gore_sirala("Veli"), [])

    # Dış ölçümün doğrulama ve tür kurallarını kontrol ettim.
    def test_olcum_uyumu(self):
        for dogrulandi in (False, None, 1, "validated"):
            with self.subTest(dogrulandi=dogrulandi):
                with self.assertRaises(ValueError):
                    self.servis.olcumden_ilerleme(1, "adim", 100, self.bugun, dogrulandi)
        with self.assertRaises(ValueError):
            self.servis.olcumden_ilerleme(1, "uyku", 5, self.bugun, True)
        self.assertEqual(self.adim.current_value, 0)
        self.assertIs(self.servis.olcumden_ilerleme(1, "adim", 100, self.bugun, True), self.adim)
        self.assertEqual(self.adim.current_value, 100)
        self.assertEqual(self.adim.ilerleme_kayitlari, [(self.bugun, 100)])


# Haftalık rapor hesaplarını test ettim.
class TestWeeklyGoalReport(unittest.TestCase):
    # Bir hafta öncesinden başlayan örnek kayıtları hazırladım.
    def setUp(self):
        self.bugun = date.today()
        self.baslangic = self.bugun - timedelta(days=6)
        self.eski = self.baslangic - timedelta(days=2)
        self.servis = GoalService(GoalRepository())
        self.adim = self.servis.hedef_olustur("adim", 1, "Ali", 10000, self.eski, 0.7)
        self.uyku = self.servis.hedef_olustur("uyku", 2, "Ali", 8, self.baslangic, time(23))
        self.aktivite = self.servis.hedef_olustur("aktivite", 3, "Ali", 60, self.bugun, "koşu")
        self.servis.hedef_olustur("adim", 4, "Ayşe", 100, self.bugun, 0.8)
        self.servis.ilerleme_guncelle(1, 1000, self.eski)
        self.servis.ilerleme_guncelle(1, 2000, self.baslangic)
        self.servis.ilerleme_guncelle(1, 3000, self.bugun)
        self.servis.ilerleme_guncelle(2, 7.5, self.bugun)
        self.servis.ilerleme_guncelle(3, 60, self.bugun)
        self.servis.ilerleme_guncelle(4, 100, self.bugun)
        self.rapor = self.servis.haftalik_rapor("Ali", self.bugun)

    # Tarih aralığının tam yedi gün olmasını kontrol ettim.
    def test_rapor_tarihi(self):
        self.assertEqual(self.rapor.owner_name, "Ali")
        self.assertEqual(self.rapor.baslangic, self.baslangic)
        self.assertEqual(self.rapor.bitis, self.bugun)
        self.assertEqual((self.rapor.bitis - self.rapor.baslangic).days + 1, 7)
        self.assertEqual(self.servis.haftalik_rapor("Ali").bitis, self.bugun)
        with self.assertRaises(ValueError):
            self.servis.haftalik_rapor("Ali", self.bugun + timedelta(days=1))

    # Haftalık ve genel ilerlemenin karıştırılmadığını test ettim.
    def test_rapor_satirlari(self):
        satirlar = self.rapor.hedef_satirlari()
        self.assertEqual(len(satirlar), 3)
        self.assertEqual(satirlar[0]["goal_id"], 1)
        self.assertEqual(satirlar[0]["haftalik_ilerleme"], 5000)
        self.assertEqual(satirlar[0]["toplam_ilerleme"], 6000)
        self.assertEqual(satirlar[0]["yuzde"], 60)
        self.assertEqual(satirlar[1]["birim"], "saat")
        self.assertEqual(satirlar[2]["guncel_durum"], "achieved")
        self.assertEqual(self.rapor.tamamlanan_hedef_sayisi(), 1)

    # Birimlerin ayrı toplanmasını ve günlük ortalamaları test ettim.
    def test_rapor_toplam(self):
        self.assertEqual(self.rapor.birim_toplamlari(), {"adim": 5000, "saat": 7.5, "dakika": 60})
        ortalamalar = self.rapor.gunluk_ortalamalar()
        self.assertAlmostEqual(ortalamalar["adim"], 5000 / 7)
        self.assertAlmostEqual(ortalamalar["saat"], 7.5 / 7)
        self.assertAlmostEqual(ortalamalar["dakika"], 60 / 7)

    # Günlük detay ve ilerleme yapılan gün sayısını test ettim.
    def test_gunluk_detay(self):
        detay = self.rapor.gunluk_detay(self.bugun)
        self.assertEqual(len(detay), 3)
        self.assertEqual(detay[0]["miktar"], 3000)
        self.assertEqual(detay[1]["miktar"], 7.5)
        self.assertEqual(detay[2]["miktar"], 60)
        self.assertEqual(len(self.rapor.gunluk_detay(self.baslangic)), 2)
        self.assertEqual(self.rapor.ilerleme_gun_sayisi(1), 2)
        self.assertEqual(self.rapor.ilerleme_gun_sayisi(2), 1)
        with self.assertRaises(KeyError):
            self.rapor.ilerleme_gun_sayisi(4)
        with self.assertRaises(ValueError):
            self.rapor.gunluk_detay(self.eski)

    # Geçmiş raporun gelecekteki kayıtları dahil etmediğini test ettim.
    def test_gecmis_rapor(self):
        dun = self.bugun - timedelta(days=1)
        rapor = self.servis.haftalik_rapor("Ali", dun)
        satirlar = rapor.hedef_satirlari()
        self.assertEqual(len(satirlar), 2)
        self.assertEqual(satirlar[0]["toplam_ilerleme"], 3000)
        self.assertEqual(satirlar[1]["haftalik_ilerleme"], 0)
        self.assertEqual(rapor.tamamlanan_hedef_sayisi(), 0)

    # Raporun kopyaları dışarıdan değiştirilemediğini test ettim.
    def test_rapor_kopyalari(self):
        satirlar = self.rapor.hedef_satirlari()
        satirlar[0]["haftalik_ilerleme"] = 0
        detay = self.rapor.gunluk_detay(self.bugun)
        detay[0]["miktar"] = 0
        self.assertEqual(self.rapor.hedef_satirlari()[0]["haftalik_ilerleme"], 5000)
        self.assertEqual(self.rapor.gunluk_detay(self.bugun)[0]["miktar"], 3000)
        self.servis.ilerleme_guncelle(1, 100)
        self.assertEqual(self.rapor.hedef_satirlari()[0]["haftalik_ilerleme"], 5000)
        self.assertEqual(self.servis.haftalik_rapor("Ali").hedef_satirlari()[0]["haftalik_ilerleme"], 5100)

    # Boş rapor ve hatalı rapor girdilerini kontrol ettim.
    def test_bos_rapor(self):
        rapor = self.servis.haftalik_rapor("Veli")
        self.assertEqual(rapor.hedef_satirlari(), [])
        self.assertEqual(rapor.birim_toplamlari(), {"adim": 0, "saat": 0, "dakika": 0})
        self.assertEqual(rapor.gunluk_detay(self.bugun), [])
        self.assertEqual(rapor.tamamlanan_hedef_sayisi(), 0)
        with self.assertRaises(ValueError):
            WeeklyGoalReport("Ali", self.bugun, ["hedef"])
        with self.assertRaises(ValueError):
            WeeklyGoalReport("Ayşe", self.bugun, [self.adim])
        with self.assertRaises(ValueError):
            WeeklyGoalReport("", self.bugun, [])
        with self.assertRaises(ValueError):
            WeeklyGoalReport("Ali", self.bugun, None)

    # Metin raporundaki temel verileri kontrol ettim.
    def test_rapor_metin(self):
        metin = self.rapor.metin()
        self.assertIn("Ali", metin)
        self.assertIn(str(self.baslangic), metin)
        self.assertIn("Haftalık toplam: 5000 adim", metin)
        self.assertIn("Haftalık toplam: 7.5 saat", metin)
        self.assertIn("Tamamlanan hedef sayısı: 1", metin)
        self.assertNotIn("Ayşe", metin)


# Modül demosunun çıktısını test ettim.
class TestDemo(unittest.TestCase):
    # Demo sırasında beklenen çıktıların geldiğini kontrol ettim.
    def test_demo(self):
        cikti = StringIO()
        with redirect_stdout(cikti):
            main()
        metin = cikti.getvalue()
        self.assertIn("Ahmet: 6000/10000 adım", metin)
        self.assertIn("Tamamlanma yüzdesi: 60.0", metin)
        self.assertIn("Kalan adım: 4000", metin)
        self.assertIn("Yürünen mesafe: 4500.0 metre", metin)
        self.assertIn("Çok biçimlilik 1", metin)
        self.assertIn("Çok biçimlilik 2", metin)
        self.assertIn("Duraklatılan hedef: paused", metin)
        self.assertIn("Sürdürülen hedef: achieved", metin)
        self.assertIn("Haftalık rapor", metin)
        self.assertIn("Tamamlanan hedef sayısı: 2", metin)


if __name__ == "__main__":
    unittest.main()
