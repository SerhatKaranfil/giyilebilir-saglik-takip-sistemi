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
