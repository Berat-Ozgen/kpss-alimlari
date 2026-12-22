"""Sağlık kontrolü ve bildirim akışı testi (ağa çıkmaz):  python scraper/test_saglik.py"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import saglik as S

S.bugun = lambda: dt.date(2026, 12, 20)
SONUC = []


def kontrol(ad, kosul, ek=""):
    print(("TAMAM " if kosul else "HATA  ") + ad + ("" if kosul else f"  -> {ek}"))
    SONUC.append(bool(kosul))


IYI = {"guncelleme": "2026-12-20 07:20", "durum": {"kaynaklar": {"memurlar.net": True, "Resmî Gazete": False},
       "sonErisim": {"memurlar.net": "2026-12-20", "Resmî Gazete": "2026-12-10"}, "baglanti": 30, "sonYeni": "2026-12-18"}}


class SahteGH(S.GitHub):
    def __init__(self):
        self.kayitlar, self.yorumlar, self.no = {}, {}, 0

    def acik_kayit(self):
        a = [k for k in self.kayitlar.values() if k["state"] == "open"]
        return a[0] if a else None

    def son_imza(self, kayit):
        ms = [kayit["body"]] + self.yorumlar.get(kayit["number"], [])
        for m in reversed(ms):
            if "<!-- imza:" in m:
                return m.split("<!-- imza:")[1].split(" ")[0]
        return ""

    def ac(self, baslik, govde):
        self.no += 1
        self.kayitlar[self.no] = {"number": self.no, "title": baslik, "body": govde, "state": "open"}
        return self.kayitlar[self.no]

    def yorum(self, no, govde):
        self.yorumlar.setdefault(no, []).append(govde)

    def kapat(self, no):
        self.kayitlar[no]["state"] = "closed"


def calistir(gh, veri, sonuc="success"):
    S.json.loads = lambda _t, _v=veri: _v  # data.json yerine verilen veri
    S.os.environ.update({"GITHUB_TOKEN": "x", "GITHUB_REPOSITORY": "a/b", "SAHIP": "kisi", "TARAMA_SONUC": sonuc,
                         "CALISMA_URL": "https://github.com/a/b/actions/runs/1"})
    S.GitHub = lambda *_: gh
    S.main()


def main():
    kontrol("Sağlıklı veride sorun yok (Resmî Gazete'ye ulaşılamaması sorun sayılmaz)", S.sorunlari_bul(IYI, "success") == [])
    kontrol("Tarama hatası yakalanıyor", len(S.sorunlari_bul(IYI, "failure")) == 1)
    kotu = {**IYI, "durum": {**IYI["durum"], "kaynaklar": {"memurlar.net": False}, "sonErisim": {"memurlar.net": "2026-12-18"}}}
    kontrol("memurlar.net'e ulaşılamaması yakalanıyor", any("memurlar.net'e ulaşılamadı" in s for s in S.sorunlari_bul(kotu, "success")))
    yerel = {**IYI, "durum": {**IYI["durum"], "kaynaklar": {"memurlar.net": False},
                             "not": "memurlar.net robots.txt HTTP 403"}}
    kontrol("Yerel başarı GitHub erişim hatasını gizlemez",
            any("403" in s for s in S.sorunlari_bul(yerel, "success")))
    bos = {**IYI, "durum": {**IYI["durum"], "baglanti": 0}}
    kontrol("Site yapısı değişikliği yakalanıyor", any("yapısı" in s for s in S.sorunlari_bul(bos, "success")))
    ilg = {**IYI, "durum": {**IYI["durum"], "kaynaklar": {"memurlar.net": True, "ilan.gov.tr": False},
                            "sonErisim": {"memurlar.net": "2026-12-20", "ilan.gov.tr": "2026-12-17"}}}
    kontrol("ilan.gov.tr'ye günlerce ulaşılamaması yakalanıyor", any("ilan.gov.tr" in s for s in S.sorunlari_bul(ilg, "success")))
    ilg1 = {**ilg, "durum": {**ilg["durum"], "sonErisim": {"memurlar.net": "2026-12-20", "ilan.gov.tr": "2026-12-19"}}}
    kontrol("ilan.gov.tr'deki kısa kesinti sorun sayılmaz", S.sorunlari_bul(ilg1, "success") == [])
    eski = {**IYI, "durum": {**IYI["durum"], "sonYeni": "2026-12-05"}}
    kontrol("Uzun süre yeni ilan gelmemesi yakalanıyor", any("yeni ilan eklenmedi" in s for s in S.sorunlari_bul(eski, "success")))

    gh = SahteGH()
    calistir(gh, IYI)
    kontrol("Sorun yokken kayıt açılmıyor", not gh.kayitlar)
    calistir(gh, IYI, "failure")
    k = gh.acik_kayit()
    kontrol("Sorun çıkınca kayıt açılıyor ve sahibi anılıyor", k and "@kisi" in k["body"] and "runs/1" in k["body"])
    calistir(gh, IYI, "failure")
    kontrol("Aynı sorun tekrar edince yorum yığılmıyor", not gh.yorumlar)
    calistir(gh, bos, "failure")
    kontrol("Sorun değişince tek yorum ekleniyor", len(gh.yorumlar.get(k["number"], [])) == 1)
    calistir(gh, IYI)
    kontrol("Düzelince kayıt kapanıyor", gh.kayitlar[k["number"]]["state"] == "closed" and len(gh.yorumlar[k["number"]]) == 2)

    print("\nSONUÇ:", "hepsi geçti" if all(SONUC) else f"{SONUC.count(False)} test başarısız")
    sys.exit(0 if all(SONUC) else 1)


if __name__ == "__main__":
    main()
