from datetime import date
from app.modules.module_3.base import GoalBase


# Hedef kayıtlarını sözlükte yönettim.
class GoalRepository:
    # Boş kayıt deposu oluşturdum.
    def __init__(self):
        self._hedefler = {}

    # Hedefi benzersiz numarasıyla kaydettim.
    def ekle(self, hedef):
        if not isinstance(hedef, GoalBase):
            raise ValueError("Sadece GoalBase türünde hedef eklenebilir.")
        if hedef.goal_id in self._hedefler:
            raise ValueError("Bu hedef numarası zaten kayıtlı.")
        self._hedefler[hedef.goal_id] = hedef
        return hedef

    # Numarası verilen hedefi buldum.
    def bul(self, goal_id):
        if type(goal_id) != int or goal_id <= 0:
            raise ValueError("Hedef numarası pozitif tam sayı olmalıdır.")
        if goal_id not in self._hedefler:
            raise KeyError(f"Hedef bulunamadı: {goal_id}")
        return self._hedefler[goal_id]

    # Hedefi depodan sildim.
    def sil(self, goal_id):
        hedef = self.bul(goal_id)
        del self._hedefler[goal_id]
        return hedef

    # Bütün hedefleri listeledim.
    def tumu(self):
        return list(self._hedefler.values())

    # Kullanıcı adına göre hedefleri filtreledim.
    def kullaniciya_gore(self, owner_name):
        if not isinstance(owner_name, str) or not owner_name.strip():
            raise ValueError("Kullanıcı adı boş olamaz.")
        return [hedef for hedef in self.tumu() if hedef.owner_name == owner_name.strip()]

    # Duruma göre hedefleri filtreledim.
    def duruma_gore(self, status):
        if status not in ("active", "achieved", "missed", "paused"):
            raise ValueError("Geçersiz hedef durumu.")
        return [hedef for hedef in self.tumu() if hedef.status == status]

    # Başlangıç tarihi aralığına göre hedefleri filtreledim.
    def tarihe_gore(self, baslangic, bitis):
        if type(baslangic) != date or type(bitis) != date or baslangic > bitis:
            raise ValueError("Geçersiz tarih aralığı.")
        return [hedef for hedef in self.tumu() if baslangic <= hedef.start_date <= bitis]

    # Hedef türüne göre kayıtları filtreledim.
    def ture_gore(self, hedef_turu):
        if not isinstance(hedef_turu, type) or not issubclass(hedef_turu, GoalBase):
            raise ValueError("Geçersiz hedef sınıfı.")
        return [hedef for hedef in self.tumu() if isinstance(hedef, hedef_turu)]

    # Kayıtlı hedef sayısını döndürdüm.
    def sayi(self):
        return len(self._hedefler)

    # Kullanılmayan ilk pozitif hedef numarasını buldum.
    def yeni_numara(self):
        numara = 1
        while numara in self._hedefler:
            numara += 1
        return numara
