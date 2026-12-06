from datetime import date, time, timedelta
from app.modules.module_3.implementations import DailyStepGoal, GoalService
from app.modules.module_3.repository import GoalRepository


# Adım hedefinin ilk günkü örneğini korudum.
def adim_ornegi():
    hedef = DailyStepGoal(1, "Ahmet", 10000, date.today(), 0.75)
    hedef.ilerleme_guncelle(6000)
    print("Günlük adım hedefi")
    print(hedef.ozet())
    print("Tamamlanma yüzdesi:", hedef.tamamlanma_yuzdesi())
    print("Kalan adım:", hedef.kalan_miktar())
    print("Yürünen mesafe:", hedef.yurume_mesafesi(), "metre")
    print("Hedef durumu:", hedef.status)


# Üç farklı hedefi aynı servis üzerinden yönettim.
def servis_ornegi():
    servis = GoalService(GoalRepository())
    bugun = date.today()
    dun = bugun - timedelta(days=1)
    servis.hedef_olustur("adim", 1, "Ayşe", 8000, dun, 0.70)
    servis.hedef_olustur("uyku", 2, "Ayşe", 8, bugun, time(23, 0))
    servis.hedef_olustur("aktivite", 3, "Ayşe", 60, bugun, "yürüyüş")
    for numara, miktar, tarih in [(1, 3000, dun), (1, 5000, bugun), (2, 7.5, bugun), (3, 30, bugun)]:
        servis.ilerleme_guncelle(numara, miktar, tarih)
    print("\nÇok biçimlilik 1: ilerleme güncelleme")
    for hedef in servis.kullanici_hedefleri("Ayşe"):
        print(type(hedef).__name__, hedef.current_value)
    print("\nÇok biçimlilik 2: özet oluşturma")
    for ozet in servis.kullanici_ozetleri("Ayşe"):
        print(ozet)
    servis.hedef_duraklat(3)
    print("Duraklatılan hedef:", servis.hedef_bul(3).status)
    try:
        servis.ilerleme_guncelle(3, 10)
    except ValueError as hata:
        print("Beklenen hata:", hata)
    servis.hedef_surdur(3)
    servis.ilerleme_guncelle(3, 30)
    print("Sürdürülen hedef:", servis.hedef_bul(3).status)
    print("Durum sayıları:", servis.durum_sayilari("Ayşe"))
    print("\nHaftalık rapor")
    print(servis.haftalik_rapor("Ayşe", bugun).metin())


# Örnekleri çalıştırıp beklenmeyen geçersiz girişleri yakaladım.
def main():
    try:
        adim_ornegi()
        servis_ornegi()
    except (ValueError, KeyError) as hata:
        print("Hata:", hata)


if __name__ == "__main__":
    main()
