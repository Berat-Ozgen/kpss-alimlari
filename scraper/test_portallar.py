"""Yeni portallar için ağ kullanmayan kontroller."""
import datetime as dt
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from bs4 import BeautifulSoup
import kpss_scraper as k
import portallar as p

GUN = dt.date(2026, 12, 23)


class Portallar(unittest.TestCase):
    def test_osym(self):
        liste = BeautifulSoup('<li class="announcement-item"><a href="/tercih">KPSS-2026/2: '
                              'Tercih Alınması</a><a href="/sonuc">KPSS-2026/2 Sonuçlar</a></li>', 'html.parser')
        detay = BeautifulSoup("KPSS-2026/2 Adaylar tercihlerini, 17-24 Aralık 2026 tarihleri arasında "
                              "yapabilir. 24 Aralık 2026 tarihinde saat 23.59", "html.parser")
        oku = Mock(side_effect=[liste, detay])
        ilan, _ = p.osym(oku, GUN)
        self.assertEqual(oku.call_count, 2)
        self.assertEqual(ilan[0]["bit"], "2026-12-24 23:59")
        elle = dict(ilan[0], id="eski", bit="2026-12-24", kaynak=p.OSYM)
        with patch.object(k, "bugun", return_value=GUN):
            veri = k.birlestir([elle], ilan, {})
        self.assertEqual([x["id"] for x in veri["ilanlar"]], ["eski"])
        self.assertEqual(veri["ilanlar"][0]["kaynak"], p.OSYM + "/tercih")
        with self.assertRaises(ValueError):
            p.aralik("Tercih sonuçları 24 Aralık 2026 tarihinde açıklandı.")

    def test_iskur(self):
        harita = "".join(f'<g id="il" data-iladi="İl {n}" data-count="{n or ""}"></g>'
                         for n in range(81))
        oku = Mock(return_value=BeautifulSoup(harita, "html.parser"))
        ilan, detay = p.iskur(oku, GUN)
        self.assertFalse(ilan)
        self.assertEqual(detay["iller"]["İl 2"]["adet"], 2)
        self.assertNotIn("İl 0", detay["iller"])
        oku.assert_called_once_with(p.ISKUR)
        with self.assertRaises(ValueError):
            p.iskur(lambda _: BeautifulSoup("", "html.parser"), GUN)

    def test_kariyer(self):
        r = dict(ilanTipi=1, guid="00112233-4455-6677-8899-aabbccddeeff", kurumAdi="Test",
                 basTarih="2026-12-21", bitTarih="2026-12-25", ilanBaslik="KPSS ile memur alımı")
        oku = Mock(return_value={"searchIlan": [r, dict(r, ilanBaslik="Staj"), dict(r, bitTarih=None),
                                               dict(r, ilanBaslik="KPSS şartı aranmayacaktır")]})
        ilan, _ = p.kariyer(oku, GUN)
        self.assertEqual(len(ilan), 1)
        self.assertTrue(ilan[0]["kaynak"].startswith(p.KAPI + "/IlanDetay"))

    def test_ret(self):
        s = Mock(headers={"User-Agent": "kpss-alimlari-bot"})
        s.get.return_value = SimpleNamespace(url="https://api.kariyerkapisi.gov.tr/robots.txt",
                                             status_code=406, history=[])
        with self.assertRaises(ValueError):
            p.kariyer(p.Okuyucu(s).al, GUN)
        s.request.assert_not_called()

    def test_kesinti(self):
        simdi = dt.datetime(2026, 12, 23, 2, tzinfo=p.TR)
        oku = Mock(side_effect=[([], {"adet": 3}), ValueError("HTTP 403")])
        durum, takip = {"kaynaklar": {}}, {}
        with patch.object(p, "KAYNAKLAR", {"ÖSYM": oku}):
            for saat in (0, 1, 4):
                p.tara(Mock(), takip, durum, {}, simdi+dt.timedelta(hours=saat))
        self.assertEqual(oku.call_count, 2)
        self.assertFalse(durum["kaynaklar"]["ÖSYM"])
        self.assertEqual(durum["portallar"]["ÖSYM"]["adet"], 3)


if __name__ == "__main__":
    unittest.main()
