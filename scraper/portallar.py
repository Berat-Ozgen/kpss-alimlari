"""Resmî başvuru portalları. Doğrulanmamış sayıları KPSS ilanlarına katma."""
import datetime as dt
import re
import time
from functools import partial
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from kurumlar import AYLAR as AY, PANOLAR, oku_pano

TR = ZoneInfo("Europe/Istanbul")
OSYM = "https://www.osym.gov.tr"
ISKUR = "https://www.iskur.gov.tr/ilanlar/kamu-memur-alim-ilanlari/"
KAPI = "https://kariyerkapisi.gov.tr"
API = "https://api.kariyerkapisi.gov.tr/api/ilan/GetIseAlimPage"
DONEM = re.compile(r"\bKPSS\s*[-–]\s*(20\d\d)/(\d{1,2})\b", re.I)


KOKLER = {urlsplit(u).netloc for u in (OSYM, ISKUR, API, *(x[0] for x in PANOLAR.values()))}


def yonlendir(url, r):
    hedef = urljoin(url, r.headers.get("Location", ""))
    u = urlsplit(hedef)
    if (u.scheme != "https" or u.netloc != urlsplit(url).netloc or hedef == url
            or "\\" in hedef or re.search("captcha|login|giris-yap|access-denied", u.path, re.I)):
        raise ValueError("Güvenli olmayan yönlendirme")
    return hedef


class Okuyucu:
    """Yalnız sabit kamu adreslerine, oturum açmadan, site kurallarına göre eriş."""
    def __init__(self, session):
        self.session = session
        self.kurallar = {}
        self.son = {}

    def al(self, url, sorgu=None):
        u = urlsplit(url)
        kok = f"{u.scheme}://{u.netloc}"
        if u.scheme != "https" or u.netloc not in KOKLER:
            raise ValueError("Beklenmeyen adres")
        ua = self.session.headers["User-Agent"]
        if kok not in self.kurallar:
            adres = kok + "/robots.txt"
            for _ in range(4):
                r = self.session.get(adres, timeout=(9, 25), allow_redirects=False)
                if r.status_code not in (301, 302, 303, 307, 308):
                    break
                adres = yonlendir(adres, r)
            else:
                raise ValueError("robots yönlendirme sınırı")
            robot = RobotFileParser()
            if r.status_code == 404:
                robot.allow_all = True
            elif r.status_code != 200:
                raise ValueError(f"robots.txt HTTP {r.status_code}")
            else:
                robot.parse(r.content.decode("utf-8-sig", "replace").splitlines())
            self.kurallar[kok] = robot
            self.son[kok] = time.monotonic()
        robot = self.kurallar[kok]
        for _ in range(4):
            if not robot.can_fetch(ua, url) or (kok == "https://www.iskur.gov.tr" and urlsplit(url).query):
                raise ValueError("robots.txt izin vermedi")
            ara = max(5 if url == ISKUR else 1.5, robot.crawl_delay(ua) or 0)
            time.sleep(max(0, self.son[kok] + ara - time.monotonic()))
            r = self.session.request("POST" if sorgu else "GET", url, json=sorgu,
                                     timeout=(9, 30), allow_redirects=False)
            self.son[kok] = time.monotonic()
            if sorgu or r.status_code not in (301, 302, 303, 307, 308):
                break
            url = yonlendir(url, r)
        else:
            raise ValueError("Yönlendirme sınırı")
        if r.status_code != 200:
            raise ValueError(f"HTTP {r.status_code}")
        return r.json() if sorgu else BeautifulSoup(r.content, "html.parser", from_encoding="utf-8")


def iskur(oku, gun):
    sayfa = oku(ISKUR)
    iller = {}
    for g in sayfa.select("g[data-iladi][data-count][id]"):
        il, kod = g["data-iladi"], g["id"]
        if not re.fullmatch("[a-z-]+", kod) or not il:
            continue
        n = int(g["data-count"] or 0)
        if n < 0:
            raise ValueError("İlan sayısı geçersiz")
        iller[il] = {"kod": kod, "adet": n}
    if len(iller) != 81:
        raise ValueError("İŞKUR il haritası eksik")
    return [], {"iller": {k: v for k, v in iller.items() if v["adet"]}}


def aralik(metin):
    t = " ".join(metin.replace("İ", "i").lower().split())
    m = re.search(r"tercihlerini\s*,?\s*(\d{1,2})\s*([a-zçğıöşü]+)?\s*[-–—]\s*"
                  r"(\d{1,2})\s+([a-zçğıöşü]+)\s+(20\d\d)\s+tarihleri arasında", t)
    if not m:
        raise ValueError("Tercih tarihleri belirsiz")
    a, ay1, b, ay2, yil = m.groups()
    bit = dt.date(int(yil), AY.index(ay2)+1, int(b))
    ilk_ay = AY.index(ay1 or ay2)+1
    bas = dt.date(bit.year - int(ilk_ay > bit.month), ilk_ay, int(a))
    if not 0 <= (bit-bas).days <= 45:
        raise ValueError("Tercih aralığı geçersiz")

    def saat(gun):
        s = re.search(rf"\b0?{gun.day}\s+{AY[gun.month-1]}\s+{gun.year} tarihinde saat "
                      r"([01]?\d|2[0-3])[:.]([0-5]\d)", t)
        return gun.isoformat() + (f" {int(s[1]):02d}:{s[2]}" if s else "")
    return saat(bas), saat(bit)


def osym(oku, gun):
    liste = oku(OSYM + "/Duyurular/Index").select("a.duyuru-list-item[href], .announcement-item a[href]")
    if not liste:
        raise ValueError("ÖSYM duyuru listesi okunamadı")
    adresler, kayit = set(), []
    for a in liste:
        tarih = a.select_one(".duyuru-list-date")
        if tarih:
            parts = tarih.get_text(" ", strip=True).replace("İ", "i").lower().split()
            if len(parts) == 3 and parts[1] in AY:
                yayin = dt.date(int(parts[2]), AY.index(parts[1])+1, int(parts[0]))
                if not 0 <= (gun-yayin).days <= 60:
                    continue
        ad = " ".join((a.select_one(".duyuru-list-title") or a).stripped_strings)
        m = DONEM.search(ad)
        if not m or not re.search(r"tercih.{0,12}alınması", ad, re.I):
            continue
        url = urljoin(OSYM, a["href"].strip())
        if not url.startswith(OSYM + "/") or url in adresler or len(adresler) >= 5:
            continue
        adresler.add(url)
        sayfa = oku(url)
        metin = " ".join(sayfa.stripped_strings)
        if not any(z.groups() == m.groups() for z in DONEM.finditer(metin)):
            raise ValueError("ÖSYM dönem uyuşmazlığı")
        bas, bit = aralik(metin)
        if bit[:10] < gun.isoformat():
            continue
        kayit.append(dict(id=f"osym-{m[1]}-{m[2]}", kurum="ÖSYM – çeşitli kamu kurumları",
                          unvan=ad, tur="Merkezi yerleştirme", kisi=None, bas=bas, bit=bit,
                          kaynak=url, kAd="ÖSYM", basvuru="https://ais.osym.gov.tr/",
                          yer="ÖSYM AİS", pl="osym", sv="Puan sırası (tercih)",
                          puan="Kadroya göre tercih kılavuzunda", req=[], sinav="Merkezi yerleştirme",
                          sartlar=["Öğrenim ve nitelik kodlarını tercih kılavuzundan kontrol et."],
                          oto=True))
    return kayit, {"adet": len(kayit)}


def kariyer(oku, gun):
    sonuc = oku(API, {"krM_ID": 0, "searchText": "", "il": "0", "ilanTuru": "0"})
    rows = sonuc.get("searchIlan")
    if not isinstance(rows, list) or any(not isinstance(r, dict) or not r.get("ilanBaslik") for r in rows):
        raise ValueError("Kariyer Kapısı listesi okunamadı")
    kayit = []
    for r in rows:
        ad, guid = r["ilanBaslik"], str(r.get("guid", ""))
        if (r.get("ilanTipi") != 1 or not re.fullmatch(r"[\da-fA-F-]{36}", guid)
                or not r.get("kurumAdi") or not re.search(r"\bKPSS\b", ad, re.I)
                or re.search(r"aranma|şartsız|sonuç|iptal|düzeltme|uzatma|aranmıyor|kpss['’]?siz", ad, re.I)):
            continue
        try:
            bas, bit = [dt.datetime.fromisoformat(r[k]).date() for k in ("basTarih", "bitTarih")]
        except (ValueError, KeyError, TypeError):
            continue
        if bit < gun or not 0 <= (bit-bas).days <= 120:
            continue
        url = KAPI + "/IlanDetay?i=" + guid
        kayit.append(dict(id="kk-"+guid, kurum=r["kurumAdi"], unvan=ad, tur="Kamu personeli",
                          kisi=None, bas=str(bas), bit=str(bit), kaynak=url, kAd="Kariyer Kapısı",
                          basvuru=url, yer="Kariyer Kapısı", pl="kk", sv="İlan metninde",
                          puan="KPSS koşulları ilan metninde", req=[], sinav="İlan metninde",
                          sartlar=["Başvuru saatini ve puan şartını kurum ilanından kontrol et."], oto=True))
    return kayit, {"adet": len(kayit)}


KAYNAKLAR = {"ÖSYM": osym, "İŞKUR": iskur, "Kariyer Kapısı": kariyer,
             **{ad: partial(oku_pano, ad) for ad in PANOLAR}}


def tara(ag, takip, durum, oto, simdi=None):
    simdi = simdi or dt.datetime.now(TR)
    tarih = simdi.isoformat(timespec="minutes")
    bilgi = takip.setdefault("portallar", {})
    oku = Okuyucu(ag.s).al
    for ad, tara_bir in KAYNAKLAR.items():
        once = bilgi.get(ad, {})
        try:
            sure = dt.timedelta(hours=3)
            if ad == "ÖSYM" and once.get("hata") == "HTTP 302":
                sure = dt.timedelta(0)
            bekle = simdi - dt.datetime.fromisoformat(once["deneme"]) < sure
        except (KeyError, TypeError, ValueError):
            bekle = False
        if not bekle:
            try:
                yeni, detay = tara_bir(oku, simdi.date())
                for x in yeni:
                    if x["id"] not in oto:
                        durum["yeni"] += 1
                        durum.setdefault("yeniIdler", []).append(x["id"])
                    oto[x["id"]] = x
                bilgi[ad] = dict(detay, deneme=tarih, basari=tarih, ok=True)
                takip.setdefault("erisim", {})[ad] = simdi.date().isoformat()
                if ad in PANOLAR:
                    print(ad, detay["incelenen"], "başlık okundu,", len(detay["duyurular"]), "duyuru")
                else:
                    print(ad, "okundu", len(yeni), "kayıt", len(detay.get("iller", {})), "il")
            except Exception as exc:
                hata = str(exc)[:90] if type(exc) is ValueError else type(exc).__name__
                bilgi[ad] = dict(once, deneme=tarih, ok=False, hata=hata)
                print(ad, "okunamadı", hata)
        durum["kaynaklar"][ad] = bool(bilgi[ad].get("ok"))
    durum["portallar"] = bilgi
    durum["panolar"] = {ad: veri[0] for ad, veri in PANOLAR.items()}
