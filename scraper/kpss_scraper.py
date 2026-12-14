#!/usr/bin/env python3
"""KPSS alımları – otomatik ilan toplayıcı.

ilan.memurlar.net'in günlük arşiv sayfalarından (Resmî Gazete ve kurum ilanlarının
kopyaları) KPSS şartı geçen kamu personel ilanlarını bulur, temel bilgileri çıkarır
ve manual.json'daki elle girilmiş ilanlarla birleştirip data.json'ı üretir.

Çalıştırma:  python scraper/kpss_scraper.py          (son 3 günü tarar)
             GUN=7 python scraper/kpss_scraper.py    (son 7 günü tarar)
             python scraper/kpss_scraper.py --cevrimdisi   (ağa çıkmadan sadece birleştirir)
"""
import datetime as dt
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib import robotparser
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data.json"
MANUAL = ROOT / "manual.json"
SEEN = ROOT / "scraper" / "seen.json"

TZ = ZoneInfo("Europe/Istanbul")
BASE = "https://ilan.memurlar.net"
UA = "kpss-alimlari-bot/1.0 (kisisel ilan takibi; gunde bir kez calisir)"
KK = "https://kariyerkapisi.gov.tr/isealim"
GUN = int(os.getenv("GUN", "3"))          # kaç günlük arşiv taransın
EN_FAZLA = int(os.getenv("EN_FAZLA", "80"))  # bir çalışmada en fazla kaç ilan sayfası açılsın
BEKLE = float(os.getenv("BEKLE", "1.5"))  # istekler arası saniye (siteyi yormamak için)
KAPANAN_SAKLA = 10                        # kapanan ilan kaç gün daha listede kalsın
PLAN = "Her sabah"

AYLAR = {"ocak": 1, "şubat": 2, "subat": 2, "mart": 3, "nisan": 4, "mayıs": 5, "mayis": 5,
         "haziran": 6, "temmuz": 7, "ağustos": 8, "agustos": 8, "eylül": 9, "eylul": 9,
         "ekim": 10, "kasım": 11, "kasim": 11, "aralık": 12, "aralik": 12}
AY_RE = "|".join(sorted(AYLAR, key=len, reverse=True))

ATLA = re.compile(r"öğretim (üyesi|elemanı|görevlisi)|araştırma görevlisi|yüksek ?lisans|doktora|"
                  r"işçi alacak|geçici .*işçi|ihale|satış|kiraya|burs|staj ilanı|lisansüstü")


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

    def al(self, url: str):
        for deneme in range(3):
            try:
                time.sleep(BEKLE if self.sayac else 0)
                self.sayac += 1
                r = self.s.get(url, timeout=25)
                if r.status_code == 200:
                    r.encoding = r.apparent_encoding or "utf-8"
                    return r.text
                log(f"  ! {url} -> HTTP {r.status_code}")
                if r.status_code in (403, 404, 410):
                    break
            except Exception as e:  # ağ hatası
                log(f"  ! {url} -> {type(e).__name__}: {e}")
            time.sleep(3 * (deneme + 1))
        self.hata += 1
        return None


def robots_izin(ag):
    """robots.txt'yi kendi bot kimliğimizle okur. True: izinli, False: yasak, None: site erişimi reddetti."""
    rp = robotparser.RobotFileParser()
    try:
        r = ag.s.get(BASE + "/robots.txt", timeout=25)
    except Exception as e:
        log("robots.txt okunamadı, devam ediliyor:", e)
        return True
    if r.status_code in (401, 403, 429):
        log(f"memurlar.net bu sunucudan gelen isteği reddetti (HTTP {r.status_code}); tarama atlandı.")
        return None
    if r.status_code != 200:
        return True
    rp.parse(r.text.splitlines())
    ok = rp.can_fetch(UA, BASE + "/ilan/1/") and rp.can_fetch(UA, BASE + "/arsiv/2026/01/01/")
    if not ok:
        log("robots.txt bu sayfaların taranmasına izin vermiyor; tarama atlandı.")
    return ok


# ----------------------------------------------------------------- ayrıştırma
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


def arsiv_linkleri(html: str) -> dict:
    """Arşiv sayfasındaki ilan numarası -> başlık."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    out = {}
    for a in soup.find_all("a", href=True):
        m = re.search(r"/ilan/(\d+)/", a["href"])
        if not m:
            continue
        t = " ".join(a.get_text(" ", strip=True).split())
        if len(t) > len(out.get(m.group(1), "")):
            out[m.group(1)] = t
    return out


def _icerik(soup, tam: str) -> str:
    for sec in ({"itemprop": "articleBody"},):
        el = soup.find(attrs=sec)
        if el and len(el.get_text(strip=True)) > 300:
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


def ilan_ayristir(no: str, html: str, baslik_ipucu: str = ""):
    """Bir ilan sayfasını data.json kaydına çevirir. KPSS'li değilse None."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    for t in soup(["script", "style", "noscript"]):
        t.decompose()
    tam = soup.get_text("\n")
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
    tl = kucuk(baslik + "\n" + icerik)

    # KPSS (ya da öğretmenlik için MEB-AGS) şartı var mı?
    ags = "akademi giriş sınavı" in tl
    if not (re.search(r"kpss|kamu personel[i]? seçme sınav", tl) or ags):
        return None
    if ATLA.search(kucuk(baslik)):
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
    if not bit:
        return None
    giris = None
    m = re.search(rf"ilan giriş\s*:\s*(\d{{1,2}})\s*({AY_RE})\s*(\d{{4}})", kucuk(tam))
    if m:
        giris = tarih_kelime(*m.groups())
    giris = giris or bugun()

    # Kurum, kişi sayısı, unvan (başlıktan)
    kurum, kisi, unvan = baslik, None, "Ayrıntılar ilan metninde"
    m = re.match(r"(.+?)[,]?\s+(\d{1,3}(?:\.\d{3})*|\d+)\s+(.+?)\s+(alacak|alımı yapacak|istihdam edecek|alım ilanı)\b",
                 baslik, re.I)
    if m:
        kurum = m.group(1).strip(" ,")
        kisi = int(m.group(2).replace(".", ""))
        u = m.group(3).strip()
        unvan = (u[:1].replace("i", "İ").upper() + u[1:]) if u else unvan

    # Tür
    kb = kucuk(baslik)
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

    return {
        "id": f"m{no}", "kurum": kurum, "unvan": unvan, "kisi": kisi, "tur": tur, "req": req,
        "puan": puan, "bas": bas.isoformat(), "bit": bit_s, "yer": yer, "basvuru": basvuru,
        "kaynak": f"{BASE}/ilan/{no}/", "kAd": "memurlar.net", "sinav": sinav or sv,
        "sartlar": sartlar or ["Şartlar için ilan metnini oku."],
        "not": "Bu ilan otomatik toplandı; puan, tarih ve şartları resmî ilan metninden kontrol et.",
        "pl": pl, "sv": sv, "oto": True,
    }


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


def birlestir(manuel: list, oto: list, durum: dict) -> dict:
    sinir = bugun() - dt.timedelta(days=KAPANAN_SAKLA)
    elle_no = {ilan_no(x.get("kaynak")) for x in manuel} - {None}
    elle_id = {x.get("id") for x in manuel}
    ilanlar = [x for x in manuel if bitis(x) >= sinir]
    for x in oto:
        if x["id"] in elle_id or ilan_no(x["kaynak"]) in elle_no:
            continue
        if bitis(x) >= sinir:
            ilanlar.append(x)
    ilanlar.sort(key=lambda x: str(x.get("bit")))
    return {"guncelleme": dt.datetime.now(TZ).strftime("%Y-%m-%d %H:%M"), "plan": PLAN,
            "durum": durum, "ilanlar": ilanlar}


def main():
    cevrimdisi = "--cevrimdisi" in sys.argv
    manuel = oku(MANUAL, {"ilanlar": []}).get("ilanlar", [])
    onceki = oku(DATA, {"ilanlar": []})
    oto = {x["id"]: x for x in onceki.get("ilanlar", []) if x.get("oto")}
    gorulen = oku(SEEN, {})
    for x in manuel:
        n = ilan_no(x.get("kaynak"))
        if n:
            gorulen.setdefault(n, bugun().isoformat())

    durum = {"tarih": dt.datetime.now(TZ).strftime("%Y-%m-%d %H:%M"), "ulasildi": False, "yeni": 0}
    if cevrimdisi:
        durum["not"] = "Çevrimdışı birleştirme"
        durum["ulasildi"] = onceki.get("durum", {}).get("ulasildi", True)
    elif (izin := robots_izin(ag := Ag())):
        adaylar = {}
        for i in range(GUN + 1):
            g = bugun() - dt.timedelta(days=i)
            url = f"{BASE}/arsiv/{g:%Y/%m/%d}/"
            log("Arşiv:", url)
            html = ag.al(url)
            if html:
                durum["ulasildi"] = True
                for no, t in arsiv_linkleri(html).items():
                    if len(t) > len(adaylar.get(no, "")):
                        adaylar[no] = t
        yeni_no = [n for n in sorted(adaylar, key=int, reverse=True)
                   if n not in gorulen and not ATLA.search(kucuk(adaylar[n]))]
        log(f"{len(adaylar)} ilan bağlantısı, {len(yeni_no)} yeni aday")
        for no in yeni_no[:EN_FAZLA]:
            html = ag.al(f"{BASE}/ilan/{no}/")
            if html is None:
                continue
            gorulen[no] = bugun().isoformat()
            try:
                k = ilan_ayristir(no, html, adaylar.get(no, ""))
            except Exception as e:
                log(f"  ! {no} ayrıştırılamadı: {e}")
                continue
            if k:
                oto[k["id"]] = k
                durum["yeni"] += 1
                log(f"  + {k['kurum']} – {k['unvan']} (son gün {k['bit']})")
        durum["hata"] = ag.hata
    else:
        durum["not"] = "Site erişimi reddetti" if izin is None else "robots.txt izin vermedi"

    veri = birlestir(manuel, list(oto.values()), durum)
    DATA.write_text(json.dumps(veri, ensure_ascii=False, indent=1), encoding="utf-8")
    eski = (bugun() - dt.timedelta(days=120)).isoformat()
    SEEN.write_text(json.dumps({k: v for k, v in gorulen.items() if v >= eski}, ensure_ascii=False, indent=0),
                    encoding="utf-8")
    log(f"Bitti: {len(veri['ilanlar'])} ilan yazıldı, {durum['yeni']} yeni.")


if __name__ == "__main__":
    main()
