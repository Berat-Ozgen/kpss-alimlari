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
    ("Elektrik", "", r"\belektrik(?![- ]?elektronik| mühendis)"),
    ("Elektronik Teknolojisi", "", r"elektronik teknolojisi|elektronik haberleşme teknolojisi"),
    ("Makine", "", r"\bmakine(?! mühendis)|makine resim"),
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


def cikar(metin: str, bit: str = "") -> dict:
    """Metinden kişisel şartları çıkarır. Bulamadığı alanları koymaz."""
    t = " ".join(kucuk(metin).split())
    cs = _cumleler(kucuk(metin))
    k = {}

    # Yaş
    for c in cs:
        mx = re.search(r"(\d{2})\s*yaşını (doldurmamış|bitirmemiş|geçmemiş|ikmal etmemiş)|(\d{2})\s*yaş sınırı|"
                       r"(\d{2})\s*yaşından (gün almamış|büyük olmamak)", c)
        if mx:
            n = int(next(g for g in (mx.group(1), mx.group(3), mx.group(4)) if g))
            if 18 <= n <= 70 and n < k.get("yasMax", 99):
                k["yasMax"] = n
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
        mn = re.search(r"(\d{2})\s*yaşını (tamamlamış|doldurmuş olmak)", c)
        if mn and 15 <= int(mn.group(1)) <= 30:
            k["yasMin"] = int(mn.group(1))
        if "doğ" in c and re.search(r"sonra|daha genç", c) and not re.search(r"önce doğ", c):
            ds = _tarihler(c)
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
        for ad, _, desen in BOLUMLER:
            if ad not in bulunan and re.search(desen, c):
                bulunan.append(ad)
        for g, desen in GRUPLAR.items():
            if re.search(desen, c) and "#" + g not in bulunan:
                bulunan.append("#" + g)
        if len(bulunan) > once and _EKSIK.search(c):
            eksik = True
    if bulunan:
        k["bolum"] = bulunan
    if acik:
        k["bolumAcik"] = True
    if eksik or (bulunan and re.search(r"dağılım|pozisyon|unvanlar|kadrolar", t)):
        k["bolumKismi"] = True

    # Cinsiyet
    for c in cs:
        m = re.search(r"(sadece|yalnızca|yalnız)\s+(erkek|kadın|bayan|bay)\b|\b(erkek|kadın|bayan) (olmak|aday(lar)?(ın|a)? (alın|başvur))", c)
        if m:
            g = (m.group(2) or m.group(3))
            k["cinsiyet"] = "erkek" if g in ("erkek", "bay") else "kadin"
            if re.search(r"güvenlik görevli|koruma|şoför|bekçi|pozisyon|kadro(su)? için", c):
                k["cinsiyetKismi"] = True
    if "cinsiyet" not in k and re.search(r"\((erkek|kadın|bay|bayan)\)", t):
        g = re.search(r"\((erkek|kadın|bay|bayan)\)", t).group(1)
        k["cinsiyet"], k["cinsiyetKismi"] = ("erkek" if g in ("erkek", "bay") else "kadin"), True

    # Sürücü belgesi
    for c in cs:
        m = re.search(r"\b([a-e])\s*(?:\d\s*)?(?:sınıfı?|tipi)?\s*(?:sürücü belgesi|ehliyet)", c) or \
            re.search(r"(sürücü belgesi|ehliyet)(e|ine)? sahip", c)
        if m:
            sinif = m.group(1).upper() if len(m.group(1)) == 1 else "var"
            if "ehliyet" not in k or k["ehliyet"] == "var":
                k["ehliyet"] = sinif
            if re.search(r"şoför|sürücü (kadro|pozisyon|personel)|araç kullan", c):
                k["ehliyetKismi"] = True
    return k


def liste():
    """Sitenin bölüm seçimi için: [{ad, grup}]"""
    return [{"ad": ad, "grup": g} for ad, g, _ in BOLUMLER]
