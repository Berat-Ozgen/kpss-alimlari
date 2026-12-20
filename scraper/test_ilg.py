"""ilan.gov.tr kaynağı ve HTML kadro tabloları testi (ağa çıkmaz):  python scraper/test_ilg.py"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import kpss_scraper as k  # noqa: E402
import tablolar  # noqa: E402
from bs4 import BeautifulSoup  # noqa: E402

k.bugun = lambda: dt.date(2026, 12, 20)
k.BEKLE = 0
SONUC = []
ORNEK = Path(__file__).parent / "ornekler"


def kontrol(ad, kosul, ek=""):
    print(("TAMAM " if kosul else "HATA  ") + ad + ("" if kosul else f"  -> {ek}"))
    SONUC.append(bool(kosul))


ADIYAMAN = (ORNEK / "ilg_adiyaman.html").read_text(encoding="utf-8")

MERSIN = """<div>Mersin Büyükşehir Belediye Başkanlığından:<br/>İLK DEFA ATANMAK ÜZERE İTFAİYE ERİ ALIM İLANI</div>
<div>Mersin Büyükşehir Belediye Başkanlığı bünyesinde 657 sayılı Devlet Memurları Kanununa tabi olarak istihdam edilmek üzere
2026 yılı KPSS sonuçlarına göre aşağıdaki kadrolara memur alınacaktır.</div>
<table><tr><td>Sıra No</td><td>Kadro Ünvanı</td><td>Hizmet Sınıfı</td><td>Kadro Derecesi</td><td>Kadro Adedi</td>
<td>Niteliği</td><td>Cinsiyeti</td><td>KPSS Puan Türü</td><td>KPSS Puanı</td></tr>
<tr><td>1</td><td>İtfaiye Eri</td><td>GİH</td><td>10</td><td>40</td><td>-İtfaiyecilik ve Sivil Savunma önlisans programından mezun olmak</td>
<td>Erkek/Kadın</td><td>P93</td><td>En az 60 Puan</td></tr></table>
<div>Başvurular 12/01/2027 - 16/01/2027 tarihleri arasında şahsen yapılacaktır. Sözlü sınav yapılacaktır.</div>"""

# Başlık satırı (colspan), birçok sütuna yayılmış açıklama satırı, rowspan, tekrar eden başlık ve TOPLAM satırı
COK = """<div>Türkiye Petrolleri Anonim Ortaklığı Genel Müdürlüğünden:</div>
<div>Kurumumuza KPSS puanına göre sözleşmeli personel alınacaktır. Başvurular 05/01/2027 tarihinde sona erecektir.</div>
<table>
<tr><td colspan="6">İŞ GÜCÜ TALEP FORMU</td></tr>
<tr><td>S.NO</td><td>ÇALIŞACAĞI YER</td><td>İSTENİLEN İŞÇİ SAYISI</td><td>KPSS</td><td>İŞÇİNİN BU İŞTEKİ POZİSYONU</td><td>ÖĞRENİM</td></tr>
<tr><td colspan="5">Genel Şartlar Tüm Branşlara Geçerlidir.</td><td>-</td></tr>
<tr><td>1</td><td rowspan="2">Ankara</td><td>2</td><td>KPSSP3</td><td>MAKİNE MÜHENDİSİ</td><td>Makine mühendisliği lisans</td></tr>
<tr><td>2</td><td>1</td><td>KPSSP93</td><td>Elektrik Teknikeri</td><td>Elektrik ön lisans</td></tr>
<tr><td>S.NO</td><td>ÇALIŞACAĞI YER</td><td>İSTENİLEN İŞÇİ SAYISI</td><td>KPSS</td><td>İŞÇİNİN BU İŞTEKİ POZİSYONU</td><td>ÖĞRENİM</td></tr>
<tr><td>3</td><td>Batman</td><td>4</td><td>KPSSP94</td><td>Güvenlik Görevlisi</td><td>Lise</td></tr>
<tr><td>TOPLAM</td><td></td><td>7</td><td></td><td></td><td></td></tr>
</table>"""


def tablo_testleri():
    s = BeautifulSoup(ADIYAMAN, "html.parser")
    kd = tablolar.tablo_kadrolar(s, "2027-01-27", tablolar.tablosuz_metin(s))
    kontrol("Adıyaman: tek kadro okundu", len(kd) == 1, kd)
    if kd:
        a = kd[0]
        kontrol("Adıyaman: Mimar, 3 kişi, P3, en az 65, lisans",
                a["ad"] == "Mimar" and a.get("kisi") == 3 and a.get("pt") == ["P3"] and a.get("min") == 65 and a.get("o") == "Lisans", a)
        kontrol("Adıyaman: ehliyet şartı kadroda", a["kosul"].get("ehliyet") == "B", a["kosul"])
    s = BeautifulSoup(COK, "html.parser")
    kd = tablolar.tablo_kadrolar(s, "2027-01-05", tablolar.tablosuz_metin(s))
    adlar = [x["ad"] for x in kd]
    kontrol("Çok satırlı tablo: 3 kadro, açıklama/başlık/toplam satırları atlandı",
            adlar == ["Makine Mühendisi", "Elektrik Teknikeri", "Güvenlik Görevlisi"], adlar)
    kontrol("Çok satırlı tablo: adet ve öğrenim düzeyleri",
            [x.get("kisi") for x in kd] == [2, 1, 4] and [x.get("o") for x in kd] == ["Lisans", "Önlisans", "Lise"],
            [(x.get("kisi"), x.get("o"), x.get("pt")) for x in kd])


def temizlik_testleri():
    kontrol("Kadro adındaki iç kodlar atılır",
            tablolar.ad_temizle("Petrol ve Doğal Gaz Mühendisi (Kod.100.1M) (İŞKUR Kod/00009933101)") == "Petrol ve Doğal Gaz Mühendisi"
            and tablolar.ad_temizle("Destek Personeli (Tespihçi)") == "Destek Personeli (Tespihçi)")
    s = BeautifulSoup("<table><tr><td>Pozisyon Kodu</td><td>Pozisyon Unvanı</td><td>Kişi Sayısı</td></tr>"
                      "<tr><td>PSO1</td><td>Psikolog</td><td>1</td></tr><tr><td>MÜH01</td><td>Mühendis</td><td>2</td></tr></table>", "html.parser")
    adlar = [x["ad"] for x in tablolar.tablo_kadrolar(s)]
    kontrol("'Pozisyon Kodu' sütunu kadro adı sayılmaz", adlar == ["Psikolog", "Mühendis"], adlar)
    kontrol("Kurum adı: kısaltma ve tire", k._kurum_adi("TÜRKİYE PETROLLERİ ANONİM ORTAKLIĞI GENEL MÜDÜRLÜĞÜ (TPAO)").endswith("(TPAO)")
            and k._kurum_adi("İSTANBUL ÜNİVERSİTESİ-CERRAHPAŞA REKTÖRLÜĞÜ") == "İstanbul Üniversitesi-Cerrahpaşa")
    h = k.ilg_ayristir(ozet("5", "Hazine ve Maliye Bakanlığı Teftiş Başkanlığı Müfettiş Yardımcılığı Giriş Sınav İlanı", "T.C. HAZİNE"),
                       "<div>Hazine ve Maliye Bakanlığı Teftiş Başkanlığından</div><div>Adayların KPSS P48 puan türünden en az 80 puan "
                       "almış olmaları gerekir. Başvurular 05/01/2027 tarihinde sona erecektir.</div>")
    kontrol("Başlıktan unvan: müfettiş yardımcısı", h and h["unvan"] == "Müfettiş yardımcısı", h and h["unvan"])


def ozet(id_, baslik, kurum, gun="2026-12-17T21:00:01Z", kaynak="DPB"):
    return {"id": id_, "adNo": f"{kaynak}{id_}", "advertiserName": kurum, "title": baslik,
            "publishStartDate": gun, "urlStr": f"/ilan/{id_}/x", "adSourceCode": kaynak}


def ayristirma_testleri():
    a = k.ilg_ayristir(ozet("2330446", "Adıyaman Belediye Başkanlığı Memur Alım İlanı", "ADIYAMAN BELEDİYE BAŞKANLIĞI"), ADIYAMAN)
    kontrol("Adıyaman ilanı kabul edildi", a is not None)
    if a:
        kontrol("Adıyaman: kurum, unvan, kişi", a["kurum"] == "Adıyaman Belediye Başkanlığı" and a["unvan"] == "Mimar" and a["kisi"] == 3,
                (a["kurum"], a["unvan"], a["kisi"]))
        kontrol("Adıyaman: son gün 27 Ocak, başlangıç 25 Ocak", a["bit"][:10] == "2027-01-27" and a["bas"] == "2027-01-25", (a["bas"], a["bit"]))
        kontrol("Adıyaman: puan özeti tablodan", a["puan"] == "Puan türü: P3; en az 65 puan.", a["puan"])
        kontrol("Adıyaman: kaynak ilan.gov.tr ve il", a["kAd"] == "ilan.gov.tr" and a["kaynak"].startswith(k.ILG + "/ilan/2330446")
                and a.get("il") == "Adıyaman", (a["kaynak"], a.get("il")))
    m = k.ilg_ayristir(ozet("2330442", "Mersin Büyükşehir Belediye Başkanlığı 40 Zabıta Memuru Alım İlanı",
                            "MERSİN BÜYÜKŞEHİR BELEDİYE BAŞKANLIĞI"), MERSIN)
    kontrol("Mersin: tablodaki unvan başlıktakinden önce gelir (İtfaiye Eri, 40)",
            m and m["unvan"] == "İtfaiye Eri" and m["kisi"] == 40, m and (m["unvan"], m["kisi"]))
    kontrol("Mersin: önlisans P93 en az 60", m and m["req"] == [{"o": "Önlisans", "pt": ["P93"], "min": 60}], m and m["req"])
    c = k.ilg_ayristir(ozet("2327734", "TPAO Genel Müdürlüğünden 118 Personel Alımı Hakkında Duyuru",
                            "TÜRKİYE PETROLLERİ ANONİM ORTAKLIĞI GENEL MÜDÜRLÜĞÜ (TPAO)"), COK)
    kontrol("Çok kadrolu ilan: kadrolar ve toplam kişi", c and len(c.get("kadrolar", [])) == 3 and c["kisi"] == 7,
            c and (len(c.get("kadrolar", [])), c["kisi"]))
    kontrol("Çok kadrolu ilan: unvan özeti", c and c["unvan"] == "Makine Mühendisi, Elektrik Teknikeri, Güvenlik Görevlisi", c and c["unvan"])
    yok = k.ilg_ayristir(ozet("1", "X Belediyesi Memur Alım İlanı", "X"), "<div>X Belediyesinden:</div><div>Memur alınacaktır. "
                                                                    "Başvurular 10/01/2027 tarihinde sona erer.</div>")
    kontrol("KPSS geçmeyen ilan alınmaz", yok is None)


class SahteAg:
    def __init__(self, liste, detay):
        self.liste, self.detay, self.istekler, self.hata, self.sayac = liste, detay, [], 0, 0

    def json_al(self, url, govde=None, basliklar=None, **_):
        self.istekler.append((url, govde, dict(basliklar or {})))
        if govde is not None:
            bas = govde["skipCount"]
            return {"result": {"ads": self.liste[bas:bas + govde["maxResultCount"]], "numFound": len(self.liste)}}
        i = url.split("id=")[-1]
        return {"result": {"content": self.detay[i]}} if i in self.detay else None


def tarama_testleri():
    liste = [ozet("11", "Bir Üniversitesi Öğretim Üyesi Alım İlanı", "BİR ÜNİVERSİTESİ REKTÖRLÜĞÜ", kaynak="YOK"),
             ozet("12", "Adıyaman Belediye Başkanlığı Memur Alım İlanı", "ADIYAMAN BELEDİYE BAŞKANLIĞI"),
             ozet("13", "Mersin Büyükşehir Belediye Başkanlığı Düzeltme İlanı", "MERSİN BÜYÜKŞEHİR BELEDİYE BAŞKANLIĞI"),
             ozet("14", "Mersin Büyükşehir Belediye Başkanlığı 40 Zabıta Memuru Alım İlanı", "MERSİN BÜYÜKŞEHİR BELEDİYE BAŞKANLIĞI")]
    liste += [ozet(str(100 + i), f"Kurum {i} Memur Alım İlanı", f"KURUM {i}", gun="2026-12-16T21:00:01Z") for i in range(20)]
    liste += [ozet("999", "Eski Kurum Memur Alım İlanı", "ESKİ KURUM", gun="2026-11-01T21:00:01Z")]
    detay = {"12": ADIYAMAN, "14": MERSIN,
             "13": "<div>Mersin Büyükşehir Belediye Başkanlığından:</div><div>DÜZELTME İLANI 18/12/2026 tarihli ilanımızda son başvuru "
                   "tarihi 20/01/2027 olarak düzeltilmiştir.</div>"}
    ag = SahteAg(liste, detay)
    oto, gorulen, duy, durum = {}, {}, [], {"yeni": 0}
    ok = k.ilg_tara(ag, oto, gorulen, duy, durum, 3)
    kontrol("Tarama: kaynağa ulaşıldı", ok is True)
    kontrol("Tarama: iki ilan eklendi", sorted(oto) == ["ilg-12", "ilg-14"], sorted(oto))
    kontrol("Tarama: düzeltme duyuru olarak ayrıldı", len(duy) == 1 and duy[0]["kurum"] == "Mersin Büyükşehir Belediye Başkanlığı", duy)
    kontrol("Tarama: YÖK ilanının metni istenmedi", not any(u.endswith("id=11") for u, _, _ in ag.istekler))
    sayfalar = [g["skipCount"] for _, g, _ in ag.istekler if g is not None]
    kontrol("Tarama: tarih sınırında sayfalama durdu", sayfalar == [0, 20], sayfalar)
    kontrol("Tarama: API başlıkları gönderildi", all(h.get("X-Request-Origin") == "IGT-UI" and h.get("X-Requested-With") for _, _, h in ag.istekler))
    kontrol("Tarama: yeni ilan kimlikleri", durum["yeniIdler"] == ["ilg-12", "ilg-14"] and durum["yeni"] == 2, durum)
    n = len(ag.istekler)
    k.ilg_tara(ag, oto, gorulen, duy, {"yeni": 0}, 3)
    kontrol("Tarama: görülen ilanların metni tekrar istenmez",
            not any(g is None and ("id=12" in u or "id=14" in u) for u, g, _ in ag.istekler[n:]))
    kontrol("Tarama: liste alınamazsa False", k.ilg_tara(type("A", (), {"json_al": lambda *a, **b: None})(), {}, {}, [], {"yeni": 0}, 3) is False)


def birlestirme_testleri():
    ilg = k.ilg_ayristir(ozet("2330446", "Adıyaman Belediye Başkanlığı Memur Alım İlanı", "ADIYAMAN BELEDİYE BAŞKANLIĞI"), ADIYAMAN)
    rg = dict(ilg, id="rg-20261218-4-1", kaynak="https://www.resmigazete.gov.tr/ilanlar/eskiilanlar/2026/12/20261218-4-1.pdf",
              kAd="Resmî Gazete", unvan="Ayrıntılar ilan metninde", kisi=None, puan="Puan türü ilan metninde; taban puan ilan metninde.")
    rg.pop("kadrolar", None)
    v = k.birlestir([], [ilg, rg], {"yeni": 0})
    kontrol("Birleştirme: RG ve ilan.gov.tr kopyası tek ilan", len(v["ilanlar"]) == 1, [x["id"] for x in v["ilanlar"]])
    x = v["ilanlar"][0]
    kontrol("Birleştirme: var olan RG kaydı ana kayıt kalır (kimlik değişmez)", x["id"] == "rg-20261218-4-1", x["id"])
    kontrol("Birleştirme: eksik unvan/kişi/puan ilan.gov.tr'den tamamlandı",
            x["unvan"] == "Mimar" and x["kisi"] == 3 and x["puan"].startswith("Puan türü: P3"), (x["unvan"], x["kisi"], x["puan"]))
    kontrol("Birleştirme: ilan.gov.tr ikinci resmî bağlantı", x.get("kaynak2", "").startswith(k.ILG) and x.get("k2Ad") == "ilan.gov.tr",
            (x.get("kaynak2"), x.get("k2Ad")))
    mem = dict(rg, id="m400100", kaynak="https://ilan.memurlar.net/ilan/400100/", kAd="memurlar.net")
    v = k.birlestir([], [ilg, rg, mem], {"yeni": 0})
    x = v["ilanlar"][0]
    kontrol("Birleştirme: memurlar.net ana kayıt, ikinci bağlantı Resmî Gazete",
            len(v["ilanlar"]) == 1 and x["id"] == "m400100" and x.get("k2Ad") == "Resmî Gazete", (len(v["ilanlar"]), x["id"], x.get("k2Ad")))
    tekrar = dict(ilg, id="ilg-2330450", kaynak=k.ILG + "/ilan/2330450/x")
    v = k.birlestir([], [ilg, tekrar], {"yeni": 0})
    kontrol("Birleştirme: aynı ilanın aynı kaynakta tekrar yayımı tek kayıt", len(v["ilanlar"]) == 1, [x["id"] for x in v["ilanlar"]])
    ikinci = dict(ilg, id="ilg-2330447", kaynak=k.ILG + "/ilan/2330447/x", unvan="Mühendis", kisi=2)
    v = k.birlestir([], [ilg, ikinci], {"yeni": 0})
    kontrol("Birleştirme: aynı kaynaktaki iki ayrı ilan (aynı kurum, aynı tarihler) birleştirilmez", len(v["ilanlar"]) == 2,
            [x["id"] for x in v["ilanlar"]])
    # Bildirim: önceki listede (RG kimliğiyle) olan ilan, ilan.gov.tr'den gelince "yeni" sayılmaz
    durum = {"yeni": 1, "yeniIdler": ["ilg-2330446"]}
    k.birlestir([], [ilg, rg], durum, onceki=[dict(rg)])
    kontrol("Bildirim: başka kaynaktan zaten listelenen ilan yeni sayılmaz", durum["yeniIdler"] == [], durum["yeniIdler"])
    durum = {"yeni": 1, "yeniIdler": ["ilg-2330446"]}
    k.birlestir([], [ilg], durum, onceki=[])
    kontrol("Bildirim: gerçekten yeni ilan bildirilir", durum["yeniIdler"] == ["ilg-2330446"], durum["yeniIdler"])


if __name__ == "__main__":
    tablo_testleri()
    temizlik_testleri()
    ayristirma_testleri()
    tarama_testleri()
    birlestirme_testleri()
    print("\nSONUÇ:", "hepsi geçti" if all(SONUC) else f"{SONUC.count(False)} hata")
    sys.exit(0 if all(SONUC) else 1)
