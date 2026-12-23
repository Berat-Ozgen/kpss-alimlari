# KPSS alımları – ücretsiz, kendi kendini güncelleyen site

**Site:** https://berat-ozgen.github.io/kpss-alimlari/

Site Memurlar.net, Resmî Gazete ve ilan.gov.tr kayıtlarını ÖSYM tercih duyurularıyla birleştirir. İŞKUR il sayıları ve Kariyer Kapısı erişim durumu ana sayfadaki resmî portallar bölümünde görünür. GitHub Actions taramayı çalıştırır ve GitHub Pages sonuçları yayımlar.

## Profil eşleştirmesi

**Profilim** ekranında mezuniyetini, bölümünü ve aynı öğrenim düzeyindeki puanlarını gir. Şehir ve virgülle ayırdığın unvan tercihleri sıralamayı etkiler. İstersen yaş, ehliyet ve cinsiyet şartlarını da karşılaştırabilirsin. Profil bu tarayıcıda saklanır. **Bilgilerimi sil** profilini kaldırır ve kaydettiğin ilanları korur.

**Bana göre sırala** her ilanın en yakın kadrosunu gösterir. Bilinen şartlar sağlanıyorsa **Eşleşen**, bilgi eksikse **Kontrol et**, belirgin bir şart karşılanmıyorsa **Uyumsuz** grubuna girer. Ayrıntılarda her kadronun gerekçelerini görebilirsin. Otomatik okuma hataları, sınav yılı ve ek şartlar için resmî ilanı doğrula. **Deneme puanı** profilindeki puanları geçici olarak değiştirir. **Denemeyi bitir** ile kayıtlı puanlarına dönersin.

Eşleştirme testlerini çalıştırmak için `node --test tests/match.test.js` kullan.

## Sürümler

[Değişiklik geçmişi](CHANGELOG.md) · [Git etiketleri](https://github.com/Berat-Ozgen/kpss-alimlari/tags)

Her sürümde bir ana hedef belirle. İlan ve takip verilerinin otomatik güncellenmesi uygulama sürümünü değiştirmez.

- `python scripts/surum.py` sürüm numarasını, alt bilgiyi, çevrimdışı önbelleği ve sürüm geçmişini kontrol eder.
- Hata düzeltmesi için `python scripts/surum.py patch "Düzeltme özeti"` kullan. Yeni özellik için `minor`, uyumsuz değişiklik için `major` seç.
- Kodla birlikte `VERSION`, `index.html`, `sw.js` ve `CHANGELOG.md` değişikliklerini kaydet. Önce mobil ve masaüstü görünümünü doğrula.
- GitHub Actions yeni sürümde testleri çalıştırır ve başarılı Pages yayınının ardından kodu etiketler. Mevcut etiketler taşınmaz.
- Geri dönüş için son çalışan etiketten yalnız etkilenen kod dosyalarını geri al, düzeltme sürümü hazırla ve tekrar test et. Güncel ilan ve takip verilerini koru.

## Telefona uygulama gibi ekleme

- **Android (Chrome):** Site adresini aç → sağ üst **⋮** → **Ana ekrana ekle** / **Uygulamayı yükle**.
- **iPhone (Safari):** Adresi aç → **Paylaş** → **Ana Ekrana Ekle**.

Simgeye dokununca tam ekran açılır. İnternet yokken son indirilen liste görünür.

## Nasıl çalışır?

- İş akışı 20 dakikada bir çalışacak şekilde zamanlanmıştır. GitHub çalışmaları geciktirebilir. **Actions → İlanları güncelle → Run workflow** ile elle başlatılabilir.
- `scraper/kpss_scraper.py` Memurlar.net [son ilan listesini](https://www.memurlar.net/son-dakika-ilanlar) okur, daha önce görmediği ilanları açar, metninde KPSS (ya da MEB-AGS) geçenleri ayıklar; kurum, kişi sayısı, son başvuru tarihi, puan türleri, asgari puan, öğrenim düzeyi, başvuru yeri ve sınav şeklini metinden çıkarır. Akademik kadrolar ve KPSS'siz işçi ilanları atlanır.
- Memurlar.net’in son ilan listesi üç saatte bir ayrı bir ortamda kontrol edilir. Her taramada robots.txt okunur. Erişim reddedilirse yeni sonuç üretilmez. Listeden düşmüş ilanlar için tam kapsama garanti edilemez.
- Sonuç `data.json`'a yazılır ve site yeniden yayımlanır. Son başvuru tarihinin üzerinden 10 gün geçen ilanlar listeden düşer.

## Memurlar.net aktarımı

GitHub sunucusunda doğrudan erişim reddedildiği için zamanlanmış görev, erişim izni bulunan ortamda `python scraper/memurlar_aktar.py` çalıştırır. Python bağımlılıkları `scraper/requirements.txt` dosyasındadır. Türkçe tablo okuma için Tesseract ve Türkçe dil verisi kullanılabilir.

Görev yalnızca `scraper/memurlar_son.json` dosyasını günceller. Dosyada tarama zamanı, bağlantı sayısı, yeni veya değişen kayıtlar ve takip bilgileri bulunur. Ham sayfa veya oturum bilgisi kaydedilmez. GitHub Actions yeni veriyi bir kez işler ve resmî kaynaklarla birleştirir. Aynı veri yeniden işlenirse son erişim zamanı ilerlemez.

- `data.json` içindeki `durum.memSonBasari` son başarılı taramayı, `memSonDogrudanHata` önceki doğrudan erişim sorununu, `kontrolHata` ise tekrar okunamayan sayfaların sayısını gösterir.
- Altı saat boyunca yeni sonuç gelmezse bir sonraki iş akışı doğrudan erişimi dener. Bu da başarısız olursa kaynak uyarısı yeniden görünür. Diğer iki kaynak çalışmayı sürdürür.
- Yayım öncesi denetim için `python scraper/test_aktar.py` çalıştırılabilir.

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

- Ek portallar için üç saatte bir kontrol yapılır. ÖSYM ana sayfasındaki tarihleri doğrulanabilen KPSS tercihleri dönem koduyla eşleşir. İŞKUR haritası il bazında kamu memuru ilan sayılarını sağlar. Sorgulu il sayfaları taranmaz, kullanıcı bağlantıyla açabilir. Bu sayılar KPSS toplamlarına eklenmez.
- Kariyer Kapısı herkese açık liste servisine erişim izni varsa başlığında KPSS geçen, başlangıç ve bitiş tarihleri belli başvuru ilanlarını ekler. Erişim engellendiğinde son kayıtlar korunur. Kaynakların son denemesi ve başarı zamanı durum.portallar içinde izlenir.
- Metinden otomatik çıkarılan bilgiler (özellikle başlangıç tarihi ve taban puan) hatalı olabilir. Başvurmadan önce her zaman resmî ilan metnini oku.
- Bu site resmî bir kaynak değildir. www.memurlar.net içeriği kendi sahiplerine aittir; site yalnızca kısa özet ve bağlantı gösterir. Kişisel kullanım içindir.
