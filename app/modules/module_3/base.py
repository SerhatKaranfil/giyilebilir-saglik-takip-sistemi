
from abc import ABC, abstractmethod
from datetime import date
from math import isfinite


# Hedeflerin ortak özelliklerini burada topladım.
class GoalBase(ABC):

    # Hedefin başlangıç değerlerini oluşturdum.
    def __init__(self, goal_id, owner_name, target_value, start_date):
        self.goal_id = goal_id
        self.owner_name = owner_name
        self.target_value = target_value
        self._current_value = 0
        self.start_date = start_date
        self._status = "active"

    # Hedef numarasını aldım.
    @property
    def goal_id(self):
        return self._goal_id

    # Hedef numarasının pozitif tam sayı olmasını sağladım.
    @goal_id.setter
    def goal_id(self, deger):
        if type(deger) != int or deger <= 0:
            raise ValueError("Hedef numarası pozitif tam sayı olmalıdır.")
        self._goal_id = deger

    # Kullanıcının adını aldım.
    @property
    def owner_name(self):
        return self._owner_name

    # Kullanıcı adının boş olmasını engelledim.
    @owner_name.setter
    def owner_name(self, deger):
        if not isinstance(deger, str) or not deger.strip():
            raise ValueError("Kullanıcı adı boş olamaz.")
        self._owner_name = deger.strip()

    # Hedef değerini aldım.
    @property
    def target_value(self):
        return self._target_value

    # Hedef değerinin geçerli olup olmadığını kontrol ettim.
    @target_value.setter
    def target_value(self, deger):
        if type(deger) not in (int, float):
            raise ValueError("Hedef değeri sayı olmalıdır.")
        if deger <= 0 or not isfinite(deger):
            raise ValueError("Hedef değeri pozitif ve sonlu olmalıdır.")
        self._target_value = deger

    # Şu anki ilerleme miktarını aldım.
    @property
    def current_value(self):
        return self._current_value

    # Hedefin başlangıç tarihini aldım.
    @property
    def start_date(self):
        return self._start_date

    # Girilen tarihin geçerli olup olmadığını kontrol ettim.
    @start_date.setter
    def start_date(self, deger):
        if type(deger) != date:
            raise ValueError("Geçerli bir tarih girilmelidir.")
        self._start_date = deger

    # Hedefin şu anki durumunu aldım.
    @property
    def status(self):
        return self._status

    # Hedefin yüzde kaçının tamamlandığını hesapladım.
    def tamamlanma_yuzdesi(self):
        return self.current_value / self.target_value * 100

    # Hedefin tamamlanması için kalan miktarı hesapladım.
    def kalan_miktar(self):
        kalan = self.target_value - self.current_value
        if kalan < 0:
            return 0
        return kalan

    # İlerlemeyi güncellemek için soyut metot oluşturdum.
    @abstractmethod
    def ilerleme_guncelle(self, deger):
        pass

    # Hedefin özetini almak için soyut metot oluşturdum.
    @abstractmethod
    def ozet(self):
        pass
