"""Ayrıştırıcı için örnek sayfalarla hızlı test:  python scraper/test_ayristirma.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import kpss_scraper as k

ALT = """<p>Memurlar.Net</p><div>3 hafta önce İçişleri Bakanlığı 1.170 sözleşmeli personel alacak
2 hafta önce Rekabet Kurumu 55 uzman yardımcısı alacak KPSSP48 en az 95 puan</div>"""


def sayfa(baslik, ozet_tarih, giris, govde):
    return f"""<html><head><title>{baslik} - Memurlar.Net</title></head><body>
<h1>{baslik}</h1><p>{baslik}. Son başvuru tarihi {ozet_tarih}</p>
<div>Kaynak : Resmi gazete</div><div>İlan Giriş : {giris}, Son Güncelleme : {giris}</div>
<div class="metin">{govde}</div>{ALT}</body></html>"""


KGM = sayfa("Karayolları Genel Müdürlüğü 14 sözleşmeli personel alacak", "17 Aralık 2026", "03 Aralık 2026 00:15", """
<p>Karayolları Genel Müdürlüğünden:</p><p>SÖZLEŞMELİ PERSONEL ALIM İLANI</p>
<p>Yazılı ve/veya sözlü sınav yapılmaksızın 2026 KPSS (B) grubu puan sıralaması esas alınarak personel alınacaktır.</p>
<p>Lisans mezunları için KPSSP3, Ön Lisans mezunları için KPSSP93 puanları esas alınacaktır.</p>
<p>2026 KPSS (B) grubunun ilgili puan türünden en az 70 (yetmiş) puan almış olmak.</p>
<p>Başvurular Kariyer Kapısı üzerinden 03/12/2026 tarihinde saat 00.00'da başlayıp 17/12/2026 tarihinde saat 23:59'da sona erecektir.</p>""")

SGK = sayfa("SGK, 50 Müfettiş Yardımcısı Alacak", "18 Aralık 2026", "19 Kasım 2026 00:35", """
<p>MÜFETTİŞ YARDIMCILIĞI GİRİŞ SINAVI İLANI</p><p>Hukuk, iktisat, işletme fakülte mezunu olmak.</p>
<p>2025 veya 2026 KPSS'den KPSSP43 veya KPSSP48 puan türlerinden en az 80 puan almış olmak.</p>
<p>Sınavın yapıldığı yılın ocak ayının ilk günü itibarıyla 35 yaşını doldurmamış olmak.</p>
<p>Başvurular 07.12.2026 ile 18.12.2026 tarihleri arasında e-Devlet ve Kariyer Kapısı üzerinden alınacaktır.</p>
<p>Yazılı sınav 16-17 Ocak 2027 tarihlerinde Ankara'da yapılacak, ardından sözlü sınav yapılacaktır.</p>""")

ZABITA = sayfa("Karatay Belediyesi 9 Memur Alacak", "18 Aralık 2026", "27 Ekim 2026 01:10", """
<p>ZABITA MEMURU ALIMI İLANI</p><p>Mahalli İdareler önlisans programından mezun olmak, 2026 KPSS P93 puan türünden en az 60 puan almış olmak.</p>
<p>30 yaşını doldurmamış olmak. En az B sınıfı sürücü belgesine sahip olmak.</p>
<p>Başvurular 14/12/2026 - 18/12/2026 tarihleri arasında şahsen yapılacaktır.</p>
<p>Sözlü ve uygulamalı sınav 07/01/2027 tarihinde saat 09.00'da yapılacaktır.</p>""")

AKADEMIK = sayfa("Bayburt Üniversitesi Öğretim Üyesi Alım İlanı", "24 Aralık 2026", "10 Aralık 2026 01:10",
                 "<p>ALES'ten en az 70 puan. KPSS şartı aranmaz.</p>")
ISCI = sayfa("Ağrı SYDV Geçici 1 İşçi Alacak", "20 Aralık 2026", "11 Aralık 2026 01:00",
             "<p>İŞKUR üzerinden başvuru alınacaktır.</p>")

ARSIV = """<html><body><a href="https://ilan.memurlar.net/ilan/83081/ufuk-universitesi-yuksek-lisans-ilani.html">Ufuk Üniversitesi Yüksek Lisans İlanı</a>
<a href="https://ilan.memurlar.net/ilan/83080/bolu-belediyesi-1-mufettis-alacak.html">Bolu Belediyesi 1 Müfettiş Alacak</a>
<a href="/ilan/83080/bolu-belediyesi-1-mufettis-alacak.html"><i>Bolu Belediyesi 1 Müfettiş Alacak</i></a>
<a href="https://ilan.memurlar.net/arsiv/2025/12/10/">Önceki gün</a></body></html>"""


def kontrol(ad, kosul):
    print(("TAMAM " if kosul else "HATA  ") + ad)
    return kosul


def main():
    ok = True
    a = k.ilan_ayristir("87150", KGM)
    ok &= kontrol("KGM bulundu", a is not None)
    ok &= kontrol("KGM kurum/kişi/unvan", (a["kurum"], a["kisi"], a["unvan"]) == ("Karayolları Genel Müdürlüğü", 14, "Sözleşmeli personel"))
    ok &= kontrol("KGM tür", a["tur"] == "Sözleşmeli (4/B)")
    ok &= kontrol("KGM tarihler", (a["bas"], a["bit"]) == ("2026-12-03", "2026-12-17 23:59"))
    ok &= kontrol("KGM düzeyler/puan", {r["o"] for r in a["req"]} == {"Lisans", "Önlisans"} and all(r["min"] == 70 for r in a["req"]))
    ok &= kontrol("KGM puan türleri", [r["pt"] for r in a["req"]] == [["P3"], ["P93"]])
    ok &= kontrol("KGM sınavsız + Kariyer Kapısı", a["sv"] == "Sınavsız" and a["pl"] == "kk")

    b = k.ilan_ayristir("87026", SGK)
    ok &= kontrol("SGK kurum virgülsüz", b["kurum"] == "SGK" and b["kisi"] == 50)
    ok &= kontrol("SGK tür", b["tur"] == "Uzman / müfettiş yardımcısı")
    ok &= kontrol("SGK puan", b["req"] == [{"o": "Lisans", "pt": ["P43", "P48"], "min": 80}])
    ok &= kontrol("SGK sınav", b["sv"] == "Yazılı + sözlü")
    ok &= kontrol("SGK başlangıç", b["bas"] == "2026-12-07")
    ok &= kontrol("SGK yaş şartı", any("35 yaşını" in s for s in b["sartlar"]))
    ok &= kontrol("Alt bölüm puanı karışmadı", 95 not in [r["min"] for r in b["req"]])

    c = k.ilan_ayristir("86821", ZABITA)
    ok &= kontrol("Zabıta önlisans P93 60", c["req"] == [{"o": "Önlisans", "pt": ["P93"], "min": 60}])
    ok &= kontrol("Zabıta şahsen + sözlü/uygulamalı", c["pl"] == "sahsen" and c["sv"] == "Sözlü + uygulamalı")
    ok &= kontrol("Zabıta tür", c["tur"] == "Kadrolu memur")

    ok &= kontrol("Akademik ilan atlandı", k.ilan_ayristir("1", AKADEMIK) is None)
    ok &= kontrol("KPSS'siz işçi ilanı atlandı", k.ilan_ayristir("2", ISCI) is None)

    l = k.arsiv_linkleri(ARSIV)
    ok &= kontrol("Arşiv bağlantıları", set(l) == {"83081", "83080"} and l["83080"] == "Bolu Belediyesi 1 Müfettiş Alacak")

    print("\nSONUÇ:", "hepsi geçti" if ok else "hata var")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
