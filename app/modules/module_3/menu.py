from datetime import date, time
from app.modules.module_3.implementations import GoalService, SleepDurationGoal
from app.modules.module_3.repository import GoalRepository


# Tarihi kullanıcıdan aldım, boş bırakılırsa bugünü kullandım.
def tarih_al(mesaj):
    deger = input(mesaj).strip()
    if not deger:
        return date.today()
    return date.fromisoformat(deger)


# Hedef türüne göre gerekli bilgileri kullanıcıdan aldım.
def hedef_olustur(servis):
    print("1. Adım hedefi | 2. Uyku hedefi | 3. Aktivite hedefi")
    secim = input("Hedef türü: ").strip()
    if secim not in ("1", "2", "3"):
        raise ValueError("Geçersiz hedef türü.")
    ad = input("Kullanıcı adı: ").strip()
    baslangic = tarih_al("Başlangıç tarihi (YYYY-AA-GG, boş: bugün): ")
    if secim == "1":
        tur = "adim"
        hedef = int(input("Hedef adım sayısı: "))
        ek = float(input("Adım uzunluğu (metre, örn. 0.75): ").replace(",", "."))
    elif secim == "2":
        tur = "uyku"
        hedef = float(input("Hedef uyku süresi (saat): ").replace(",", "."))
        ek = time.fromisoformat(input("Yatış saati (SS:DD): ").strip())
    else:
        tur = "aktivite"
        hedef = int(input("Hedef aktivite süresi (dakika): "))
        ek = input("Aktivite türü: ").strip()
    kayit = servis.otomatik_hedef_olustur(tur, ad, hedef, baslangic, ek)
    print("Hedef oluşturuldu. ID:", kayit.goal_id)
    print(kayit.ozet())


# Hedefin türüne uygun ilerleme miktarını servise gönderdim.
def ilerleme_gir(servis):
    numara = int(input("Hedef ID: "))
    hedef = servis.hedef_bul(numara)
    print(hedef.ozet())
    if isinstance(hedef, SleepDurationGoal):
        miktar = float(input("Eklenecek uyku süresi (saat): ").replace(",", "."))
    else:
        miktar = int(input("Eklenecek adım veya dakika: "))
    tarih = tarih_al("İlerleme tarihi (YYYY-AA-GG, boş: bugün): ")
    sonuc = servis.ilerleme_guncelle(numara, miktar, tarih)
    print("İlerleme güncellendi:", sonuc.ozet())
    print("Durum:", sonuc.status)


# Kullanıcının hedeflerini numaraları ve durumlarıyla listeledim.
def hedefleri_listele(servis):
    ad = input("Kullanıcı adı: ").strip()
    hedefler = servis.kullanici_hedefleri(ad)
    if not hedefler:
        print("Bu kullanıcıya ait hedef bulunamadı.")
        return
    for hedef in hedefler:
        print(f"ID: {hedef.goal_id} | {hedef.ozet()} | Durum: {hedef.status}")


# Hedefin tamamlanma yüzdesini gösterdim.
def yuzde_goster(servis):
    numara = int(input("Hedef ID: "))
    yuzde = servis.tamamlanma_yuzdesi(numara)
    print(f"Tamamlanma yüzdesi: %{yuzde:.2f}")


# Kullanıcının seçtiği bitiş tarihine göre haftalık rapor aldım.
def rapor_goster(servis):
    ad = input("Kullanıcı adı: ").strip()
    bitis = tarih_al("Rapor bitiş tarihi (YYYY-AA-GG, boş: bugün): ")
    print(servis.haftalik_rapor(ad, bitis).metin())


# Menü seçeneklerini ekrana yazdırdım.
def menu_goster():
    print("\n=== HEDEF YÖNETİM SİSTEMİ ===")
    print("1. Yeni hedef oluştur")
    print("2. İlerleme güncelle")
    print("3. Hedefleri listele")
    print("4. Hedefi duraklat")
    print("5. Hedefi sürdür")
    print("6. Tamamlanma yüzdesini göster")
    print("7. Haftalık rapor oluştur")
    print("8. Hedef sil")
    print("9. Hedefi kaçırılmış olarak işaretle")
    print("0. Çıkış")


# Seçilen işlemi mevcut servis metotlarıyla gerçekleştirdim.
def islem_yap(servis, secim):
    if secim == "1":
        hedef_olustur(servis)
    elif secim == "2":
        ilerleme_gir(servis)
    elif secim == "3":
        hedefleri_listele(servis)
    elif secim == "4":
        hedef = servis.hedef_duraklat(int(input("Hedef ID: ")))
        print("Hedef duraklatıldı:", hedef.status)
    elif secim == "5":
        hedef = servis.hedef_surdur(int(input("Hedef ID: ")))
        print("Hedef sürdürüldü:", hedef.status)
    elif secim == "6":
        yuzde_goster(servis)
    elif secim == "7":
        rapor_goster(servis)
    elif secim == "8":
        hedef = servis.hedef_sil(int(input("Hedef ID: ")))
        print("Silinen hedef:", hedef.goal_id)
    elif secim == "9":
        hedef = servis.hedef_kacirildi(int(input("Hedef ID: ")))
        print("Hedef durumu:", hedef.status)
    else:
        print("Geçersiz seçim, tekrar deneyin.")


# Programı kullanıcı çıkana kadar çalıştırıp giriş hatalarını yakaladım.
def main():
    servis = GoalService(GoalRepository())
    print("Simülasyon: Veriler yalnızca bu oturumda saklanır.")
    while True:
        try:
            menu_goster()
            secim = input("Seçiminiz: ").strip()
            if secim == "0":
                print("Program kapatıldı.")
                break
            islem_yap(servis, secim)
        except (ValueError, KeyError, OverflowError) as hata:
            print("Hata:", hata)
        except (EOFError, KeyboardInterrupt):
            print("\nProgram kapatıldı.")
            break


if __name__ == "__main__":
    main()
