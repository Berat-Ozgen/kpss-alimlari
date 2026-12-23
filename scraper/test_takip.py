"""Resmî Gazete kaynağı ve değişiklik takibi için testler:  python scraper/test_takip.py
Ağa çıkmaz; sahte bir 'Ag' ile gerçek akışı (main) baştan sona çalıştırır."""
import datetime as dt
import io
import time
from unittest.mock import patch
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import kpss_scraper as k

BUGUN = dt.date(2026, 12, 14)
k.bugun = lambda: BUGUN

SONUC = []


def kontrol(ad, kosul, ek=""):
    print(("TAMAM " if kosul else "HATA  ") + ad + ("" if kosul else f"  -> {ek}"))
    SONUC.append(bool(kosul))


def pdf_yap(metin: str) -> bytes:
    """Türkçe karakterli, metin içeren gerçek bir PDF üretir (pypdf ile okunabilsin diye)."""
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas
    pdfmetrics.registerFont(TTFont("DV", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
    b = io.BytesIO()
    c = canvas.Canvas(b, pagesize=A4)
    c.setFont("DV", 9)
    y = 800
    for satir in metin.strip().split("\n"):
        while satir:
            c.drawString(40, y, satir[:105])
            satir = satir[105:]
            y -= 12
            if y < 40:
                c.showPage(); c.setFont("DV", 9); y = 800
    c.save()
    return b.getvalue()


GAZI_RG = """GAZİ ÜNİVERSİTESİ REKTÖRLÜĞÜNDEN
SÖZLEŞMELİ PERSONEL ALIM İLANI
Üniversitemiz birimlerinde 657 sayılı Devlet Memurları Kanununun 4 üncü maddesinin (B) fıkrası uyarınca
toplam 20 (yirmi) sözleşmeli personel alınacaktır.
Lisans mezunları için 2026 KPSS (B) grubu KPSS P3, önlisans mezunları için KPSS P93 puan türü esas alınacaktır.
Hemşire kadrosu için lisans mezunu olmak ve KPSS P3 puan türünden en az 70 puan almış olmak.
Başvurular, ilanın Resmî Gazete'de yayımlandığı tarihten itibaren 15 (on beş) gün içinde şahsen yapılacaktır.
Posta ile yapılan başvurular kabul edilmeyecektir."""

AKADEMIK_RG = """BALIKESİR ÜNİVERSİTESİ REKTÖRLÜĞÜNDEN
Üniversitemize 2547 sayılı Kanun uyarınca öğretim üyesi alınacaktır. ALES puanı ve yabancı dil şartı aranır.
Başvurular 14.12.2026 - 28.12.2026 tarihleri arasında yapılacaktır."""

SIBER_RG = """CUMHURBAŞKANLIĞI SİBER GÜVENLİK BAŞKANLIĞINDAN
SÖZLEŞMELİ BİLİŞİM PERSONELİ ALIM İLANI
Başkanlığımızda istihdam edilmek üzere 255 sözleşmeli bilişim personeli alınacaktır. KPSS P3 puanı ...
Başvurular 15.12.2026 tarihinde başlayıp 25.12.2026 tarihinde saat 17:00'de sona erecektir."""

UZATMA_RG = """GAZİ ÜNİVERSİTESİ REKTÖRLÜĞÜNDEN
DÜZELTME İLANI
14.12.2026 tarihli ve 33460 sayılı Resmî Gazete'de yayımlanan sözleşmeli personel alım ilanımızın
başvuru süresi 05.01.2027 tarihine kadar uzatılmıştır. Duyurulur."""

GUN_SAYFASI = """<html><body>
<a href="http://www.resmigazete.gov.tr/main.aspx?home=http://www.resmigazete.gov.tr/ilanlar/eskiilanlar/2026/12/{g}.htm&main=http://www.resmigazete.gov.tr/ilanlar/eskiilanlar/2026/12/{g}-2.htm">a - Yargı İlânları</a>
<a href="http://www.resmigazete.gov.tr/main.aspx?home=x&main=http://www.resmigazete.gov.tr/ilanlar/eskiilanlar/2026/12/{g}-4.htm">c - Çeşitli İlânlar</a>
</body></html>"""

CESITLI_14 = """<html><body><p>ÇEŞİTLİ İLÂNLAR</p>
<a href="20261214-4-1.pdf">Cumhurbaşkanlığı Siber
  Güvenlik Başkanlığından:</a>
<a href="20261214-4-2.pdf">Balıkesir Üniversitesi
  Rektörlüğünden:</a>
<a href="20261214-4-8.pdf">Gazi Üniversitesi
  Rektörlüğünden:</a></body></html>"""

CESITLI_16 = """<html><body><a href="20261216-4-3.pdf">Gazi Üniversitesi Rektörlüğünden:</a></body></html>"""


def memurlar_sayfa(baslik, son, giris, govde):
    return f"""<html><body><h1>{baslik}</h1><p>{baslik}. Son başvuru tarihi {son}</p>
<div>İlan Giriş : {giris}, Son Güncelleme : {giris}</div><div>{govde}</div><p>Memurlar.Net</p></body></html>"""


GAZI_M = memurlar_sayfa("Gazi Üniversitesi 20 sözleşmeli personel alacak", "29 Aralık 2026", "14 Aralık 2026 00:20",
                        GAZI_RG.replace("\n", "<br>"))
SGK_M1 = memurlar_sayfa("SGK 50 müfettiş yardımcısı alacak", "18 Aralık 2026", "19 Kasım 2026 00:35",
                        "<p>KPSSP48 puan türünden en az 80 puan. Başvurular 07.12.2026 ile 18.12.2026 tarihleri arasında e-Devlet üzerinden alınacaktır.</p>")
SGK_M2 = SGK_M1.replace("18 Aralık 2026", "28 Aralık 2026").replace("18.12.2026", "28.12.2026")
IPTAL_M = memurlar_sayfa("Karatay Belediyesi memur alım ilanı iptal edildi", "18 Aralık 2026", "13 Aralık 2026 10:00",
                         "<p>Belediyemizce yayımlanan zabıta memuru alım ilanı iptal edilmiştir.</p>")
ARSIV_13 = """<a href="/ilan/90001/gazi.html">Gazi Üniversitesi 20 sözleşmeli personel alacak</a>
<a href="/ilan/90002/iptal.html">Karatay Belediyesi memur alım ilanı iptal edildi</a>"""


class SahteAg:
    """Sabit sayfalar döndüren sahte ağ. sayfalar: url -> metin/bayt"""
    def __init__(self, sayfalar):
        self.sayfalar, self.hata, self.sayac, self.istekler = sayfalar, 0, 0, []
        self.s = self

    def get(self, url, timeout=0):  # robots.txt için
        class R:
            status_code, text = 200, "User-agent: *\nDisallow: /ilan/yonet/\n"
        return R()

    def json_al(self, url, govde=None, basliklar=None, **_):   # ilan.gov.tr: bu testlerde ilan yok
        self.istekler.append(url)
        return {"result": {"ads": []}} if govde is not None else None

    def al(self, url, ikili=False, sessiz404=False, deneme_sayisi=3, zaman=40):
        self.istekler.append(url)
        for anahtar, v in self.sayfalar.items():
            if url.endswith(anahtar):
                return v
        return None


def calistir(kok: Path, sayfalar):
    k.DATA, k.MANUAL, k.SEEN, k.TAKIP = kok / "data.json", kok / "manual.json", kok / "seen.json", kok / "takip.json"
    k.FEED, k.OCR_DIR = kok / "feed.xml", kok / "ocr"
    ag = SahteAg(sayfalar)
    k.Ag = lambda: ag
    eski_argv = sys.argv
    sys.argv = ["x"]
    try:
        with patch.object(k.portallar, "tara"):
            k.main()
    finally:
        sys.argv = eski_argv
    return json.loads(k.DATA.read_text(encoding="utf-8")), ag


def tablo_resmi() -> bytes:
    """Resmî Gazete tablo sayfasına benzeyen bir resim (tablo okuma testi için)."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("L", (1226, 760), 255)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", 22)
    fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 22)
    y = 40
    for metin, font, x in [("İNŞAAT MÜHENDİSİ", fb, 450), ("Nitelik ve Özel Şartlar:", f, 150),
                           ("İnşaat Mühendisliği lisans programından mezun olmak.", f, 150),
                           ("2026 KPSS (B) grubunun KPSSP3 puan türünden en az 70 (yetmiş) puan almış olmak.", f, 150),
                           ("Birimi: Kişi", f, 150), ("Genel Müdürlük (Ankara) 3", f, 150), ("", f, 150),
                           ("BÜRO PERSONELİ", fb, 470), ("Nitelik ve Özel Şartlar:", f, 150),
                           ("Herhangi bir ön lisans programından mezun olmak.", f, 150),
                           ("2026 KPSS (B) grubunun KPSSP93 puan türünden en az 70 (yetmiş) puan almış olmak.", f, 150),
                           ("Birimi: Kişi", f, 150), ("Genel Müdürlük (Ankara) 2", f, 150)]:
        d.text((x, y), metin, fill=0, font=font)
        y += 40
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def ocr_testi():
    import os
    import subprocess
    try:
        diller = subprocess.run(["tesseract", "--list-langs"], capture_output=True, text=True).stdout.split()
    except Exception:
        diller = []
    if "tur" not in diller:
        print("ATLANDI tablo okuma testi (tesseract ya da Türkçe dil dosyası yok)")
        return
    k.bugun = lambda: dt.date(2026, 12, 14)
    kok = Path(tempfile.mkdtemp())
    manuel = [{"id": "kgm14", "kurum": "Karayolları Genel Müdürlüğü", "unvan": "Sözleşmeli personel", "kisi": None,
               "tur": "Sözleşmeli (4/B)", "req": [{"o": "Lisans", "pt": ["P3"], "min": 70}], "puan": "", "bas": "2026-12-03",
               "bit": "2026-12-17", "yer": "", "basvuru": None, "kaynak": "https://www.kgm.gov.tr/ilan", "mno": "90003",
               "kAd": "KGM", "sinav": "", "sartlar": [], "not": "", "pl": "kk", "sv": "Sınavsız"}]
    (kok / "manual.json").write_text(json.dumps({"ilanlar": manuel}, ensure_ascii=False), encoding="utf-8")
    sayfa = memurlar_sayfa("Karayolları Genel Müdürlüğü 5 sözleşmeli personel alacak", "17 Aralık 2026", "03 Aralık 2026 00:15",
                           "<p>2026 KPSS (B) grubu puan sıralaması esas alınarak sözleşmeli personel alınacaktır.</p>"
                           '<p><img src="/common/job/advert/documents/90003/1_000001.png"></p>')
    sf = {k.MEM_LISTE: '<a href="/ilan/90003/">Karayolları</a>', "/ilan/90003/": sayfa, "/advert/documents/90003/1_000001.png": tablo_resmi()}
    v, ag = calistir(kok, sf)
    x = next(i for i in v["ilanlar"] if i["id"] == "kgm14")
    kd = {z["ad"]: z for z in x.get("kadrolar", [])}
    kontrol("Elle girilen ilan tablo resminden kadrolara ayrıldı",
            set(kd) == {"İnşaat Mühendisi", "Büro Personeli"} and kd["İnşaat Mühendisi"].get("kisi") == 3
            and kd["Büro Personeli"].get("o") == "Önlisans" and x.get("kisi") == 5, x.get("kadrolar"))
    kontrol("Tablo metni saklandı ve RSS beslemesi yazıldı", (kok / "ocr" / "90003.txt").exists()
            and "<rss" in (kok / "feed.xml").read_text(encoding="utf-8") and "kgm14" in (kok / "feed.xml").read_text(encoding="utf-8"))
    kontrol("Kadro şartı tablodan okundu", kd.get("İnşaat Mühendisi", {}).get("kosul", {}).get("bolum") == ["İnşaat Mühendisliği"])
    v2, ag2 = calistir(kok, sf)
    kontrol("Aynı sürümle ikinci çalışmada resim yeniden okunmadı", not any("documents" in u for u in ag2.istekler))
    shutil.rmtree(kok)

    # Süre dolduğu için resimler okunamazsa ilan "okundu" sayılmaz, sonraki çalışmada yeniden denenir
    kok = Path(tempfile.mkdtemp())
    (kok / "manual.json").write_text(json.dumps({"ilanlar": manuel}, ensure_ascii=False), encoding="utf-8")
    eski_sure = k.OCR_SURE
    k.OCR_SURE = -1
    v3, ag3 = calistir(kok, sf)
    x3 = next(i for i in v3["ilanlar"] if i["id"] == "kgm14")
    k.OCR_SURE = eski_sure
    with patch("time.time", return_value=time.time() + 4 * 3600):
        v4, ag4 = calistir(kok, sf)
    x4 = next(i for i in v4["ilanlar"] if i["id"] == "kgm14")
    kontrol("Süre dolunca kadro yok, ertesi çalışmada resim okunup kadrolar geldi",
            not x3.get("kadrolar") and any("documents" in u for u in ag4.istekler) and len(x4.get("kadrolar", [])) == 2,
            (x3.get("kadrolar"), x4.get("kadrolar")))
    shutil.rmtree(kok)


def main():
    # --- birim testleri
    y = dt.date(2026, 12, 14)
    kontrol("15 gün kuralı", k.bitis_bul(GAZI_RG, y) == dt.date(2026, 12, 29), k.bitis_bul(GAZI_RG, y))
    kontrol("Tarih aralığı", k.bitis_bul(AKADEMIK_RG, y) == dt.date(2026, 12, 28), k.bitis_bul(AKADEMIK_RG, y))
    kontrol("İş günü sayımı", k.bitis_bul("yayımı tarihinden itibaren 10 iş günü içinde başvuru", y) == dt.date(2026, 12, 28))
    kontrol("Son başvuru tarihi satırı", k.bitis_bul("Son başvuru tarihi: 31 Aralık 2026 saat 17.00", y) == dt.date(2026, 12, 31))
    kontrol("Kurum adı", k.rg_kurum("Gazi Üniversitesi\n  Rektörlüğünden:") == "Gazi Üniversitesi")
    kontrol("Kurum adı 2", k.rg_kurum("Cumhurbaşkanlığı Siber Güvenlik Başkanlığından:") == "Cumhurbaşkanlığı Siber Güvenlik Başkanlığı")
    kontrol("Aynı kurum", k.benzer("Cumhurbaşkanlığı Siber Güvenlik Başkanlığı", "Siber Güvenlik Başkanlığı"))
    kontrol("Farklı kurum", not k.cok_benzer("Ankara Üniversitesi", "Ankara Hacı Bayram Veli Üniversitesi ilanında süre uzatıldı"))
    l = k.rg_ilan_linkleri(CESITLI_14, "https://www.resmigazete.gov.tr/ilanlar/eskiilanlar/2026/12/20261214-4.htm")
    kontrol("RG bağlantıları", [x[0] for x in l] == ["20261214-4-1", "20261214-4-2", "20261214-4-8"] and
            l[2][2] == "https://www.resmigazete.gov.tr/ilanlar/eskiilanlar/2026/12/20261214-4-8.pdf" and
            l[0][1] == "Cumhurbaşkanlığı Siber Güvenlik Başkanlığından:", l)
    metin = k.pdf_metin(pdf_yap(GAZI_RG))
    kontrol("PDF metni Türkçe okunuyor", "Rektörlüğünden".upper()[:5] in metin.upper() and "yayımlandığı" in metin, metin[:120])
    g = k.rg_ayristir("20261214-4-8", "Gazi Üniversitesi Rektörlüğünden:", metin, y, "u")
    kontrol("RG ilanı ayrıştı", g and (g["kurum"], g["kisi"], g["bit"][:10], g["pl"]) == ("Gazi Üniversitesi", 20, "2026-12-29", "sahsen"), g)
    kontrol("RG puan türleri", g and {r["o"]: r["pt"] for r in g["req"]}.get("Lisans") == ["P3"], g and g["req"])
    kontrol("Akademik RG atlandı", k.rg_ayristir("x", "Balıkesir Üniversitesi Rektörlüğünden:", AKADEMIK_RG, y, "u") is None)
    dz = k.duzeltme_ayristir("Gazi Üniversitesi", UZATMA_RG, "u", dt.date(2026, 12, 16))
    kontrol("Süre uzatma duyurusu", (dz["tip"], dz.get("yeniBit")) == ("sure", "2027-01-05"), dz)
    kontrol("Duyuru metni algılandı", k.DUZ_METIN.search(" ".join(k.kucuk(UZATMA_RG[:700]).split())))

    # --- uçtan uca: 1. gün (14 Aralık)
    kok = Path(tempfile.mkdtemp())
    manuel = [{"id": "siber255", "kurum": "Cumhurbaşkanlığı Siber Güvenlik Başkanlığı", "unvan": "Bilişim personeli",
               "kisi": 255, "tur": "Sözleşmeli (4/B)", "req": [{"o": "Lisans", "pt": ["P3"], "min": 70}], "puan": "",
               "bas": "2026-12-15", "bit": "2026-12-25 17:00", "yer": "", "basvuru": None,
               "kaynak": "https://ilan.memurlar.net/ilan/87233/", "kAd": "memurlar.net", "sinav": "", "sartlar": [],
               "not": "", "pl": "kk", "sv": "Sözlü sınav"},
              {"id": "sgk50", "kurum": "Sosyal Güvenlik Kurumu", "unvan": "Müfettiş yardımcısı", "kisi": 50,
               "tur": "Uzman / müfettiş yardımcısı", "req": [{"o": "Lisans", "pt": ["P48"], "min": 80}], "puan": "",
               "bas": "2026-12-07", "bit": "2026-12-18", "yer": "", "basvuru": None,
               "kaynak": "https://ilan.memurlar.net/ilan/86000/", "kAd": "memurlar.net", "sinav": "", "sartlar": [],
               "not": "", "pl": "edevlet", "sv": "Yazılı + sözlü"},
              {"id": "karatay9", "kurum": "Karatay Belediyesi", "unvan": "Zabıta memuru", "kisi": 9, "tur": "Kadrolu memur",
               "req": [{"o": "Önlisans", "pt": ["P93"], "min": 60}], "puan": "", "bas": "2026-12-14", "bit": "2026-12-18",
               "yer": "", "basvuru": None, "kaynak": "https://www.karatay.bel.tr/ilan", "kAd": "Karatay", "sinav": "",
               "sartlar": [], "not": "", "pl": "sahsen", "sv": "Sözlü / uygulamalı"}]
    (kok / "manual.json").write_text(json.dumps({"ilanlar": manuel}, ensure_ascii=False), encoding="utf-8")
    sayfalar = {
        k.MEM_LISTE: ARSIV_13,
        "/ilan/90001/gazi.html": GAZI_M, "/ilan/90002/iptal.html": IPTAL_M,
        "/ilan/86000/": SGK_M1, "/ilan/87233/": memurlar_sayfa("Siber", "25 Aralık 2026", "13 Aralık 2026 01:00", "<p>x</p>"),
        "/eskiler/2026/12/20261214.htm": GUN_SAYFASI.format(g="20261214"),
        "/ilanlar/eskiilanlar/2026/12/20261214-4.htm": CESITLI_14,
        "20261214-4-1.pdf": pdf_yap(SIBER_RG), "20261214-4-2.pdf": pdf_yap(AKADEMIK_RG), "20261214-4-8.pdf": pdf_yap(GAZI_RG),
    }
    v, ag = calistir(kok, sayfalar)
    ids = [x["id"] for x in v["ilanlar"]]
    kontrol("Kaynak durumu", v["durum"]["kaynaklar"] == {"memurlar.net": True, "Resmî Gazete": True, "ilan.gov.tr": True}, v["durum"])
    kontrol("Gazi tek kayıt (memurlar + RG birleşti)", sum(1 for x in v["ilanlar"] if "Gazi" in x["kurum"]) == 1, ids)
    gz = next((x for x in v["ilanlar"] if "Gazi" in x["kurum"]), {})
    kontrol("Gazi'ye Resmî Gazete linki eklendi", gz.get("kaynak2", "").endswith("20261214-4-8.pdf"), gz)
    kontrol("Siber elle girilen kayıtta kaldı, kopyası yok", ids.count("siber255") == 1 and not any(i.startswith("rg-20261214-4-1") for i in ids), ids)
    kontrol("Siber'e Resmî Gazete linki eklendi", next(x for x in v["ilanlar"] if x["id"] == "siber255").get("kaynak2", "").endswith("4-1.pdf"))
    kr = next(x for x in v["ilanlar"] if x["id"] == "karatay9")
    kontrol("İptal duyurusu bağlandı", kr.get("iptal") and kr["degisim"][0]["tip"] == "iptal", kr)
    kontrol("Akademik ilan eklenmedi", not any("Balıkesir" in x["kurum"] for x in v["ilanlar"]))
    kontrol("Yeni ilanlar bildirim için listelendi", set(v["durum"].get("yeniIdler", [])) >= {gz.get("id")} if gz.get("oto") else bool(v["durum"].get("yeniIdler")), v["durum"].get("yeniIdler"))
    kontrol("Gazi'nin ili bulundu", gz.get("il") == "Ankara", gz.get("il"))

    # --- 2. gün (16 Aralık): SGK sayfası değişti, Gazi'ye süre uzatma geldi
    k.bugun = lambda: dt.date(2026, 12, 16)
    sayfalar.update({
        "/ilan/86000/": SGK_M2,
        "/eskiler/2026/12/20261216.htm": GUN_SAYFASI.format(g="20261216"),
        "/ilanlar/eskiilanlar/2026/12/20261216-4.htm": CESITLI_16,
        "20261216-4-3.pdf": pdf_yap(UZATMA_RG),
    })
    with patch("time.time", return_value=time.time() + 2 * 86400):
        v, ag = calistir(kok, sayfalar)
    sgk = next(x for x in v["ilanlar"] if x["id"] == "sgk50")
    kontrol("SGK değişikliği yakalandı, yeni son gün işlendi",
            sgk["bit"][:10] == "2026-12-28" and sgk.get("bitEski") == "2026-12-18" and sgk["degisim"][0]["tip"] == "sure", sgk)
    gz = next((x for x in v["ilanlar"] if "Gazi" in x["kurum"]), {})
    kontrol("Gazi süre uzatması işlendi", gz.get("bit", "")[:10] == "2027-01-05" and gz.get("bitEski", "")[:10] == "2026-12-29", gz)
    kontrol("Gazi hâlâ tek kayıt", sum(1 for x in v["ilanlar"] if "Gazi" in x["kurum"]) == 1)
    kontrol("Görülen ilanlar tekrar indirilmedi", not any(u.endswith("4-8.pdf") for u in ag.istekler))

    # --- 3. çalışma: aynı gün tekrar; değişiklikler kaybolmamalı, çoğalmamalı
    v, ag = calistir(kok, sayfalar)
    gz = next((x for x in v["ilanlar"] if "Gazi" in x["kurum"]), {})
    sgk = next(x for x in v["ilanlar"] if x["id"] == "sgk50")
    kontrol("Bekleme süresinde Memurlar.net yeniden taranmadı", k.MEM_LISTE not in ag.istekler)
    kontrol("Tekrar çalışınca değişiklikler korunuyor", gz.get("bit", "")[:10] == "2027-01-05" and len(gz.get("degisim", [])) == 1
            and len(sgk["degisim"]) == 1 and gz.get("kaynak2"), (gz.get("degisim"), sgk.get("degisim")))
    shutil.rmtree(kok)

    # --- Resmî Gazete hiç yanıt vermezse: 3 denemeden sonra vazgeçer, memurlar.net sonucu yine yazılır
    kok = Path(tempfile.mkdtemp())
    (kok / "manual.json").write_text(json.dumps({"ilanlar": manuel}, ensure_ascii=False), encoding="utf-8")
    v, ag = calistir(kok, {k.MEM_LISTE: ARSIV_13, "/ilan/90001/gazi.html": GAZI_M, "/ilan/90002/iptal.html": IPTAL_M})
    rg_istek = [u for u in ag.istekler if "resmigazete" in u]
    kontrol("RG yanıt vermeyince 3 istekte bırakıldı", len(rg_istek) == 3, rg_istek)
    kontrol("RG erişilemedi ama liste yazıldı", v["durum"]["kaynaklar"] == {"memurlar.net": True, "Resmî Gazete": False, "ilan.gov.tr": True}
            and any("Gazi" in x["kurum"] for x in v["ilanlar"]) and v["durum"]["sonErisim"].get("memurlar.net"), v["durum"])
    shutil.rmtree(kok)

    ocr_testi()
    print("\nSONUÇ:", "hepsi geçti" if all(SONUC) else f"{SONUC.count(False)} test başarısız")
    sys.exit(0 if all(SONUC) else 1)


if __name__ == "__main__":
    main()
