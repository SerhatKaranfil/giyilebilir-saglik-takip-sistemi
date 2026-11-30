
from datetime import date
from app.modules.module_3.implementations import DailyStepGoal


# Adım hedefinin çalışmasını örnek verilerle gösterdim.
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

    except ValueError as hata:
        print("Hata:", hata)


if __name__ == "__main__":
    main()
