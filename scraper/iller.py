"""İlanın hangi ilde olduğunu bulur (kurum adından, üniversite listesinden ya da ilan metninden).

bul(kurum, metin) -> "Ankara" / "Çeşitli iller" / ""
"""
import re

ILLER = ["Adana", "Adıyaman", "Afyonkarahisar", "Ağrı", "Amasya", "Ankara", "Antalya", "Artvin", "Aydın",
         "Balıkesir", "Bilecik", "Bingöl", "Bitlis", "Bolu", "Burdur", "Bursa", "Çanakkale", "Çankırı", "Çorum",
         "Denizli", "Diyarbakır", "Edirne", "Elazığ", "Erzincan", "Erzurum", "Eskişehir", "Gaziantep", "Giresun",
         "Gümüşhane", "Hakkari", "Hatay", "Isparta", "Mersin", "İstanbul", "İzmir", "Kars", "Kastamonu", "Kayseri",
         "Kırklareli", "Kırşehir", "Kocaeli", "Konya", "Kütahya", "Malatya", "Manisa", "Kahramanmaraş", "Mardin",
         "Muğla", "Muş", "Nevşehir", "Niğde", "Ordu", "Rize", "Sakarya", "Samsun", "Siirt", "Sinop", "Sivas",
         "Tekirdağ", "Tokat", "Trabzon", "Tunceli", "Şanlıurfa", "Uşak", "Van", "Yozgat", "Zonguldak", "Aksaray",
         "Bayburt", "Karaman", "Kırıkkale", "Batman", "Şırnak", "Bartın", "Ardahan", "Iğdır", "Yalova", "Karabük",
         "Kilis", "Osmaniye", "Düzce"]

# Adında il geçmeyen kurumlar (çoğu üniversite)
KURUM_IL = {
    "gazi üniversitesi": "Ankara", "hacettepe": "Ankara", "orta doğu teknik": "Ankara", "odtü": "Ankara",
    "bilkent": "Ankara", "marmara üniversitesi": "İstanbul", "boğaziçi": "İstanbul", "yıldız teknik": "İstanbul",
    "galatasaray üniversitesi": "İstanbul", "mimar sinan": "İstanbul", "türk-alman üniversitesi": "İstanbul",
    "medeniyet üniversitesi": "İstanbul", "selçuk üniversitesi": "Konya", "necmettin erbakan": "Konya",
    "munzur": "Tunceli", "bandırma": "Balıkesir", "alanya": "Antalya", "akdeniz üniversitesi": "Antalya",
    "ege üniversitesi": "İzmir", "dokuz eylül": "İzmir", "katip çelebi": "İzmir", "uludağ": "Bursa",
    "atatürk üniversitesi": "Erzurum", "ondokuz mayıs": "Samsun", "karadeniz teknik": "Trabzon",
    "erciyes": "Kayseri", "cumhuriyet üniversitesi": "Sivas", "fırat üniversitesi": "Elazığ",
    "inönü": "Malatya", "dicle": "Diyarbakır", "harran": "Şanlıurfa", "pamukkale": "Denizli",
    "süleyman demirel": "Isparta", "anadolu üniversitesi": "Eskişehir", "çukurova": "Adana", "trakya": "Edirne",
    "abant izzet baysal": "Bolu", "hitit": "Çorum", "ahi evran": "Kırşehir", "mehmet akif ersoy": "Burdur",
    "afyon kocatepe": "Afyonkarahisar", "recep tayyip erdoğan": "Rize", "kafkas": "Kars",
    "yüzüncü yıl": "Van", "karamanoğlu": "Karaman", "gebze teknik": "Kocaeli", "dumlupınar": "Kütahya",
    "celal bayar": "Manisa", "sıtkı koçman": "Muğla", "namık kemal": "Tekirdağ", "bülent ecevit": "Zonguldak",
    "ömer halisdemir": "Niğde", "hacı bektaş": "Nevşehir", "korkut ata": "Osmaniye", "sütçü imam": "Kahramanmaraş",
    "mustafa kemal üniversitesi": "Hatay", "çoruh": "Artvin", "karatekin": "Çankırı", "artuklu": "Mardin",
    "alparslan": "Muş", "bitlis eren": "Bitlis", "ibrahim çeçen": "Ağrı", "binali yıldırım": "Erzincan",
    "şeyh edebali": "Bilecik", "7 aralık": "Kilis", "zeytinburnu": "İstanbul", "mudurnu": "Bolu",
    "safranbolu": "Karabük", "gerede": "Bolu", "bergama": "İzmir", "karatay": "Konya", "bozköy": "",
}

_HARF = "a-zçğıöşüâîû"
_IL_RE = re.compile(r"(?<![" + _HARF + r"A-ZÇĞİÖŞÜ])(" + "|".join(sorted(ILLER, key=len, reverse=True)) +
                    r")(?![" + _HARF + r"])")
_MERKEZ = re.compile(r"bakanlığı|başkanlığı|genel müdürlüğü|kurumu|kurulu|ajansı|enstitüsü|başsavcılığı|jandarma|"
                     r"emniyet|cumhurbaşkanlığı|tbmm|sayıştay|danıştay|yargıtay|ösym|kariyer")


def kucuk(s: str) -> str:
    return (s or "").replace("İ", "i").replace("I", "ı").lower()


def bul(kurum: str, metin: str = "") -> str:
    k = kucuk(kurum)
    for anahtar, il in KURUM_IL.items():
        if anahtar in k:
            if il:
                return il
            break
    m = _IL_RE.findall(kurum or "")
    if m:
        return m[0]
    say = {}
    for il in _IL_RE.findall(metin or ""):
        say[il] = say.get(il, 0) + 1
    if len(say) >= 3:
        return "Çeşitli iller"
    if _MERKEZ.search(k):
        # merkezi kurum: metinde tek il geçiyorsa (genelde adres) orası, yoksa taşra da olabilir
        return max(say, key=say.get) if len(say) == 1 else ("Çeşitli iller" if say else "")
    if len(say) == 1:
        return next(iter(say))
    return ""
