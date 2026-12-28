"""Kurumların kendi duyuru panoları. Başlıklar aktif KPSS ilanı sayılmaz."""
import datetime as dt
import re
from urllib.parse import urljoin, urlsplit

ADALET = "Adalet Bakanlığı PGM"
CTE = "Ceza ve Tevkifevleri"
SAGLIK = "Sağlık Bakanlığı YHGM"
SBB = "Strateji ve Bütçe Başkanlığı"
CU = "Çukurova Üniversitesi"
ADANA = "Adana Büyükşehir Belediyesi"
ADALET_SEC = "#content1 .duyuru-ozet a[href]"
PANOLAR = {
    ADALET: ("https://pgm.adalet.gov.tr/Home", ADALET_SEC, "/Home/SayfaDetay/"),
    CTE: ("https://cte.adalet.gov.tr/", ADALET_SEC, "/Home/SayfaDetay/"),
    SAGLIK: ("https://yhgm.saglik.gov.tr/TR-10084/duyurular.html",
             "table.post_content_item tr[data-id] th a[href]", "/TR-"),
    SBB: ("https://www.sbb.gov.tr/tumu/", "article.post .entry-title a[href]", "/"),
    CU: ("https://personel.cu.edu.tr/posts/ilanlar", "a.search-results-links__title[href]", "/haber-detay/"),
    ADANA: ("https://www.adana.bel.tr/tr/duyuru", ".event-list-box h5 a[href]", "/tr/duyuru/"),
}
AYLAR = "ocak şubat mart nisan mayıs haziran temmuz ağustos eylül ekim kasım aralık".split()
ILGILI = re.compile(
    r"\b(kpss|ekpss|zabıta|itfaiye eri|işçi alım|memur alım|personel(?:i|in)? (?:al|istihdam|yerleştir|sözlü)"
    r"|sözleşmeli .{0,60}(?:alım|alına|sonuç|sınav|yerleştir|yedek)|(?:uzman|müfettiş|denetçi) yardımc)"
)
HARIC = re.compile(r"akademik personel|öğretim (üye|eleman|görevli)|ihale|görevde yükselme|naklen atama")


def tarih_bul(ad, a, gun):
    if ad == SAGLIK:  # Bu liste yayın tarihi içermiyor.
        return None
    try:
        if ad == SBB:
            return dt.date.fromisoformat(a.find_parent("article").select_one("span.updated").text.strip()[:10])
        if ad in (ADALET, CTE):
            kutu = a.find_parent(class_="duyuru-kutu-icerik")
            d, ay = kutu.select_one(".duyuru-tarih").get_text(" ", strip=True).split()
            m = next(i for i, s in enumerate(AYLAR, 1) if s.startswith(ay.lower()[:3]))
            return dt.date(gun.year - int(m > gun.month), m, int(d))
        kutu = a.parent.select_one("small") if ad == CU else a.find_parent(class_="event-list-box")
        t = kutu.get_text(" ", strip=True).replace("İ", "i").lower()
        m = re.match(r"(\d{1,2})\s+(\w+)\s+(?:\w+\s+)?(20\d\d)\b", t)
        if m:
            return dt.date(int(m[3]), AYLAR.index(m[2])+1, int(m[1]))
    except (StopIteration, ValueError, AttributeError):
        pass
    return None


def oku_pano(ad, oku, gun):
    adres, secici, onek = PANOLAR[ad]
    site = urlsplit(adres).netloc
    gorulen, haberler = set(), []
    for a in oku(adres).select(secici):
        baslik = " ".join(a.stripped_strings)
        baslik = " ".join(baslik.split())
        url = urlsplit(urljoin(adres, a["href"].strip()))
        if (url.netloc != site or url.scheme not in ("https", "http") or not url.path.startswith(onek)
                or len(url.path) <= len(onek) or not baslik or "\\" in url.path):
            continue
        link = url._replace(scheme="https", fragment="").geturl()
        if link in gorulen:
            continue
        gorulen.add(link)
        t = baslik.replace("İ", "i").replace("I", "ı").lower()
        if not ILGILI.search(t) or HARIC.search(t):
            continue
        tarih = tarih_bul(ad, a, gun)
        if tarih and not 0 <= (gun-tarih).days <= 60:
            continue
        tur = "Alım"
        if re.search("iptal|düzelt|değiş|uzat|güncelle", t):
            tur = "Değişiklik"
        elif re.search("sonuç|yedek|hak kazan|yerleşen|evrak|belge teslim", t):
            tur = "Sonuç"
        elif not re.search("alım|alınacak", t) and ("sınav" in t or "mülakat" in t):
            tur = "Sınav"
        haberler.append(dict(baslik=baslik[:360], url=link, tarih=tarih and tarih.isoformat(), tur=tur))
    if not gorulen:
        raise ValueError("Duyuru listesi okunamadı")
    return [], dict(duyurular=haberler[:15], incelenen=len(gorulen))
