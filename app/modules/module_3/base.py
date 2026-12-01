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
        self._kayitlar = []

    # Hedef numarasını aldım.
    @property
    def goal_id(self):
        return self._goal_id

    # Hedef numarasının pozitif tam sayı olmasını sağladım.
    @goal_id.setter
    def goal_id(self, deger):
        if type(deger) != int or deger <= 0:
            raise ValueError("Hedef numarası pozitif tam sayı olmalıdır.")
        if hasattr(self, "_goal_id") and self._goal_id != deger:
            raise ValueError("Hedef numarası değiştirilemez.")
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
        self.pozitif_sayi_kontrol(deger)
        if hasattr(self, "_status") and self.status != "active":
            raise ValueError("Sadece aktif hedefin değeri değiştirilebilir.")
        self._target_value = deger
        if hasattr(self, "_current_value") and self.current_value >= deger:
            self._status = "achieved"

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
        if hasattr(self, "_start_date") and self._start_date != deger:
            raise ValueError("Başlangıç tarihi değiştirilemez.")
        self._start_date = deger

    # Hedefin şu anki durumunu aldım.
    @property
    def status(self):
        return self._status

    # İlerleme kayıtlarının kopyasını döndürdüm.
    @property
    def ilerleme_kayitlari(self):
        return self._kayitlar.copy()

    # Pozitif sayı kontrolünü ortak hale getirdim.
    @staticmethod
    def pozitif_sayi_kontrol(deger):
        if type(deger) not in (int, float):
            raise ValueError("Değer sayı olmalıdır.")
        if deger <= 0 or not isfinite(deger):
            raise ValueError("Değer pozitif ve sonlu olmalıdır.")

    # İlerleme değerinin negatif veya geçersiz olmasını engelledim.
    @staticmethod
    def ilerleme_kontrol(deger):
        if type(deger) not in (int, float):
            raise ValueError("İlerleme sayı olmalıdır.")
        if deger < 0 or not isfinite(deger):
            raise ValueError("İlerleme negatif veya sonsuz olamaz.")

    # Bugün başlayan hedef oluşturmayı kolaylaştırdım.
    @classmethod
    def bugun_baslat(cls, goal_id, owner_name, target_value, ek_ozellik):
        return cls(goal_id, owner_name, target_value, date.today(), ek_ozellik)

    # Sözlükteki bilgilerden hedef oluşturdum.
    @classmethod
    def sozlukten_olustur(cls, bilgiler):
        if not isinstance(bilgiler, dict):
            raise ValueError("Bilgiler sözlük olmalıdır.")
        return cls(**bilgiler)

    # Hedefin yüzde kaçının tamamlandığını hesapladım.
    def tamamlanma_yuzdesi(self):
        return self.current_value / self.target_value * 100

    # Hedefin tamamlanması için kalan miktarı hesapladım.
    def kalan_miktar(self):
        kalan = self.target_value - self.current_value
        if kalan < 0:
            return 0
        return kalan

    # Aktif hedefin ilerlemesini ve tarihli kaydını güncelledim.
    def _ilerleme_ekle(self, deger, tarih=None):
        self.ilerleme_kontrol(deger)
        if self.status != "active":
            raise ValueError("Hedef aktif değil.")
        if tarih is None:
            tarih = date.today()
        if type(tarih) != date or not self.start_date <= tarih <= date.today():
            raise ValueError("İlerleme tarihi hedefin başlangıcı ile bugün arasında olmalıdır.")
        yeni_deger = self.current_value + deger
        if not isfinite(yeni_deger):
            raise ValueError("Toplam ilerleme sonlu olmalıdır.")
        self._current_value = yeni_deger
        self._kayitlar.append((tarih, deger))
        if self.current_value >= self.target_value:
            self._status = "achieved"

    # Aktif hedefi duraklattım.
    def duraklat(self):
        if self.status != "active":
            raise ValueError("Sadece aktif hedef duraklatılabilir.")
        self._status = "paused"

    # Duraklatılmış hedefi sürdürdüm.
    def surdur(self):
        if self.status != "paused":
            raise ValueError("Sadece duraklatılmış hedef sürdürülebilir.")
        self._status = "active"

    # Tamamlanmamış hedefi kaçırılmış olarak işaretledim.
    def kacirildi(self):
        if self.status not in ("active", "paused"):
            raise ValueError("Bu hedef kaçırılmış olarak işaretlenemez.")
        self._status = "missed"

    # Belirli tarih aralığındaki ilerleme miktarını hesapladım.
    def tarih_araligi_ilerleme(self, baslangic, bitis):
        if type(baslangic) != date or type(bitis) != date or baslangic > bitis:
            raise ValueError("Tarih aralığı geçersiz.")
        toplam = 0
        for tarih, miktar in self._kayitlar:
            if baslangic <= tarih <= bitis:
                toplam += miktar
        return toplam

    # İlerlemeyi güncellemek için soyut metot oluşturdum.
    @abstractmethod
    def ilerleme_guncelle(self, deger, tarih=None):
        pass

    # Hedefin özetini almak için soyut metot oluşturdum.
    @abstractmethod
    def ozet(self):
        pass
