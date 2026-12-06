from datetime import date, timedelta
from app.modules.module_3.base import GoalBase
from app.modules.module_3.implementations import DailyStepGoal, SleepDurationGoal, ActiveMinutesGoal


# Yedi günlük ilerleme kayıtlarını bir raporda topladım.
class WeeklyGoalReport:
    # Raporun tarihini ve kullanıcı hedeflerini doğruladım.
    def __init__(self, owner_name, bitis, hedefler):
        if not isinstance(owner_name, str) or not owner_name.strip():
            raise ValueError("Kullanıcı adı boş olamaz.")
        if type(bitis) != date or bitis > date.today() or bitis.toordinal() < 7:
            raise ValueError("Geçersiz rapor tarihi.")
        if not isinstance(hedefler, list):
            raise ValueError("Hedefler liste olmalıdır.")
        self._owner_name = owner_name.strip()
        self._bitis = bitis
        self._baslangic = bitis - timedelta(days=6)
        self._satirlar = []
        self._gunler = []
        for hedef in hedefler:
            if not isinstance(hedef, GoalBase) or hedef.owner_name != self._owner_name:
                raise ValueError("Hedef rapor kullanıcısına ait olmalıdır.")
            if hedef.start_date <= bitis:
                self._satirlar.append(self._hedef_satiri(hedef))
                self._gunler.extend(self._gunluk_kayitlar(hedef))

    # Raporun kullanıcı adını döndürdüm.
    @property
    def owner_name(self):
        return self._owner_name

    # Raporun başlangıç tarihini döndürdüm.
    @property
    def baslangic(self):
        return self._baslangic

    # Raporun bitiş tarihini döndürdüm.
    @property
    def bitis(self):
        return self._bitis

    # Hedefe uygun ölçüm birimini belirledim.
    @staticmethod
    def birim(hedef):
        if isinstance(hedef, DailyStepGoal):
            return "adim"
        if isinstance(hedef, SleepDurationGoal):
            return "saat"
        if isinstance(hedef, ActiveMinutesGoal):
            return "dakika"
        return type(hedef).__name__

    # Bir hedefin haftalık ve toplam ilerlemesini ayrı ayrı kaydettim.
    def _hedef_satiri(self, hedef):
        haftalik = hedef.tarih_araligi_ilerleme(self.baslangic, self.bitis)
        bitise_kadar = hedef.tarih_araligi_ilerleme(hedef.start_date, self.bitis)
        return {"goal_id": hedef.goal_id, "birim": self.birim(hedef), "hedef": hedef.target_value, "haftalik_ilerleme": haftalik, "toplam_ilerleme": bitise_kadar, "yuzde": bitise_kadar / hedef.target_value * 100, "guncel_durum": hedef.status}

    # Hedefin her gün için ilerleme miktarını hesapladım.
    def _gunluk_kayitlar(self, hedef):
        kayitlar = []
        for gun in range(7):
            tarih = self.baslangic + timedelta(days=gun)
            if tarih >= hedef.start_date:
                miktar = hedef.tarih_araligi_ilerleme(tarih, tarih)
                kayitlar.append({"goal_id": hedef.goal_id, "tarih": tarih, "birim": self.birim(hedef), "miktar": miktar})
        return kayitlar

    # Rapor satırlarının kopyalarını döndürdüm.
    def hedef_satirlari(self):
        return [satir.copy() for satir in self._satirlar]

    # Bir günün kayıtlarını hedef bazında listeledim.
    def gunluk_detay(self, tarih):
        if type(tarih) != date or not self.baslangic <= tarih <= self.bitis:
            raise ValueError("Tarih rapor aralığında olmalıdır.")
        return [kayit.copy() for kayit in self._gunler if kayit["tarih"] == tarih]

    # Farklı birimleri birbirine eklemeden haftalık toplamı hesapladım.
    def birim_toplamlari(self):
        toplamlar = {"adim": 0, "saat": 0, "dakika": 0}
        for satir in self._satirlar:
            birim = satir["birim"]
            toplamlar[birim] = toplamlar.get(birim, 0) + satir["haftalik_ilerleme"]
        return toplamlar

    # Her ölçüm birimi için yedi günlük ortalamayı hesapladım.
    def gunluk_ortalamalar(self):
        return {birim: toplam / 7 for birim, toplam in self.birim_toplamlari().items()}

    # Hedef bazında ilerleme yapılan gün sayısını buldum.
    def ilerleme_gun_sayisi(self, goal_id):
        if not any(satir["goal_id"] == goal_id for satir in self._satirlar):
            raise KeyError("Hedef raporda bulunamadı.")
        return sum(1 for kayit in self._gunler if kayit["goal_id"] == goal_id and kayit["miktar"] > 0)

    # Rapor bitişine kadar hedef değerine ulaşan kayıtları saydım.
    def tamamlanan_hedef_sayisi(self):
        return sum(1 for satir in self._satirlar if satir["yuzde"] >= 100)

    # Raporu okunabilir metin olarak hazırladım.
    def metin(self):
        satirlar = [f"{self.owner_name} - {self.baslangic} / {self.bitis}"]
        for satir in self._satirlar:
            satirlar.append(f"Hedef {satir['goal_id']}: haftalık {satir['haftalik_ilerleme']} {satir['birim']}, bitişe kadar %{satir['yuzde']:.1f}, güncel durum {satir['guncel_durum']}")
        for birim, toplam in self.birim_toplamlari().items():
            satirlar.append(f"Haftalık toplam: {toplam} {birim}")
        satirlar.append(f"Tamamlanan hedef sayısı: {self.tamamlanan_hedef_sayisi()}")
        return "\n".join(satirlar)
