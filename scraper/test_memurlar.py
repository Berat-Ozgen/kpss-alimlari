"""Memurlar.net erişim ve yeni liste düzeni için çevrimdışı testler."""
import datetime as dt
import time
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import kpss_scraper as k


def yanit(kod, metin="", **headers):
    return SimpleNamespace(status_code=kod, text=metin, content=metin.encode(),
                           encoding="utf-8", headers=headers)


IZIN = yanit(200, "User-agent: *\nDisallow: /ara\n")
LISTE = yanit(200, """<div class="card-timeline">
<a href="/ilan/123/ornek.html">Örnek Belediyesi 3 memur alacak</a>
<a href="https://example.org/ilan/999/yabanci.html">Dış bağlantı</a>
</div><aside><a href="/ilan/222/diger.html">Başka haber</a></aside>""")
DETAY = yanit(200, """<article><header><h1>Örnek Belediyesi 3 memur alacak</h1>
İlan Giriş : 21 Aralık 2026</header>
<div data-article-body>KPSS P3 en az 70 puan. Başvurular 21-31 Aralık 2026 tarihleri arasında alınacaktır.</div>
<aside>Son başvuru tarihi 27 Aralık 2026</aside></article>""")


@patch.object(k, "BEKLE", 0)
class MemurlarTest(unittest.TestCase):
    def tara(self, *yanitlar):
        self.ag = k.Ag()
        self.ag.s.get = Mock(side_effect=yanitlar)
        self.oto, self.gorulen, self.durum = {}, {}, {"yeni": 0}
        with patch.object(k, "bugun", return_value=dt.date(2026, 12, 22)):
            return k.memurlar_tara(self.ag, self.oto, self.gorulen, [], self.durum)

    def test_liste_detay(self):
        self.assertTrue(self.tara(IZIN, LISTE, DETAY))
        self.assertEqual(self.durum["baglanti"], 1)
        self.assertEqual(self.oto["m123"]["bit"][:10], "2026-12-31")
        self.assertEqual(self.oto["m123"]["kaynak"], k.BASE + "/ilan/123/ornek.html")
        self.assertEqual(self.ag.s.get.call_count, 3)

    def test_robots(self):
        for r in (yanit(403), yanit(200, "User-agent: *\nDisallow: /son-dakika-ilanlar"), TimeoutError()):
            self.assertFalse(self.tara(r))
            self.assertEqual(self.ag.hata, 1)
            self.assertEqual(self.ag.s.get.call_count, 1)

    def test_detay_izni(self):
        self.assertFalse(self.tara(yanit(200, "User-agent: *\nDisallow: /ilan/123/"), LISTE))
        self.assertEqual(self.ag.s.get.call_count, 2)
        self.assertFalse(self.gorulen)

    def test_bos_veya_kayip_liste(self):
        for r in (yanit(404), yanit(200, "<html>Bakım</html>")):
            self.assertFalse(self.tara(IZIN, r))
            self.assertTrue(self.ag.mem_hata)
            self.assertEqual(self.ag.hata, 1)

    def test_hiz_siniri(self):
        bas = time.time()
        self.assertFalse(self.tara(IZIN, LISTE, yanit(429, **{"Retry-After": "14400"})))
        self.assertGreaterEqual(self.ag.mem_bekle, bas + 14400)
        self.assertFalse(self.gorulen)

    def test_itiraz_tarihi(self):
        metin = ("Adaylar başvurularını 28/12/2026 gününden 15/01/2027 gününe kadar yapabilir. "
                 "Başvurusu kabul edilmeyenler 05/02/2027 tarihine kadar itiraz edebilir.")
        self.assertEqual(k.bitis_bul(metin, dt.date(2026, 12, 22)), dt.date(2027, 1, 15))


if __name__ == "__main__":
    unittest.main()
