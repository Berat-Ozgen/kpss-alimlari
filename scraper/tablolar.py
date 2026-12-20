"""HTML ilan metnindeki kadro tablolarını kadro listesine çevirir.

ilan.gov.tr (Devlet Personel Başkanlığı) ilanlarında kadro bilgileri resim değil gerçek HTML tablosu
olarak gelir: unvan, adet, puan türü, taban puan ve nitelik sütunları doğrudan okunabilir.
"""
import re

import kosullar
from kosullar import kucuk

# Sütun başlığı -> alan (sıra önemli: ilk eşleşen alan kazanır, bir alan için ilk sütun alınır)
SUTUNLAR = [
    ("pt", re.compile(r"puan türü|puan turu|^kpss$")),
    ("min", re.compile(r"taban|asgari puan|en az|en düşük|kpss puanı|^puan$")),
    ("adet", re.compile(r"adedi|adet|sayısı|\bsayı\b|kişi|kontenjan")),
    ("ad", re.compile(r"unvan|ünvan|pozisyon|kadro adı|görev adı|branş")),
    ("yas", re.compile(r"\byaş")),
    ("nit", re.compile(r"nitelik|öğrenim|mezuniyet|aranan|özel şart|bölüm")),
    ("cins", re.compile(r"cinsiyet")),
]


def _metin(hucre) -> str:
    return " ".join(hucre.get_text(" ", strip=True).split())


def izgara(tablo) -> list:
    """rowspan/colspan açılmış satır listesi: [[hücre metni, ...], ...]"""
    satirlar, tasinan = [], {}  # tasinan: sütun -> (kalan satır, metin)
    for tr in tablo.find_all("tr"):
        hucreler = tr.find_all(["td", "th"], recursive=False) or tr.find_all(["td", "th"])
        satir, sutun = [], 0
        sira = list(hucreler)
        while sira or sutun in tasinan:
            if sutun in tasinan:
                kalan, m = tasinan[sutun]
                satir.append(m)
                if kalan <= 1:
                    del tasinan[sutun]
                else:
                    tasinan[sutun] = (kalan - 1, m)
                sutun += 1
                continue
            h = sira.pop(0)
            m = _metin(h)
            try:
                cs = max(1, min(int(h.get("colspan", 1) or 1), 30))
                rs = max(1, min(int(h.get("rowspan", 1) or 1), 200))
            except ValueError:
                cs, rs = 1, 1
            for _ in range(cs):
                satir.append(m)
                if rs > 1:
                    tasinan[sutun] = (rs - 1, m)
                sutun += 1
        satirlar.append(satir)
    return satirlar


def sutunlari_bul(satir: list) -> dict:
    out = {}
    for i, h in enumerate(satir):
        k = kucuk(h).strip(" :")
        if not k or len(k) > 90:
            continue
        for alan, desen in SUTUNLAR:
            if alan == "ad" and re.search(r"\bkod|\bno\b|numara", k):   # "Pozisyon Kodu" ad değil
                continue
            if desen.search(k):
                if alan not in out:
                    out[alan] = i
                break
    return out


def _sayi(s: str):
    m = re.search(r"\d{1,4}", (s or "").replace(".", ""))
    return int(m.group()) if m else None


def tablo_kadrolar(soup, bit: str = "", genel_metin: str = "") -> list:
    """Sayfadaki kadro tablolarından [{ad, kisi?, pt?, min?, o?, kosul}] (en fazla 60)."""
    genel = kosullar.cikar(genel_metin, bit) if genel_metin else {}
    m = [int(x) for x in re.findall(r"(?:en az|asgari)\s*(\d{2})", " ".join(kucuk(genel_metin).split()))
         if 40 <= int(x) <= 100]
    if m:
        genel["_min"] = min(m)
    out = []
    for tablo in soup.find_all("table"):
        if tablo.find_parent("table"):
            continue
        satirlar = izgara(tablo)
        bas, sut = None, {}
        for i, s in enumerate(satirlar[:4]):
            c = sutunlari_bul(s)
            if "ad" in c and ({"adet", "pt", "nit", "min"} & set(c)):
                bas, sut = i, c
                break
        if bas is None:
            continue
        basliklar = satirlar[bas]
        for s in satirlar[bas + 1:]:
            if len(out) >= 60:
                break
            if len(s) <= sut["ad"] or s == basliklar or len({x for x in s if x}) <= 1:
                continue
            ad = s[sut["ad"]].strip(" -–")
            if s.count(s[sut["ad"]]) >= 3:   # birçok sütuna yayılmış açıklama satırı ("Genel şartlar ...")
                continue
            if not ad or re.match(r"toplam|genel toplam", kucuk(ad)) or kucuk(ad) == kucuk(basliklar[sut["ad"]]):
                continue
            if sum(c.isupper() for c in ad if c.isalpha()) > 0.85 * max(1, sum(c.isalpha() for c in ad)):
                ad = kosullar.tr_baslik(ad)
            ad = ad_temizle(ad)
            if not ad:
                continue
            govde = "\n".join(f"{basliklar[i] if i < len(basliklar) else ''}: {x}" for i, x in enumerate(s)
                              if x and i not in (sut.get("adet"),))
            d = kosullar.kadro_bilgisi(ad, govde, genel, bit)
            d.pop("kisi", None)
            adet = _sayi(s[sut["adet"]]) if "adet" in sut and sut["adet"] < len(s) else None
            if adet and 0 < adet < 5000:
                d["kisi"] = adet
            if "pt" in sut and sut["pt"] < len(s):
                pts = sorted({f"P{int(n)}" for n in re.findall(r"p\s?-?(\d{1,2})\b", kucuk(s[sut["pt"]]))
                              if 1 <= int(n) <= 48 or int(n) in (93, 94)}, key=lambda p: int(p[1:]))
                if pts:
                    d["pt"] = pts
                    if all(p == "P94" for p in pts):
                        d["o"] = "Lise"
                    elif all(p == "P93" for p in pts):
                        d["o"] = "Önlisans"
                    elif all(p not in ("P93", "P94") for p in pts):
                        d["o"] = "Lisans"
            if "min" in sut and sut["min"] < len(s):
                v = [int(x) for x in re.findall(r"\d{2}", s[sut["min"]]) if 40 <= int(x) <= 100]
                if v:
                    d["min"] = min(v)
            out.append(d)
    return out


def ad_temizle(ad: str) -> str:
    """Kadro adından iç kodları atar: 'Ambarcı (Kod.202T) (İŞKUR Kod/00009933612)' -> 'Ambarcı'"""
    ad = re.sub(r"\s*\((?:[^()]*\bkod\b[^()]*|[^()]*\d{6,}[^()]*)\)", "", ad, flags=re.I)
    ad = " ".join(ad.split()).strip(" ,;-–")
    return kosullar.roma(ad)[:90]


def tablosuz_metin(soup) -> str:
    """Tablolar çıkarılmış düz metin (genel şartlar için)."""
    import copy
    s = copy.copy(soup)
    for t in s.find_all("table"):
        t.decompose()
    return re.sub(r"[ \t\xa0]+", " ", s.get_text("\n"))
