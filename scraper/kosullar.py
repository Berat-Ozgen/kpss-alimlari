"""İlan metninden kişisel başvuru şartlarını çıkarır: yaş, doğum tarihi, bölüm, cinsiyet, sürücü belgesi.

Çıktı (ilan kaydındaki "kosul" alanı), hepsi isteğe bağlı:
  yasMax      : "X yaşını doldurmamış olmak"  -> başvuru için yaş < X
  yasMin      : "X yaşını tamamlamış olmak"   -> yaş >= X
  yasRef      : yaşın hesaplanacağı tarih (YYYY-MM-DD); yoksa son başvuru günü
  yasRefNot   : yaşın hangi tarihe göre hesaplandığına dair kısa açıklama
  dogumSonra  : bu tarihte ya da sonrasında doğmuş olmak (YYYY-MM-DD)
  bolum       : metinde geçen bölümlerin kısa adları (BOLUMLER listesindeki "ad"lar)
  bolumAcik   : bölüm şartı yok / tüm bölümler kabul
  bolumKismi  : bölüm listesi eksik olabilir ("gibi", "ilanda sayılan" vb.) ya da kadroya göre değişiyor
  cinsiyet    : "erkek" | "kadin"
  cinsiyetKismi: cinsiyet şartı yalnızca bazı kadrolar için
  ehliyet     : sürücü belgesi sınıfı ("B", "C", "D", "E" ya da "var")
  ehliyetKismi: yalnızca bazı kadrolar (ör. şoför) için
"""
import datetime as dt
import re


def kucuk(s: str) -> str:
    return (s or "").replace("İ", "i").replace("I", "ı").lower()


# (kısa ad, grup, desen). Desenler küçük harfli metinde aranır.
BOLUMLER = [
    # Hukuk ve İİBF
    ("Hukuk", "", r"hukuk(?! ?(müşavir|işleri|hizmet|danışman|birim|bürosu|büroları))"),
    ("İktisat", "iibf", r"iktisat(?!i)|ekonomi(?!k|st)"),
    ("İşletme", "iibf", r"işletme(?! ?(müdürlüğü|si|sinin|genel|yönetimi\b)|si\b)"),
    ("Kamu Yönetimi", "iibf", r"kamu yönetimi|siyaset bilimi ve kamu yönetimi"),
    ("Siyaset Bilimi", "iibf", r"siyaset bilimi|siyasal bilimler"),
    ("Uluslararası İlişkiler", "iibf", r"uluslararası ilişkiler"),
    ("Maliye", "iibf", r"maliye(?! bakanlığı)"),
    ("Çalışma Ekonomisi", "iibf", r"çalışma ekonomisi"),
    ("Ekonometri", "iibf", r"ekonometri"),
    ("Uluslararası Ticaret", "iibf", r"uluslararası ticaret|dış ticaret"),
    ("Bankacılık ve Finans", "iibf", r"bankacılık|finans(?!man)"),
    ("Sigortacılık", "iibf", r"sigortacılık"),
    ("Aktüerya", "iibf", r"aktüerya"),
    ("Sağlık Yönetimi", "iibf", r"sağlık (yönetimi|idaresi|kurumları işletmeciliği)"),
    ("Muhasebe ve Finans", "iibf", r"muhasebe ve finans"),
    # Sosyal ve fen bilimleri
    ("Sosyal Hizmet", "", r"sosyal hizmet"),
    ("Psikoloji", "", r"psikoloji"),
    ("Sosyoloji", "", r"sosyoloji"),
    ("Tarih", "", r"\btarih bölüm|\btarih lisans"),
    ("Türk Dili ve Edebiyatı", "", r"türk dili ve edebiyatı|türk dili ve literatürü"),
    ("Mütercim-Tercümanlık", "", r"mütercim|tercümanlık|çeviribilim"),
    ("İngiliz Dili ve Edebiyatı", "", r"ingiliz dili"),
    ("İletişim", "", r"iletişim fakülte|gazetecilik|halkla ilişkiler|radyo,? televizyon"),
    ("İlahiyat", "", r"ilahiyat|islami ilimler"),
    ("Matematik", "", r"matematik(?! öğretmen)"),
    ("İstatistik", "", r"istatistik(?!çi\b)"),
    ("Fizik", "", r"\bfizik(?! ?tedavi)"),
    ("Kimya", "", r"\bkimya(?! ?mühendis| ?teknoloji)|kimyager"),
    ("Biyoloji", "", r"biyoloji|biyolog"),
    ("Moleküler Biyoloji ve Genetik", "", r"moleküler biyoloji"),
    ("Coğrafya", "", r"coğrafya"),
    ("Arkeoloji", "", r"arkeoloji"),
    ("Sanat Tarihi", "", r"sanat tarihi"),
    ("Kütüphanecilik", "", r"kütüphane|bilgi ve belge yönetimi"),
    ("Arşivcilik", "", r"arşivcilik"),
    # Mühendislik ve mimarlık
    ("Bilgisayar Mühendisliği", "muh", r"bilgisayar mühendis|bilgisayar bilimleri"),
    ("Yazılım Mühendisliği", "muh", r"yazılım mühendis"),
    ("Elektrik-Elektronik Mühendisliği", "muh", r"elektrik[- ]?elektronik mühendis|elektrik mühendis|elektronik mühendis"),
    ("Elektronik ve Haberleşme Mühendisliği", "muh", r"elektronik ve haberleşme|telekomünikasyon mühendis"),
    ("Makine Mühendisliği", "muh", r"makine mühendis|makina mühendis"),
    ("İnşaat Mühendisliği", "muh", r"inşaat mühendis"),
    ("Endüstri Mühendisliği", "muh", r"endüstri mühendis"),
    ("Çevre Mühendisliği", "muh", r"çevre mühendis"),
    ("Gıda Mühendisliği", "muh", r"gıda mühendis"),
    ("Ziraat Mühendisliği", "muh", r"ziraat|tarım bilimleri|bahçe bitkileri|tarla bitkileri|zootekni"),
    ("Harita Mühendisliği", "muh", r"harita mühendis|geomatik"),
    ("Jeoloji Mühendisliği", "muh", r"jeoloji"),
    ("Maden Mühendisliği", "muh", r"maden mühendis"),
    ("Kimya Mühendisliği", "muh", r"kimya mühendis"),
    ("Metalurji ve Malzeme Mühendisliği", "muh", r"metalurji|malzeme mühendis"),
    ("Orman Mühendisliği", "muh", r"orman mühendis|orman endüstri"),
    ("Su Ürünleri Mühendisliği", "muh", r"su ürünleri"),
    ("Balıkçılık Teknolojisi Mühendisliği", "muh", r"balıkçılık teknolojisi"),
    ("Biyomedikal Mühendisliği", "muh", r"biyomedikal"),
    ("Mekatronik Mühendisliği", "muh", r"mekatronik"),
    ("Enerji Sistemleri Mühendisliği", "muh", r"enerji sistemleri"),
    ("Jeofizik Mühendisliği", "muh", r"jeofizik"),
    ("Mimarlık", "", r"mimarlık(?! fakültesi)|\bmimar\b"),
    ("İç Mimarlık", "", r"iç mimar"),
    ("Peyzaj Mimarlığı", "", r"peyzaj"),
    ("Şehir ve Bölge Planlama", "", r"şehir ve bölge planlama|şehir plancı"),
    # Sağlık
    ("Hemşirelik", "", r"hemşire"),
    ("Ebelik", "", r"ebelik|\bebe\b"),
    ("Tıp", "", r"tıp fakülte|hekimlik(?! fakülte)|tabip"),
    ("Diş Hekimliği", "", r"diş hekim"),
    ("Eczacılık", "", r"eczacı"),
    ("Veteriner", "", r"veteriner(?! sağlık)"),
    ("Fizyoterapi", "", r"fizyoterap|fizik tedavi"),
    ("Beslenme ve Diyetetik", "", r"beslenme ve diyetetik|diyetisyen"),
    # Önlisans programları
    ("Büro Yönetimi ve Yönetici Asistanlığı", "", r"büro yönetimi|yönetici asistanlığı|sekreterlik(?! ve tıbbi)"),
    ("Bilgisayar Programcılığı", "", r"bilgisayar programcılığı"),
    ("Bilgisayar Teknolojisi", "", r"bilgisayar teknolojisi|bilgisayar teknikerli|bilgi yönetimi"),
    ("Muhasebe ve Vergi Uygulamaları", "", r"muhasebe(?! ve finans)"),
    ("Adalet", "", r"\badalet (meslek|programı|önlisans|bölüm)|\badalet,"),
    ("Tıbbi Dokümantasyon ve Sekreterlik", "", r"tıbbi dokümantasyon"),
    ("Tıbbi Laboratuvar Teknikleri", "", r"tıbbi laboratuvar|laborant"),
    ("Tıbbi Görüntüleme Teknikleri", "", r"tıbbi görüntüleme|radyoloji"),
    ("Anestezi", "", r"anestezi"),
    ("İlk ve Acil Yardım", "", r"ilk ve acil yardım|paramedik"),
    ("Elektrik", "", r"\belektrik(?= (programı|önlisans|ön lisans|teknikerliği|teknolojisi|ve enerji))"),
    ("Elektronik Teknolojisi", "", r"elektronik teknolojisi|elektronik haberleşme teknolojisi"),
    ("Makine", "", r"\bmakine(?= (programı|önlisans|ön lisans|teknikerliği|teknolojisi|resim))"),
    ("İnşaat Teknolojisi", "", r"inşaat teknolojisi"),
    ("Harita ve Kadastro", "", r"harita ve kadastro|harita kadastro"),
    ("Yerel Yönetimler", "", r"yerel yönetimler|mahalli idareler"),
    ("Pazarlama", "", r"pazarlama"),
    ("Özel Güvenlik ve Koruma", "", r"özel güvenlik ve koruma|güvenlik ve koruma"),
    ("Gıda Teknolojisi", "", r"gıda teknolojisi"),
    ("İklimlendirme ve Soğutma", "", r"iklimlendirme|soğutma"),
    ("Otomotiv", "", r"otomotiv"),
    ("Aşçılık", "", r"aşçılık"),
    ("Çocuk Gelişimi", "", r"çocuk gelişimi"),
    ("Lojistik", "", r"lojistik"),
    ("Grafik Tasarım", "", r"grafik"),
    ("Mekatronik", "", r"mekatronik(?! mühendis)"),
]
GRUPLAR = {
    "iibf": r"iktisadi ve idari bilimler|i̇ibf|iibf|siyasal bilgiler",
    "muh": r"mühendislik fakülte",
}
_ACIK = re.compile(r"herhangi bir (lisans|önlisans|ön lisans|bölüm|program|fakülte)|tüm bölüm|bütün bölüm|"
                   r"bölüm şartı (aranmaz|yoktur|bulunmamaktadır)|alan şartı aranmaz|her hangi bir (bölüm|program)")
_EKSIK = re.compile(r"\bgibi\b|ilanda (sayılan|belirtilen)|diğer|\bvb\b|\bvs\b|nitelik tablosu|ilgili bölüm|kadroya uygun|unvana göre")
_BAGLAM = re.compile(r"mezun|bölüm|fakülte|program|lisans|öğrenim|diploma|yüksekokul|meslek yüksek")


def _cumleler(t: str):
    # Satır sonunda bölünmüş cümleleri birleştir (tablo/OCR metinlerinde sık görülür)
    t = re.sub(r"\n[ \t]*(?=[a-zçğıöşü(])", " ", t or "")
    return [c.strip() for c in re.split(r"(?<=[.;])\s+|\n+", t) if c.strip()]


def _tarih(m_g, m_a, m_y):
    try:
        return dt.date(int(m_y), int(m_a), int(m_g))
    except ValueError:
        return None


_AY = {"ocak": 1, "şubat": 2, "mart": 3, "nisan": 4, "mayıs": 5, "haziran": 6, "temmuz": 7, "ağustos": 8,
       "eylül": 9, "ekim": 10, "kasım": 11, "aralık": 12}


def _tarihler(c: str):
    out = []
    for g, a, y in re.findall(r"(\d{1,2})[./](\d{1,2})[./](\d{4})", c):
        d = _tarih(g, a, y)
        if d:
            out.append(d)
    for g, ay, y in re.findall(r"(\d{1,2})\s+(" + "|".join(_AY) + r")\s+(\d{4})", c):
        d = _tarih(g, _AY[ay], y)
        if d:
            out.append(d)
    return out


def _kisa(c: str, n: int = 200) -> str:
    c = " ".join(c.split())
    w = c.split()
    if "|" in c or not w or sum(len(re.sub(r"[^a-zçğıöşüâîûA-ZÇĞİÖŞÜ]", "", x)) <= 2 for x in w) / len(w) >= 0.3:
        return ""   # tablo başlığı ya da okuma çöpü: kanıt olarak gösterme
    return c if len(c) <= n else c[: n - 1].rsplit(" ", 1)[0] + "…"


def cikar(metin: str, bit: str = "", tek_kadro: bool = False) -> dict:
    """Metinden kişisel şartları çıkarır. Bulamadığı alanları koymaz.
    tek_kadro: metin yalnızca bir kadroya ait (bölüm listesi o kadro için kesin sayılır)."""
    t = " ".join(kucuk(metin).split())
    cs = _cumleler(kucuk(metin))
    asil = {kucuk(c).strip(): c.strip() for c in _cumleler(metin)}  # kanıt için özgün yazımla cümle
    kanit = {}
    k = {}

    # Yaş
    for c in cs:
        mx = re.search(r"(\d{2})\)?\s*(?:\([a-zçğıöşü ]{2,20}\)\s*)?yaşını (doldurmamış|bitirmemiş|geçmemiş|ikmal etmemiş)|(\d{2})\)?\s*(?:\([a-zçğıöşü ]{2,20}\)\s*)?yaş sınırı|"
                       r"(\d{2})\)?\s*(?:\([a-zçğıöşü ]{2,20}\)\s*)?yaşından (gün almamış|büyük olmamak)", c)
        if mx:
            n = int(next(g for g in (mx.group(1), mx.group(3), mx.group(4)) if g))
            if 18 <= n <= 70 and n < k.get("yasMax", 99):
                k["yasMax"] = n
                kanit["yas"] = _kisa(asil.get(c, c))
                ds = _tarihler(c)
                if "itibar" in c and ds:
                    k["yasRef"] = ds[0].isoformat()
                    k["yasRefNot"] = f"{ds[0].day}.{ds[0].month:02d}.{ds[0].year} tarihine göre"
                elif re.search(r"ocak ayının (ilk günü|1)|1 ocak", c) and "sınav" in c:
                    k["yasRefNot"] = "sınavın yapıldığı yılın 1 Ocak tarihine göre"
                    try:
                        b = dt.date.fromisoformat(str(bit)[:10])
                        yil = b.year + 1 if b.month >= 10 else b.year
                        k["yasRef"] = dt.date(yil, 1, 1).isoformat()
                    except ValueError:
                        pass
        mn = re.search(r"(\d{2})\)?\s*(?:\([a-zçğıöşü ]{2,20}\)\s*)?yaşını (tamamlamış|doldurmuş olmak)", c)
        if mn and 15 <= int(mn.group(1)) <= 30:
            k["yasMin"] = int(mn.group(1))
        if "doğ" in c and re.search(r"sonra|daha genç", c) and not re.search(r"önce doğ", c):
            ds = [d for d in _tarihler(c) if d.year <= 2012]  # "1 Ocak 2026 itibarıyla" gibi referans tarihleri ele
            if not kanit.get("yas"):
                kanit["yas"] = _kisa(asil.get(c, c))
            if ds:
                k["dogumSonra"] = ds[0].isoformat()
            else:
                my = re.search(r"\b(19[5-9]\d|20[0-1]\d)\b", c)
                if my:
                    k["dogumSonra"] = f"{my.group(1)}-01-01"

    # Bölüm
    bulunan, acik, eksik = [], False, False
    for c in cs:
        if not _BAGLAM.search(c):
            continue
        if _ACIK.search(c):
            acik = True
        once = len(bulunan)
        if _ACIK.search(c):
            if not kanit.get("bolum"):
                kanit["bolum"] = _kisa(asil.get(c, c))
        for ad, _, desen in BOLUMLER:
            if ad not in bulunan and re.search(desen, c):
                bulunan.append(ad)
        for g, desen in GRUPLAR.items():
            if re.search(desen, c) and "#" + g not in bulunan:
                bulunan.append("#" + g)
        if len(bulunan) > once:
            if not kanit.get("bolum"):
                kanit["bolum"] = _kisa(asil.get(c, c), 300)
            if _EKSIK.search(c):
                eksik = True
    if bulunan:
        k["bolum"] = bulunan
    if acik:
        k["bolumAcik"] = True
    if eksik or (not tek_kadro and bulunan and re.search(r"dağılım|pozisyon|unvanlar|kadrolar", t)):
        k["bolumKismi"] = True

    # Cinsiyet
    for c in cs:
        m = re.search(r"(sadece|yalnızca|yalnız)\s+(erkek|kadın|bayan|bay)\b|\b(erkek|kadın|bayan) (olmak|aday(lar)?(ın|a)? (alın|başvur))", c)
        if m:
            g = (m.group(2) or m.group(3))
            k["cinsiyet"] = "erkek" if g in ("erkek", "bay") else "kadin"
            if not kanit.get("cinsiyet"):
                kanit["cinsiyet"] = _kisa(asil.get(c, c))
            if re.search(r"güvenlik görevli|koruma|şoför|bekçi|pozisyon|kadro(su)? için", c):
                k["cinsiyetKismi"] = True
    if "cinsiyet" not in k and re.search(r"\((erkek|kadın|bay|bayan)\)", t):
        g = re.search(r"\((erkek|kadın|bay|bayan)\)", t).group(1)
        k["cinsiyet"], k["cinsiyetKismi"] = ("erkek" if g in ("erkek", "bay") else "kadin"), True

    # Sürücü belgesi
    for c in cs:
        m = re.search(r"\(?\b([a-e])\)?\s*(?:\d\s*)?(?:sınıfı?|tipi)?\s*(?:sürücü belgesi|ehliyet)", c) or \
            re.search(r"(sürücü belgesi|ehliyet)(ne|e|ine)? sahip", c)
        if m:
            sinif = m.group(1).upper() if len(m.group(1)) == 1 else "var"
            if "ehliyet" not in k or k["ehliyet"] == "var":
                k["ehliyet"] = sinif
                kanit["ehliyet"] = _kisa(asil.get(c, c))
            if re.search(r"şoför|sürücü (kadro|pozisyon|personel)|araç kullan", c):
                k["ehliyetKismi"] = True
    # cinsiyet şartı cümle değil başlıkta olabilir: "Koruma ve Güvenlik Görevlisi (Erkek)"
    if "cinsiyet" not in k and tek_kadro and re.search(r"cinsiyeti (erkek|kadın) olmak", t):
        g = re.search(r"cinsiyeti (erkek|kadın) olmak", t).group(1)
        k["cinsiyet"] = "erkek" if g == "erkek" else "kadin"
    kanit = {a: v for a, v in kanit.items() if v}
    if kanit:
        k["kanit"] = kanit
    return k


# ----------------------------------------------------------------- kadrolara ayırma
_BASLIK_ICIN = re.compile(r"^\s*(?:[ivx]+\)|\d{1,2}\)|[a-zçğıöşü]\)|[-–•])?\s*(.{3,90}?)\s+pozisyon(?:u|ları)?\s+için\s*:?\s*$", re.I)
_BASLIK_KOD = re.compile(r"^\s*([A-ZÇĞİÖŞÜ]{1,2}-?\d{1,3})\s+(?:İlan|Pozisyon|Kadro)\s+Kod(?:u|undan|lu)\b\s*[;:,]?", re.I)
_NITELIK = re.compile(r"^\s*(nitelik|özel şart|aranan şart|aranan nitelik|genel ve özel)", re.I)
_BOLUM_SONU = re.compile(r"^\s*(?:[IVX]+\s*[-–.)]\s*|\d+\)\s*)?(BAŞVURU|İSTENEN BELGE|SINAV(?:IN)? |DEĞERLENDİRME|GENEL AÇIKLAMA|DİĞER HUSUS)")


def roma(ad: str) -> str:
    """Tablo okumasında Romen rakamı karışmalarını düzeltir: '(111. Grup)' -> '(III. Grup)'."""
    harita = {"111": "III", "11": "II", "1": "I", "1V": "IV", "V1": "VI", "lll": "III", "ll": "II"}
    return re.sub(r"(\(|\b)(111|11|1V|V1|lll|ll|1)(\.\s*grup)",
                  lambda m: m.group(1) + harita[m.group(2)] + m.group(3), ad, flags=re.I)


def tr_baslik(s: str) -> str:
    """'ELEKTRİK ELEKTRONİK MÜHENDİSİ' -> 'Elektrik Elektronik Mühendisi'"""
    kelimeler = []
    for w in kucuk(" ".join(s.split())).split(" "):
        if not w:
            continue
        on = re.match(r'^[(\["“]*', w).group(0)   # "(lisans" -> "(Lisans"
        g = w[len(on):]
        if not g:
            kelimeler.append(w)
            continue
        ilk = "İ" if g[0] == "i" else ("I" if g[0] == "ı" else g[0].upper())
        kelimeler.append(on + ilk + g[1:] if len(g) > 2 or not g.isalpha() else w)
    return " ".join(kelimeler)


def _buyuk_baslik(satir: str) -> bool:
    s = satir.strip()
    harf = [c for c in s if c.isalpha()]
    if not (4 <= len(s) <= 70) or len(harf) < 4 or sum(c.isdigit() for c in s) > 2:
        return False
    if re.search(r"nitelik|şart|birimi|kişi|toplam|açıklama|başvuru|ilan|alım|pozisyonları|müdürlüğü|başkanlığı|bakanlığı|rektörlüğü", kucuk(s)):
        return False
    return sum(c.isupper() for c in harf) / len(harf) >= 0.85


def kadrolar_ayir(metin: str):
    """Çok kadrolu ilan metnini kadrolara böler: [(kadro adı, o kadronun metni)].
    Tanınan biçimler: "X pozisyonu için:" başlıkları, "A1 İlan Kodundan; ..." satırları ve tablo
    sayfalarından okunan BÜYÜK HARFLİ kadro başlığı + "Nitelik ve Özel Şartlar" düzeni. 2'den az kadro bulunursa boş liste."""
    satirlar = [s for s in (metin or "").split("\n")]
    bas = []  # (satır no, ad, aynı satırdaki metin)
    for i, s in enumerate(satirlar):
        m = _BASLIK_ICIN.match(s)
        if m and not re.search(r"başvuru yaptığı|tercih edilen|her bir|aşağıda", kucuk(m.group(1))):
            bas.append((i, m.group(1).strip(" :-–"), ""))
            continue
        m = _BASLIK_KOD.match(s)
        if m:
            bas.append((i, m.group(1).upper(), s[m.end():]))
            continue
        if _buyuk_baslik(s):
            sonraki = [x for x in satirlar[i + 1:i + 4] if x.strip()]
            if sonraki and _NITELIK.search(sonraki[0]):
                bas.append((i, tr_baslik(s), ""))
    if len(bas) < 2:
        return [], metin
    out = []
    for j, (i, ad, ilk) in enumerate(bas):
        son = bas[j + 1][0] if j + 1 < len(bas) else min(len(satirlar), i + 60)
        for z in range(i + 1, son):
            if _BOLUM_SONU.match(satirlar[z]):
                son = z
                break
        govde = "\n".join([ilk] + satirlar[i + 1:son]).strip()
        out.append((roma(ad)[:90], govde[:4000]))
    return out, "\n".join(satirlar[:bas[0][0]])


def kadro_bilgisi(ad: str, govde: str, genel: dict, bit: str = "") -> dict:
    """Bir kadronun puan türü, taban puanı, öğrenim düzeyi, kişi sayısı ve şartları."""
    t = " ".join(kucuk(ad + "\n" + govde).split())
    adaylar = re.findall(r"kpss\s*-?\s*\(?p\s*\(?\s*(\d{1,2})", t)
    if "kpss" in t:
        adaylar += re.findall(r"(?<![a-zçğıöşü0-9])p\s?(\d{1,2})(?![0-9])", t)
    pts = sorted({f"P{int(n)}" for n in adaylar if 1 <= int(n) <= 48 or int(n) in (93, 94)}, key=lambda p: int(p[1:]))
    mins = [int(x) for x in re.findall(r"(?:en az|asgari)\s*(\d{2})", t) if 40 <= int(x) <= 100]
    o = None
    if "P94" in pts or re.search(r"ortaöğretim|lise ve dengi|lise mezun", t):
        o = "Lise"
    if "P93" in pts or re.search(r"ön ?lisans", t):
        o = "Önlisans"
    if any(p not in ("P93", "P94") for p in pts) or re.search(r"(?<!ön )(?<!ön)lisans program|fakülte|mühendisliği|dört yıllık", t):
        o = o if o and pts and all(p in ("P93", "P94") for p in pts) else "Lisans"
    kisi = 0
    for m in re.finditer(r"(?m)^\s*(?!.*(?:kpss|puan|yaş|19\d\d|20\d\d)).{3,80}?\s(\d{1,3})\s*$", govde):
        kisi += int(m.group(1))
    if not kisi:
        m = re.search(r"(\d{1,4})\s*(?:\([a-zçğıöşü ]+\)\s*)?(?:kişi|adet)\b", t)
        kisi = int(m.group(1)) if m else 0
    if not mins and genel.get("_min"):
        mins = [genel["_min"]]
    kk = cikar(govde, bit, tek_kadro=True)
    GEN = ("yasMax", "yasMin", "yasRef", "yasRefNot", "dogumSonra", "ehliyet", "cinsiyet")
    birlesik = {a: b for a, b in genel.items() if a in GEN}
    birlesik.update({a: b for a, b in kk.items() if a != "kanit"})
    for a in ("ehliyetKismi", "cinsiyetKismi"):
        birlesik.pop(a, None)
    if "(erkek)" in kucuk(ad) or "- erkek" in kucuk(ad):
        birlesik["cinsiyet"] = "erkek"
    elif "(kadın)" in kucuk(ad) or "- kadın" in kucuk(ad):
        birlesik["cinsiyet"] = "kadin"
    kan = {a: b for a, b in genel.get("kanit", {}).items() if a in ("yas", "cinsiyet", "ehliyet")}
    kan.update(kk.get("kanit", {}))
    if kan:
        birlesik["kanit"] = kan
    d = {"ad": ad, "kosul": birlesik}
    if kisi and kisi < 5000:
        d["kisi"] = kisi
    if o:
        d["o"] = o
    if pts:
        d["pt"] = pts
    if mins:
        d["min"] = min(mins)
    return d


def kadrolar(metin: str, bit: str = ""):
    """Metni kadrolara böler ve her kadronun bilgilerini döndürür (en fazla 60 kadro).
    Kadro bölümlerinden önceki metindeki genel şartlar (yaş vb.) her kadroya uygulanır."""
    bolum, onsoz = kadrolar_ayir(metin)
    if not bolum:
        return []
    genel = cikar(onsoz, bit)
    m = [int(x) for x in re.findall(r"(?:en az|asgari)\s*(\d{2})", " ".join(kucuk(onsoz).split())) if 40 <= int(x) <= 100]
    if m:
        genel["_min"] = min(m)
    return [kadro_bilgisi(ad, g, genel, bit) for ad, g in bolum[:60]]


def liste():
    """Sitenin bölüm seçimi için: [{ad, grup}]"""
    return [{"ad": ad, "grup": g} for ad, g, _ in BOLUMLER]
