from datetime import date, time
from app.modules.module_3.implementations import DailyStepGoal, SleepDurationGoal, ActiveMinutesGoal

from app.modules.module_3.repository import GoalRepository


# Adım ve uyku hedeflerinin çalışmasını örnek verilerle gösterdim.
def main():
    try:
        hedef = DailyStepGoal(1, "Ahmet", 10000, date.today(), 0.75)
        hedef.ilerleme_guncelle(6000)
        print("Günlük adım hedefi")
        print(hedef.ozet())
        print("Tamamlanma yüzdesi:", hedef.tamamlanma_yuzdesi())
        print("Kalan adım:", hedef.kalan_miktar())
        print("Yürünen mesafe:", hedef.yurume_mesafesi(), "metre")
        print("Hedef durumu:", hedef.status)
        uyku = SleepDurationGoal(2, "Ahmet", 8, date.today(), time(23))
        uyku.ilerleme_guncelle(6.5)
        print(uyku.ozet())
        print("Planlanan kalkış:", uyku.planlanan_kalkis())
        aktivite = ActiveMinutesGoal(3, "Ahmet", 60, date.today(), "yürüyüş")
        aktivite.ilerleme_guncelle(30)
        print(aktivite.ozet())
        print("Kalan aktivite:", aktivite.kalan_miktar())
        depo = GoalRepository()
        for kayit in (hedef, uyku, aktivite):
            depo.ekle(kayit)
        print("Kayıt sayısı:", depo.sayi())
        print("Bulunan:", depo.bul(2).ozet())
    except (ValueError, KeyError) as hata:
        print("Hata:", hata)


if __name__ == "__main__":
    main()
