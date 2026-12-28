# KPSS alımları – ücretsiz, kendi kendini güncelleyen site

**Site:** https://berat-ozgen.github.io/kpss-alimlari/

Site Memurlar.net, Resmî Gazete ve ilan.gov.tr kayıtlarını ÖSYM tercih duyurularıyla birleştirir. İŞKUR il sayıları ve Kariyer Kapısı erişim durumu ana sayfadaki **Kaynaklar** bölümünde görünür. Web sürümü için taramayı GitHub Actions, yayını GitHub Pages yapar. İlanlar için ChatGPT oturumu, ücretli API, kişisel erişim anahtarı veya açık bir bilgisayar gerekmez. GitHub kullanmadan kendi bilgisayarında çalıştırmak için aşağıdaki yerel sürümü kullanabilirsin.

## Kaynaklar ve başvuru takibi

**Kaynaklar** altı ilan ve başvuru kaynağı ile altı kurum panosunun son kontrol durumunu gösterir. Portallar ve kurum panoları üç saat arayla kontrol edilir. Bir sayfa okunamazsa önceki başarılı kayıt korunur.

**Duyurular** Adalet Bakanlığı PGM, Ceza ve Tevkifevleri, Sağlık Bakanlığı YHGM, Strateji ve Bütçe Başkanlığı, Çukurova Üniversitesi ve Adana Büyükşehir Belediyesinin ilgili duyurularını ayrı listeler. Başlık, kurum veya türle ara. Tarihi okunabilen duyurular son 60 gün ile sınırlıdır. Tarihi belirtilmeyenler daha eski olabilir. KPSS şartını ve başvuru süresini kurumun sayfasında doğrula. Duyurular ve İŞKUR il sayıları ilan toplamlarına katılmaz.

İlan listesindeki **Son gün** filtresi Türkiye saatiyle bugün kapanan açık ilanları gösterir. İlan detayında bir başvuru durumu seçmek ilanı **Kaydedilenler** bölümüne ekler. Bu işlem başvuru göndermez. Durum, ilan adı ve görünüm tercihi yalnızca kullanılan tarayıcıda tutulur. Kaydı kaldırmak takip bilgisini de siler.

## Profil eşleştirmesi

**Profilim** ekranında mezuniyetini, bölümünü ve aynı öğrenim düzeyindeki puanlarını gir. Şehir ve virgülle ayırdığın unvan tercihleri sıralamayı etkiler. İstersen yaş, ehliyet ve cinsiyet şartlarını da karşılaştırabilirsin. Profil bu tarayıcıda saklanır. **Bilgilerimi sil** profilini kaldırır ve kaydettiğin ilanları korur.

**Bana göre sırala** her ilanın en yakın kadrosunu gösterir. Bilinen şartlar sağlanıyorsa **Eşleşen**, bilgi eksikse **Kontrol et**, belirgin bir şart karşılanmıyorsa **Uyumsuz** grubuna girer. Ayrıntılarda her kadronun gerekçelerini görebilirsin. Otomatik okuma hataları, sınav yılı ve ek şartlar için resmî ilanı doğrula. **Deneme puanı** profilindeki puanları geçici olarak değiştirir. **Denemeyi bitir** ile kayıtlı puanlarına dönersin.

Eşleştirme testlerini çalıştırmak için `node --test tests/match.test.js` kullan.

## Geçmiş taban puanlar

[Puanlar](https://berat-ozgen.github.io/kpss-alimlari/#puanlar) ekranı 2023/1–2026/1 arasındaki yedi ÖSYM merkezi yerleştirmesini kapsar. Kurumların kendi ilanlarındaki başvuru sınırları ve özel yerleştirmeler arşive dahil değildir. Her satırdaki bağlantı resmî puan tablosunun ilgili sayfasını açar.

- Lisans P3, ön lisans P93, ortaöğretim P94 dosyaları ayrı yüklenir. Profil puanı ve elle girilen puan cihazda işlenir. CSV yalnızca filtrelenmiş kamu verisini içerir.
- Karşılaştırma için puanlar 100.000 ile çarpılmış tam sayılar olarak tutulur. Tabanı olmayan programlarda puan alanları `null` değerindedir. Grafikte her programın tabanı bir kez sayılır. Dönem ve puan eşiği liste ile özeti süzer, grafik tüm dönemleri korur.
- **Puanımın yettiği** grafiği her dönem için girdiğin puana eşit veya daha düşük tabanı olan programların oranını gösterir. Tabanı olmayan programlar hesaplamaya katılmaz. Oran atama olasılığını ölçmez.
- Arşiv sürümle güncellenir. Yeni dönem için ÖSYM sonuçlarındaki üç min–maks tablosu ile sayısal özetin bağlantılarını ve doğrulanmış verilerini `taban/P3.json`, `taban/P93.json` ve `taban/P94.json` dosyalarına ekle. İlan taraması bu dosyalara yazmaz.
- Her dönem için satırlar sırasıyla program kodu, kurum dizini, yer dizini, unvan dizini, kontenjan, yerleşen, taban, tavan ve PDF sayfasını taşır. Dizinler sıfırdan başlar. Dönem ve program kodu birlikte benzersizdir.
- Yeni veriyi resmî toplamlarla karşılaştırıp `tests/taban.test.js` içindeki beklenen değerleri ve sayfadaki tarih aralığını güncelle. `node --test tests/*.test.js` tüm profil ve arşiv testlerini çalıştırır.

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
- Memurlar.net erişim izni varsa doğrudan kontrol edilir. Dışarıdan bir tarama paketi gelmesi gerekmez. Her taramada robots.txt okunur. Erişim reddedilirse yeni sonuç üretilmez. Listeden düşmüş ilanlar için tam kapsama garanti edilemez.
- Sonuç `data.json`'a yazılır ve site yeniden yayımlanır. Son başvuru tarihinin üzerinden 10 gün geçen ilanlar listeden düşer.

## Memurlar.net aktarımı

GitHub sunucusundan erişim reddedilebilir. İsteğe bağlı ek kaynak olarak erişime izin verilen bir ortamdaki ayrı görev `python scraper/memurlar_aktar.py` çalıştırır. Python bağımlılıkları `scraper/requirements.txt` dosyasındadır. Türkçe tablo okuma için Tesseract ve Türkçe dil verisi kullanılabilir.

Görev yalnızca `scraper/memurlar_son.json` dosyasını günceller. Dosyada tarama zamanı, bağlantı sayısı, yeni veya değişen kayıtlar ve takip bilgileri bulunur. Ham sayfa veya oturum bilgisi kaydedilmez. GitHub Actions yeni veriyi bir kez işler ve resmî kaynaklarla birleştirir. Aynı veri yeniden işlenirse son erişim zamanı ilerlemez.

- `data.json` içindeki `durum.memSonBasari` son başarılı taramayı, `memSonDogrudanHata` önceki doğrudan erişim sorununu, `kontrolHata` ise tekrar okunamayan sayfaların sayısını gösterir.
- Altı saat boyunca yeni sonuç gelmezse bir sonraki iş akışı doğrudan erişimi dener. Bu da başarısız olursa kaynak uyarısı yeniden görünür. Resmî kaynaklar kendi takvimlerinde taranır. Yalnız Memurlar.net’te bulunan ilanlar erişim yokken eksik kalabilir.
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

## GitHub olmadan yerel kullanım

[Uygulamayı ZIP olarak indir](https://github.com/Berat-Ozgen/kpss-alimlari/archive/refs/heads/main.zip) ve yazma iznin olan bir klasöre çıkar. Klasörü başka bir bilgisayara da kopyalayabilirsin. Python 3.12 önerilir. İlk kurulumda bağımlılıkları indirmek ve güncel ilanları almak için internet gerekir.

**Windows** üzerinde Python kuruluysa `Baslat.cmd` dosyasına çift tıkla. İlk açılışta uygulamaya özel bir Python ortamı hazırlanır. Sonraki açılışlarda mevcut ortam kullanılır.

**macOS veya Linux** üzerinde proje klasöründe ilk iki komutu bir kez çalıştır. Son satır uygulamayı başlatır.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r scraper/requirements.txt
.venv/bin/python baslat.py
```

- [Yerel uygulama](http://127.0.0.1:8765/) otomatik açılır. Yalnız bu bilgisayardan erişilebilir. Durdurmak için terminalde Ctrl+C kullan.
- Program açık kaldığı sürece açılışta ve yaklaşık 20 dakikada bir kontrol yapılır. Uzun süren taramalar üst üste binmez. Resmî Gazete ve ek portallar yaklaşık üç saatte bir kontrol edilir. Memurlar.net erişim kurallarına ve bekleme sürelerine uyar.
- Yerel sürüm ilk açılışta depodaki listeyi ve takip verisini kopyalar. Sonraki sonuçları sadece `.yerel` altında saklar. GitHub’a yüklemez, mesaj göndermez, dış tarama paketi beklemez. İnternet yokken kayıtlı listeyi açabilirsin. Web ve yerel sürümdeki profil ve favoriler ayrı saklanır.
- Kesinti sonrasında ilan.gov.tr ile Resmî Gazete için arama aralığı son başarılı erişime göre en fazla 30 güne kadar genişler. Sayfa sınırları ve kaynak kesintileri nedeniyle eksiksiz tarama garanti edilmez. Açılır kaynak bölümünde son başarılı kontrolleri görebilirsin.
- Bu otomatik işlem ilanları kapsar. Uygulama kodu ve geçmiş taban puan arşivi yeni sürümle değişir.

## Sınırlamalar

- Ek portallar için üç saatte bir kontrol yapılır. ÖSYM ana sayfasındaki tarihleri doğrulanabilen KPSS tercihleri dönem koduyla eşleşir. İŞKUR haritası il bazında kamu memuru ilan sayılarını sağlar. Sorgulu il sayfaları taranmaz, kullanıcı bağlantıyla açabilir. Bu sayılar KPSS toplamlarına eklenmez.
- Kariyer Kapısı herkese açık liste servisine erişim izni varsa başlığında KPSS geçen, başlangıç ve bitiş tarihleri belli başvuru ilanlarını ekler. Erişim engellendiğinde son kayıtlar korunur. Kaynakların son denemesi ve başarı zamanı durum.portallar içinde izlenir.
- Metinden otomatik çıkarılan bilgiler (özellikle başlangıç tarihi ve taban puan) hatalı olabilir. Başvurmadan önce her zaman resmî ilan metnini oku.
- Bu site resmî bir kaynak değildir. www.memurlar.net içeriği kendi sahiplerine aittir; site yalnızca kısa özet ve bağlantı gösterir. Kişisel kullanım içindir.
