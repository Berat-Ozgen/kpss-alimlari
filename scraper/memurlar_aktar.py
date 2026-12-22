"""Memurlar.net taramasını yayımdan ayırır. Yalnız bu kaynağın farkını taşır."""
import copy
import datetime as dt
import json
import re
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Istanbul")
DOSYA = "memurlar_son.json"
SURE = 6 * 3600
ILAN = re.compile(r"https://www\.memurlar\.net/ilan/(\d+)/(?:[^/?#]+\.html)?")


def zaman(s):
    t = dt.datetime.fromisoformat(s)
    if not t.tzinfo:
        raise ValueError("Saat dilimi eksik")
    return t.astimezone(TZ)


def fark(yeni, eski):
    return {i: v for i, v in yeni.items() if eski.get(i) != v}


def hazirla(k, takip, gorulen, manuel):
    """Tarama başarısızsa çıktı üretme. Ana takip dosyalarını değiştirme."""
    once = copy.deepcopy(takip)
    eski = dict(gorulen)
    oto = takip["oto"]
    for x in manuel:
        if k.mno(x):
            gorulen.setdefault(k.mno(x), k.bugun().isoformat())
    ag = k.Ag()
    ocr = k.OCR(ag)
    durum, duyurular = {"yeni": 0}, []
    bas = dt.datetime.now(TZ).isoformat(timespec="seconds")
    if not k.memurlar_tara(ag, oto, gorulen, duyurular, durum, ocr=ocr):
        raise RuntimeError(ag.mem_hata or "Liste okunamadı")
    k.kontrol_et(ag, manuel, oto, takip, durum, ocr)
    if ag.mem_hata:
        raise RuntimeError(ag.mem_hata)
    ekler = {}
    for i, liste in takip.get("d", {}).items():
        yeni = [d for d in liste if d not in once.get("d", {}).get(i, [])]
        if yeni:
            ekler[i] = yeni
    return {
        "surum": 1, "zaman": bas, "baglanti": durum["baglanti"],
        "oto": fark(oto, once["oto"]), "gorulen": fark(gorulen, eski),
        "duyurular": duyurular, "d": ekler, "ocr": ocr.sayfa,
        "h": fark(takip["h"], once.get("h", {})),
        "tam": fark(takip["tam"], once.get("tam", {})),
        "kontrolHata": ag.hata,
    }


def aktar(p, simdi, takip, oto, gorulen, manuel, duyurular, durum):
    """Yeni paketi yalnız bir kez işle. Zamanı, tarihi ve önceki kaynakları koru."""
    if not p:
        return False
    t = zaman(p["zaman"])
    if not 0 <= (simdi - t).total_seconds() < SURE:
        return False
    son = takip.get("memSonBasari", {}).get("zaman")
    if son and zaman(son) >= t:
        return False
    if p["surum"] != 1 or not 0 < p["baglanti"] <= 1000:
        raise ValueError("Geçersiz liste")
    if not all(isinstance(p[a], dict) for a in ("oto", "gorulen", "d", "h", "tam")):
        raise ValueError("Geçersiz paket yapısı")
    if not isinstance(p["duyurular"], list) or not all(isinstance(l, list) for l in p["d"].values()):
        raise ValueError("Geçersiz duyuru listesi")
    if not all(isinstance(p.get(a, 0), int) and p.get(a, 0) >= 0 for a in ("kontrolHata", "ocr")):
        raise ValueError("Geçersiz sayaç")
    for no, tarih in p["gorulen"].items():
        dt.date.fromisoformat(tarih)
        if not no.isdigit():
            raise ValueError("Geçersiz ilan numarası")
    for i, x in p["oto"].items():
        url = ILAN.fullmatch(x["kaynak"])
        if not url or i != "m" + url[1] or x["id"] != i or not x.get("oto") or not x["kurum"]:
            raise ValueError("Geçersiz ilan")
        dt.date.fromisoformat(x["bit"][:10])
    izinli = set(oto) | set(p["oto"]) | {x["id"] for x in manuel}
    for alan in ("h", "tam", "d"):
        if not set(p[alan]) <= izinli:
            raise ValueError("Bilinmeyen takip kaydı")
    for alan in ("tam", "h"):
        if not all(isinstance(v, dict) for v in p[alan].values()):
            raise ValueError("Geçersiz takip bilgisi")
    for d in p["duyurular"] + [e for lst in p["d"].values() for e in lst]:
        if not d["tip"] or not d["ozet"] or not ILAN.fullmatch(d["link"]):
            raise ValueError("Geçersiz duyuru bağlantısı")
    yeni = [i for i in p["oto"] if i not in oto]
    oto.update(p["oto"])
    gorulen.update(p["gorulen"])
    duyurular.extend(p["duyurular"])
    for alan in ("h", "tam"):
        takip.setdefault(alan, {}).update(p[alan])
    for i, ekler in p["d"].items():
        lst = takip.setdefault("d", {}).setdefault(i, [])
        for e in ekler:
            if e not in lst:
                lst.append(e)
    durum["yeni"] += len(yeni)
    if yeni:
        durum.setdefault("yeniIdler", []).extend(yeni)
    durum["baglanti"] = p["baglanti"]
    durum["kontrol"] = len(p["h"])
    durum["kontrolHata"] = p.get("kontrolHata", 0)
    durum["degisen"] = sum(len(v) for v in p["d"].values())
    durum["ocrSayfa"] = p.get("ocr", 0)
    takip["memSonBasari"] = {"ortam": "Harici tarama", "zaman": p["zaman"],
                             "baglanti": p["baglanti"], "alinan": len(yeni),
                             "kontrolHata": p.get("kontrolHata", 0)}
    takip.setdefault("erisim", {})["memurlar.net"] = t.date().isoformat()
    takip.setdefault("geriDoldurma", t.date().isoformat())
    if takip.get("memHata"):
        takip["memSonDogrudanHata"] = takip.pop("memHata")
    takip["memSonraki"] = max(takip.get("memSonraki", 0), int(t.timestamp()) + SURE)
    return True


def main():
    import kpss_scraper as k

    def oku(yol):
        return json.loads(yol.read_text(encoding="utf-8"))

    yol = k.TAKIP.with_name(DOSYA)
    takip = oku(k.TAKIP)
    simdi = dt.datetime.now(TZ)
    if yol.exists():
        once = zaman(oku(yol)["zaman"])
        # Tam saatli görevlerin birkaç dakika erken başlamasına tolerans.
        if (simdi - once).total_seconds() < 2.75 * 3600:
            print("Yakın zamanda tarandı. Yeni paket üretilmedi.")
            return
        son = takip.get("memSonBasari", {}).get("zaman")
        if (not son or zaman(son) < once) and (simdi - once).total_seconds() < SURE:
            raise RuntimeError("Önceki paket henüz işlenmedi")
    if "429" in takip.get("memHata", "") and takip.get("memSonraki", 0) > simdi.timestamp():
        raise RuntimeError("Kaynağın bekleme süresi dolmadı")
    with tempfile.TemporaryDirectory() as gecici:
        k.OCR_DIR = Path(gecici)
        orijinal, gorulen, manuel = copy.deepcopy(takip), oku(k.SEEN), oku(k.MANUAL)["ilanlar"]
        paket = hazirla(k, takip, dict(gorulen), manuel)
        if not aktar(paket, dt.datetime.now(TZ), orijinal, orijinal["oto"], gorulen,
                     manuel, [], {"yeni": 0}):
            raise RuntimeError("Yeni tarama doğrulanamadı")
    # Yalnız tek JSON yaz. Kaynak HTML, çerez ve OCR dosyaları taşınmaz.
    ham = json.dumps(paket, ensure_ascii=False, indent=1, allow_nan=False) + "\n"
    if len(ham.encode()) > 750000:
        raise ValueError("Beklenmedik paket boyutu")
    gecici = yol.with_suffix(".tmp")
    gecici.write_text(ham, encoding="utf-8")
    gecici.replace(yol)
    print("Paket hazır", paket["zaman"], paket["baglanti"], "bağlantı,", len(paket["oto"]), "ilan farkı")


if __name__ == "__main__":
    main()
