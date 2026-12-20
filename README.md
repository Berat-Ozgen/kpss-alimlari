# KPSS alımları – ücretsiz, kendi kendini güncelleyen site

**Site:** https://berat-ozgen.github.io/kpss-alimlari/

KPSS şartlı kamu personel ilanlarını tek sayfada toplar. Siteyi ücretsiz **GitHub Pages** barındırır. 20 dakikada bir ücretsiz **GitHub Actions** çalışır: üç kaynaktan yeni ilanları bulur: ilan.memurlar.net günlük arşivi, Resmî Gazete "Çeşitli İlânlar" bölümü ve ilan.gov.tr personel alımı ilanları (Basın İlan Kurumu portalı, Devlet Personel Başkanlığı kaynaklı resmî metinler); KPSS şartı olanları ayıklar ve listeyi günceller. Claude'a ya da herhangi bir ücretli hizmete bağlı değildir.

## Telefona uygulama gibi ekleme

- **Android (Chrome):** Site adresini aç → sağ üst **⋮** → **Ana ekrana ekle** / **Uygulamayı yükle**.
- **iPhone (Safari):** Adresi aç → **Paylaş** → **Ana Ekrana Ekle**.

Simgeye dokununca tam ekran açılır. İnternet yokken son indirilen liste görünür.

## Nasıl çalışır?

- `.github/workflows/guncelle.yml` her gün 07.17'de (Türkiye saati) çalışır. Saati değiştirmek için `cron: "17 4 * * *"` satırını düzenle (saat UTC'dir; Türkiye = UTC+3). **Actions → İlanları güncelle → Run workflow** ile istediğin an elle de çalıştırabilirsin.
- `scraper/kpss_scraper.py` son 3 günün arşiv sayfalarını okur, daha önce görmediği ilanları açar, metninde KPSS (ya da MEB-AGS) geçenleri ayıklar; kurum, kişi sayısı, son başvuru tarihi, puan türleri, asgari puan, öğrenim düzeyi, başvuru yeri ve sınav şeklini metinden çıkarır. Akademik kadrolar ve KPSS'siz işçi ilanları atlanır.
- Siteyi yormamak için istekler arasında 1,5 saniye bekler, günde bir kez çalışır ve robots.txt kurallarına uyar.
- Sonuç `data.json`'a yazılır ve site yeniden yayımlanır. Son başvuru tarihinin üzerinden 10 gün geçen ilanlar listeden düşer.

## Elle ilan ekleme ya da düzeltme

Otomatik toplanan ilanlar **"Otomatik eklendi"** etiketiyle görünür; metinden makineyle çıkarıldıkları için puan ya da tarih hatalı olabilir. Önemli bir ilanı kendin girmek ya da düzeltmek için `manual.json` dosyasını aç → kalem simgesi → `"ilanlar":[` ifadesinin hemen arkasına şu şablonu ekle → **Commit changes**. Site birkaç dakika içinde güncellenir.

```json
{"id":"ornek-1","kurum":"Kurum adı","unvan":"Unvan","kisi":10,"tur":"Sözleşmeli (4/B)",
 "req":[{"o":"Lisans","pt":["P3"],"min":70},{"o":"Önlisans","pt":["P93"],"min":70},{"o":"Lise","pt":["P94"],"min":60}],
 "puan":"2026 KPSS, en az 70.","bas":"2026-12-20","bit":"2027-01-05 23:59",
 "yer":"Kariyer Kapısı","basvuru":"https://kariyerkapisi.gov.tr/isealim",
 "kaynak":"https://ilan.memurlar.net/ilan/12345/","kAd":"memurlar.net",
 "sinav":"Sınavsız; KPSS sıralaması.","sartlar":["Şart 1","Şart 2"],"not":"",
 "pl":"kk","sv":"Sınavsız"},
```

- `tur`: `Merkezi yerleştirme` · `Sözleşmeli (4/B)` · `Kadrolu memur` · `Uzman / müfettiş yardımcısı` · `Öğretmen (MEB-AGS)`
- `pl` (başvuru rehberi): `kk` Kariyer Kapısı · `osym` ÖSYM · `meb` · `sahsen` · `edevlet` · `diger`
- `sv` (seçim): `Sınavsız`, `Puan sırası (tercih)`, `Sözlü sınav`, `Yazılı + sözlü` …
- `pt` bilinmiyorsa `["*"]`, taban puan yoksa `"min": null`.
- Aynı memurlar.net ilanı otomatik de bulunursa `manual.json`'daki kayıt geçerli olur.
- Virgül ve tırnaklara dikkat et: dosya bozulursa Actions kırmızı olur, site eski haliyle kalır.

## Sorun giderme

- **Actions kırmızı:** Çalışmaya tıkla, hangi adımda hata verdiğini oku. Çoğu zaman `manual.json`'da eksik virgül ya da tırnaktır.
- **Sitede "ilan sitesine ulaşılamadı" uyarısı:** O sabah memurlar.net'e bağlanılamamış demektir; liste bir önceki haliyle durur, ertesi gün yeniden denenir. Sürekli oluyorsa site GitHub'ın yurt dışındaki sunucularını engelliyor olabilir; o durumda betiği kendi bilgisayarında çalıştırabilirsin.
- **Otomatik çalışma durdu:** GitHub, 60 gün hiç değişiklik olmayan herkese açık depolarda zamanlanmış çalışmaları kapatabilir. Normalde bot her gün kayıt yaptığı için bu olmaz. Olursa **Actions** sekmesinde **Enable workflow** düğmesine bas.

## Kendi bilgisayarında çalıştırma (isteğe bağlı)

```
pip install -r scraper/requirements.txt
python scraper/kpss_scraper.py          # ilanları topla, data.json'ı güncelle
python scraper/test_ayristirma.py       # ayrıştırıcı testleri
python -m http.server 8000              # sonra tarayıcıda http://localhost:8000
```

## Sınırlamalar

- Yalnızca bu üç kaynağa düşen ilanları bulur. Kariyer Kapısı'nın ilan listesine otomatik erişilemediği için o site taranmıyor. ÖSYM'nin KPSS merkezi yerleştirme kılavuzları gibi duyuruları `manual.json`'a elle eklemek en sağlamıdır.
- Metinden otomatik çıkarılan bilgiler (özellikle başlangıç tarihi ve taban puan) hatalı olabilir. Başvurmadan önce her zaman resmî ilan metnini oku.
- Bu site resmî bir kaynak değildir. ilan.memurlar.net içeriği kendi sahiplerine aittir; site yalnızca kısa özet ve bağlantı gösterir. Kişisel kullanım içindir.
