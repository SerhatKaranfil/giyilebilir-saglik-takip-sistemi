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
