"""Dışarıda taranan Memurlar.net ilanlarının yayım ve tekrar işleme testleri."""
import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import kpss_scraper as k
import memurlar_aktar as m
from test_memurlar import IZIN, LISTE, DETAY, yanit


class Aktar(unittest.TestCase):
    def setUp(self):
        self.an = dt.datetime.now(m.TZ).replace(microsecond=0)
        self.t = {"memHata": "robots.txt HTTP 403", "oto": {"rg-k": {"id": "rg-k"}},
                  "erisim": {"memurlar.net": "2026-12-19"}}
        self.d = {"yeni": 0}
        self.seen = {"ilg:1": "2026-12-19"}
        self.p = {"surum": 1, "zaman": self.an.isoformat(), "baglanti": 50,
                  "oto": {"m123": {"id": "m123", "oto": True, "kurum": "Örnek",
                                   "bit": "2027-01-20", "kaynak": k.BASE + "/ilan/123/ornek.html"}},
                  "gorulen": {"123": "2026-12-22"}, "h": {}, "d": {}, "tam": {}, "duyurular": []}

    def uygula(self, saat=0):
        return m.aktar(self.p, self.an + dt.timedelta(hours=saat), self.t, self.t["oto"],
                       self.seen, [], [], self.d)

    def test_tekrar_ve_eski_kaynak(self):
        self.assertTrue(self.uygula())
        self.assertFalse(self.uygula(1))
        self.assertEqual(self.d["yeniIdler"], ["m123"])
        self.assertEqual(set(self.t["oto"]), {"m123", "rg-k"})
        self.assertEqual(set(self.seen), {"123", "ilg:1"})
        self.assertNotIn("memHata", self.t)
        self.assertIn("403", self.t["memSonDogrudanHata"])
        self.assertEqual(self.t["memSonraki"], int(self.an.timestamp()) + 21600)

    def test_gecmis_ve_gelecek(self):
        for saat in (-1, 6, 24):
            self.assertFalse(self.uygula(saat))
        self.assertEqual(self.t["erisim"]["memurlar.net"], "2026-12-19")
        self.assertIn("memHata", self.t)

    def test_gecersiz_veri(self):
        self.p["oto"]["m123"]["kaynak"] = "https://example.org/ilan/123/test.html"
        with self.assertRaises(ValueError):
            self.uygula()
        self.assertNotIn("123", self.seen)
        self.assertIn("memHata", self.t)

    def test_tarama_ve_tekrar(self):
        takip = {"oto": {}}
        with patch.object(k, "bugun", return_value=dt.date(2026, 12, 22)), \
             patch.object(k, "BEKLE", 0), \
             patch("requests.Session.get", side_effect=[IZIN, LISTE, DETAY]):
            self.p = m.hazirla(k, takip, {}, [])
        self.an = m.zaman(self.p["zaman"])
        self.assertTrue(self.uygula())
        self.assertEqual(self.t["oto"]["m123"]["bit"][:10], "2026-12-31")
        self.assertFalse(self.uygula(2))

    def test_reddedilen_tarama(self):
        with patch("requests.Session.get", return_value=yanit(403)):
            with self.assertRaisesRegex(RuntimeError, "403"):
                m.hazirla(k, {"oto": {}}, {}, [])

    def test_bagli_akisin_suresi(self):
        with tempfile.TemporaryDirectory() as tmp:
            kok = Path(tmp)
            alanlar = {a: kok / getattr(k, a).name for a in ("DATA", "MANUAL", "TAKIP", "SEEN", "OCR_DIR", "FEED")}
            (kok / m.DOSYA).write_text(json.dumps({**self.p, "oto": {}, "gorulen": {}}))
            alanlar["TAKIP"].write_text(json.dumps({"memHata": "HTTP 403"}))
            with patch.object(k.portallar, "tara"), patch.multiple(k, **alanlar), patch.object(k, "rg_tara", return_value=True), \
                 patch.object(k, "ilg_tara", return_value=True), \
                 patch.object(k, "memurlar_tara", return_value=False) as tara:
                k.main()
                k.main()
                tara.assert_not_called()
                sonuc = json.loads(k.DATA.read_text())["durum"]
                self.assertTrue(sonuc["kaynaklar"]["memurlar.net"])
                self.assertEqual(sonuc["memSonBasari"]["ortam"], "Harici tarama")
                with patch("time.time", return_value=self.an.timestamp() + 21601):
                    k.main()
                tara.assert_called_once()
                sonuc = json.loads(k.DATA.read_text())["durum"]
                self.assertFalse(sonuc["kaynaklar"]["memurlar.net"])
                self.assertTrue(sonuc["kaynaklar"]["ilan.gov.tr"])


if __name__ == "__main__":
    unittest.main()
