# KPSS alımları – ücretsiz, kendi kendini güncelleyen site

**Site:** https://berat-ozgen.github.io/kpss-alimlari/

Site KPSS şartı aranan kamu ilanlarını üç kaynaktan toplar. Memurlar.net son ilan listesini, Resmî Gazete’nin çeşitli ilanlar bölümünü ve ilan.gov.tr personel ilanlarını kullanır. GitHub Actions taramayı çalıştırır ve GitHub Pages sonuçları yayımlar.

## Telefona uygulama gibi ekleme

- **Android (Chrome):** Site adresini aç → sağ üst **⋮** → **Ana ekrana ekle** / **Uygulamayı yükle**.
- **iPhone (Safari):** Adresi aç → **Paylaş** → **Ana Ekrana Ekle**.

Simgeye dokununca tam ekran açılır. İnternet yokken son indirilen liste görünür.

## Nasıl çalışır?

- İş akışı 20 dakikada bir çalışacak şekilde zamanlanmıştır. GitHub çalışmaları geciktirebilir. **Actions → İlanları güncelle → Run workflow** ile elle başlatılabilir.
- `scraper/kpss_scraper.py` Memurlar.net [son ilan listesini](https://www.memurlar.net/son-dakika-ilanlar) okur, daha önce görmediği ilanları açar, metninde KPSS (ya da MEB-AGS) geçenleri ayıklar; kurum, kişi sayısı, son başvuru tarihi, puan türleri, asgari puan, öğrenim düzeyi, başvuru yeri ve sınav şeklini metinden çıkarır. Akademik kadrolar ve KPSS'siz işçi ilanları atlanır.
- Memurlar.net için iki tarama arasında en az üç saat bekler. Bekleme süresinde son erişim tarihi değişmez. Tarama öncesinde robots.txt kontrol edilir. Erişim reddedilirse diğer kaynaklar çalışmaya devam eder. Kesintiden sonra listede kalan görülmemiş ilanlar yeniden taranır. Listeden düşmüş ilanlar için geçmişe dönük tam kapsama garanti edilemez.
- Sonuç `data.json`'a yazılır ve site yeniden yayımlanır. Son başvuru tarihinin üzerinden 10 gün geçen ilanlar listeden düşer.

## Elle ilan ekleme ya da düzeltme

Otomatik toplanan ilanlar **"Otomatik eklendi"** etiketiyle görünür; metinden makineyle çıkarıldıkları için puan ya da tarih hatalı olabilir. Önemli bir ilanı kendin girmek ya da düzeltmek için `manual.json` dosyasını aç → kalem simgesi → `"ilanlar":[` ifadesinin hemen arkasına şu şablonu ekle → **Commit changes**. Site birkaç dakika içinde güncellenir.

```json
{"id":"ornek-1","kurum":"Kurum adı","unvan":"Unvan","kisi":10,"tur":"Sözleşmeli (4/B)",
 "req":[{"o":"Lisans","pt":["P3"],"min":70},{"o":"Önlisans","pt":["P93"],"min":70},{"o":"Lise","pt":["P94"],"min":60}],
 "puan":"2026 KPSS, en az 70.","bas":"2026-12-20","bit":"2027-01-05 23:59",
 "yer":"Kariyer Kapısı","basvuru":"https://kariyerkapisi.gov.tr/isealim",
 "kaynak":"https://www.memurlar.net/ilan/12345/","kAd":"memurlar.net",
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
- **Kaynak uyarısı** durumunda Actions içinde “İlanları topla” adımını incele. Memurlar.net hata nedeni ve son başarılı tarih data.json dosyasında görülebilir.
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
- Bu site resmî bir kaynak değildir. www.memurlar.net içeriği kendi sahiplerine aittir; site yalnızca kısa özet ve bağlantı gösterir. Kişisel kullanım içindir.
