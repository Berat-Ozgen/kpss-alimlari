#!/usr/bin/env python3
"""KPSS alımları – otomatik ilan toplayıcı.

Farklı kaynaklardan KPSS şartı geçen kamu personel ilanlarını toplar:
  1. www.memurlar.net son ilanlar listesi (kurum ilanlarının kopyaları)
  2. Resmî Gazete "Çeşitli İlânlar" bölümü (resmî PDF metinleri)
  3. ilan.gov.tr personel alımı ilanları (Basın İlan Kurumu portalı; Devlet Personel Başkanlığı
     kaynaklı resmî metinler, kadro tabloları gerçek HTML tablosu olarak)
  4. ÖSYM tercihleri, İŞKUR il sayıları ve izin verildiğinde Kariyer Kapısı (portallar.py)
Ayrıca açık ilanların sayfalarını yeniden kontrol eder; süre uzatma, iptal ve düzeltme
duyurularını ilgili ilana bağlar. Sonucu manual.json'daki elle girilmiş ilanlarla
birleştirip data.json'ı üretir. Takip bilgileri scraper/takip.json'da tutulur.

Çalıştırma:  python scraper/kpss_scraper.py          (son 3 günü tarar)
             GUN=7 python scraper/kpss_scraper.py    (son 7 günü tarar)
             python scraper/kpss_scraper.py --cevrimdisi   (ağa çıkmadan sadece birleştirir)
"""
import datetime as dt
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path
from urllib import robotparser
from urllib.parse import urljoin, urlsplit
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import portallar  # noqa: E402
import memurlar_aktar  # noqa: E402
import kosullar  # noqa: E402  (yaş, bölüm, cinsiyet, ehliyet şartları)
import iller  # noqa: E402  (ilanın ili)
import tablolar  # noqa: E402  (HTML kadro tabloları)

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data.json"
MANUAL = ROOT / "manual.json"
SEEN = ROOT / "scraper" / "seen.json"
TAKIP = ROOT / "scraper" / "takip.json"
FEED = ROOT / "feed.xml"
OCR_DIR = ROOT / "scraper" / "ocr"   # tablo resimlerinden okunan metinler (ayrıştırıcıyı geliştirmek için saklanır)
SITE = "https://berat-ozgen.github.io/kpss-alimlari/"

TZ = ZoneInfo("Europe/Istanbul")
BASE = "https://www.memurlar.net"
MEM_LISTE = BASE + "/son-dakika-ilanlar"
RG = "https://www.resmigazete.gov.tr"
UA = "kpss-alimlari-bot/1.0 (+https://github.com/Berat-Ozgen/kpss-alimlari)"
KK = "https://kariyerkapisi.gov.tr/isealim"
ILG = "https://www.ilan.gov.tr"
ILG_API = ILG + "/api/api/services/app"
# Portalın kendi arayüzünün gönderdiği başlıklar (bunlar olmadan API 403 verir)
ILG_BASLIK = {"Accept": "text/plain", "X-Requested-With": "XMLHttpRequest", "X-Request-Origin": "IGT-UI",
              "Referer": ILG + "/ilan/tum-ilanlar/personel-alimi?ats=5"}
ILG_VER = 2                                   # ilan.gov.tr ayrıştırıcı sürümü: artınca okunan ilanlar yeniden okunur
ILG_SURE = int(os.getenv("ILG_SURE", "240"))  # ilan.gov.tr'ye bir çalışmada ayrılan en fazla süre (sn)
GUN = int(os.getenv("GUN", "3"))          # kaç günlük arşiv taransın
EN_FAZLA = int(os.getenv("EN_FAZLA", "80"))  # bir çalışmada en fazla kaç ilan sayfası açılsın
BEKLE = float(os.getenv("BEKLE", "1.5"))  # istekler arası saniye (siteyi yormamak için)
AYRISTIRICI = 5                             # ayrıştırıcı sürümü: artınca açık ilanlar yeniden okunur
GUN_ILK = int(os.getenv("GUN_ILK", "30"))   # ilk çalışmada geriye dönük taranacak gün (hâlâ açık ilanlar için)
EN_FAZLA_ILK = int(os.getenv("EN_FAZLA_ILK", "200"))
OCR_SURE = int(os.getenv("OCR_SURE", "600"))  # tablo resimlerini okumaya ayrılan en fazla süre (sn)
RG_SURE = int(os.getenv("RG_SURE", "420"))  # Resmî Gazete'ye bir çalışmada ayrılan en fazla süre (sn)
KONTROL = int(os.getenv("KONTROL", "30"))
ARALIK_SAAT = float(os.getenv("ARALIK_SAAT", "3"))  # açık ilan sayfaları ve Resmî Gazete en sık bu kadar saatte bir okunur
KONTROL_SURE = int(os.getenv("KONTROL_SURE", "240"))  # açık ilanların yeniden kontrolüne ayrılan en fazla süre (sn)   # bir çalışmada en fazla kaç açık ilan yeniden kontrol edilsin
KAPANAN_SAKLA = 10                        # kapanan ilan kaç gün daha listede kalsın
OTO_NOT = "Bu ilan otomatik toplandı; puan, tarih ve şartları resmî ilan metninden kontrol et."
PLAN = "Kaynağa göre 20 dakika veya 3 saat arayla"

AYLAR = {"ocak": 1, "şubat": 2, "subat": 2, "mart": 3, "nisan": 4, "mayıs": 5, "mayis": 5,
         "haziran": 6, "temmuz": 7, "ağustos": 8, "agustos": 8, "eylül": 9, "eylul": 9,
         "ekim": 10, "kasım": 11, "kasim": 11, "aralık": 12, "aralik": 12}
AY_RE = "|".join(sorted(AYLAR, key=len, reverse=True))

# Başlıkta geçerse ilan değil, önceki bir ilana ait duyuru sayılır (memurlar.net başlıkları)
DUZ_BASLIK = re.compile(r"düzelt|iptal|süre(si)? uzat|uzatıl|ertele|değişiklik|zeyilname")
# Resmî Gazete metninin başında geçerse duyuru sayılır
DUZ_METIN = re.compile(r"düzeltme ilan|ilan(ı|ımız|ımızın)? iptal|iptal edil|süre(si)? uzat|uzatılmıştır|"
                       r"ertelen|değişiklik ilan|zeyilname")
ATLA = re.compile(r"öğretim (üyesi|elemanı|görevlisi)|araştırma görevlisi|yüksek ?lisans|doktora|"
                  r"işçi alacak|geçici .*işçi|ihale|satış|kiraya|burs|staj ilanı|lisansüstü|"
                  r"uzman erbaş|sözleşmeli er\b|sözleşmeli erbaş|astsubay|subay|harp okulu|askeri öğrenci")
# Metinde geçerse KPSS şartı yok demektir
KPSS_YOK = re.compile(r"kpss (şartı|puanı|puan şartı) (aranmaz|aranmayacak|istenmez)")


def kucuk(s: str) -> str:
    """Türkçe küçük harf (İ→i, I→ı)."""
    return s.replace("İ", "i").replace("I", "ı").lower()


def bugun() -> dt.date:
    return dt.datetime.now(TZ).date()


def log(*a):
    print(*a, flush=True)


# ----------------------------------------------------------------- ağ
class Ag:
    def __init__(self):
        import requests
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": UA, "Accept-Language": "tr-TR,tr;q=0.9"})
        self.sayac = 0
        self.hata = 0
        self.mem_yok = set()
        self.mem_hata = ""
        self.mem_bekle = 0
        self.mem_robots = None
        self.mem_linkler = {}

    def mem_ret(self, r):
        self.mem_hata = f"HTTP {r.status_code}"
        if r.status_code == 429:
            deger = r.headers.get("Retry-After", "")
            try:
                self.mem_bekle = (time.time() + int(deger) if deger.isdigit()
                                  else parsedate_to_datetime(deger).timestamp())
            except (ValueError, TypeError, OverflowError):
                pass

    def al(self, url: str, ikili: bool = False, sessiz404: bool = False, deneme_sayisi: int = 3, zaman=40):
        """Sayfayı metin (ikili=True ise bayt) olarak döndürür; alınamazsa None."""
        mem = url.startswith(BASE + "/")
        if mem and (self.mem_hata or not self.mem_robots or not self.mem_robots.can_fetch(UA, url)):
            if not self.mem_hata:
                self.mem_hata = "robots.txt izin vermedi"
                self.hata += 1
            return None
        for deneme in range(deneme_sayisi):
            try:
                time.sleep(BEKLE if self.sayac else 0)
                self.sayac += 1
                r = self.s.get(url, timeout=zaman)
                if r.status_code == 200:
                    if ikili:
                        return r.content
                    m = re.search(rb"charset=[\"']?([\w-]+)", r.content[:3000])
                    enc = m.group(1).decode("ascii") if m else (r.encoding or r.apparent_encoding or "utf-8")
                    try:
                        return r.content.decode(enc, errors="replace")
                    except LookupError:
                        return r.content.decode("utf-8", errors="replace")
                if mem and r.status_code in (404, 410):
                    self.mem_yok.add(url)
                if r.status_code == 404 and sessiz404:
                    return None
                log(f"  ! {url} -> HTTP {r.status_code}")
                if mem and r.status_code in (401, 403, 429):
                    self.mem_ret(r)
                    break
                if mem and url == MEM_LISTE and r.status_code == 404:
                    self.mem_hata = "HTTP 404 (liste adresini kontrol et)"
                if r.status_code in (403, 404, 410):
                    break
            except Exception as e:  # ağ hatası
                log(f"  ! {url} -> {type(e).__name__}: {e}")
            if deneme + 1 < deneme_sayisi:
                time.sleep(3 * (deneme + 1))
        self.hata += 1
        return None

    def json_al(self, url: str, govde=None, basliklar=None, deneme_sayisi: int = 2, zaman=(10, 40)):
        """JSON API isteği (govde verilirse POST). Alınamazsa None."""
        for deneme in range(deneme_sayisi):
            try:
                time.sleep(BEKLE if self.sayac else 0)
                self.sayac += 1
                if govde is None:
                    r = self.s.get(url, headers=basliklar, timeout=zaman)
                else:
                    h = dict(basliklar or {}, **{"Content-Type": "application/json-patch+json"})
                    r = self.s.post(url, data=json.dumps(govde), headers=h, timeout=zaman)
                if r.status_code == 200:
                    return r.json()
                log(f"  ! {url} -> HTTP {r.status_code}")
                if r.status_code in (401, 403, 404, 410):
                    break
            except Exception as e:
                log(f"  ! {url} -> {type(e).__name__}: {e}")
            if deneme + 1 < deneme_sayisi:
                time.sleep(3 * (deneme + 1))
        self.hata += 1
        return None


def robots_izin(ag):
    """İzin doğrulanamazsa bu turda sadece Memurlar.net'i durdur."""
    ag.mem_hata, ag.mem_bekle, ag.mem_linkler = "", 0, {}
    try:
        ag.sayac += 1
        r = ag.s.get(BASE + "/robots.txt", timeout=25)
        if r.status_code != 200:
            ag.mem_ret(r)
            ag.mem_hata = "robots.txt " + ag.mem_hata
        elif "<html" in r.text.lower():
            ag.mem_hata = "robots.txt yerine HTML geldi"
        else:
            ag.mem_robots = robotparser.RobotFileParser()
            ag.mem_robots.parse(r.text.splitlines())
            if ag.mem_robots.can_fetch(UA, MEM_LISTE):
                return True
            ag.mem_hata = "robots.txt listeye izin vermedi"
    except Exception as e:
        ag.mem_hata = "robots.txt okunamadı (" + type(e).__name__ + ")"
    ag.hata += 1
    return False


def tarih_kelime(g, ay, y):
    m = AYLAR.get(kucuk(ay))
    try:
        return dt.date(int(y), m, int(g)) if m else None
    except ValueError:
        return None


def tarih_sayi(g, a, y):
    try:
        return dt.date(int(y), int(a), int(g))
    except ValueError:
        return None


def arsiv_linkleri(html: str, linkler=None) -> dict:
    """İlan numarasına göre başlık ve güvenilir detay adresini sakla."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    out = {}
    liste = soup.select_one(".card-timeline") or soup
    for a in liste.find_all("a", href=True):
        try:
            u = urlsplit(urljoin(BASE + "/", a["href"]))
        except ValueError:
            continue
        m = re.fullmatch(r"/ilan/(\d+)/(?:[^/]+\.html)?", u.path)
        if not m or u.scheme != "https" or u.netloc not in ("www.memurlar.net", "ilan.memurlar.net"):
            continue
        no = m.group(1)
        t = " ".join(a.get_text(" ", strip=True).split())
        if len(t) > len(out.get(no, "")):
            out[no] = t
            if linkler is not None:
                linkler[no] = BASE + u.path
    return out


def _icerik(soup, tam: str) -> str:
    for sec in ({"data-article-body": True}, {"itemprop": "articleBody"}):
        el = soup.find(attrs=sec)
        if el and (el.has_attr("data-article-body") or len(el.get_text(strip=True)) > 300):
            return el.get_text("\n")
    art = soup.find("article")
    if art and len(art.get_text(strip=True)) > 300:
        return art.get_text("\n")
    # Yedek: "İlan Giriş" satırından sonra, sayfa altındaki "Memurlar.Net" satırına kadar
    i = tam.find("İlan Giriş")
    if i >= 0:
        i = tam.find("\n", i) + 1 or i  # "İlan Giriş" satırının kendisini alma
    j = tam.find("\nMemurlar.Net", i + 1) if i >= 0 else -1
    if i >= 0:
        return tam[i: j if j > i else i + 20000]
    return tam[:20000]


def _satirlar(metin: str):
    for s in re.split(r"\n+|(?<=[.;])\s+(?=[A-ZÇĞİÖŞÜ0-9a-z])", metin):
        s = " ".join(s.split())
        if 12 <= len(s) <= 600:
            yield s


def _kisalt(s: str, n=220) -> str:
    return s if len(s) <= n else s[: n - 1].rsplit(" ", 1)[0] + "…"




# ----------------------------------------------------------------- yardımcılar (tarih, kurum adı)
def tarihler(t: str):
    """Metindeki tarihleri (tarih, konum) olarak sırayla döndürür. '15-29 Aralık 2026' iki tarih sayılır."""
    out = []
    for m in re.finditer(r"(\d{1,2})[./](\d{1,2})[./](\d{4})", t):
        d = tarih_sayi(*m.groups())
        if d:
            out.append((d, m.start()))
    for m in re.finditer(rf"(\d{{1,2}})(?:\s*[-–]\s*(\d{{1,2}}))?\s+({AY_RE})\s+(\d{{4}})", t):
        g1, g2, ay, y = m.groups()
        for g in (g1, g2):
            if g:
                d = tarih_kelime(g, ay, y)
                if d:
                    out.append((d, m.start()))
    return sorted(out, key=lambda x: x[1])


def _cumleler(t: str):
    return [c for c in re.split(r"(?<=[.;])\s+|\n\s*\n", t) if c.strip()]


def bitis_bul(metin: str, yayin: dt.date):
    """İlan metninden son başvuru gününü bulur (yayın tarihine göre makul aralıkta)."""
    t = " ".join(kucuk(metin).split())
    ok = lambda d: d and yayin - dt.timedelta(days=3) <= d <= yayin + dt.timedelta(days=90)
    # 1) "son başvuru tarihi ..."
    for m in re.finditer(r"son başvuru (tarihi|günü)", t):
        for d, _ in tarihler(t[m.end(): m.end() + 90]):
            if ok(d):
                return d
    # 2) "ilanın Resmî Gazete'de yayımı tarihinden itibaren 15 (on beş) gün içinde"
    m = re.search(r"yayı[mn]\w*\s+(?:tarih|gün)\w*\s+(?:itibaren|başlamak üzere)\s+(\d{1,2})\s*(?:\([^)]{1,25}\)\s*)?(iş\s+)?gün", t)
    if m:
        n = int(m.group(1))
        if m.group(2):  # iş günü: hafta sonlarını atla
            d, say = yayin, 0
            while say < n:
                d += dt.timedelta(days=1)
                if d.weekday() < 5:
                    say += 1
            return d
        return yayin + dt.timedelta(days=n)
    # İtiraz ve sınav takviminden önce açıkça belirtilen başvuru aralığını kullan.
    for c in _cumleler(t):
        if re.search(r"başvurularını\s+\d{1,2}[./]", c) and "kadar" in c:
            aralik = [d for d, _ in tarihler(c) if ok(d)]
            if len(aralik) == 2:
                return aralik[1]
    # 3) Başvuru tarihlerini veren cümlelerdeki en geç tarih
    adaylar = []
    # cümleler ve (madde madde yazılmış metinlerde cümle virgülle sürüp gittiği için) satırlar
    parcalar = _cumleler(t) + [" ".join(kucuk(s).split()) for s in metin.split("\n") if len(s.strip()) > 20]
    for c in parcalar:
        if "başvuru" in c and re.search(r"arasında|kadar|tarihleri|son gün|bitiş|sona er|bitecek", c) and "sınav" not in c:
            adaylar += [d for d, _ in tarihler(c) if ok(d)]
    return max(adaylar) if adaylar else None


GENEL = set("""t.c tc genel müdürlüğü başkanlığı bakanlığı rektörlüğü üniversitesi il ili ilçe belediye belediyesi
kurumu kurulu işletmesi ajansı cumhurbaşkanlığı ve bölge daire dairesi kamu personel personeli alımı alım alımında
alacak ilanı ilanında ilanının ilanları sözleşmeli türkiye türk aş merkezi idaresi valiliği kaymakamlığı
komutanlığı iptal edildi süre süresi uzatıldı uzatıldığı düzeltme ertelendi erteleme değişiklik yapıldı duyuru
duyurusu kadro kadrolu memur yapacak ilişkin hakkında sınav sınavı tarihi tarihleri başvuru başvuruları son yeni
kişi istihdam edecek için olarak ile""".split())


def anahtar(s: str) -> set:
    """Kurum adından karşılaştırma için ayırt edici kelimeler."""
    out = set()
    for w in re.sub(r"[^\wçğıöşü]+", " ", kucuk(s or "")).split():
        if w.isdigit() or len(w) < 3:
            continue
        if len(w) > 6:
            w = re.sub(r"(n?(dan|den)|nın|nin|nun|nün)$", "", w)
        if w not in GENEL:
            out.add(w)
    return out


def benzer(a: str, b: str, esik: float = 0.75) -> bool:
    """Kısa olan adın kelimelerinin çoğu uzun olanda da geçiyorsa aynı kurum sayılır."""
    A, B = anahtar(a), anahtar(b)
    return bool(A and B) and len(A & B) / min(len(A), len(B)) >= esik


def cok_benzer(a: str, b: str) -> bool:
    """Duyuru eşleştirmesi için daha sıkı ölçü (Jaccard)."""
    A, B = anahtar(a), anahtar(b)
    return bool(A and B) and len(A & B) / len(A | B) >= 0.6


def tarih_str(s) -> dt.date:
    return dt.date.fromisoformat(str(s)[:10])


def ayni_ilan(x: dict, y: dict) -> bool:
    """Farklı kaynaklardan gelen aynı ilan mı? (aynı kurum, son günleri ve başlangıçları yakın)"""
    try:
        yakin = abs((tarih_str(x["bit"]) - tarih_str(y["bit"])).days) <= 2 and \
                abs((tarih_str(x["bas"]) - tarih_str(y["bas"])).days) <= 7
    except (KeyError, ValueError):
        return False
    # Eski kayıtta itiraz günü son başvuru sanılmış olabilir. Uzak tarihleri
    # yalnız kaynaklar farklı ve kadro, sayı, başlangıç birebir aynıysa eşleştir.
    if not yakin and ((ilan_no(x.get("kaynak")) and _resmi_mi(y.get("kaynak"))) or
                      (ilan_no(y.get("kaynak")) and _resmi_mi(x.get("kaynak")))):
        yakin = (x.get("oto") and y.get("oto") and x.get("kisi") and x["kisi"] == y.get("kisi")
                 and x.get("unvan") not in (None, "", "Ayrıntılar ilan metninde")
                 and x["unvan"] == y.get("unvan") and tarih_str(x["bas"]) == tarih_str(y["bas"])
                 and abs((tarih_str(x["bit"]) - tarih_str(y["bit"])).days) <= 31)
    return bool(yakin and benzer(x.get("kurum", ""), y.get("kurum", "")))


def parmak_izi(metin: str):
    """Metindeki önemli bilgilerin (tarihler, taban puanlar) özeti; değişiklik tespiti için."""
    t = kucuk(metin)
    ds = sorted({d.isoformat() for d, _ in tarihler(t)})
    mins = sorted(set(re.findall(r"en az\s*(\d{2})", t)))
    return hashlib.sha1(json.dumps([ds, mins]).encode()).hexdigest()[:12], ds


def tr_tarih(d) -> str:
    d = tarih_str(d)
    ad = [k for k, v in AYLAR.items() if v == d.month and not k.isascii()] or [k for k, v in AYLAR.items() if v == d.month]
    return f"{d.day} {ad[0].capitalize()} {d.year}"


def _ortak(baslik_tur: str, tl: str, icerik: str, giris: dt.date, bit: dt.date, ags: bool) -> dict:
    """İki kaynak için ortak alanlar: tür, puan, öğrenim, başvuru yeri, seçim, tarihler, şartlar."""
    # Tür
    kb = kucuk(baslik_tur)
    if ags:
        tur = "Öğretmen (MEB-AGS)"
    elif re.search(r"(uzman|müfettiş|denetçi|denetmen|kontrolör|stajyer)\w*\s+(yardımcı|kontrolör)|kontrolör", kb):
        tur = "Uzman / müfettiş yardımcısı"
    elif "sözleşmeli" in kb or "4/b" in tl[:4000]:
        tur = "Sözleşmeli (4/B)"
    else:
        tur = "Kadrolu memur"

    # Puan türleri ve asgari puan
    pts = set()
    for n in re.findall(r"kpss\s*-?\s*p\s*\(?\s*(\d{1,2})\s*\)?", tl):
        k = int(n)
        if 1 <= k <= 48 or k in (93, 94):
            pts.add(f"P{k}")
    mins = [int(x) for x in re.findall(r"en az\s*(\d{2})(?:[.,]\d+)?\s*(?:\([^)]{0,20}\)\s*)?puan", tl)]
    mins += [int(x) for x in re.findall(r"(\d{2})(?:[.,]\d+)?\s*(?:\([^)]{0,20}\)\s*)?(?:ve üzeri|veya üzeri) puan", tl)]
    mins = [x for x in mins if 40 <= x <= 100]
    enaz = min(mins) if mins else None

    # Öğrenim düzeyleri
    lv = []
    if "P94" in pts or re.search(r"ortaöğretim|lise mezun|lise veya dengi|lise ve dengi|\(lise\)", tl):
        lv.append("Lise")
    if "P93" in pts or re.search(r"ön ?lisans", tl):
        lv.append("Önlisans")
    if any(p not in ("P93", "P94") for p in pts) or re.search(r"(?<!ön)(?<!ön )lisans (mezun|düzey|program)|fakülte|dört yıllık|4 yıllık", tl):
        lv.append("Lisans")
    if ags:
        req = [{"o": "Lisans", "pt": ["AGS"], "min": enaz or 50}]
    else:
        lv = lv or ["Lisans", "Önlisans", "Lise"]
        a_grup = sorted([p for p in pts if p not in ("P93", "P94")], key=lambda p: int(p[1:]))
        ptl = {"Lise": ["P94"] if "P94" in pts else ["*"],
               "Önlisans": ["P93"] if "P93" in pts else ["*"],
               "Lisans": a_grup or ["*"]}
        cumleler = re.split(r"(?<=[.;])\s+|\n", tl)

        def seviye_min(pl_):
            v = []
            for c in cumleler:
                if any(re.search(r"kpss\s*-?\s*p\s*\(?\s*" + p[1:] + r"\b", c) for p in pl_ if p != "*"):
                    v += [int(x) for x in re.findall(r"en az\s*(\d{2})", c) if 40 <= int(x) <= 100]
            return min(v) if v else enaz
        req = [{"o": o, "pt": ptl[o], "min": seviye_min(ptl[o])} for o in ("Lisans", "Önlisans", "Lise") if o in lv]

    # Başvuru yeri
    if "kariyer kapısı" in tl or "kariyerkapisi" in tl:
        pl, basvuru, yer = "kk", KK, "Kariyer Kapısı (e-Devlet ile giriş)"
    elif "akademibasvuru" in tl:
        pl, basvuru, yer = "meb", "https://akademibasvuru.meb.gov.tr", "MEB Akademi başvuru sistemi"
    elif "ais.osym" in tl or re.search(r"ösym.{0,60}başvuru|başvuru.{0,60}ösym", tl):
        pl, basvuru, yer = "osym", "https://ais.osym.gov.tr", "ÖSYM Aday İşlemleri Sistemi"
    elif re.search(r"şahsen|elden teslim|posta (ile|yoluyla) yapılan başvurular kabul", tl) and "e-devlet" not in tl:
        pl, basvuru, yer = "sahsen", None, "Şahsen – adres ilan metninde"
    elif "e-devlet" in tl or "turkiye.gov.tr" in tl:
        pl, basvuru, yer = "edevlet", "https://www.turkiye.gov.tr", "e-Devlet üzerinden"
    else:
        pl, basvuru, yer = "diger", None, "İlan metninde"

    # Seçim şekli
    if re.search(r"sınav yapılmaksızın|sınav yapılmadan|sınavsız|mülakatsız|mülakat yapılmaksızın", tl):
        sv = "Sınavsız"
    elif ags:
        sv = "AGS puanıyla"
    else:
        yaz = re.search(r"yazılı (ve/veya |ve |veya )?(sözlü )?sınav", tl)
        soz = re.search(r"sözlü (ve/veya |ve |veya )?(uygulamalı )?sınav|(ve|veya) sözlü sınav", tl)
        uyg = re.search(r"uygulamalı (ve/veya |ve |veya )?(sözlü )?sınav|ve uygulamalı sınav", tl)
        sv = ("Yazılı + sözlü" if yaz and soz else "Sözlü + uygulamalı" if soz and uyg else
              "Sözlü sınav" if soz else "Yazılı sınav" if yaz else "Sözlü / uygulamalı" if uyg else "İlan metninde")

    # Başvuru başlangıcı: metindeki tarihlerden, ilan girişi ile son gün arasındaki en erken olan
    adaylar = []
    for g, a, y in re.findall(r"(\d{1,2})[./](\d{1,2})[./](\d{4})", icerik):
        d = tarih_sayi(g, a, y)
        if d:
            adaylar.append(d)
    for g, a, y in re.findall(rf"(\d{{1,2}})\s+({AY_RE})\s+(\d{{4}})", kucuk(icerik)):
        d = tarih_kelime(g, a, y)
        if d:
            adaylar.append(d)
    adaylar = [d for d in adaylar if giris - dt.timedelta(days=5) <= d <= bit]
    bas = min(adaylar) if adaylar else min(giris, bit)
    bit_s = bit.isoformat()
    for desen in (f"{bit.day:02d}[./]{bit.month:02d}[./]{bit.year}", f"{bit.day}[./]{bit.month}[./]{bit.year}"):
        m = re.search(desen + r"(?:(?!\d{1,2}[./]\d{1,2}[./]\d{4}).){0,30}?saat\s*(\d{1,2})[:.](\d{2})", icerik, re.S)
        if m and int(m.group(1)) < 24:
            bit_s += f" {int(m.group(1)):02d}:{m.group(2)}"
            break

    # Şartlardan öne çıkanlar ve sınav satırı
    sartlar, sinav = [], ""
    for s in _satirlar(icerik):
        ks = kucuk(s)
        if (not sinav and "sınav" in ks and "başvuru" not in ks and "yaş" not in ks and
                re.search(r"\d{1,2}[./]\d{1,2}[./]20[2-9]\d|\d{1,2}(-\d{1,2})?\s+(" + AY_RE + r")\s+20[2-9]\d", ks)):
            sinav = _kisalt(s)
        if re.search(r"yaşını (doldurmamış|tamamlamış)|doğumlu|en az \d{2}|sürücü belgesi|güvenlik soruşturması|\bboy\b|boy-kilo|mezun olmak", ks):
            k = _kisalt(s)
            if k not in sartlar:
                sartlar.append(k)
        if len(sartlar) >= 5:
            break

    puan = ("Puan türü: " + ", ".join(sorted(pts, key=lambda p: int(p[1:]))) if pts else "Puan türü ilan metninde") + \
           (f"; en az {enaz} puan." if enaz else "; taban puan ilan metninde.")
    if ags:
        puan = f"MEB-AGS'de en az {enaz or 50} puan."

    return {"tur": tur, "req": req, "puan": puan, "bas": bas.isoformat(), "bit": bit_s, "yer": yer,
            "basvuru": basvuru, "sinav": sinav or sv, "sartlar": sartlar or ["Şartlar için ilan metnini oku."],
            "pl": pl, "sv": sv}


def ocr_kaydet(no: str, metin: str):
    if metin and metin.strip():
        OCR_DIR.mkdir(exist_ok=True)
        (OCR_DIR / f"{no}.txt").write_text(metin, encoding="utf-8")


def rss(veri: dict) -> str:
    """Yeni ilanları takip etmek için RSS beslemesi (son 40 ilan, eklenme sırasına göre)."""
    from email.utils import format_datetime
    from xml.sax.saxutils import escape as e
    ilanlar = sorted(veri.get("ilanlar", []), key=lambda x: (str(x.get("bas", "")), x["id"]), reverse=True)[:40]
    ogeler = []
    for x in ilanlar:
        try:
            t = dt.datetime.fromisoformat(str(x.get("bas"))[:10]).replace(hour=9, tzinfo=TZ)
        except ValueError:
            t = dt.datetime.now(TZ)
        aciklama = (f"{x.get('kisi') or '?'} kişi · {x.get('tur', '')} · son başvuru {x.get('bit', '')[:10]}"
                    + (f" · {x['il']}" if x.get("il") else "") + f" · {x.get('puan', '')}")
        ogeler.append(f"<item><title>{e(x.get('kurum', '') + ' – ' + x.get('unvan', ''))}</title>"
                      f"<link>{e(SITE + '#ilan-' + x['id'])}</link><guid isPermaLink=\"false\">{e(x['id'])}</guid>"
                      f"<pubDate>{format_datetime(t)}</pubDate><description>{e(aciklama)}</description></item>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>KPSS alımları</title>'
            f"<link>{SITE}</link><description>Her gün güncellenen KPSS'li kamu personel ilanları</description>"
            f"<language>tr</language>{''.join(ogeler)}</channel></rss>\n")


def ilan_ayristir(no: str, html: str, baslik_ipucu: str = "", ek: str = ""):
    """Bir ilan sayfasını data.json kaydına çevirir. KPSS'li değilse None."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    for t in soup(["script", "style", "noscript"]):
        t.decompose()
    # Yan sütundaki farklı ilanların son başvuru tarihlerini karıştırma.
    baslik_alani = soup.select_one("article header") if soup.select_one("[data-article-body]") else None
    tam = (baslik_alani or soup).get_text("\n")
    tam = re.sub(r"[ \t\xa0]+", " ", tam)

    h1 = soup.find("h1")
    baslik = " ".join((h1.get_text(" ", strip=True) if h1 else "").split())
    if not baslik:
        tt = soup.title.get_text(strip=True) if soup.title else baslik_ipucu
        baslik = re.split(r"\s+[-|–]\s+Memurlar", tt)[0].strip()
    baslik = baslik or baslik_ipucu
    if not baslik:
        return None

    icerik = _icerik(soup, tam)
    tum = icerik + ("\n" + ek if ek else "")   # ek: ilan içindeki tablo resimlerinden okunan metin
    tl = kucuk(baslik + "\n" + tum)

    # KPSS (ya da öğretmenlik için MEB-AGS) şartı var mı?
    ags = "akademi giriş sınavı" in tl
    if not (re.search(r"kpss|kamu personel[i]? seçme sınav", tl) or ags):
        return None
    if ATLA.search(kucuk(baslik)) or KPSS_YOK.search(tl):
        return None

    # Son başvuru tarihi (memurlar.net özet satırı) ve ilan giriş tarihi
    bit = None
    m = re.search(rf"son başvuru tarihi\s*:?\s*(\d{{1,2}})\s*({AY_RE})\s*(\d{{4}})", kucuk(tam))
    if m:
        bit = tarih_kelime(*m.groups())
    if not bit:
        m = re.search(r"son başvuru tarihi[^\d]{0,30}(\d{1,2})[./](\d{1,2})[./](\d{4})", kucuk(tam))
        if m:
            bit = tarih_sayi(*m.groups())
    giris = None
    m = re.search(rf"ilan giriş\s*:\s*(\d{{1,2}})\s*({AY_RE})\s*(\d{{4}})", kucuk(tam))
    if m:
        giris = tarih_kelime(*m.groups())
    giris = giris or bugun()
    if not bit:
        bit = bitis_bul(icerik, giris)
    if not bit:
        return None

    # Kurum, kişi sayısı, unvan (başlıktan)
    kurum, kisi, unvan = baslik, None, "Ayrıntılar ilan metninde"
    m = re.match(r"(.+?)[,]?\s+(\d{1,3}(?:\.\d{3})*|\d+)\s+(.+?)\s+(alacak|alımı yapacak|istihdam edecek|alım ilanı)\b",
                 baslik, re.I)
    if m:
        kurum = re.sub(r"\s+sınavsız$", "", m.group(1).strip(" ,"), flags=re.I)
        kisi = int(m.group(2).replace(".", ""))
        u = m.group(3).strip()
        unvan = (u[:1].replace("i", "İ").upper() + u[1:]) if u else unvan

    alan = _ortak(baslik, tl, icerik, giris, bit, ags)
    alan["kosul"] = kosullar.cikar(baslik + ".\n" + tum, alan["bit"])
    kd = kosullar.kadrolar(tum, alan["bit"])
    if kd:
        alan["kadrolar"] = kd
        alan["req"] = req_kadrolardan(kd, alan["req"])
        if kisi is None and sum(k.get("kisi", 0) for k in kd):
            kisi = sum(k.get("kisi", 0) for k in kd)
    alan["il"] = iller.bul(kurum, tum)
    return {"id": f"m{no}", "kurum": kurum, "unvan": unvan, "kisi": kisi, **alan,
            "kaynak": f"{BASE}/ilan/{no}/", "kAd": "memurlar.net", "not": OTO_NOT, "oto": True,
            "ver": AYRISTIRICI, **({"ocr": True} if ek else {})}


def req_kadrolardan(kd: list, eski: list) -> list:
    """Kadro bazında bulunan puan türü ve taban puanlarından öğrenim düzeyi başına özet."""
    sira = {"Lisans": 0, "Önlisans": 1, "Lise": 2}
    duz = {}
    for k in kd:
        if not k.get("o"):
            continue
        d = duz.setdefault(k["o"], {"pt": set(), "min": []})
        d["pt"].update(k.get("pt") or [])
        if k.get("min"):
            d["min"].append(k["min"])
    if not duz:
        return eski
    out = []
    for o in sorted(duz, key=lambda o: sira.get(o, 9)):
        pts = sorted(duz[o]["pt"], key=lambda p: int(p[1:])) or ["*"]
        out.append({"o": o, "pt": pts, "min": min(duz[o]["min"]) if duz[o]["min"] else None})
    return out


def memurlar_resimleri(html: str) -> list:
    """İlanın kendi belge sayfaları (Resmî Gazete tablolarının resimleri)."""
    out = []
    for m in re.finditer(r"""src=["']([^"']*/advert/documents/[^"']+\.(?:jpe?g|png|gif))["']""", html, re.I):
        u = urljoin(BASE + "/", m.group(1))
        if u not in out:
            out.append(u)
    return out[:10]


class OCR:
    """Tablo resimlerini tesseract ile metne çevirir (kuruluysa). Süre sınırlı."""
    def __init__(self, ag):
        import shutil
        import subprocess
        self.ag, self.bas, self.sp = ag, time.monotonic(), subprocess
        self.harcanan = 0.0   # yalnızca tablo okumaya harcanan süre
        self.var = shutil.which("tesseract") is not None
        self.dil = "eng"
        if self.var:
            try:
                d = subprocess.run(["tesseract", "--list-langs"], capture_output=True, text=True, timeout=20)
                self.dil = "tur" if "tur" in (d.stdout + d.stderr).split() else "eng"
            except Exception:
                self.var = False
        self.sayfa = 0
        self.eksik = False   # son okumada okunamayan resim kaldı mı (süre doldu / indirilemedi)

    def oku(self, urls: list) -> str:
        self.eksik = False
        if not self.var or not urls:
            return ""
        parcalar = []
        for u in urls:
            if self.harcanan > OCR_SURE:
                log("  Tablo okuma süresi doldu; kalan resimler sonraki çalışmada okunacak.")
                self.eksik = True
                break
            t0 = time.monotonic()
            b = self.ag.al(u, ikili=True, deneme_sayisi=2, zaman=(10, 40))
            if not b:
                self.harcanan += time.monotonic() - t0
                self.eksik = True
                continue
            try:
                r = self.sp.run(["tesseract", "stdin", "stdout", "-l", self.dil], input=b, capture_output=True, timeout=90)
                metin = r.stdout.decode("utf-8", errors="replace")
            except Exception as e:
                log(f"  ! OCR hatası: {e}")
                continue
            self.harcanan += time.monotonic() - t0
            self.sayfa += 1
            parcalar.append(metin)
        return "\n".join(parcalar)


def memurlar_metin(html: str):
    """memurlar.net ilan sayfasından (başlık, ilan metni, giriş tarihi)."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    for t in soup(["script", "style", "noscript"]):
        t.decompose()
    tam = re.sub(r"[ \t\xa0]+", " ", soup.get_text("\n"))
    h1 = soup.find("h1")
    baslik = " ".join((h1.get_text(" ", strip=True) if h1 else "").split())
    giris = None
    m = re.search(rf"ilan giriş\s*:\s*(\d{{1,2}})\s*({AY_RE})\s*(\d{{4}})", kucuk(tam))
    if m:
        giris = tarih_kelime(*m.groups())
    return baslik, _icerik(soup, tam), giris


# ----------------------------------------------------------------- Resmî Gazete
def rg_kurum(baslik: str) -> str:
    """'Gazi Üniversitesi Rektörlüğünden:' -> 'Gazi Üniversitesi'"""
    k = " ".join(baslik.replace(":", " ").split())
    k = re.sub(r"(ndan|nden|dan|den)$", "", k)
    k = re.sub(r"\s+Rektörlüğü$", "", k)
    return k


class RGErisim:
    """Resmî Gazete istekleri: kısa zaman aşımı, toplam süre sınırı, art arda hatada vazgeçme.
    (Site yurt dışı sunuculara çoğu zaman çok yavaş yanıt veriyor; memurlar.net taramasını bekletmesin.)"""
    def __init__(self, ag):
        self.ag, self.bas, self.ardisik, self.basarili, self.vazgecti = ag, time.monotonic(), 0, 0, False

    def al(self, url, **k):
        if self.vazgecti or time.monotonic() - self.bas > RG_SURE:
            if not self.vazgecti:
                log(f"Resmî Gazete için ayrılan süre ({RG_SURE} sn) doldu; kalanı sonraki çalışmaya kaldı.")
            self.vazgecti = True
            return None
        v = self.ag.al(url, deneme_sayisi=2, zaman=(10, 45), **k)
        if v is None and not k.get("sessiz404"):
            self.ardisik += 1
            if self.ardisik >= 3:
                log("Resmî Gazete art arda yanıt vermedi; bu çalışmada bırakıldı.")
                self.vazgecti = True
        elif v is not None:
            self.ardisik = 0
            self.basarili += 1
        return v


def rg_cesitli_url(ag, g: dt.date):
    """O günün 'Çeşitli İlânlar' sayfasının adresi. Gazete sayfasına ulaşılamazsa None."""
    html = ag.al(f"{RG}/eskiler/{g:%Y/%m}/{g:%Y%m%d}.htm")
    if not html:
        return None
    from bs4 import BeautifulSoup
    for a in BeautifulSoup(html, "html.parser").find_all("a", href=True):
        if "çeşitli" in kucuk(a.get_text(" ", strip=True)):
            m = re.search(r"(\d{8}-\d+)\.htm", a["href"])
            if m:
                return f"{RG}/ilanlar/eskiilanlar/{g:%Y/%m}/{m.group(1)}.htm"
    return ""  # gazete var ama o gün çeşitli ilan yok


def rg_ilan_linkleri(html: str, sayfa_url: str):
    """Çeşitli İlânlar sayfasındaki ilanlar: [(kod, başlık, tam adres)]"""
    from bs4 import BeautifulSoup
    out, gor = [], set()
    for a in BeautifulSoup(html, "html.parser").find_all("a", href=True):
        m = re.search(r"(\d{8}-\d+-\d+)\.(pdf|htm)$", a["href"].strip(), re.I)
        if not m or m.group(1) in gor:
            continue
        gor.add(m.group(1))
        out.append((m.group(1), " ".join(a.get_text(" ", strip=True).split()), urljoin(sayfa_url, a["href"].strip())))
    return out


def pdf_metin(b: bytes) -> str:
    from pypdf import PdfReader
    r = PdfReader(io.BytesIO(b))
    return "\n".join((p.extract_text() or "") for p in r.pages[:40])


def rg_ayristir(kod: str, baslik: str, metin: str, yayin: dt.date, url: str):
    """Resmî Gazete ilan metnini data.json kaydına çevirir. KPSS'li personel ilanı değilse None."""
    return resmi_ayristir(f"rg-{kod}", rg_kurum(baslik) or "Resmî Gazete ilanı", metin, yayin, url, "Resmî Gazete")


def resmi_ayristir(id_: str, kurum: str, metin: str, yayin: dt.date, url: str, kad: str):
    """Resmî ilan metnini (Resmî Gazete / ilan.gov.tr) data.json kaydına çevirir. KPSS'li personel ilanı değilse None."""
    kod = id_
    t = " ".join(kucuk(metin).split())
    bas_kisim = t[:900]
    ags = "akademi giriş sınavı" in t
    if not (re.search(r"kpss|kamu personel[i]? seçme sınav", t) or ags):
        return None
    if "ihale" in bas_kisim or "satış" in bas_kisim[:300]:
        return None
    if re.search(r"öğretim (üyesi|elemanı|görevlisi)|araştırma görevlisi", bas_kisim) and \
            not re.search(r"sözleşmeli personel|memur|personel alım|personel alın", bas_kisim):
        return None
    bit = bitis_bul(metin, yayin)
    if not bit:
        log(f"  ? {kod}: son başvuru tarihi bulunamadı -> {t[:160]}")
        return None

    kisi, unvan = None, "Ayrıntılar ilan metninde"
    m = re.search(r"toplam\s+(\d{1,4})\s*(?:\([^)]{1,30}\)\s*)?(?:adet\s+|kişi\s+)?(?:sözleşmeli\s+)?(personel|memur|kadro|pozisyon)", t)
    if m:
        kisi = int(m.group(1))
    m2 = re.search(r"(\d{1,4})\s*(?:\([a-zçğıöşü ]{2,30}\)\s*)?(?:adet\s+|kişi\s+)?"
                   r"((?:sözleşmeli\s+)?(?:[a-zçğıöşü]+\s+){0,3}?(?:personel|memur|memuru|yardımcısı|polis|bekçi|eri))"
                   r"\w*\s+(?:alın|alım|istihdam)", t[:4000])
    if m2:
        kisi = kisi or int(m2.group(1))
        u = m2.group(2).strip()
        unvan = u[:1].upper() + u[1:]
    elif "sözleşmeli personel" in bas_kisim:
        unvan = "Sözleşmeli personel"
    if kisi is not None and not (0 < kisi <= 20000):
        kisi = None

    alan = _ortak(kurum + " " + bas_kisim, t, metin, yayin, bit, ags)
    alan["kosul"] = kosullar.cikar(metin, alan["bit"])
    alan["il"] = iller.bul(kurum, metin)
    return {"id": id_, "kurum": kurum, "unvan": unvan, "kisi": kisi, **alan,
            "kaynak": url, "kAd": kad, "not": OTO_NOT, "oto": True}


# ----------------------------------------------------------------- değişiklik duyuruları
def duzeltme_ayristir(baslik: str, metin: str, link: str, tarih: dt.date) -> dict:
    """Süre uzatma / iptal / düzeltme / erteleme duyurusunun özeti."""
    t = " ".join(kucuk(baslik + "\n" + metin).split())
    if re.search(r"süre(si)? uzat|uzatıl", t):
        tip = "sure"
    elif "iptal" in t:
        tip = "iptal"
    elif "ertele" in t:
        tip = "erteleme"
    else:
        tip = "duzeltme"
    yeni = None
    if tip in ("sure", "duzeltme", "erteleme"):
        ds = []
        for c in _cumleler(t):
            if re.search(r"uzat|son başvuru|kadar|başvuru", c) and "sınav" not in c:
                ds += [d for d, _ in tarihler(c) if tarih < d <= tarih + dt.timedelta(days=90)]
        yeni = max(ds) if ds else None
    ozet = {
        "sure": "Başvuru süresi uzatıldı" + (f"; yeni son gün {tr_tarih(yeni)}." if yeni else "; yeni tarihi duyurudan kontrol et."),
        "iptal": "Kurum bu ilanla ilgili bir iptal duyurusu yayımladı. İlanın tamamı mı, yalnızca bazı kadrolar mı iptal edildi, duyurudan kontrol et.",
        "erteleme": "Kurum ilandaki bir tarihi erteledi; yeni tarihleri duyurudan kontrol et.",
        "duzeltme": "Kurum ilanda düzeltme yaptı; değişen bilgileri duyurudan kontrol et.",
    }[tip]
    e = {"t": tarih.isoformat(), "tip": tip, "ozet": ozet, "link": link, "kurum": baslik[:160]}
    if yeni and tip == "sure":
        e["yeniBit"] = yeni.isoformat()
    return e


def duzeltme_esle(dz: dict, ilanlar: list):
    """Duyuruyu ait olduğu ilana bağlar; ilan id'si ya da None."""
    tarih = tarih_str(dz["t"])
    aday = []
    for x in ilanlar:
        try:
            bas, bit = tarih_str(x["bas"]), tarih_str(x["bit"])
        except (KeyError, ValueError):
            continue
        if bas - dt.timedelta(days=3) <= tarih and bit >= tarih - dt.timedelta(days=45) and \
                (cok_benzer(x.get("kurum", ""), dz["kurum"]) or benzer(x.get("kurum", ""), dz["kurum"], 1.0)
                 and len(anahtar(dz["kurum"]) - anahtar(x.get("kurum", ""))) <= 1):
            aday.append(x)
    if not aday:
        return None
    # Duyurudan önceki en yakın tarihli ilan
    aday.sort(key=lambda x: tarih_str(x["bas"]), reverse=True)
    return aday[0]["id"]


# ----------------------------------------------------------------- tarama adımları
def memurlar_tara(ag, oto: dict, gorulen: dict, duyurular: list, durum: dict,
                  en_fazla: int = None, ocr: "OCR" = None) -> bool:
    en_fazla = EN_FAZLA if en_fazla is None else en_fazla
    if not robots_izin(ag):
        return False
    log("Memurlar.net listesi:", MEM_LISTE)
    html = ag.al(MEM_LISTE)
    if not html:
        ag.mem_hata = ag.mem_hata or "İlan listesi alınamadı"
        return False
    # Kesintiden sonra listede hâlâ bulunan tüm görülmemiş ilanları da oku.
    adaylar = arsiv_linkleri(html, ag.mem_linkler)
    if not adaylar:
        ag.hata += 1
        ag.mem_hata = "Listede ilan bağlantısı bulunamadı"
        durum["baglanti"] = 0
        return False
    yeni = [n for n in sorted(adaylar, key=int, reverse=True) if n not in gorulen]
    duz = [n for n in yeni if DUZ_BASLIK.search(kucuk(adaylar[n]))]
    ilan = [n for n in yeni if n not in duz and not ATLA.search(kucuk(adaylar[n]))]
    durum["baglanti"] = len(adaylar)
    log(f"memurlar.net: {len(adaylar)} ilan bağlantısı, {len(ilan)} yeni aday, {len(duz)} duyuru")
    for no in (duz + ilan)[:en_fazla]:
        url = ag.mem_linkler[no]
        html = ag.al(url)
        if ag.mem_hata:
            return False
        if not html or not re.search(r"<h1\b", html, re.I) or "ilan giriş" not in kucuk(html):
            if html:
                ag.hata += 1
            durum["eksikDetay"] = durum.get("eksikDetay", 0) + 1
            continue
        try:
            if no in duz:
                b, ic, giris = memurlar_metin(html)[:3]
                dz = duzeltme_ayristir(adaylar[no] or b, ic, url, giris or bugun())
                duyurular.append(dz)
                gorulen[no] = bugun().isoformat()
                log(f"  ~ duyuru ({dz['tip']}): {dz['kurum'][:90]}")
                continue
            k = ilan_ayristir(no, html, adaylar.get(no, ""))
            if k and ocr and tarih_str(k["bit"]) >= bugun():
                res = memurlar_resimleri(html)
                ek = ocr.oku(res)
                ocr_kaydet(no, ek)
                if ek.strip():
                    k = ilan_ayristir(no, html, adaylar.get(no, ""), ek) or k
                    log(f"    tablo resimleri okundu: {len(res)} sayfa, {len(ek)} karakter")
                if ocr.eksik:
                    k["ver"] = 0  # resimler tam okunamadı: sonraki çalışmada yeniden okunsun
        except Exception as e:
            durum["eksikDetay"] = durum.get("eksikDetay", 0) + 1
            log(f"  ! {no} ayrıştırılamadı: {e}")
            continue
        gorulen[no] = bugun().isoformat()
        if k:
            k["kaynak"] = url
            if tarih_str(k["bit"]) < bugun() - dt.timedelta(days=KAPANAN_SAKLA):
                continue  # geriye dönük taramada çoktan kapanmış ilanları ekleme
            oto[k["id"]] = k
            durum["yeni"] += 1
            durum.setdefault("yeniIdler", []).append(k["id"])
            log(f"  + {k['kurum']} – {k['unvan']} (son gün {k['bit']}{', ' + str(len(k.get('kadrolar', []))) + ' kadro' if k.get('kadrolar') else ''})")
    if durum.get("eksikDetay"):
        ag.mem_hata = f'{durum["eksikDetay"]} ilan detayı alınamadı'
        return False
    return True


def rg_tara(ag, oto: dict, gorulen: dict, duyurular: list, durum: dict, gun=GUN) -> bool:
    ag = RGErisim(ag)
    ulasti, sayac = False, 0
    for i in range(gun + 1):
        if ag.vazgecti:
            break
        g = bugun() - dt.timedelta(days=i)
        url = rg_cesitli_url(ag, g)
        if url is None:
            if not ag.vazgecti:
                log(f"Resmî Gazete {g}: gazete sayfası alınamadı")
            continue
        ulasti = True
        if not url:
            continue
        html = ag.al(url)
        if not html:
            continue
        linkler = rg_ilan_linkleri(html, url)
        yeni = [l for l in linkler if "rg:" + l[0] not in gorulen]
        log(f"Resmî Gazete {g}: {len(linkler)} çeşitli ilan, {len(yeni)} yeni")
        for kod, baslik, link in yeni:
            if sayac >= EN_FAZLA or ag.vazgecti:
                break
            sayac += 1
            veri = ag.al(link, ikili=link.lower().endswith(".pdf"))
            if veri is None:
                continue
            try:
                if isinstance(veri, bytes):
                    metin = pdf_metin(veri)
                else:
                    from bs4 import BeautifulSoup
                    metin = BeautifulSoup(veri, "html.parser").get_text("\n")
            except Exception as e:
                log(f"  ! {kod} okunamadı: {e}")
                continue
            if len(metin.strip()) < 200:
                log(f"  ? {kod} ({baslik[:50]}): metin çıkarılamadı (taranmış PDF olabilir)")
                continue
            t0 = " ".join(kucuk(metin[:700]).split())
            try:
                if DUZ_METIN.search(t0):
                    dz = duzeltme_ayristir(rg_kurum(baslik), metin, link, g)
                    gorulen["rg:" + kod] = bugun().isoformat()
                    dz["kurum"] = rg_kurum(baslik)
                    duyurular.append(dz)
                    log(f"  ~ duyuru ({dz['tip']}): {dz['kurum'][:90]}")
                    continue
                k = rg_ayristir(kod, baslik, metin, g, link)
                gorulen["rg:" + kod] = bugun().isoformat()
            except Exception as e:
                log(f"  ! {kod} ayrıştırılamadı: {e}")
                continue
            if k:
                oto[k["id"]] = k
                durum["yeni"] += 1
                durum.setdefault("yeniIdler", []).append(k["id"])
                log(f"  + {k['kurum']} – {k['unvan']} (son gün {k['bit']})")
            else:
                log(f"  - {kod} {baslik[:50]}: KPSS'li personel ilanı değil")
    return ulasti


# ----------------------------------------------------------------- ilan.gov.tr
def ilg_tarih(s: str) -> dt.date:
    """'2026-12-17T21:00:01Z' -> İstanbul saatine göre gün (2026-12-18)"""
    try:
        return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00")).astimezone(TZ).date()
    except ValueError:
        return bugun()


def buyuk_harfli(s: str) -> bool:
    h = [c for c in s or "" if c.isalpha()]
    return bool(h) and sum(c.isupper() for c in h) >= 0.8 * len(h)


def okunur(s: str) -> str:
    """BÜYÜK HARFLİ adı okunur yazar; parantez içi kısaltmalar (TPAO) ve tireden sonrası büyük kalır."""
    if not buyuk_harfli(s):
        return s
    k = kosullar.tr_baslik(s)
    k = re.sub(r"-([a-zçğıöşü])", lambda m: "-" + ("İ" if m.group(1) == "i" else m.group(1).upper()), k)
    return re.sub(r"\(([A-Za-zÇĞİÖŞÜçğıöşü]{2,6})\)", lambda m: "(" + m.group(1).replace("i", "İ").upper() + ")", k)


def _kurum_adi(ad: str) -> str:
    """'MERSİN BÜYÜKŞEHİR BELEDİYE BAŞKANLIĞI' / 'T.C. ...' -> okunur kurum adı"""
    k = re.sub(r"^T\.?\s?C\.?\s+", "", " ".join((ad or "").split()))
    k = re.sub(r"\s+REKTÖRLÜĞÜ$", "", k)
    return okunur(k)


def _unvan_kadrolardan(kd: list):
    adlar = []
    for k in kd:
        if k["ad"] not in adlar:
            adlar.append(k["ad"])
    if not adlar:
        return None
    if len(adlar) <= 3 and sum(len(a) for a in adlar) <= 90:
        return ", ".join(adlar)
    return f"{adlar[0]}, {adlar[1]} ve {len(adlar) - 2} kadro daha"


def ilg_ayristir(ozet: dict, html: str):
    """ilan.gov.tr ilanını (liste özeti + ilan metni HTML'i) data.json kaydına çevirir. KPSS'li değilse None."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html or "", "html.parser")
    for t in soup(["script", "style", "noscript"]):
        t.decompose()
    metin = re.sub(r"[ \t\xa0]+", " ", soup.get_text("\n"))
    baslik = " ".join((ozet.get("title") or "").split())
    if ATLA.search(kucuk(baslik)) or KPSS_YOK.search(" ".join(kucuk(metin).split())):
        return None
    ilk = next((x.strip() for x in metin.split("\n") if x.strip()), "")
    kurum = rg_kurum(ilk) if re.search(r"(ndan|nden|dan|den):?$", ilk) and len(ilk) < 140 else ""
    kurum = okunur(kurum) if kurum else (_kurum_adi(ozet.get("advertiserName", "")) or "ilan.gov.tr ilanı")
    if re.search(r"-[a-zçğıöşü]", kurum):   # "İstanbul Üniversitesi-cerrahpaşa"
        kurum = re.sub(r"-([a-zçğıöşü])", lambda m: "-" + ("İ" if m.group(1) == "i" else m.group(1).upper()), kurum)
    yayin = ilg_tarih(ozet.get("publishStartDate"))
    url = ILG + (ozet.get("urlStr") or f"/ilan/{ozet['id']}")
    k = resmi_ayristir(f"ilg-{ozet['id']}", kurum, metin, yayin, url, "ilan.gov.tr")
    if not k:
        return None
    kd = tablolar.tablo_kadrolar(soup, k["bit"], tablolar.tablosuz_metin(soup))
    if kd:
        u = _unvan_kadrolardan(kd)
        if u:
            k["unvan"] = u
        top = sum(x.get("kisi", 0) for x in kd)
        if top:
            k["kisi"] = top
        k["req"] = req_kadrolardan(kd, k["req"])
        pts = sorted({p for x in kd for p in x.get("pt", [])}, key=lambda p: int(p[1:]))
        mins = [x["min"] for x in kd if x.get("min")]
        if pts and "ilan metninde" in k["puan"]:
            k["puan"] = "Puan türü: " + ", ".join(pts) + (f"; en az {min(mins)} puan." if mins else
                                                          "; taban puan ilan metninde.")
        if len(kd) >= 2:
            k["kadrolar"] = kd
    if k["unvan"] == "Ayrıntılar ilan metninde":   # başlıktan: "... 40 Zabıta Memuru Alım İlanı"
        m = re.search(r"\s(\d{1,4})\s+(.+?)\s+(?:alım ilanı|alacak|alımı|istihdam)", baslik, re.I)
        m2 = re.search(r"(?:(\S+)\s+)?((?:Müfettiş|Uzman|Denetçi|Kontrolör|Denetmen|Aktüer)\w*)\s+Yardımcılığı", baslik, re.I)
        if m:
            k["kisi"] = k["kisi"] or int(m.group(1))
            k["unvan"] = m.group(2).strip()
        elif m2:   # "Vergi Müfettiş Yardımcılığı" -> "Vergi Müfettiş yardımcısı"; kurum adı ("Başkanlığı") alınmaz
            on = m2.group(1) if m2.group(1) and not re.search(r"(ğı|ği|ğu|ğü|kurulu|kurumu)$", kucuk(m2.group(1))) else ""
            k["unvan"] = (on + " " + m2.group(2)).strip() + " yardımcısı"
    if buyuk_harfli(k["unvan"]) or re.search(r"[A-ZÇĞİÖŞÜ]{4,}", k["unvan"]):
        k["unvan"] = okunur(re.sub(r"[A-ZÇĞİÖŞÜ]{3,}(?:\s+[A-ZÇĞİÖŞÜ]{3,})*",
                                   lambda x: kosullar.tr_baslik(x.group()), k["unvan"]))
    k["ver"] = AYRISTIRICI
    return k


def ilg_tara(ag, oto: dict, gorulen: dict, duyurular: list, durum: dict, gun: int) -> bool:
    """ilan.gov.tr 'Personel Alımı' ilanlarını (en yeniden geriye, son `gun` gün) okur."""
    bas, sinir = time.monotonic(), bugun() - dt.timedelta(days=gun)
    ulasti, yeni_sayi, bitti = False, 0, False
    for sayfa in range(15):
        if bitti or time.monotonic() - bas > ILG_SURE:
            break
        j = ag.json_al(ILG_API + "/Ad/AdsByFilter", {"keys": {"ats": [5]}, "skipCount": sayfa * 20,
                                                     "maxResultCount": 20}, ILG_BASLIK)
        ads = ((j or {}).get("result") or {}).get("ads")
        if ads is None:
            if sayfa == 0:
                log("ilan.gov.tr: ilan listesi alınamadı")
            break
        ulasti = True
        if not ads:
            break
        for a in ads:
            yayin = ilg_tarih(a.get("publishStartDate"))
            if yayin < sinir:
                bitti = True
                continue
            anahtar_ = f"ilg:{a.get('id')}"
            if anahtar_ in gorulen or a.get("adSourceCode") == "YOK":   # YÖK: akademik kadrolar (KPSS'siz)
                continue
            baslik = " ".join((a.get("title") or "").split())
            if ATLA.search(kucuk(baslik)) or yeni_sayi >= EN_FAZLA or time.monotonic() - bas > ILG_SURE:
                continue
            d = ag.json_al(f"{ILG_API}/AdDetail/GetAdDetail?id={a['id']}", basliklar=ILG_BASLIK)
            r = (d or {}).get("result") or {}
            if not r.get("content"):
                continue
            yeni_sayi += 1
            url = ILG + (a.get("urlStr") or f"/ilan/{a['id']}")
            try:
                from bs4 import BeautifulSoup
                metin = BeautifulSoup(r["content"], "html.parser").get_text("\n")
                t0 = " ".join(kucuk(metin[:700]).split())
                if DUZ_BASLIK.search(kucuk(baslik)) or DUZ_METIN.search(t0):
                    ilk = next((x.strip() for x in metin.split("\n") if x.strip()), "")
                    kurum = rg_kurum(ilk) if re.search(r"(ndan|nden|dan|den):?$", ilk) else _kurum_adi(a.get("advertiserName", ""))
                    dz = duzeltme_ayristir(kurum, metin, url, yayin)
                    gorulen[anahtar_] = bugun().isoformat()
                    dz["kurum"] = kurum
                    duyurular.append(dz)
                    log(f"  ~ ilan.gov.tr duyuru ({dz['tip']}): {kurum[:90]}")
                    continue
                k = ilg_ayristir(a, r["content"])
                gorulen[anahtar_] = bugun().isoformat()
            except Exception as e:
                log(f"  ! ilan.gov.tr {a.get('adNo')} ayrıştırılamadı: {e}")
                continue
            if k:
                oto[k["id"]] = k
                durum["yeni"] += 1
                durum.setdefault("yeniIdler", []).append(k["id"])
                log(f"  + ilan.gov.tr: {k['kurum']} – {k['unvan']} (son gün {k['bit']}"
                    f"{', ' + str(len(k.get('kadrolar', []))) + ' kadro' if k.get('kadrolar') else ''})")
            else:
                log(f"  - ilan.gov.tr {a.get('adNo')} {baslik[:60]}: KPSS'li personel ilanı değil")
    log(f"ilan.gov.tr: {yeni_sayi} yeni ilan metni okundu")
    return ulasti


def mno(x: dict):
    """İlanın memurlar.net numarası (elle girilen ilanlarda "mno" alanı ya da kaynak bağlantısı)."""
    return str(x["mno"]) if x.get("mno") else ilan_no(x.get("kaynak"))


def sure_doldu(zaman: str, saat: float = None) -> bool:
    """Verilen zamandan bu yana ARALIK_SAAT geçti mi? (eski kayıtlarda yalnızca tarih olabilir)"""
    if not zaman:
        return True
    try:
        t = dt.datetime.fromisoformat(zaman)
    except ValueError:
        return True
    if t.tzinfo is None:
        t = t.replace(tzinfo=TZ)
    if t.date() != bugun():   # başka gün (testlerde sahte tarih ileride kalabilir)
        return True
    return dt.datetime.now(TZ) - t >= dt.timedelta(hours=ARALIK_SAAT if saat is None else saat)


def kontrol_et(ag, manuel: list, oto: dict, takip: dict, durum: dict, ocr: "OCR" = None):
    """Açık ilanların memurlar.net sayfalarını yeniden okur:
    - önemli bilgiler (tarih, taban puan) değiştiyse değişiklik notu düşer,
    - elle girilen ilanların tam metninden (ve tablo resimlerinden) kişisel şartları ve kadroları çıkarır,
    - ayrıştırıcı sürümü yükseldiyse otomatik ilanları baştan okur."""
    izler, dlar, tam = takip.setdefault("h", {}), takip.setdefault("d", {}), takip.setdefault("tam", {})
    adaylar = []
    for x in list(manuel) + list(oto.values()):
        n = mno(x)
        try:
            acik = tarih_str(x["bit"]) >= bugun()
        except (KeyError, ValueError):
            acik = False
        if not (n and acik):
            continue
        # Kaldırılmış sayfalar her turda kontrol sırasının başına dönmesin.
        if time.time() < izler.get(x["id"], {}).get("tekrar", 0):
            continue
        yeniden = (x.get("oto") and x.get("ver") != AYRISTIRICI) or \
                  (not x.get("oto") and tam.get(x["id"], {}).get("v") != AYRISTIRICI)
        if not yeniden and not sure_doldu(izler.get(x["id"], {}).get("k", "")):
            continue  # yakın zamanda kontrol edildi (tarama 20 dakikada bir çalışıyor, siteyi yormayalım)
        # Önce baştan okunması gerekenler, sonra en uzun süredir bakılmayanlar
        adaylar.append(((0 if yeniden else 1), izler.get(x["id"], {}).get("k", ""), x, n, yeniden))
    adaylar.sort(key=lambda a: (a[0], a[1]))
    say, bas, ardisik, okunan = 0, time.monotonic(), 0, 0
    for _, _, x, n, yeniden in adaylar[:KONTROL]:
        if time.monotonic() - bas > KONTROL_SURE or ardisik >= 3:
            log("Yeniden kontrol için ayrılan süre doldu ya da site yanıt vermiyor; kalanlar yarın kontrol edilecek.")
            break
        if "m" + n in durum.get("yeniIdler", []):
            continue  # bu turda detayını zaten okuduk
        kisa = f"{BASE}/ilan/{n}/"
        kayitli = x.get("kaynak") or ""
        url = ag.mem_linkler.get(n) or (kayitli if kayitli.startswith(kisa) else kisa)
        html = ag.al(url, deneme_sayisi=2, zaman=(10, 30))
        if ag.mem_hata:
            break
        if url in getattr(ag, "mem_yok", ()):
            izler.setdefault(x["id"], {})["tekrar"] = int(time.time()) + 86400
            continue
        ardisik = 0 if html is not None else ardisik + 1
        if not html or "ilan giriş" not in kucuk(html):
            continue
        try:
            baslik, ic, _ = memurlar_metin(html)
            iz, ds = parmak_izi(ic)
        except Exception as e:
            log(f"  ! kontrol {x['id']}: {e}")
            continue
        eski = izler.get(x["id"])
        izler[x["id"]] = {"p": iz, "ds": ds, "k": dt.datetime.now(TZ).isoformat(timespec="minutes")}
        degisti = bool(eski and eski.get("p")) and eski["p"] != iz
        if not (degisti or yeniden):
            continue
        # Tam okuma: metin + tablo resimleri
        ek = ""
        if ocr:
            ek = ocr.oku(memurlar_resimleri(html))
            ocr_kaydet(n, ek)
        try:
            k = ilan_ayristir(n, html, ek=ek)
        except Exception as e:
            log(f"  ! {x['id']} yeniden okunamadı: {e}")
            k = None
        tamam = not (ocr and ocr.eksik)   # resimler okunamadıysa sürüm işaretlenmez, yarın yeniden denenir
        if x.get("oto"):
            if k:
                k["id"] = x["id"]
                k["kaynak"] = url
                if not tamam:
                    k["ver"] = 0
                    if x.get("kadrolar") and not k.get("kadrolar"):   # yarım okumada önceki kadroları kaybetme
                        for a in ("kadrolar", "req", "kosul", "kisi"):
                            if x.get(a) is not None:
                                k[a] = x[a]
                oto[x["id"]] = k
        else:
            tum = ic + ("\n" + ek if ek else "")
            kd = kosullar.kadrolar(tum, str(x.get("bit", "")))
            onceki = tam.get(x["id"]) or {}
            if not tamam and onceki.get("kadrolar") and not kd:   # yarım okumada önceki kadroları kaybetme
                tam[x["id"]] = {**onceki, "v": 0}
            else:
                tam[x["id"]] = {"v": AYRISTIRICI if tamam else 0, "kosul": kosullar.cikar(baslik + ".\n" + tum, str(x.get("bit", ""))),
                                **({"kadrolar": kd} if kd else {})}
        if yeniden:
            okunan += 1
            kd_say = len((k or {}).get("kadrolar", []) if x.get("oto") else tam[x["id"]].get("kadrolar", []))
            log(f"  ~ tam okundu: {x['kurum'][:50]} ({kd_say} kadro{', tablo resmi okundu' if ek.strip() else ''})")
        if not degisti:
            continue
        # Sayfa düzeni değişince eski, ilgisiz tarihler metinden çıkabilir.
        if (k and x.get("oto") and set(ds) < set(eski.get("ds", []))
                and all(k.get(a) == x.get(a) for a in ("bit", "puan", "req", "kisi"))):
            continue
        # Değişiklik var
        yeni_t = sorted(set(ds) - set(eski.get("ds", [])))
        ozet = "İlan metninde önemli bir bilgi değişti (tarih ya da puan)"
        if yeni_t:
            ozet += "; metne eklenen tarih: " + ", ".join(tr_tarih(d) for d in yeni_t[:3])
        ozet += ". Ayrıntıları ilan metninden kontrol et."
        e = {"t": bugun().isoformat(), "tip": "guncelleme", "ozet": ozet, "link": url}
        if k and tarih_str(k["bit"]) > tarih_str(x["bit"]):
            e["tip"], e["yeniBit"] = "sure", k["bit"]
            e["ozet"] = f"Son başvuru tarihi değişti: yeni son gün {tr_tarih(k['bit'])}."
        dlar.setdefault(x["id"], []).append(e)
        say += 1
        log(f"  * değişti: {x['kurum']} – {e['ozet']}")
    durum["kontrol"] = min(len(adaylar), KONTROL)
    durum["degisen"] = say
    durum["tamOkunan"] = okunan


# ----------------------------------------------------------------- birleştirme
def oku(p: Path, varsayilan):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return varsayilan


def ilan_no(url: str):
    m = re.search(r"memurlar\.net/ilan/(\d+)/", url or "")
    return m.group(1) if m else None


def bitis(x) -> dt.date:
    return dt.date.fromisoformat(str(x.get("bit", "1970-01-01"))[:10])


def uygula(x: dict, dlar: dict) -> dict:
    """Takip edilen değişiklikleri ilana işler (süre uzatma, iptal duyurusu, değişiklik listesi)."""
    x = dict(x)
    dl = dlar.get(x["id"])
    if not dl:
        return x
    tekil = {}
    for e in dl:
        tekil.setdefault((e.get("link"), e["tip"], e.get("yeniBit")), e)
    dl = sorted(tekil.values(), key=lambda e: e["t"], reverse=True)
    x["degisim"] = [{k: e[k] for k in ("t", "tip", "ozet", "link") if e.get(k)} for e in dl[:6]]
    if any(e["tip"] == "iptal" for e in dl):
        x["iptal"] = True
    yb = max((e["yeniBit"] for e in dl if e.get("yeniBit")), default=None)
    if yb and yb[:10] > str(x["bit"])[:10]:
        x["bitEski"], x["bit"] = x["bit"], yb
    return x


RESMI = (("resmigazete", "Resmî Gazete"), ("ilan.gov.tr", "ilan.gov.tr"))


def _resmi_mi(url: str) -> bool:
    return any(a in (url or "") for a, _ in RESMI)


def _kaynak_sira(x: dict):
    """Aynı ilan birden çok kaynakta varsa hangisi ana kayıt olsun: memurlar.net, Resmî Gazete, ilan.gov.tr.
    (Var olan kayıtların kimliği değişmesin diye yeni kaynak en sonda; eksik bilgileri ona tamamlatırız.)"""
    i = x["id"]
    if i.startswith(("osym-", "kk-")):
        return (3, i)
    return (0 if i.startswith("m") else 1 if i.startswith("rg-") else 2, i)


def ayni_kaynak(x: dict, y: dict) -> bool:
    """İkisi de Resmî Gazete ya da ikisi de ilan.gov.tr kaydı mı? Aynı kaynaktaki iki kayıt ayrı ilandır
    (TPAO'nun bölge bölge ilanları gibi); yalnızca unvan ve kişi sayısı da aynıysa tekrar yayımlanmış sayılır."""
    a, b = x.get("id", ""), y.get("id", "")
    ayni = (a.startswith("rg-") and b.startswith("rg-")) or (a.startswith("ilg-") and b.startswith("ilg-"))
    return ayni and (x.get("unvan"), x.get("kisi")) != (y.get("unvan"), y.get("kisi"))


def zenginlestir(es: dict, x: dict):
    """Ana kayıtta eksik olan bilgileri aynı ilanın diğer kaynaktaki kaydından tamamlar."""
    # Kopyanın yayın günü bir gün geç olabiliyor. Daha erken resmî tarihi koru.
    if (es.get("oto") and ilan_no(es.get("kaynak")) and _resmi_mi(x.get("kaynak"))
            and (tarih_str(es["bit"]) - tarih_str(x["bit"])).days == 1):
        es["bit"] = x["bit"]
    if _resmi_mi(x.get("kaynak")) and not es.get("kaynak2") and x["kaynak"] != es.get("kaynak"):
        if not _resmi_mi(es.get("kaynak")) or "resmigazete" in es.get("kaynak", ""):
            es["kaynak2"], es["k2Ad"] = x["kaynak"], x.get("kAd") or "Resmî metin"
    if x.get("kadrolar") and not es.get("kadrolar"):
        es["kadrolar"] = x["kadrolar"]
        if x.get("req"):
            es["req"] = x["req"]
    if es.get("unvan") in (None, "", "Ayrıntılar ilan metninde") and x.get("unvan") not in (None, "", "Ayrıntılar ilan metninde"):
        es["unvan"] = x["unvan"]
    if not es.get("kisi") and x.get("kisi"):
        es["kisi"] = x["kisi"]
    if "ilan metninde" in str(es.get("puan", "")) and x.get("puan") and "ilan metninde" not in x["puan"]:
        es["puan"] = x["puan"]
        if x.get("req") and not es.get("kadrolar"):
            es["req"] = x["req"]
    if not es.get("il") and x.get("il"):
        es["il"] = x["il"]


def birlestir(manuel: list, oto: list, durum: dict, dlar: dict = None, tam: dict = None, onceki: list = None) -> dict:
    dlar, tam = dlar or {}, tam or {}
    sinir = bugun() - dt.timedelta(days=KAPANAN_SAKLA)
    elle_no = {mno(x) for x in manuel} - {None}
    elle_id = {x.get("id") for x in manuel}
    kabul = [dict(x) for x in manuel]          # değişiklikler işlenmemiş (ilk ilandaki) halleri
    takma = {}                                  # aynı ilanın diğer kaynaktaki id'si -> kabul edilen id
    # memurlar.net kayıtları (m...) önce, sonra Resmî Gazete (rg-...), sonra ilan.gov.tr (ilg-...)
    for x in sorted(oto, key=_kaynak_sira):
        if x["id"] in elle_id or ilan_no(x["kaynak"]) in elle_no:
            continue
        if x["id"].startswith("osym-"):
            # Dönemi birebir eşleştir. Elle eklenmiş kaydın kimliği ve nitelikleri korunsun.
            kod = tuple(x["id"].split("-")[1:])
            es = next((y for y in kabul if y.get("tur") == "Merkezi yerleştirme"
                       and (m := portallar.DONEM.search(y.get("unvan", ""))) and m.groups() == kod), None)
            if es:
                es.update({a: x[a] for a in ("kaynak", "kAd", "bas", "bit", "basvuru")})
                es["sartlar"] = [t for t in es.get("sartlar", []) if "henüz yayımlanmadı" not in t]
                if "Kılavuz yayımlanınca" in es.get("not", ""):
                    es["not"] = "Tercih kılavuzu ve tablolar ÖSYM duyurusunda yer alıyor."
                es.pop("vurgu", None)
        elif x["id"].startswith("kk-"):
            adaylar = [y for y in kabul if not y["id"].startswith("kk-")
                       and bitis(y) == bitis(x) and cok_benzer(y["kurum"], x["kurum"])]
            es = adaylar[0] if len(adaylar) == 1 else None
            if es and es.get("basvuru") in (None, "", KK):
                es.update(basvuru=x["basvuru"], pl="kk", yer="Kariyer Kapısı")
        else:
            es = next((y for y in kabul if ayni_ilan(x, y) and not ayni_kaynak(x, y)), None)
        if es:  # aynı ilan başka kaynaktan zaten var: resmî bağlantıyı ve eksik bilgileri ekle
            takma[x["id"]] = es["id"]
            zenginlestir(es, x)
            continue
        kabul.append(dict(x))
    birlesik = {}
    for id_, lst in dlar.items():
        birlesik.setdefault(takma.get(id_, id_), []).extend(lst)
    ilanlar = [y for y in (uygula(x, birlesik) for x in kabul) if bitis(y) >= sinir]
    for x in ilanlar:
        if (x.get("kaynak") or "").startswith("https://ilan.memurlar.net/ilan/"):
            x["kaynak"] = x["kaynak"].replace("https://ilan.memurlar.net", BASE, 1)
        t = tam.get(x["id"])
        if t and not x.get("oto"):  # elle girilenler: ilanın tam metninden çıkarılan şartlar ve kadrolar
            if "kosul" not in x and t.get("kosul"):
                x["kosul"] = t["kosul"]
            if "kadrolar" not in x and t.get("kadrolar"):
                x["kadrolar"] = t["kadrolar"]
                if not x.get("kisi") and sum(k.get("kisi", 0) for k in t["kadrolar"]):
                    x["kisi"] = sum(k.get("kisi", 0) for k in t["kadrolar"])
        if "kosul" not in x:  # elle girilenler: şartlar metninden çıkar
            metin = ".\n".join([x.get("unvan", "")] + list(x.get("sartlar") or []) + [x.get("puan", ""), x.get("sinav", "")])
            x["kosul"] = kosullar.cikar(metin, x.get("bit", ""))
    for x in ilanlar:
        if not x.get("il"):
            x["il"] = iller.bul(x.get("kurum", ""), " ".join([x.get("unvan", ""), x.get("yer", "")] + list(x.get("sartlar") or [])))
    ilanlar.sort(key=lambda x: str(x.get("bit")))
    if onceki is not None and durum.get("yeniIdler"):
        # Bildirim yalnızca sitede gerçekten yeni görünen ilanlar için: başka kaynaktan gelen kopyası
        # ya da önceki listede zaten olan ilanlar "yeni" sayılmaz.
        hedef = {takma.get(i, i) for i in durum["yeniIdler"]}
        durum["yeniIdler"] = [x["id"] for x in ilanlar if x["id"] in hedef and
                              not any(o.get("id") == x["id"] or ayni_ilan(x, o) for o in onceki)]
    return {"guncelleme": dt.datetime.now(TZ).strftime("%Y-%m-%d %H:%M"), "plan": PLAN,
            "durum": durum, "bolumler": kosullar.liste(), "ilanlar": ilanlar}


def tarama_gunu(son, ad):
    """Kesintiden dönüşte, normal pencereyi en çok ilk tarama kadar genişlet."""
    try:
        ara = (bugun() - dt.date.fromisoformat(son[ad])).days
    except (KeyError, ValueError, TypeError):
        return GUN
    return max(GUN, min(GUN_ILK, ara + 1))


def resmi_tara(ad, tara, ag, oto, gorulen, duyurular, durum, gun):
    # Hatalı yanıt başka bir kaynağın sonuçlarını veya 'görüldü' listesini bozmasın.
    yeni, okunan, ekler, sayilar = {}, dict(gorulen), [], {"yeni": 0}
    try:
        if not tara(ag, yeni, okunan, ekler, sayilar, gun):
            return False
        for id_, x in yeni.items():
            if x["id"] != id_ or not x["kurum"] or not x["unvan"] or not isinstance(x["req"], list):
                raise ValueError("Geçersiz ilan")
            bitis(x)
    except Exception as exc:
        ag.hata += 1
        log(f"::warning::{ad} taranamadı ({type(exc).__name__})")
        return False
    oto.update(yeni)
    gorulen.update(okunan)
    duyurular.extend(ekler)
    durum["yeni"] += sayilar["yeni"]
    if sayilar.get("yeniIdler"):
        durum.setdefault("yeniIdler", []).extend(sayilar["yeniIdler"])
    return True


def yaz(yol, metin):
    # Okuyucular yarım yazılmış dosya görmesin.
    f = tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=yol.parent, delete=False)
    gecici = Path(f.name)
    try:
        with f:
            f.write(metin)
        gecici.chmod(0o644)
        gecici.replace(yol)
    finally:
        gecici.unlink(missing_ok=True)


def main():
    cevrimdisi = "--cevrimdisi" in sys.argv
    manuel = oku(MANUAL, {"ilanlar": []}).get("ilanlar", [])
    onceki = oku(DATA, {"ilanlar": []})
    takip = oku(TAKIP, {})
    oto = takip.get("oto") or {x["id"]: {k: v for k, v in x.items() if k not in ("degisim", "iptal", "bitEski", "kaynak2", "k2Ad")}
                               for x in onceki.get("ilanlar", []) if x.get("oto")}
    oto = {k: v for k, v in oto.items() if not ATLA.search(kucuk(v.get("kurum", "") + " " + v.get("unvan", "")))}
    dlar = takip.setdefault("d", {})
    gorulen = oku(SEEN, {})
    for x in manuel:
        n = mno(x)
        if n:
            gorulen.setdefault(n, bugun().isoformat())

    durum = {"tarih": dt.datetime.now(TZ).strftime("%Y-%m-%d %H:%M"), "ulasildi": False, "yeni": 0, "kaynaklar": {}}
    if cevrimdisi:
        durum["not"] = "Çevrimdışı birleştirme"
        durum["ulasildi"] = onceki.get("durum", {}).get("ulasildi", True)
        durum["kaynaklar"] = onceki.get("durum", {}).get("kaynaklar", {})
        durum["portallar"] = takip.get("portallar", {})
        durum["panolar"] = onceki.get("durum", {}).get("panolar", {})
        durum["sonErisim"] = onceki.get("durum", {}).get("sonErisim", {})
    else:
        ag = Ag()
        ocr = OCR(ag)
        log(f"Tablo okuma (OCR): {'açık, dil=' + ocr.dil if ocr.var else 'kurulu değil, atlanıyor'}")
        duyurular = []
        ilk = not takip.get("geriDoldurma")
        if ilk:
            log(f"İlk geniş tarama: son {GUN_ILK} günün arşivi (hâlâ açık ilanlar için)")
        paket = TAKIP.with_name(memurlar_aktar.DOSYA)
        if paket.exists():
            try:
                aktarildi = memurlar_aktar.aktar(
                    json.loads(paket.read_text(encoding="utf-8")), dt.datetime.now(TZ),
                    takip, oto, gorulen, manuel, duyurular, durum)
                if aktarildi:
                    log("Memurlar.net harici tarama işlendi:", takip["memSonBasari"])
                    if durum.get("kontrolHata"):
                        log("Memurlar.net yeniden kontrol edilemeyen sayfa sayısı:", durum["kontrolHata"])
            except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError) as e:
                log("::warning::Memurlar.net paketi okunamadı:", type(e).__name__)
        mem_tara = time.time() >= takip.get("memSonraki", 0)
        if mem_tara:
            try:
                ok = memurlar_tara(ag, oto, gorulen, duyurular, durum,
                                   EN_FAZLA_ILK if ilk else EN_FAZLA, ocr)
                if ok:
                    kontrol_et(ag, manuel, oto, takip, durum, ocr)
                    ok = not ag.mem_hata
            except Exception as e:
                ag.hata += 1
                ok = False
                ag.mem_hata = f"Tarama hatası ({type(e).__name__})"
                log("Memurlar.net:", e)
            takip["memSonraki"] = max(int(time.time()) + 3 * 3600, int(getattr(ag, "mem_bekle", 0)))
            if ok:
                takip["memSonBasari"] = {
                    "zaman": dt.datetime.now(TZ).isoformat(timespec="minutes"),
                    "ortam": "GitHub Actions" if os.getenv("GITHUB_ACTIONS") else "yerel",
                    "baglanti": durum["baglanti"], "alinan": durum["yeni"],
                }
                takip["geriDoldurma"] = bugun().isoformat()
                takip.pop("memHata", None)
                takip.pop("memSonDogrudanHata", None)
            else:
                takip["memHata"] = getattr(ag, "mem_hata", "") or "Tarama tamamlanamadı"
                log("::warning::Memurlar.net: " + takip["memHata"])
        else:
            log("Memurlar.net için bekleme süresi dolmadı, son sonuç korunuyor.")
        if takip.get("memSonBasari"):
            durum["memSonBasari"] = takip["memSonBasari"]
        if takip.get("memSonDogrudanHata"):
            durum["memSonDogrudanHata"] = takip["memSonDogrudanHata"]
        durum["kaynaklar"]["memurlar.net"] = bool(takip.get("memSonBasari")) and not takip.get("memHata")
        if takip.get("memHata"):
            durum["not"] = "memurlar.net " + takip["memHata"]
        # Önbellekteki bir sonuç, bu turda gerçekten erişilmiş gibi görünmesin.
        son = takip.setdefault("erisim", {})
        saatler = dict(onceki.get("durum", {}).get("basariSaatleri", {}))
        if takip.get("memSonBasari"):
            saatler["memurlar.net"] = takip["memSonBasari"]["zaman"]
            if mem_tara and not takip.get("memHata"):
                son["memurlar.net"] = bugun().isoformat()
        kaynak = durum["kaynaklar"]
        rg, ilg = "Resmî Gazete", "ilan.gov.tr"
        if takip.get("ilgVer") != ILG_VER:
            gorulen = {k: v for k, v in gorulen.items() if not k.startswith("ilg:")}
            takip.pop("ilgIlk", None)
        gun = tarama_gunu(son, ilg) if takip.get("ilgIlk") else GUN_ILK
        kaynak[ilg] = resmi_tara(ilg, ilg_tara, ag, oto, gorulen, duyurular, durum, gun)
        if kaynak[ilg]:
            takip.setdefault("ilgIlk", bugun().isoformat())
            takip["ilgVer"] = ILG_VER
            saatler[ilg] = dt.datetime.now(TZ).isoformat(timespec="minutes")
            son[ilg] = saatler[ilg][:10]
        if sure_doldu(takip.get("sonRG", "")):
            kaynak[rg] = resmi_tara(rg, rg_tara, ag, oto, gorulen, duyurular, durum,
                                    tarama_gunu(son, rg))
            takip["sonRG"] = dt.datetime.now(TZ).isoformat(timespec="minutes")
            if kaynak[rg]:
                saatler[rg] = takip["sonRG"]
                son[rg] = saatler[rg][:10]
        else:
            kaynak[rg] = (onceki.get("durum", {}).get("kaynaklar") or {}).get(rg, False)
        portallar.tara(ag, takip, durum, oto)
        durum["ulasildi"] = any(v for k, v in kaynak.items() if k != "İŞKUR" and k not in portallar.PANOLAR)
        durum["sonErisim"] = dict(son)
        durum["basariSaatleri"] = dict(saatler)
        durum["ocrSayfa"] = durum.get("ocrSayfa", 0) + ocr.sayfa
        hepsi = list(manuel) + list(oto.values())
        bagli = 0
        for dz in duyurular:
            id_ = duzeltme_esle(dz, hepsi)
            if not id_:
                log(f"  ? duyuru eşleşmedi: {dz['kurum'][:90]}")
                continue
            lst = dlar.setdefault(id_, [])
            if not any(e.get("link") == dz["link"] for e in lst):
                lst.append({k: v for k, v in dz.items() if k != "kurum"})
                bagli += 1
                log(f"  = duyuru bağlandı -> {id_}: {dz['ozet']}")
        durum["duyuru"] = bagli
        if durum["yeni"] or "sonYeni" not in takip:
            takip["sonYeni"] = bugun().isoformat()
        durum["sonYeni"] = takip["sonYeni"]
        durum["hata"] = ag.hata + durum.get("kontrolHata", 0)

    veri = birlestir(manuel, list(oto.values()), durum, dlar, takip.get("tam", {}),
                     None if cevrimdisi else onceki.get("ilanlar", []))
    if not durum["ulasildi"] and not cevrimdisi and onceki.get("ilanlar"):
        veri["guncelleme"] = onceki.get("guncelleme")
        veri["ilanlar"] = onceki["ilanlar"]
        durum.pop("yeniIdler", None)
        durum["yeni"] = 0
    if not veri["ilanlar"] and onceki.get("ilanlar") and not cevrimdisi:
        raise RuntimeError("Boş sonuç yayımlanmadı. Son dolu liste korundu.")
    icerik = json.dumps(veri, ensure_ascii=False, indent=1, allow_nan=False)
    besleme = rss(veri)

    # Takip dosyasını temizle: listeden çıkmış ilanların kayıtlarını at
    sinir = bugun() - dt.timedelta(days=KAPANAN_SAKLA + 5)
    takip["oto"] = {k: v for k, v in oto.items() if bitis(v) >= sinir}
    gecerli = {x["id"] for x in manuel} | set(takip["oto"])
    takip["d"] = {k: v for k, v in dlar.items() if k in gecerli}
    takip["h"] = {k: v for k, v in takip.get("h", {}).items() if k in gecerli}
    takip["tam"] = {k: v for k, v in takip.get("tam", {}).items() if k in gecerli}
    takip.setdefault("erisim", {})
    if OCR_DIR.exists():
        acik_no = {mno(x) for x in veri["ilanlar"]}
        for f in OCR_DIR.glob("*.txt"):
            if f.stem not in acik_no:
                f.unlink()
    yaz(TAKIP, json.dumps(takip, ensure_ascii=False, indent=0))
    eski = (bugun() - dt.timedelta(days=120)).isoformat()
    yaz(SEEN, json.dumps({k: v for k, v in gorulen.items() if v >= eski}, ensure_ascii=False, indent=0))
    yaz(FEED, besleme)
    yaz(DATA, icerik)
    log(f"Bitti: {len(veri['ilanlar'])} ilan yazıldı, {durum['yeni']} yeni, "
        f"{durum.get('degisen', 0)} değişen, {durum.get('duyuru', 0)} duyuru bağlandı.")


if __name__ == "__main__":
    main()
