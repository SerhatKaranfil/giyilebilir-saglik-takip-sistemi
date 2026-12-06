from datetime import date, time
from app.modules.module_3.base import GoalBase


# Günlük adım hedefi için alt sınıf oluşturdum.
class DailyStepGoal(GoalBase):
    # Ortak özelliklere adım uzunluğunu ekledim.
    def __init__(self, goal_id, owner_name, target_value, start_date, step_length):
        super().__init__(goal_id, owner_name, target_value, start_date)
        self.step_length = step_length

    # Adım uzunluğunu aldım.
    @property
    def step_length(self):
        return self._step_length

    # Adım uzunluğunun geçerli olup olmadığını kontrol ettim.
    @step_length.setter
    def step_length(self, deger):
        self.pozitif_sayi_kontrol(deger)
        self._step_length = deger

    # Adım hedefinin tam sayı olmasını sağladım.
    @GoalBase.target_value.setter
    def target_value(self, deger):
        if type(deger) != int:
            raise ValueError("Adım hedefi tam sayı olmalıdır.")
        GoalBase.target_value.fset(self, deger)

    # Atılan adımları mevcut adım sayısına ekledim.
    def ilerleme_guncelle(self, deger, tarih=None):
        if type(deger) != int:
            raise ValueError("Adım sayısı tam sayı olmalıdır.")
        self._ilerleme_ekle(deger, tarih)

    # Yürünen tahmini mesafeyi metre olarak hesapladım.
    def yurume_mesafesi(self):
        return self.current_value * self.step_length

    # Hedefe ulaşmak için kalan tahmini mesafeyi hesapladım.
    def kalan_mesafe(self):
        return self.kalan_miktar() * self.step_length

    # Adım hedefinin özetini oluşturdum.
    def ozet(self):
        return f"{self.owner_name}: {self.current_value}/{self.target_value} adım"


# Uyku süresi hedefi için alt sınıf oluşturdum.
class SleepDurationGoal(GoalBase):
    # Ortak özelliklere yatış saatini ekledim.
    def __init__(self, goal_id, owner_name, target_value, start_date, bedtime):
        super().__init__(goal_id, owner_name, target_value, start_date)
        self.bedtime = bedtime

    # Yatış saatini aldım.
    @property
    def bedtime(self):
        return self._bedtime

    # Yatış saatinin geçerli bir saat olmasını sağladım.
    @bedtime.setter
    def bedtime(self, deger):
        if not isinstance(deger, time) or deger.tzinfo is not None:
            raise ValueError("Yatış saati datetime.time türünde olmalıdır.")
        self._bedtime = deger

    # Günlük uyku hedefinin 24 saati aşmasını engelledim.
    @GoalBase.target_value.setter
    def target_value(self, deger):
        self.pozitif_sayi_kontrol(deger)
        if deger > 24:
            raise ValueError("Uyku hedefi 24 saati aşamaz.")
        GoalBase.target_value.fset(self, deger)

    # Uyku süresini saat olarak güncelledim.
    def ilerleme_guncelle(self, deger, tarih=None):
        self.ilerleme_kontrol(deger)
        if tarih is None:
            tarih = date.today()
        if self.tarih_araligi_ilerleme(tarih, tarih) + deger > 24:
            raise ValueError("Bir günlük uyku süresi 24 saati aşamaz.")
        self._ilerleme_ekle(deger, tarih)

    # Uyku süresini dakikaya çevirdim.
    def uyku_dakikasi(self):
        return self.current_value * 60

    # Yatış ve hedef süresinden planlanan kalkış saatini hesapladım.
    def planlanan_kalkis(self):
        dakika = self.bedtime.hour * 60 + self.bedtime.minute
        dakika = (dakika + round(self.target_value * 60)) % 1440
        return time(dakika // 60, dakika % 60)

    # Uyku hedefinin özetini oluşturdum.
    def ozet(self):
        return f"{self.owner_name}: {self.current_value}/{self.target_value} saat uyku"


# Aktivite süresi hedefi için alt sınıf oluşturdum.
class ActiveMinutesGoal(GoalBase):
    # Ortak özelliklere aktivite türünü ekledim.
    def __init__(self, goal_id, owner_name, target_value, start_date, activity_type):
        super().__init__(goal_id, owner_name, target_value, start_date)
        self.activity_type = activity_type

    # Aktivite türünü aldım.
    @property
    def activity_type(self):
        return self._activity_type

    # Aktivite türünün boş olmasını engelledim.
    @activity_type.setter
    def activity_type(self, deger):
        if not isinstance(deger, str) or not deger.strip():
            raise ValueError("Aktivite türü boş olamaz.")
        self._activity_type = deger.strip()

    # Dakika hedefinin pozitif tam sayı olmasını sağladım.
    @GoalBase.target_value.setter
    def target_value(self, deger):
        if type(deger) != int or deger > 1440:
            raise ValueError("Aktivite hedefi 1-1440 dakika arasında tam sayı olmalıdır.")
        GoalBase.target_value.fset(self, deger)

    # Aktivite dakikalarını güncelledim.
    def ilerleme_guncelle(self, deger, tarih=None):
        if type(deger) != int:
            raise ValueError("Aktivite dakikası tam sayı olmalıdır.")
        if tarih is None:
            tarih = date.today()
        if self.tarih_araligi_ilerleme(tarih, tarih) + deger > 1440:
            raise ValueError("Bir günlük aktivite 1440 dakikayı aşamaz.")
        self._ilerleme_ekle(deger, tarih)

    # Aktivite süresini saate çevirdim.
    def aktivite_saati(self):
        return self.current_value / 60

    # Kalan süreyi verilen oturumlara böldüm.
    def oturum_plani(self, oturum_suresi):
        if type(oturum_suresi) != int or oturum_suresi <= 0:
            raise ValueError("Oturum süresi pozitif tam sayı olmalıdır.")
        tam, kalan = divmod(self.kalan_miktar(), oturum_suresi)
        return tam + int(kalan > 0)

    # Aktivite hedefinin özetini oluşturdum.
    def ozet(self):
        return f"{self.owner_name}: {self.current_value}/{self.target_value} dakika {self.activity_type}"


# Hedef yönetiminin iş kurallarını bir araya getirdim.
class GoalService:
    # Servisin kullanacağı depoyu dışarıdan aldım.
    def __init__(self, repository):
        from app.modules.module_3.repository import GoalRepository
        if not isinstance(repository, GoalRepository):
            raise ValueError("Geçerli bir hedef deposu gereklidir.")
        self._repository = repository

    # Hedef türlerini isimleriyle eşleştirdim.
    @staticmethod
    def hedef_sinifi(tur):
        siniflar = {"adim": DailyStepGoal, "uyku": SleepDurationGoal, "aktivite": ActiveMinutesGoal}
        if not isinstance(tur, str) or tur not in siniflar:
            raise ValueError("Geçersiz hedef türü.")
        return siniflar[tur]

    # Yeni hedef oluşturup depoya ekledim.
    def hedef_olustur(self, tur, goal_id, owner_name, target_value, start_date, ek_ozellik):
        sinif = self.hedef_sinifi(tur)
        hedef = sinif(goal_id, owner_name, target_value, start_date, ek_ozellik)
        return self._repository.ekle(hedef)

    # Yeni numara seçerek hedef oluşturdum.
    def otomatik_hedef_olustur(self, tur, owner_name, target_value, start_date, ek_ozellik):
        numara = self._repository.yeni_numara()
        return self.hedef_olustur(tur, numara, owner_name, target_value, start_date, ek_ozellik)

    # Hedefi numarasına göre buldum.
    def hedef_bul(self, goal_id):
        return self._repository.bul(goal_id)

    # Hedefi kayıt deposundan sildim.
    def hedef_sil(self, goal_id):
        return self._repository.sil(goal_id)

    # Hedef türünü bilmeden uygun ilerleme metodunu çağırdım.
    def ilerleme_guncelle(self, goal_id, deger, tarih=None):
        hedef = self.hedef_bul(goal_id)
        hedef.ilerleme_guncelle(deger, tarih)
        return hedef

    # Hedefi duraklattım.
    def hedef_duraklat(self, goal_id):
        hedef = self.hedef_bul(goal_id)
        hedef.duraklat()
        return hedef

    # Duraklatılan hedefi sürdürdüm.
    def hedef_surdur(self, goal_id):
        hedef = self.hedef_bul(goal_id)
        hedef.surdur()
        return hedef

    # Hedefi kaçırılmış olarak işaretledim.
    def hedef_kacirildi(self, goal_id):
        hedef = self.hedef_bul(goal_id)
        hedef.kacirildi()
        return hedef

    # Aktif hedefin hedef değerini değiştirdim.
    def hedef_degeri_degistir(self, goal_id, deger):
        hedef = self.hedef_bul(goal_id)
        hedef.target_value = deger
        return hedef

    # Hedefin tamamlanma yüzdesini döndürdüm.
    def tamamlanma_yuzdesi(self, goal_id):
        return self.hedef_bul(goal_id).tamamlanma_yuzdesi()

    # Kullanıcının bütün hedeflerini getirdim.
    def kullanici_hedefleri(self, owner_name):
        return self._repository.kullaniciya_gore(owner_name)

    # Kullanıcının belirli durumdaki hedeflerini listeledim.
    def kullanici_durum_hedefleri(self, owner_name, status):
        hedefler = self.kullanici_hedefleri(owner_name)
        durumdakiler = self._repository.duruma_gore(status)
        return [hedef for hedef in hedefler if hedef in durumdakiler]

    # Kullanıcının belirli türdeki hedeflerini listeledim.
    def kullanici_tur_hedefleri(self, owner_name, tur):
        sinif = self.hedef_sinifi(tur)
        return [hedef for hedef in self.kullanici_hedefleri(owner_name) if isinstance(hedef, sinif)]

    # Her hedefin kendi özet metodunu çağırdım.
    def kullanici_ozetleri(self, owner_name):
        return [hedef.ozet() for hedef in self.kullanici_hedefleri(owner_name)]

    # Kullanıcının hedeflerini tamamlanma yüzdesine göre sıraladım.
    def ilerlemeye_gore_sirala(self, owner_name):
        hedefler = self.kullanici_hedefleri(owner_name)
        return sorted(hedefler, key=lambda hedef: hedef.tamamlanma_yuzdesi(), reverse=True)

    # Kullanıcının hedef sayılarını durumlara göre hesapladım.
    def durum_sayilari(self, owner_name):
        sayilar = {"active": 0, "achieved": 0, "missed": 0, "paused": 0}
        for hedef in self.kullanici_hedefleri(owner_name):
            sayilar[hedef.status] += 1
        return sayilar

    # Başarı oranını tamamlanan hedef sayısından hesapladım.
    def basari_orani(self, owner_name):
        sayilar = self.durum_sayilari(owner_name)
        toplam = sum(sayilar.values())
        if toplam == 0:
            return 0.0
        return sayilar["achieved"] / toplam * 100

    # Kullanıcının hedeflerini türlerine göre grupladım.
    def ture_gore_grupla(self, owner_name):
        gruplar = {"adim": [], "uyku": [], "aktivite": []}
        for tur in gruplar:
            gruplar[tur] = self.kullanici_tur_hedefleri(owner_name, tur)
        return gruplar

    # Başlangıç tarihi aralığındaki kullanıcı hedeflerini getirdim.
    def tarih_araligi_hedefleri(self, owner_name, baslangic, bitis):
        hedefler = self._repository.tarihe_gore(baslangic, bitis)
        kullanici_hedefleri = self.kullanici_hedefleri(owner_name)
        return [hedef for hedef in hedefler if hedef in kullanici_hedefleri]

    # Ölçüm ve hedef türü uyumluysa ilgili hedefe ilerleme ekledim.
    def olcumden_ilerleme(self, goal_id, tur, deger, tarih, dogrulandi):
        if dogrulandi is not True:
            raise ValueError("Ölçüm doğrulanmış olmalıdır.")
        hedef = self.hedef_bul(goal_id)
        if not isinstance(hedef, self.hedef_sinifi(tur)):
            raise ValueError("Ölçüm türü hedefle uyuşmuyor.")
        return self.ilerleme_guncelle(goal_id, deger, tarih)

    # Verilen bitiş gününü içeren yedi günlük raporu hazırladım.
    def haftalik_rapor(self, owner_name, bitis=None):
        from app.modules.module_3.reporting import WeeklyGoalReport
        if bitis is None:
            bitis = date.today()
        rapor = WeeklyGoalReport(owner_name, bitis, self.kullanici_hedefleri(owner_name))
        return rapor
