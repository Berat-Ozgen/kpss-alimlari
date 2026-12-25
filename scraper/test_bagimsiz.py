"""Haricî görev olmadan güncelleme, kesinti ve yerel sunucu testleri."""
import datetime as dt
import http.client
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import kpss_scraper as k

sys.path.insert(0, str(k.ROOT))
import baslat


class Bagimsiz(unittest.TestCase):
    def test_aktarimsiz(self):
        # Dış paket yok, bir portal biçim değiştirdi, Memurlar.net erişimi kapalı.
        def bozuk(ag, yeni, okunan, ekler, sayilar, gun):
            okunan["ilg:123"] = k.bugun().isoformat()
            raise ValueError("Hatalı liste")

        def gazete(ag, yeni, okunan, ekler, sayilar, gun):
            yeni["rg-1"] = dict(id="rg-1", kurum="Örnek", unvan="Memur", req=[], oto=True,
                                kaynak=k.RG + "/ilan.pdf", bas=str(k.bugun()), bit=str(k.bugun()))
            sayilar.update(yeni=1, yeniIdler=["rg-1"])
            return True

        with tempfile.TemporaryDirectory() as tmp:
            dosyalar = {a: Path(tmp) / getattr(k, a).name for a in
                        ("DATA", "FEED", "SEEN", "TAKIP", "MANUAL", "OCR_DIR")}
            with patch.multiple(k, **dosyalar), patch.object(k.portallar, "tara"), \
                    patch.object(k, "memurlar_tara", return_value=False), \
                    patch.object(k, "ilg_tara", bozuk), patch.object(k, "rg_tara", gazete):
                k.main()
                j = json.loads(k.DATA.read_text(encoding="utf-8"))
                self.assertEqual(j["ilanlar"][0]["id"], "rg-1")
                self.assertNotIn("ilg:123", json.loads(k.SEEN.read_text()))
                self.assertTrue(j["durum"]["ulasildi"])
                self.assertEqual(j["durum"]["kaynaklar"],
                                 {"memurlar.net": False, "ilan.gov.tr": False, "Resmî Gazete": True})
                self.assertNotIn("memSonBasari", j["durum"])
                self.assertEqual(list(j["durum"]["basariSaatleri"]), ["Resmî Gazete"])

    def test_tam_kesintide_son_liste(self):
        with tempfile.TemporaryDirectory() as tmp:
            dosyalar = {a: Path(tmp) / getattr(k, a).name for a in
                        ("DATA", "FEED", "SEEN", "TAKIP", "MANUAL", "OCR_DIR")}
            with patch.multiple(k, **dosyalar), patch.object(k.portallar, "tara"), \
                    patch.object(k, "memurlar_tara", return_value=False), \
                    patch.object(k, "ilg_tara", return_value=False), patch.object(k, "rg_tara", return_value=False):
                kayit = {"id": "onceki", "kurum": "Örnek", "unvan": "Memur", "bit": "2026-10-01"}
                tarih = "2026-10-01 10:20"
                k.yaz(k.DATA, json.dumps({"ilanlar": [kayit], "guncelleme": tarih}))
                k.main()
                j = json.loads(k.DATA.read_text(encoding="utf-8"))
                self.assertFalse(j["durum"]["ulasildi"])
                self.assertEqual(j["guncelleme"], tarih)
                self.assertEqual(j["ilanlar"], [kayit])

    def test_kesinti(self):
        with patch.object(k, "bugun", return_value=dt.date(2026, 12, 20)):
            self.assertEqual(k.tarama_gunu({"rg": "2026-12-10"}, "rg"), 11)
            self.assertEqual(k.tarama_gunu({"rg": "2026-01-01"}, "rg"), k.GUN_ILK)
            self.assertEqual(k.tarama_gunu({}, "rg"), k.GUN)

    def test_kayit_korunur(self):
        with tempfile.TemporaryDirectory() as tmp:
            yol = Path(tmp) / "data.json"
            k.yaz(yol, "önceki")
            with patch.object(Path, "replace", side_effect=OSError), self.assertRaises(OSError):
                k.yaz(yol, "yeni")
            self.assertEqual(yol.read_text(encoding="utf-8"), "önceki")
            self.assertEqual(list(Path(tmp).iterdir()), [yol])

    def test_yerel(self):
        with tempfile.TemporaryDirectory() as tmp, \
                patch.multiple(k, **{a: getattr(k, a) for a in ("SITE","DATA","TAKIP","SEEN","OCR_DIR","FEED")}), \
                baslat.ThreadingHTTPServer(("127.0.0.1", 0), baslat.Uygulama) as sunucu:
            adres = f"http://127.0.0.1:{sunucu.server_port}/"
            baslat.hazirla(Path(tmp), adres)
            self.assertFalse(k.TAKIP.with_name("memurlar_son.json").exists())
            self.assertEqual(k.DATA.parent, Path(tmp))
            threading.Thread(target=sunucu.serve_forever, daemon=True).start()
            try:
                for yol, kod in (("/", 200), ("/data.json", 200), ("/sw.js", 200),
                                 ("/scraper/seen.json", 404), ("/.yerel/takip.json", 404),
                                 ("/../manual.json", 404), ("/.git/config", 404)):
                    c = http.client.HTTPConnection("127.0.0.1", sunucu.server_port, timeout=4)
                    c.request("GET", yol)
                    with c.getresponse() as r:
                        self.assertEqual(r.status, kod)
                        if yol == "/data.json":
                            self.assertIn("ilanlar", json.load(r))
                    c.close()
            finally:
                sunucu.shutdown()


if __name__ == "__main__":
    unittest.main()
