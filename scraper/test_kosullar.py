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


def kadro_testleri():
    from kosullar import kadrolar
    ok = True
    ornek = Path(__file__).parent / "ornekler"
    durumlar = [
        ("siber_metin.txt", {"Avukat": ("Lisans", ["P3"], 70, {"bolum": ["Hukuk"], "yasMax": 35}),
                             "Koruma ve Güvenlik Görevlisi (II.Grup)": ("Lise", ["P94"], 60, {"cinsiyet": "erkek"}),
                             "Destek Personeli (Şoför)": ("Lise", ["P94"], 60, {"ehliyet": "B"})}),
        ("yokak_metin.txt", {"A1": ("Lisans", ["P14", "P15", "P16", "P17", "P18"], 75, {"bolum": ["İktisat"], "dogumSonra": "1991-01-01"}),
                             "A4": ("Lisans", ["P3"], 75, {"bolum": ["İletişim"]})}),
        ("kgm_ocr.txt", {"İnşaat Mühendisi": ("Lisans", ["P3"], 70, {"bolum": ["İnşaat Mühendisliği"]}),
                         "Büro Personeli": ("Önlisans", ["P93"], 70, {"bolumAcik": True})}),
    ]
    for dosya, bek in durumlar:
        kd = {k["ad"]: k for k in kadrolar((ornek / dosya).read_text(encoding="utf-8"), "2026-12-25")}
        for ad, (o, pt, mn, kos) in bek.items():
            k = kd.get(ad, {})
            dogru = (k.get("o"), k.get("pt"), k.get("min")) == (o, pt, mn) and all(k.get("kosul", {}).get(a) == v for a, v in kos.items())
            ok &= dogru
            print(("TAMAM " if dogru else "HATA  ") + f"kadro {dosya}: {ad}" + ("" if dogru else f"  -> {k}"))
    kgm = kadrolar((ornek / "kgm_ocr.txt").read_text(encoding="utf-8"))
    d = [k.get("kisi") for k in kgm] == [2, 4, 3] and not any("Karayollari" in k["ad"] or "Alım" in k["ad"] for k in kgm)
    ok &= d
    print(("TAMAM " if d else "HATA  ") + "tablo kişi sayıları ve başlık ayıklama" + ("" if d else f"  -> {[(k['ad'], k.get('kisi')) for k in kgm]}"))
    tek = kadrolar("Herhangi bir lisans programından mezun olmak. KPSS P3 en az 70.")
    ok &= (tek == [])
    print(("TAMAM " if tek == [] else "HATA  ") + "tek kadrolu ilan bölünmüyor")
    return ok


def main():
    ok = kadro_testleri()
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
