#!/usr/bin/env python3
"""Günlük taramanın sağlık kontrolü ve bildirimi.

Sorun varsa depoda "tarama-sorunu" etiketli bir kayıt (issue) açar ve depo sahibini anar;
GitHub bunu e-postayla ve (GitHub mobil uygulaması kuruluysa) telefona bildirim olarak iletir.
Sorunlar değişirse aynı kayda yorum ekler; her şey düzelince kaydı kendiliğinden kapatır.

GitHub Actions içinde çalışır. Ortam değişkenleri:
  GITHUB_TOKEN, GITHUB_REPOSITORY, SAHIP (depo sahibi), CALISMA_URL (bu çalışmanın adresi),
  TARAMA_SONUC (tarama adımının sonucu: success / failure / cancelled)
Yerel deneme:  python scraper/saglik.py --kuru   (GitHub'a bir şey göndermez, yalnızca yazdırır)
"""
import datetime as dt
import hashlib
import json
import os
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
TZ = ZoneInfo("Europe/Istanbul")
ETIKET = "tarama-sorunu"
YENI_ILAN_GUN = int(os.getenv("YENI_ILAN_GUN", "10"))   # bu kadar gün yeni ilan gelmezse uyar
ERISIM_GUN = 2                                           # memurlar.net'e bu kadar gün ulaşılamazsa uyar


def bugun():
    return dt.datetime.now(TZ).date()


def sorunlari_bul(veri: dict, tarama_sonuc: str) -> list:
    out = []
    if tarama_sonuc not in ("success", ""):
        out.append("Tarama programı hata verdi ya da süre sınırına takıldı; bugünkü güncelleme yapılamadı.")
    d = veri.get("durum") or {}
    kay = d.get("kaynaklar") or {}
    son = d.get("sonErisim") or {}
    if kay.get("memurlar.net") is False:
        g = son.get("memurlar.net")
        gun = (bugun() - dt.date.fromisoformat(g)).days if g else None
        if gun is None or gun >= ERISIM_GUN - 1:
            out.append("Ana ilan kaynağı memurlar.net'e ulaşılamadı"
                       + (f" (son başarılı erişim: {g})." if g else ".")
                       + (" Site, GitHub sunucularını engellemiş olabilir." if d.get("not", "").startswith("memurlar.net erişimi") else ""))
    if kay.get("memurlar.net") and d.get("baglanti", 1) == 0:
        out.append("memurlar.net arşiv sayfalarında hiç ilan bağlantısı bulunamadı; sitenin sayfa yapısı değişmiş olabilir.")
    sy = d.get("sonYeni")
    if sy and (bugun() - dt.date.fromisoformat(sy)).days >= YENI_ILAN_GUN:
        out.append(f"{YENI_ILAN_GUN} gündür otomatik olarak yeni ilan eklenmedi (son: {sy}). "
                   "İlan okuyucu bozulmuş olabilir.")
    g = veri.get("guncelleme")
    if g:
        try:
            gun = (bugun() - dt.date.fromisoformat(str(g)[:10])).days
            if gun >= 2:
                out.append(f"Site verisi {gun} gündür güncellenmedi (son güncelleme: {g}).")
        except ValueError:
            pass
    return out


def imza(sorunlar: list) -> str:
    return hashlib.sha1("\n".join(sorted(s.split(" (son")[0][:60] for s in sorunlar)).encode()).hexdigest()[:10]


class GitHub:
    def __init__(self, depo: str, token: str):
        import requests
        self.r = requests.Session()
        self.r.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                               "X-GitHub-Api-Version": "2022-11-28"})
        self.u = f"https://api.github.com/repos/{depo}"

    def _c(self, yontem, yol, **k):
        r = self.r.request(yontem, self.u + yol, timeout=30, **k)
        if r.status_code >= 400 and not (yontem == "POST" and yol == "/labels" and r.status_code == 422):
            raise RuntimeError(f"GitHub {yontem} {yol}: {r.status_code} {r.text[:200]}")
        return r.json() if r.text else {}

    def acik_kayit(self):
        k = self._c("GET", f"/issues?state=open&labels={ETIKET}&per_page=5")
        return k[0] if k else None

    def son_imza(self, kayit) -> str:
        metinler = [kayit.get("body") or ""] + [c.get("body") or "" for c in
                                                self._c("GET", f"/issues/{kayit['number']}/comments?per_page=100")]
        for m in reversed(metinler):
            if "<!-- imza:" in m:
                return m.split("<!-- imza:")[1].split(" ")[0]
        return ""

    def ac(self, baslik, govde):
        self._c("POST", "/labels", json={"name": ETIKET, "color": "d93f0b",
                                         "description": "Otomatik ilan taramasında sorun"})
        return self._c("POST", "/issues", json={"title": baslik, "body": govde, "labels": [ETIKET]})

    def yorum(self, no, govde):
        return self._c("POST", f"/issues/{no}/comments", json={"body": govde})

    def kapat(self, no):
        return self._c("PATCH", f"/issues/{no}", json={"state": "closed", "state_reason": "completed"})


def govde(sorunlar, sahip, url, imz, ilk=True):
    satirlar = [f"@{sahip}" if (ilk and sahip) else "", "**Günlük ilan taramasında sorun var.**" if ilk else
                "**Sorunlar değişti:**", ""]
    satirlar += [f"- {s}" for s in sorunlar]
    satirlar += ["", f"Çalışma kaydı: {url}" if url else "",
                 "Site bu sırada bir önceki başarılı taramadaki ilanları göstermeye devam ediyor. "
                 "Sorun kendiliğinden düzelirse bu kayıt otomatik kapanır." if ilk else "",
                 f"<!-- imza:{imz} -->"]
    return "\n".join(s for s in satirlar if s is not None)


def main():
    kuru = "--kuru" in sys.argv
    try:
        veri = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
    except Exception:
        veri = {}
    sorunlar = sorunlari_bul(veri, os.getenv("TARAMA_SONUC", "success"))
    imz = imza(sorunlar) if sorunlar else ""
    print("Sorunlar:" if sorunlar else "Sorun yok.", *[f"\n- {s}" for s in sorunlar])
    if kuru or not os.getenv("GITHUB_TOKEN"):
        return
    gh = GitHub(os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"])
    url, sahip = os.getenv("CALISMA_URL", ""), os.getenv("SAHIP", "")
    kayit = gh.acik_kayit()
    if sorunlar and not kayit:
        k = gh.ac("Otomatik ilan taramasında sorun var", govde(sorunlar, sahip, url, imz))
        print("Kayıt açıldı:", k.get("html_url"))
    elif sorunlar and kayit and gh.son_imza(kayit) != imz:
        gh.yorum(kayit["number"], govde(sorunlar, sahip, url, imz, ilk=False))
        print("Kayda yorum eklendi:", kayit.get("html_url"))
    elif not sorunlar and kayit:
        gh.yorum(kayit["number"], "Tarama yeniden sorunsuz çalıştı; kayıt kapatılıyor."
                                  + (f"\n\nÇalışma kaydı: {url}" if url else ""))
        gh.kapat(kayit["number"])
        print("Kayıt kapatıldı:", kayit.get("html_url"))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # bildirim hatası günlük güncellemeyi bozmasın
        print("Bildirim gönderilemedi:", e)
