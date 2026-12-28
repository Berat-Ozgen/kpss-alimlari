"""Kurum panoları ve ÖSYM için çevrimdışı kontroller."""
import datetime as dt
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from bs4 import BeautifulSoup
import kurumlar as k
import portallar as p

GUN = dt.date(2026, 12, 28)


def html(metin):
    return BeautifulSoup(metin, "html.parser")


def pano(ad, metin):
    return k.oku_pano(ad, lambda _: html(metin), GUN)


class Kurumlar(unittest.TestCase):
    def test_panolar(self):
        adalet = """<div id="content1"><div class="duyuru-kutu-icerik">
          <span class="duyuru-tarih">15 Ara</span><div class="duyuru-ozet">{}</div></div></div>"""
        kaliplar = {
            k.ADALET: adalet, k.CTE: adalet,
            k.CU: '<div><small>15 Aralık 2026</small>{}</div>',
            k.ADANA: '<div class="event-list-box">15 Aralık Salı 2026<h5>{}</h5></div>',
            k.SBB: '<article class="post"><span class="updated">2026-12-15</span>'
                   '<h2 class="entry-title">{}</h2></article>',
            k.SAGLIK: '<table class="post_content_item"><tr data-id="1"><th>{}</th></tr></table>',
        }
        for ad, kalip in kaliplar.items():
            with self.subTest(ad=ad):
                yol = k.PANOLAR[ad][2]
                def bag(link, ad):
                    return f'<a class="search-results-links__title" href="{link}">{ad}</a>'
                ilan = bag(yol+'123', 'SÖZLEŞMELİ PERSONEL ALIMI SONUÇLARI')
                metin = kalip.format(ilan*2 + bag(yol+'124', 'İhale') +
                                    bag('https://example.org/'+yol, 'KPSS') + bag('javascript:alert(1)', 'KPSS'))
                kayit, veri = pano(ad, metin)
                self.assertFalse(kayit)
                self.assertEqual(veri["incelenen"], 2)
                self.assertEqual(len(veri["duyurular"]), 1)
                haber = veri["duyurular"][0]
                self.assertEqual(haber["tarih"], None if ad == k.SAGLIK else '2026-12-15')
                self.assertEqual(haber["tur"], 'Sonuç')

    def test_eski_ve_bos(self):
        with self.assertRaises(ValueError):
            pano(k.SBB, '<p>Bağlantı yok</p>')
        _, d = pano(k.SBB, '<article class="post"><span class="updated">2025-12-22</span>'
                    '<h2 class="entry-title"><a href="/1">KPSS alımı</a></h2></article>')
        self.assertEqual(d["duyurular"], [])

    def test_kesintide_son_veri(self):
        zaman = dt.datetime(2026, 12, 28, 0, tzinfo=p.TR)
        son = dict(duyurular=[{"baslik": "KPSS"}], incelenen=1)
        oku = Mock(side_effect=[([], son), ValueError("HTTP 403")])
        durum, takip, oto = {"kaynaklar": {}}, {}, {}
        with patch.object(p, "KAYNAKLAR", {k.SBB: oku}):
            for saat in (0, 2, 3):
                p.tara(Mock(), takip, durum, oto, zaman + dt.timedelta(hours=saat))
        self.assertFalse(oto)
        self.assertEqual(oku.call_count, 2)
        self.assertFalse(durum["kaynaklar"][k.SBB])
        self.assertEqual(durum["portallar"][k.SBB]["duyurular"], son["duyurular"])

    def test_osym_arsiv(self):
        def link(t, yol):
            return (f'<a class="duyuru-list-item" href="/{yol}"><div class="duyuru-list-date">{t}</div>'
                    '<div class="duyuru-list-title">KPSS-2026/2 Tercih Alınması</div></a>')
        liste = html(link("11 Ocak 2026", "eski") + link("28 Aralık 2026", "yeni"))
        oku = Mock(side_effect=[liste, html('KPSS-2026/2 adaylar tercihlerini 28 Aralık - 3 Ocak 2027 tarihleri arasında')])
        ilan, _ = p.osym(oku, GUN)
        self.assertEqual(oku.call_count, 2)
        self.assertEqual((ilan[0]['bas'], ilan[0]['bit']), ('2026-12-28', '2027-01-03'))
        self.assertEqual(ilan[0]['kaynak'], p.OSYM + '/yeni')

    @patch('portallar.time.sleep')
    def test_yonlendirme(self, _):
        for hedef in ('https://example.org/', 'http://www.osym.gov.tr/test', '/gizli', '/login', '/acik'):
            with self.subTest(hedef=hedef):
                s = Mock(headers={'User-Agent':'test'})
                s.get.return_value = SimpleNamespace(status_code=200, content=b'User-agent: *\nDisallow: /gizli')
                s.request.side_effect = [SimpleNamespace(status_code=302, headers={'Location':hedef}),
                                         SimpleNamespace(status_code=200, content=b'OK')]
                oku = p.Okuyucu(s).al
                if hedef == '/acik':
                    self.assertEqual(oku(p.OSYM).text, 'OK')
                    self.assertEqual(s.request.call_count, 2)
                else:
                    with self.assertRaises(ValueError):
                        oku(p.OSYM)
                    self.assertEqual(s.request.call_count, 1)
                for call in s.request.call_args_list:
                    self.assertFalse(call.kwargs['allow_redirects'])


if __name__ == "__main__":
    unittest.main()
