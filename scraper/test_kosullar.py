"""Kişisel şart çıkarımı testi:  python scraper/test_kosullar.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from kosullar import cikar

DURUMLAR = [
    ("18 yaşını tamamlamış, 35 yaşını doldurmamış olmak. Şoför en az B sınıfı ehliyet.",
     {"yasMin": 18, "yasMax": 35, "ehliyet": "B", "ehliyetKismi": True}),
    ("1 Ocak 1991 ve sonrasında doğmuş olmak.", {"dogumSonra": "1991-01-01"}),
    ("25 Aralık 2026 itibarıyla 35 yaşını doldurmamış olmak.", {"yasMax": 35, "yasRef": "2026-12-25"}),
    ("Sınavın yapıldığı yılın ocak ayının ilk günü itibarıyla 35 yaşını doldurmamış olmak.", {"yasMax": 35, "yasRef": "2027-01-01"}),
    ("65 yaşını dolduranlar ve emekli aylığı alanlar atanamaz.", {}),
    ("Hukuk, siyasal bilgiler, iktisat, işletme fakültelerinden mezun olmak.",
     {"bolum": ["Hukuk", "İktisat", "İşletme", "#iibf"]}),
    ("Herhangi bir lisans programından mezun olmak.", {"bolumAcik": True}),
    ("Sadece erkek adaylar başvurabilir.", {"cinsiyet": "erkek"}),
    ("Koruma ve güvenlik görevlisi (erkek) 6 kişi, büro personeli 4 kişi.", {"cinsiyet": "erkek", "cinsiyetKismi": True}),
    ("TCDD İşletmesi Genel Müdürlüğünden duyurulur.", {}),
]


def main():
    ok = True
    for metin, bek in DURUMLAR:
        k = cikar(metin, "2026-12-20")
        alt = {a: k.get(a) for a in bek}
        dogru = alt == bek and (bek or not k)
        ok &= bool(dogru)
        print(("TAMAM " if dogru else "HATA  ") + metin[:60] + ("" if dogru else f"  -> {k}"))
    print("\nSONUÇ:", "hepsi geçti" if ok else "başarısız")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
