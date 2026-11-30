
from app.modules.module_3.base import GoalBase
from math import isfinite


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
        if type(deger) not in (int, float):
            raise ValueError("Adım uzunluğu sayı olmalıdır.")
        if deger <= 0 or not isfinite(deger):
            raise ValueError("Adım uzunluğu pozitif ve sonlu olmalıdır.")
        self._step_length = deger

    # Atılan adımları mevcut adım sayısına ekledim.
    def ilerleme_guncelle(self, deger):
        if type(deger) != int:
            raise ValueError("Adım sayısı tam sayı olmalıdır.")

        if deger < 0:
            raise ValueError("Adım sayısı negatif olamaz.")

        if self.status != "active":
            raise ValueError("Hedef aktif değil.")

        self._current_value += deger

        if self.current_value >= self.target_value:
            self._status = "achieved"

    # Yürünen tahmini mesafeyi metre olarak hesapladım.
    def yurume_mesafesi(self):
        return self.current_value * self.step_length

    # Adım hedefinin özetini oluşturdum.
    def ozet(self):
        return f"{self.owner_name}: {self.current_value}/{self.target_value} adım"
