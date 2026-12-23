'use strict';
const turkiye = () => {
  const d = new Date();
  return new Date(d.getTime() + (180 + d.getTimezoneOffset()) * 60000);
};
let now = turkiye();
let D = [],
  META = {};
const NOEX = ['Sınavsız', 'Puan sırası (tercih)', 'AGS puanıyla'];
const STEPS = {
  kk: [
    'e-Devlet şifrenle Kariyer Kapısı\'na (kariyerkapisi.gov.tr/isealim) gir ya da e-Devlet\'te kurumun "Kariyer Kapısı Kamu İşe Alım" hizmetini aç.',
    'İlanı kurum adıyla bul, başvuracağın pozisyonu seç.',
    'Mezuniyet ve KPSS bilgilerin otomatik gelir; kontrol et, istenen belgeleri yükle.',
    'Başvuruyu onayla ve başvuru listende tamamlandığını gör; belge teslimi isteniyorsa çıktısını al.',
  ],
  osym: [
    'ais.osym.gov.tr adresine T.C. kimlik numaran ve ÖSYM aday şifrenle gir.',
    'Tercih kılavuzunu oku; kadroların öğrenim ve nitelik kodu şartlarını kontrol et.',
    'Tercihlerini önem sırasına göre gir ve süre bitmeden onayla.',
  ],
  osym2: [
    "13–20 Ocak 2027'de ais.osym.gov.tr üzerinden ön başvuru yap ve ücreti 21 Ocak'a kadar öde.",
    'Ön başvuru sonucu açıklanınca 29 Ocak – 3 Şubat arasında nihai başvuruyu tamamla.',
    "27 Şubat 2027'deki yazılı sınava gir; başarılı olursan sözlüye çağrılırsın.",
  ],
  meb: [
    'akademibasvuru.meb.gov.tr adresine e-Devlet bilgilerinle gir.',
    'AGS puanının en az 50 olduğu alanı seç, bilgilerini kontrol et.',
    "Başvuruyu 15 Aralık 16.00'dan önce tamamla; 17 Aralık'ta asıl ve yedek listelere bak.",
  ],
  sahsen: [
    'İlan metnindeki belgeleri hazırla (diploma, KPSS sonuç belgesi, ehliyet vb.).',
    'İlanda yazan adrese mesai saatlerinde şahsen götür; posta ile başvuru kabul edilmez.',
    'Sınava çağrı listesini kurumun sitesinden takip et.',
  ],
  edevlet: [
    "e-Devlet'te kurumun başvuru hizmetini aç.",
    'Formu doldur, bilgilerini kontrol edip onayla.',
    'Sınav ve sonuç duyurularını kurumun sitesinden takip et.',
  ],
  diger: [
    'İlan metnini aç ve başvuru yöntemini oku.',
    'İstenen belgeleri hazırla ve ilandaki adresten başvur.',
  ],
};

const $ = (id) => document.getElementById(id);
const esc = (s) =>
  String(s ?? '').replace(
    /[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
  );
const AY = ['Oca', 'Şub', 'Mar', 'Nis', 'May', 'Haz', 'Tem', 'Ağu', 'Eyl', 'Eki', 'Kas', 'Ara'];
const OG = ['Lise', 'Önlisans', 'Lisans'];
const P = (s, end) => {
  const [d, t] = s.split(' ');
  const [y, m, dd] = d.split('-').map(Number);
  let h = end ? 23 : 0,
    mi = end ? 59 : 0;
  if (t) [h, mi] = t.split(':').map(Number);
  return new Date(y, m - 1, dd, h, mi);
};
const day = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate());
const fd = (s) => {
  const d = P(s);
  return d.getDate() + ' ' + AY[d.getMonth()];
};
const ft = (s) => {
  const t = s.split(' ')[1];
  return t ? ' · ' + t.replace(':', '.') : '';
};
const fy = (s) => {
  const d = P(s);
  return d.getDate() + ' ' + AY[d.getMonth()] + ' ' + d.getFullYear() + ft(s);
};
const nf = (n) => n.toLocaleString('tr-TR');
const st = (x) => {
  const a = P(x.bas),
    b = P(x.bit, 1);
  const t0 = day(now);
  if (now < a) {
    const g = Math.round((day(a) - t0) / 864e5);
    return {
      k: 'soon',
      p: 0,
      t: g <= 1 ? (g === 1 ? 'Yarın açılıyor' : 'Bugün açılıyor') : g + ' gün sonra açılıyor',
      c: '',
    };
  }
  if (now.getTime() > b.getTime() + 59999) return { k: 'off', p: 100, t: 'Kapandı', c: 'off' };
  const g = Math.round((day(b) - t0) / 864e5);
  return {
    k: 'open',
    g,
    p: Math.round(((now - a) / (b - a)) * 100),
    t: g === 0 ? 'Son gün bugün' + ft(x.bit) : g === 1 ? 'Yarın son gün' : g + ' gün kaldı',
    c: g <= 3 ? 'hot' : '',
  };
};

let PTS = [],
  TURS = [],
  ILS = [];
const DEF = {
  q: '',
  tur: 'Tümü',
  il: 'Tümü',
  dur: 'aktif',
  sort: 'bit',
  ogr: 'Tümü',
  pt: '',
  puan: '',
  uygun: false,
  hiz: [],
};
let F = { ...DEF },
  FAV = [];
try {
  F = { ...DEF, ...JSON.parse(localStorage.getItem('kpss-f') || '{}') };
  FAV = JSON.parse(localStorage.getItem('kpss-fav') || '[]');
} catch (e) {}
if (!Array.isArray(FAV)) FAV = [];
if (!Array.isArray(F.hiz)) F.hiz = [];
if (F.dur === 'acik' || F.dur === 'fav') {
  F.hiz = [F.dur];
  F.dur = 'aktif';
}
const save = () => {
  try {
    localStorage.setItem('kpss-f', JSON.stringify(F));
    localStorage.setItem('kpss-fav', JSON.stringify(FAV));
  } catch (e) {}
};

const lvl = () => (F.pt === 'P94' ? 'Lise' : F.pt === 'P93' ? 'Önlisans' : F.pt ? 'Lisans' : '');

const fitReq = (req) => {
  if (!F.pt) return null;
  const o = F.ogr !== 'Tümü' ? F.ogr : lvl();
  const v = parseFloat(String(F.puan).replace(',', '.'));
  const rs = (req || []).filter(
    (r) => (!o || r.o === o) && (r.pt.includes(F.pt) || (r.pt.includes('*') && F.pt !== 'AGS')),
  );
  if (!rs.length) return { k: 'no', t: 'Puan türün uymuyor' };
  if (isNaN(v)) return { k: '', t: F.pt + ' ile başvurulabilir' };
  if (rs.some((r) => r.min == null)) return { k: 'ok', t: 'Taban puan yok, sıralamaya girersin' };
  const m = Math.min(...rs.map((r) => r.min));
  return v >= m ? { k: 'ok', t: 'Puanın yetiyor (' + m + '+)' } : { k: 'no', t: m + ' gerekli' };
};

const hz = (x, h) => {
  const s = x.status;
  return h === 'hafta'
    ? s.k === 'open' && s.g <= 7
    : h === 'acik'
      ? s.k === 'open'
      : h === 'yakin'
        ? s.k === 'soon'
        : h === 'sinavsiz'
          ? NOEX.includes(x.sv)
          : h === 'fav'
            ? FAV.includes(x.id)
            : h === 'degisen'
              ? !!(x.degisim && x.degisim.length)
              : true;
};
const minTxt = (x) => {
  if (!x.req.length) return '';
  const ms = x.req.map((r) => r.min).filter((m) => m != null);
  if (!ms.length) return x.tur.startsWith('Öğretmen') ? '' : 'KPSS sıralaması';
  const lo = Math.min(...ms),
    hi = Math.max(...ms);
  return (x.req[0].pt[0] === 'AGS' ? 'AGS ' : 'KPSS ') + (lo === hi ? lo : lo + '–' + hi) + '+';
};

const flow = (x) => {
  const s = st(x);
  const i = s.k === 'off' ? 1 : 0;
  const it = [
    ['Başvuru', s.k === 'soon' ? fd(x.bas) + ' · açılış' : fd(x.bas) + ' – ' + fd(x.bit)],
    ['Seçim', x.sv],
    ['Sonuç', 'Kurum sitesinde ve başvuru ekranında ilan edilir'],
  ];
  return `<ol class="flow" aria-label="Süreç">${it.map((t, j) => `<li class="${j < i ? 'done' : j === i ? 'now' : ''}"><b>${t[0]}</b>${esc(t[1])}</li>`).join('')}</ol>`;
};

let PR = { dogum: '', cins: '', bolum: '', ehl: '', ogr: '' },
  BOL = [];
try {
  PR = { ...PR, ...JSON.parse(localStorage.getItem('kpss-profil') || '{}') };
} catch (e) {}
const prSave = () => {
  try {
    localStorage.setItem('kpss-profil', JSON.stringify(PR));
  } catch (e) {}
};
const prOn = () => !!(PR.dogum || PR.cins || PR.bolum || PR.ehl || PR.ogr);
const OGS = ['Lise', 'Önlisans', 'Lisans'];
const sira = (o) => OGS.indexOf(o);
const olAl = () => (F.ogr !== 'Tümü' ? F.ogr : lvl() || PR.ogr || '');
// Öğrenim karşılaştırması: düzey yetmiyorsa 'no'; yalnızca üst düzey mezunuysan 'bak' (ilan üst öğrenimi kabul ediyor mu?)
const ogrKontrol = (gerek, kim) => {
  const ol = olAl();
  if (!ol || !gerek.length || gerek.includes(ol)) return null;
  if (F.pt) return { k: 'no', a: 'Öğrenim', t: gerek.join(' / ') + ' mezunlarına açık.' };
  const alt = gerek.filter((o) => sira(o) >= 0 && sira(o) < sira(ol));
  if (alt.length === gerek.length)
    return {
      k: 'bak',
      a: 'Öğrenim',
      t:
        gerek.join(' / ') +
        ' mezunlarına yönelik; ' +
        ol.toLocaleLowerCase('tr') +
        ' mezunlarının başvurup başvuramayacağını ilandan kontrol et.',
    };
  return { k: 'no', a: 'Öğrenim', t: (kim || 'Bu ilan') + ' ' + gerek.join(' / ') + ' mezunlarına açık.' };
};
const norm = (v) =>
  String(v || '')
    .trim()
    .toLocaleLowerCase('tr');
const bolBul = (v) => {
  const n = norm(v);
  if (!n) return '';
  const b =
    BOL.find((b) => norm(b.ad) === n) || (n.length >= 4 && BOL.find((b) => norm(b.ad).startsWith(n)));
  return b ? b.ad : v.trim();
};
const grupOf = (ad) => (BOL.find((b) => b.ad === ad) || {}).grup || '';
const yasAt = (dogum, ref) => {
  const [y, m, d] = dogum.split('-').map(Number);
  const r = P(ref);
  let a = r.getFullYear() - y;
  if (r.getMonth() + 1 < m || (r.getMonth() + 1 === m && r.getDate() < d)) a--;
  return a;
};
const GRUPAD = {
  iibf: 'iktisadi ve idari bilimler / siyasal bilgiler fakülteleri',
  muh: 'mühendislik fakülteleri',
};
const kosulTxt = (x) => {
  const c = x.kosul || {},
    t = [];
  if (c.yasMax)
    t.push(`${c.yasMax} yaşını doldurmamış olmak${c.yasRefNot ? ' (' + c.yasRefNot + ')' : ''}`);
  if (c.yasMin && c.yasMin !== 18) t.push(`${c.yasMin} yaşını tamamlamış olmak`);
  if (c.dogumSonra) t.push(`${fy(c.dogumSonra)} ve sonrasında doğmuş olmak`);
  if (c.bolumAcik) t.push('Bölüm şartı yok');
  else if (c.bolum && c.bolum.length)
    t.push(
      'Bölümler: ' +
        c.bolum.map((b) => (b[0] === '#' ? GRUPAD[b.slice(1)] || b : b)).join(', ') +
        (c.bolumKismi ? ' (liste eksik olabilir ya da kadroya göre değişir)' : ''),
    );
  if (c.cinsiyet)
    t.push(
      (c.cinsiyetKismi ? 'Bazı kadrolar yalnızca ' : 'Yalnızca ') +
        (c.cinsiyet === 'erkek' ? 'erkek' : 'kadın') +
        ' adaylara açık',
    );
  if (c.ehliyet)
    t.push(
      (c.ehliyet === 'var' ? 'Sürücü belgesi' : c.ehliyet + ' sınıfı sürücü belgesi') +
        (c.ehliyetKismi ? ' (yalnızca ilgili kadrolar için)' : ''),
    );
  return t.join(' · ');
};
const kadroReq = (x, k) =>
  k.o ? [{ o: k.o, pt: k.pt && k.pt.length ? k.pt : ['*'], min: k.min == null ? null : k.min }] : x.req;
const kontrol = (x) => {
  const kd = Array.isArray(x.kadrolar) ? x.kadrolar : [];
  if (kd.length < 2 || !(prOn() || F.pt)) return kontrolTek(x, x.req, x.kosul || {}, false);
  const sn = kd.map((k) => {
    const og = k.o ? ogrKontrol([k.o], 'Bu kadro') : null;
    return {
      k,
      it:
        og && og.k === 'no'
          ? [og]
          : (og ? [og] : []).concat(kontrolTek(x, kadroReq(x, k), k.kosul || {}, true)),
    };
  });
  x._kd = sn;
  const uyan = sn.filter((z) => !z.it.some((i) => i.k === 'no')),
    temiz = uyan.filter((z) => !z.it.some((i) => i.k === 'bak'));
  const bakS = uyan.length - temiz.length;
  if (temiz.length)
    return [
      {
        k: 'ok',
        a: 'Kadrolar',
        t: `${kd.length} kadronun ${temiz.length} tanesine uyuyorsun: ${temiz
          .slice(0, 4)
          .map((z) => z.k.ad)
          .join(
            ', ',
          )}${temiz.length > 4 ? '…' : ''}.${bakS ? ` ${bakS} kadroda da kontrol etmen gereken bir şart var.` : ''}`,
      },
    ];
  if (uyan.length)
    return [
      {
        k: 'bak',
        a: 'Kadrolar',
        t: `${kd.length} kadrodan ${uyan.length} tanesinde şartları kontrol etmen gerekiyor: ${uyan
          .slice(0, 4)
          .map((z) => z.k.ad)
          .join(', ')}${uyan.length > 4 ? '…' : ''}.`,
      },
    ];
  const say = {};
  sn.forEach((z) => {
    const n = z.it.find((i) => i.k === 'no');
    if (n) say[n.a] = (say[n.a] || 0) + 1;
  });
  const en = Object.keys(say).sort((a, b) => say[b] - say[a])[0];
  return [
    {
      k: 'no',
      a: 'Kadrolar',
      t: `${kd.length} kadronun hiçbirine uymuyorsun${en ? ' (en sık neden: ' + en.toLocaleLowerCase('tr') + ')' : ''}.`,
    },
  ];
};
const kontrolTek = (x, req, c, tek) => {
  const out = [];
  const f = fitReq(req);
  const kn = c.kanit || {};
  if (f) out.push({ k: f.k === 'no' ? 'no' : f.k === 'ok' ? 'ok' : '', a: 'Puan', t: f.t });
  if (!tek && PR.ogr && !F.pt && !x.tur.startsWith('Öğretmen')) {
    const og = ogrKontrol([...new Set((req || []).map((r) => r.o).filter((o) => OGS.includes(o)))]);
    if (og) out.push(og);
  }
  if (PR.dogum && /^\d{4}-\d{2}-\d{2}$/.test(PR.dogum)) {
    const yas = yasAt(PR.dogum, c.yasRef || x.bit);
    const rn = c.yasRefNot || 'son başvuru günü itibarıyla';
    if (c.dogumSonra && PR.dogum < c.dogumSonra)
      out.push({
        k: 'no',
        a: 'Yaş',
        t: fy(c.dogumSonra) + ' ve sonrasında doğmuş olmak gerekiyor.',
        kn: kn.yas,
      });
    else if (c.yasMax && yas >= c.yasMax)
      out.push({
        k: 'no',
        a: 'Yaş',
        t: `${c.yasMax} yaşını doldurmamış olmak gerekiyor; ${rn} ${yas} yaşında oluyorsun.`,
        kn: kn.yas,
      });
    else if (c.yasMin && yas < c.yasMin)
      out.push({
        k: 'no',
        a: 'Yaş',
        t: `${c.yasMin} yaşını tamamlamış olmak gerekiyor; ${rn} ${yas} yaşında oluyorsun.`,
        kn: kn.yas,
      });
    else if (yas < 18) out.push({ k: 'no', a: 'Yaş', t: 'Genel şart: 18 yaşını tamamlamış olmak.' });
    else if (c.yasMax || c.yasMin || c.dogumSonra)
      out.push({
        k: 'ok',
        a: 'Yaş',
        t: 'Yaş şartına uyuyorsun' + (c.yasRefNot ? ' (' + c.yasRefNot + ' hesaplandı)' : '') + '.',
      });
    else out.push({ k: '', a: 'Yaş', t: 'İlan özetinde özel yaş sınırı bulunamadı.' });
  }
  const ol = olAl();
  const liseKd = tek && req[0] && req[0].o === 'Lise';
  if (PR.bolum && liseKd && (c.bolum || []).length && !c.bolumAcik)
    out.push({
      k: 'bak',
      a: 'Bölüm',
      t: 'Bu kadro belirli lise alanlarından mezun istiyor; diplomanın alanını kontrol et.',
      kn: kn.bolum,
    });
  if (
    PR.bolum &&
    ol !== 'Lise' &&
    !liseKd &&
    !x.tur.startsWith('Öğretmen') &&
    x.tur !== 'Merkezi yerleştirme'
  ) {
    const b = c.bolum || [];
    const tan = BOL.some((z) => z.ad === PR.bolum);
    if (c.bolumAcik) out.push({ k: 'ok', a: 'Bölüm', t: 'Bölüm şartı yok.' });
    else if (!b.length) out.push({ k: '', a: 'Bölüm', t: 'Bölüm şartları ilan metninde.' });
    else if (!tan)
      out.push({ k: 'bak', a: 'Bölüm', t: 'Yazdığın bölümü tanıyamadım; ilan metninden kontrol et.' });
    else {
      const g = grupOf(PR.bolum);
      const var_ = b.includes(PR.bolum) || (g && b.includes('#' + g));
      if (var_)
        out.push({
          k: c.bolumKismi ? 'bak' : 'ok',
          a: 'Bölüm',
          t: c.bolumKismi
            ? 'Bölümün ilanda geçiyor; hangi kadro için istendiğine bak.'
            : 'Bölümün kabul edilenler arasında.',
          kn: c.bolumKismi ? kn.bolum : '',
        });
      else {
        const kesin = (tek || x.tur.startsWith('Uzman')) && !c.bolumKismi;
        out.push({
          k: kesin ? 'no' : 'bak',
          a: 'Bölüm',
          t: kesin
            ? 'Bölümün kabul edilen bölümler arasında görünmüyor.'
            : 'Bölümün ilan özetinde geçmiyor; kadro tablosundan kontrol et.',
          kn: kn.bolum,
        });
      }
    }
  }
  if (PR.cins && c.cinsiyet && c.cinsiyet !== PR.cins)
    out.push({
      k: c.cinsiyetKismi ? 'bak' : 'no',
      a: 'Cinsiyet',
      kn: kn.cinsiyet,
      t: c.cinsiyetKismi
        ? 'Bazı kadrolar yalnızca ' + (c.cinsiyet === 'erkek' ? 'erkek' : 'kadın') + ' adaylara açık.'
        : (tek ? 'Bu kadro' : 'Bu ilan') +
          ' yalnızca ' +
          (c.cinsiyet === 'erkek' ? 'erkek' : 'kadın') +
          ' adaylara açık.',
    });
  if (PR.ehl && c.ehliyet) {
    const s = c.ehliyet === 'var' ? 'Sürücü belgesi' : c.ehliyet + ' sınıfı sürücü belgesi';
    out.push(
      PR.ehl === 'yok'
        ? {
            k: c.ehliyetKismi ? 'bak' : 'no',
            a: 'Ehliyet',
            kn: kn.ehliyet,
            t: s + (c.ehliyetKismi ? ' bazı kadrolar için isteniyor.' : ' isteniyor.'),
          }
        : {
            k: 'ok',
            a: 'Ehliyet',
            t: s + ' isteniyor' + (c.ehliyet !== 'var' ? '; sınıfının uyduğunu kontrol et.' : '.'),
          },
    );
  }
  return out;
};
const ADI = {
  Puan: '',
  Yaş: 'Yaş sınırına takılıyorsun',
  Bölüm: 'Bölümün uymuyor',
  Cinsiyet: 'Cinsiyet şartı uymuyor',
  Ehliyet: 'Sürücü belgesi gerekli',
  Kadrolar: 'Hiçbir kadroya uymuyorsun',
  Öğrenim: 'Öğrenim düzeyin uymuyor',
};
const ozet = (x) => {
  const it = kontrol(x);
  if (!it.length) return null;
  const no = it.find((i) => i.k === 'no');
  if (no) return { k: 'no', t: no.a === 'Puan' ? no.t : ADI[no.a] };
  const kd = it.find((i) => i.a === 'Kadrolar');
  if (kd) {
    const z = (x._kd || []).filter((z) => !z.it.some((i) => i.k === 'no'));
    const n = z.filter((z) => !z.it.some((i) => i.k === 'bak')).length;
    return n ? { k: 'ok', t: n + ' kadroya uyuyorsun' } : { k: 'bak', t: z.length + ' kadroda kontrol et' };
  }
  const bak = it.filter((i) => i.k === 'bak');
  if (bak.length)
    return { k: 'bak', t: 'Kontrol et: ' + bak.map((i) => i.a.toLocaleLowerCase('tr')).join(', ') };
  const ok = it.filter((i) => i.k === 'ok');
  if (ok.length && prOn()) return { k: 'ok', t: 'Bilinen şartlara uyuyorsun' };
  const f = it.find((i) => i.a === 'Puan');
  return f && f.t ? { k: f.k, t: f.t } : null;
};
const okunur = (t) => {
  if (!t || /[|]/.test(t)) return false;
  const w = t.split(/\s+/);
  return w.length >= 4 && w.filter((x) => x.replace(/[^\p{L}]/gu, '').length <= 2).length / w.length < 0.3;
};
const knt = (i) => ((i.k === 'no' || i.k === 'bak') && okunur(i.kn) ? `<q>İlanda: ${esc(i.kn)}</q>` : '');
const uyKutu = (x) => {
  const it = kontrol(x);
  if (!it.length || (!prOn() && !F.pt)) return '';
  return `<div class="uy"><h4>Senin durumun</h4><ul>${it.map((i) => `<li class="${i.k}"><b>${i.a}</b><span>${esc(i.t)}${knt(i)}</span></li>`).join('')}</ul><p class="small">Bu kontrol ilan metninden otomatik yapılır; başvurmadan önce şartları ilan metninden mutlaka oku.</p></div>`;
};
const kadroTablo = (x) => {
  const kd = Array.isArray(x.kadrolar) ? x.kadrolar : [];
  if (kd.length < 2) return '';
  const sn = x._kd && x._kd.length === kd.length && (prOn() || F.pt) ? x._kd : null;
  const sira = kd
    .map((k, i) => ({ k, i, z: sn ? sn[i].it : null }))
    .sort((a, b) =>
      sn ? (a.z.some((i) => i.k === 'no') ? 1 : 0) - (b.z.some((i) => i.k === 'no') ? 1 : 0) : 0,
    );
  const pt = (k) => [k.o, (k.pt || []).join('/'), k.min ? k.min + '+' : ''].filter(Boolean).join(' · ');
  const ks = kd.some((k) => k.kisi);
  const durum = (z) => {
    if (!z) return '';
    const no = z.find((i) => i.k === 'no');
    if (no) return `<td class="no">✗ ${esc(no.a === 'Puan' ? no.t : no.t.split(';')[0])}</td>`;
    const bk = z.find((i) => i.k === 'bak');
    return bk ? `<td class="bak">? ${esc(bk.a)} kontrol et</td>` : `<td class="ok">✓ Uyuyorsun</td>`;
  };
  return `<details class="kd"><summary>${kd.length} kadro${sn ? ' – sana uyanlar üstte' : ''}</summary><table><thead><tr><th>Kadro</th>${ks ? '<th>Kişi</th>' : ''}<th>Öğrenim · puan</th>${sn ? '<th>Durumun</th>' : ''}</tr></thead><tbody>${sira.map(({ k, z }) => `<tr><td>${esc(k.ad)}</td>${ks ? `<td>${k.kisi ? k.kisi + ' kişi' : ''}</td>` : ''}<td>${esc(pt(k))}</td>${sn ? durum(z) : ''}</tr>`).join('')}</tbody></table><p class="small">${sn && !(F.ogr !== 'Tümü' || F.pt || PR.ogr) ? 'Profilinde mezuniyetini seçersen düzeyine uymayan kadrolar elenir. ' : ''}Kadro bilgileri ilan metninden ve tablo resimlerinden otomatik okunur; hata olabilir.</p></details>`;
};
const yeniDeg = (x) =>
  Array.isArray(x.degisim) && x.degisim.some((e) => e.t && (day(now) - P(e.t)) / 864e5 <= 14);
const chg = (x) =>
  Array.isArray(x.degisim) && x.degisim.length
    ? `<div class="chg"><h4>İlan yayımlandıktan sonra gelen değişiklikler</h4><ul>${x.degisim.map((e) => `<li><b>${fd(e.t)}</b> – ${esc(e.ozet || '')}${e.link && /^https?:/.test(e.link) ? ` <a href="${esc(e.link)}" target="_blank" rel="noopener">Duyuru ↗</a>` : ''}</li>`).join('')}</ul></div>`
    : '';
const okI = (x) =>
  x &&
  typeof x.id === 'string' &&
  typeof x.bas === 'string' &&
  typeof x.bit === 'string' &&
  Array.isArray(x.req) &&
  x.kurum &&
  x.unvan;
const meta = () => {
  const g = META.guncelleme ? P(String(META.guncelleme)) : null;
  const gun = g ? Math.floor((day(now) - day(g)) / 864e5) : null;
  $('upd').textContent = g
    ? 'Son güncelleme ' +
      (day(g).getTime() === +day(now)
        ? 'bugün ' + String(META.guncelleme).slice(11)
        : fy(String(META.guncelleme)))
    : '';
  $('upd').title = META.plan || '';
  const s = $('stale');
  const ul = META.durum && META.durum.ulasildi === false;
  if (gun != null && gun >= 3) {
    s.hidden = false;
    s.textContent =
      'Bu liste ' + gun + ' gün önce güncellendi; o tarihten sonra çıkan ilanlar eksik olabilir.';
  } else if (ul) {
    s.hidden = false;
    s.textContent =
      'Son otomatik taramada ilan kaynaklarına ulaşılamadı; liste bir önceki taramadaki haliyle duruyor.';
  } else {
    const kk = (META.durum && META.durum.kaynaklar) || {};
    const se = (META.durum && META.durum.sonErisim) || {};
    const yok = Object.keys(kk).filter(
      (k) => !META.durum?.portallar?.[k] && kk[k] === false && (!se[k] || (day(now) - P(se[k])) / 864e5 >= 3),
    );
    if (yok.length) {
      s.hidden = false;
      s.textContent =
        'Birkaç gündür ' +
        yok.join(' ve ') +
        ' sitesine ulaşılamıyor; o kaynaktaki yeni ilanlar ulaşılınca eklenecek.';
    } else s.hidden = true;
  }
};

function detailBody(x) {
  const s = st(x),
    fv = FAV.includes(x.id);
  return `<div class="body">${flow(x)}<dl>
  <dt>Başvuru tarihleri</dt><dd>${fy(x.bas)} – ${fy(x.bit)}${x.bitEski ? ` <small>(ilk ilanda son gün ${fy(x.bitEski)})</small>` : ''}</dd>
  <dt>Nereden</dt><dd>${esc(x.yer)}</dd>${x.il ? `<dt>İl</dt><dd>${esc(x.il)}</dd>` : ''}
  <dt>Puan şartı</dt><dd>${esc(x.puan)}</dd>
  <dt>Seçim / sınav</dt><dd>${esc(x.sinav)}</dd>${kosulTxt(x) ? `<dt>Kişisel şartlar</dt><dd>${esc(kosulTxt(x))}</dd>` : ''}</dl>
  ${uyKutu(x)}${kadroTablo(x)}
  <div class="two"><div><h4>Aranan şartlar</h4><ul>${x.sartlar.map((t) => `<li>${esc(t)}</li>`).join('')}<li>657 sayılı Kanun'un 48. maddesindeki genel şartlar (Rehber bölümünde).</li></ul></div>
  <div><h4>Nasıl başvurulur?</h4><ol class="steps">${(STEPS[x.pl] || STEPS.diger).map((t) => `<li><span>${esc(t)}</span></li>`).join('')}</ol></div></div>
  ${chg(x)}${x.not ? `<p class="not">${esc(x.not)}</p>` : ''}
  <div class="acts">${x.basvuru && s.k !== 'off' ? `<a class="btn pri" href="${esc(x.basvuru)}" target="_blank" rel="noopener">Başvuru sayfası ↗</a>` : ''}<a class="btn" href="${esc(x.kaynak)}" target="_blank" rel="noopener">İlan metni – ${esc(x.kAd)} ↗</a>${x.kaynak2 ? `<a class="btn" href="${esc(x.kaynak2)}" target="_blank" rel="noopener">${esc(x.k2Ad || 'Resmî metin')} ↗</a>` : ''}<button class="btn" type="button" data-fav="${esc(x.id)}" aria-pressed="${fv}">${fv ? 'Kaydı kaldır' : 'Kaydet'}</button></div>
</div>`;
}
function renderPortals() {
  const info = META.durum?.portallar || {};
  const iskur = info['İŞKUR'];
  const cities = Object.entries(iskur?.iller || {}).sort(([a], [b]) => a.localeCompare(b, 'tr'));
  for (const [name, id] of [['ÖSYM', 'osymInfo'], ['Kariyer Kapısı', 'kkInfo'], ['İŞKUR', 'iskurInfo']]) {
    const item = info[name];
    const date = item?.basari?.slice(0, 16).replace('T', ' ');
    const label = name === 'İŞKUR' ? cities.length + ' ilde ilan' :
      name === 'ÖSYM' ? item?.adet + ' tercih duyurusu' : item?.adet + ' KPSS ilanı';
    $(id).textContent = item?.ok ? label + ' · ' + date :
      (date ? 'Son kayıt gösteriliyor · ' + date : 'Otomatik veri alınamadı. Resmî sayfayı açabilirsin.');
  }
  const base = 'https://www.iskur.gov.tr/ilanlar/kamu-memur-alim-ilanlari/';
  $('cities').innerHTML = cities.map(([city, row]) => {
    const params = new URLSearchParams({idId: row.kod, il: city});
    return `<a href="${base}?${esc(params)}" target="_blank" rel="noopener">${esc(city)} <b>${esc(row.adet)}</b></a>`;
  }).join('');
}

function ingest(j) {
  META = j || {};
  renderPortals();
  D = (Array.isArray(j.ilanlar) ? j.ilanlar : [])
    .filter(okI)
    .map((x) => ({
      sartlar: [],
      not: '',
      sv: 'İlan metninde',
      pl: 'diger',
      tur: 'Diğer',
      puan: '',
      yer: '',
      sinav: '',
      kAd: 'kaynak',
      ...x,
      sartlar: Array.isArray(x.sartlar) ? x.sartlar : [],
    }));
  PTS = [
    'P94',
    'P93',
    'P3',
    'AGS',
    ...[...new Set(D.flatMap((x) => x.req.flatMap((r) => r.pt || [])))]
      .filter((p) => /^P\d+$/.test(p) && !['P3', 'P93', 'P94'].includes(p))
      .sort((a, b) => +a.slice(1) - +b.slice(1)),
  ];
  TURS = ['Tümü', ...new Set(D.map((x) => x.tur))];
  ILS = [
    'Tümü',
    ...[...new Set(D.map((x) => x.il).filter((i) => i && i !== 'Çeşitli iller'))].sort((a, b) =>
      a.localeCompare(b, 'tr'),
    ),
  ];
  BOL = Array.isArray(META.bolumler) ? META.bolumler.filter((b) => b && b.ad) : [];
  $('tur').innerHTML = TURS.map((t) => `<option>${esc(t)}</option>`).join('');
  $('il').innerHTML = ILS.map(
    (t) => `<option value="${esc(t)}">${t === 'Tümü' ? 'Tüm iller' : esc(t)}</option>`,
  ).join('');
  $('pt').innerHTML =
    '<option value="">Seç</option>' + PTS.map((p) => `<option>${esc(p)}</option>`).join('');
  if (!TURS.includes(F.tur)) F.tur = 'Tümü';
  if (!ILS.includes(F.il)) F.il = 'Tümü';
  if (F.pt && !PTS.includes(F.pt)) F.pt = '';
}

const icons = {
  grid: 'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
  calendar: 'M5 5h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V7q0-2 2-2M7 3v4m10-4v4M3 10h18m-13 5h1m3 0h1',
  bookmark: 'M5 21V5q0-2 2-2h10q2 0 2 2v16l-7-4z',
  book: 'M12 6Q8 3 2 5v14q6-2 10 1 4-3 10-1V5Q16 3 12 6v14',
  moon: 'M21 14A9.2 9.2 0 0 1 10 3 9.2 9.2 0 1 0 21 14z',
  sun: 'M7 12a5 5 0 1 0 10 0 5 5 0 1 0-10 0M12 1v2m0 18v2M1 12h2m18 0h2M4 4l1.5 1.5m13 13L20 20M4 20l1.5-1.5m13-13L20 4',
  user: 'M8 7a4 4 0 1 0 8 0 4 4 0 1 0-8 0M4 21v-2q0-5 8-5t8 5v2',
  users: 'M5 8a3.5 3.5 0 1 0 7 0 3.5 3.5 0 1 0-7 0M2 20v-1q0-5 6.5-5t6.5 5v1M16 5q5 3 0 6m2 4q4 1 4 5',
  down: 'm6 9 6 6 6-6',
  left: 'm15 6-6 6 6 6',
  right: 'm9 6 6 6-6 6',
  x: 'M6 6l12 12M18 6 6 18',
  pin: 'M20 10q0 5-8 12Q4 15 4 10a8 8 0 1 1 16 0M9 10a3 3 0 1 0 6 0 3 3 0 0 0-6 0',
  refresh: 'M20 10a8 8 0 0 0-14-3L3 10m0-6v6h6m-5 4a8 8 0 0 0 14 3l3-3m0 6v-6h-6',
  case: 'M4 7h16q2 0 2 2v9q0 2-2 2H4q-2 0-2-2V9q0-2 2-2M8 7V4h8v3M2 12q10 4 20 0m-10 1v3',
  clock: 'M2.5 12a9.5 9.5 0 1 0 19 0 9.5 9.5 0 1 0-19 0M12 6v6l4 2',
  filter: 'M3 7h3m4 0h11M3 17h11m4 0h3M6 7a2 2 0 1 0 4 0 2 2 0 1 0-4 0m8 10a2 2 0 1 0 4 0 2 2 0 1 0-4 0',
  search: 'M3 10.5a7.5 7.5 0 1 0 15 0 7.5 7.5 0 1 0-15 0M16 16l5 5',
  sort: 'M7 20V4L3 8m4-4 4 4m6-4v16l-4-4m4 4 4-4',
  university: 'm1 9 11-5 11 5-11 5zM5 11v6q7 5 14 0v-6m3-1v6',
  government: 'M2 9h20L12 3zM5 12v6m5-6v6m4-6v6m5-6v6M2 21h20',
  office: 'M3 21h18M5 21V4h10v17m0-12h5v12M8 8h.5m3 0h.5m-4 4h.5m3 0h.5M9 21v-5h3v5',
  link: 'M9 15l6-6m-4-2 3-3a4.95 4.95 0 0 1 7 7l-3 3m-5 3-3 3a4.95 4.95 0 0 1-7-7l3-3',
};
const icon = (name) =>
  `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="${icons[name]}"/></svg>`;
const all = (selector) => [...document.querySelectorAll(selector)];
all('[data-icon]').forEach((el) => (el.outerHTML = icon(el.dataset.icon)));
function theme() {
  const dark = document.documentElement.dataset.theme === 'dark';
  $('theme').innerHTML = icon(dark ? 'sun' : 'moon');
  $('theme').ariaLabel = dark ? 'Açık tema' : 'Koyu tema';
}
theme();
$('theme').onclick = () => {
  const t = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  document.documentElement.dataset.theme = t;
  try {
    localStorage.setItem('kpss-theme', t);
  } catch {}
  theme();
};
let toastTimer;
function notify(text) {
  clearTimeout(toastTimer);
  $('toast').textContent = text;
  toastTimer = setTimeout(() => ($('toast').textContent = ''), 2200);
}
const fold = (v) => norm(v).replaceAll('ı', 'i').normalize('NFD').replace(/\p{M}/gu, '');
function indexJobs() {
  for (const x of D) {
    x.search = fold(
      [
        x.kurum,
        x.unvan,
        x.il,
        x.tur,
        x.sv,
        x.puan,
        ...x.sartlar,
        ...x.req.flatMap((r) => [r.o, ...r.pt]),
        ...(x.kadrolar || []).map((k) => k.ad),
      ].join(' '),
    );
    x.start = +P(x.bas);
    x.end = +P(x.bit, true);
    x.edu = OG.filter((o) => x.req.some((r) => r.o === o));
    for (const key of ['kaynak', 'basvuru', 'kaynak2']) if (!/^https?:\/\//i.test(x[key])) x[key] = '';
    x.symbol = fold(x.kurum).includes('universite')
      ? 'university'
      : /ÖSYM|Eğitim/.test(x.kurum)
        ? 'book'
        : /Belediye/.test(x.kurum)
          ? 'office'
          : /Bakanlığı/.test(x.kurum)
            ? 'government'
            : 'case';
  }
}
function heading(x) {
  return `<div class="inst ${x.symbol}">${icon(x.symbol)}</div>
 <div class="title"><h3>${esc(x.kurum)}</h3><p>${esc(x.unvan)}</p></div>`;
}
function facts(x) {
  const fields = [
    ['pin', x.il || 'İl belirtilmemiş'],
    ['users', x.kisi ? nf(x.kisi) + ' kişi' : 'Kılavuzda'],
    ['university', x.edu.join(', ')],
  ];
  return `<div class="facts">${fields
    .filter(([, v]) => v)
    .map(([i, v]) => `<span>${icon(i)}${esc(v)}</span>`)
    .join('')}${minTxt(x) ? `<b>${esc(minTxt(x))}</b>` : ''}</div>`;
}
function card(x) {
  const s = x.status,
    saved = FAV.includes(x.id),
    f = prOn() || F.pt ? ozet(x) : null;
  return `<article class="job panel">
 <div class="jobhead">${heading(x)}
 <button data-fav="${esc(x.id)}" aria-label="${saved ? 'Kaydı kaldır' : 'Kaydet'} · ${esc(x.kurum)}" aria-pressed="${saved}">${icon('bookmark')}</button></div>
 <a href="#ilan-${encodeURIComponent(x.id)}" class="hit" aria-label="${esc(x.kurum + ' · ' + x.unvan)}"></a>
 ${facts(x)}
 <div class="deadline"><span>${icon('calendar')}Son başvuru <strong>${fy(x.bit)}</strong></span><b class="${s.k} ${s.c}">${icon('clock')}${esc(s.t)}</b></div>
 ${x.iptal || yeniDeg(x) || f?.t ? `<div class="notes">${x.iptal ? '<b class="no">İptal duyurusu var</b>' : yeniDeg(x) ? '<b>İlan güncellendi</b>' : ''}${f?.t ? `<b class="${f.k}">${esc(f.t)}</b>` : ''}</div>` : ''}
 </article>`;
}
const batch = 10;
let limit = batch,
  view = '',
  matches = [],
  lastLoaded = 0,
  busy = false;
const byDeadline = (a, b) => (a.status.k === 'off') - (b.status.k === 'off') || a.end - b.end;
const sorters = {
  bit: byDeadline,
  bas: (a, b) => a.start - b.start,
  kisi: (a, b) => (b.kisi || 0) - (a.kisi || 0),
  yeni: (a, b) => b.start - a.start,
};
const sync = () => {
  $('puan').setCustomValidity('');
  for (const k of ['q', 'tur', 'il', 'sort', 'pt', 'puan']) $(k).value = F[k];
  $('uygun').checked = F.uygun;
  $('degisen').checked = F.hiz.includes('degisen');
  $('closed').checked = F.dur === 'hepsi';
};
function renderList() {
  const terms = fold(F.q).split(/\s+/);
  const base = D.filter(
    (x) =>
      (F.dur === 'hepsi' || x.status.k !== 'off') &&
      (F.tur === 'Tümü' || F.tur === x.tur) &&
      (F.il === 'Tümü' || F.il === x.il || x.il === 'Çeşitli iller') &&
      terms.every((t) => x.search.includes(t)) &&
      (!F.hiz.includes('degisen') || hz(x, 'degisen')) &&
      (!F.uygun || compatible(x)),
  );
  const active = F.hiz.filter((h) => h !== 'degisen');
  const filtered = base.filter((x) => active.every((h) => hz(x, h)));
  const forLevel = (arr, o) => (o === 'Tümü' ? arr : arr.filter((x) => x.edu.includes(o)));
  matches = forLevel(filtered, F.ogr).sort(sorters[F.sort] || byDeadline);
  $('total').textContent = forLevel(base, F.ogr).length;
  $('levels').innerHTML = ['Tümü', ...OG]
    .map(
      (o) =>
        `<label><input type="radio" name="ogr" value="${o}" ${o === F.ogr ? 'checked' : ''}>${o}<span>${forLevel(filtered, o).length}</span></label>`,
    )
    .join('');
  for (const el of all('[data-chip]'))
    el.setAttribute('aria-pressed', el.dataset.chip ? active.includes(el.dataset.chip) : !active.length);
  const filters = [
    F.ogr,
    F.il,
    F.tur,
    F.pt && [F.pt, F.puan].join(' '),
    F.uygun && 'Profilime uygun',
    F.hiz.includes('degisen') && 'Güncellenen',
    F.dur === 'hepsi' && 'Kapananlar dahil',
  ].filter((v) => v && v !== 'Tümü');
  $('fnum').hidden = !filters.length;
  $('fnum').textContent = filters.length;
  $('criteria').innerHTML =
    filters.length || F.q || active.length
      ? `<b>${matches.length} ilan</b> ${esc(filters.join(' · '))} <button data-reset>Tümünü temizle</button>`
      : '';
  $('scoreNote').hidden = !(F.puan && !F.pt);
  $('scoreNote').textContent = 'Puan karşılaştırması için puan türünü seç.';
  $('results').textContent = matches.length + ' ilan bulundu';
  $('apply').textContent = matches.length + ' ilanı göster';
  $('list').innerHTML =
    matches.slice(0, limit).map(card).join('') ||
    '<div class="empty panel">Bu aramada ilan bulunamadı.<br><button data-reset>Filtreleri temizle</button></div>';
  updateMore();
}
function updateMore() {
  $('more').hidden = matches.length <= limit;
  $('more').textContent =
    'Daha fazla göster (' + Math.min(limit, matches.length) + ' / ' + matches.length + ')';
}
function compatible(x) {
  const it = kontrol(x);
  return (it.length || (!F.pt && PR.ogr && x.edu.includes(PR.ogr))) && !it.some((i) => i.k === 'no');
}
function update(reset = true) {
  if (!prOn() && !F.pt) F.uygun = false;
  if (reset) limit = batch;
  sync();
  save();
  render();
}
$('more').onclick = () => {
  const n = limit;
  limit += batch;
  $('list').insertAdjacentHTML('beforeend', matches.slice(n, limit).map(card).join(''));
  updateMore();
};
let searchFrame;
$('q').oninput = (e) => {
  F.q = e.target.value;
  cancelAnimationFrame(searchFrame);
  searchFrame = requestAnimationFrame(() => {
    limit = batch;
    save();
    renderList();
  });
};
$('levels').onchange = (e) => {
  F.ogr = e.target.value;
  if (F.pt && F.ogr !== 'Tümü' && F.ogr !== lvl()) F.pt = '';
  update();
  $('levels').querySelector(':checked').focus({ preventScroll: true });
};
for (const k of ['il', 'tur', 'sort', 'pt', 'puan'])
  $(k).onchange = (e) => {
    if (
      k === 'puan' &&
      e.target.value &&
      (!/^\d{1,3}([.,]\d+)?$/.test(e.target.value) || Number(e.target.value.replace(',', '.')) > 100)
    ) {
      e.target.setCustomValidity('0 ile 100 arasında bir puan gir.');
      e.target.reportValidity();
      return;
    }
    F[k] = e.target.value;
    if (k === 'pt' && F.pt) F.ogr = lvl();
    update();
  };
$('puan').oninput = (e) => e.target.setCustomValidity('');
$('closed').onchange = (e) => {
  F.dur = e.target.checked ? 'hepsi' : 'aktif';
  update();
};
$('degisen').onchange = (e) => {
  F.hiz = F.hiz.filter((h) => h !== 'degisen');
  if (e.target.checked) F.hiz.push('degisen');
  update();
};
$('uygun').onchange = (e) => {
  if (e.target.checked && !prOn() && !F.pt) {
    e.target.checked = false;
    openProfile(true);
    return;
  }
  F.uygun = e.target.checked;
  update();
};
const phone = matchMedia('(max-width: 840px)');
$('filterOpen').onclick = () => {
  $('drawer').append($('filters'));
  $('drawer').showModal();
};
$('drawer').onclose = () => $('aside').append($('filters'));
$('apply').onclick = () => $('drawer').close();
phone.onchange = () => {
  if (!phone.matches) $('drawer').close();
};
let matchOnSave = false;
function openProfile(match = false) {
  matchOnSave = match;
  for (const k of ['Ogr', 'Dog', 'Cin', 'Bol', 'Ehl'])
    $('p' + k).value = PR[{ Dog: 'dogum', Cin: 'cins', Bol: 'bolum' }[k] || k.toLowerCase()] || '';
  $('bolList').innerHTML = BOL.map((b) => `<option value="${esc(b.ad)}"></option>`).join('');
  $('settings').showModal();
}
$('profile').onclick = () => openProfile();
$('profileForm').onsubmit = (e) => {
  e.preventDefault();
  PR = {
    dogum: $('pDog').value,
    cins: $('pCin').value,
    bolum: bolBul($('pBol').value),
    ehl: $('pEhl').value,
    ogr: $('pOgr').value,
  };
  prSave();
  if (matchOnSave) F.uygun = true;
  $('settings').close();
  update();
  notify('Profil kaydedildi');
};
$('erase').onclick = () => {
  PR = {};
  prSave();
  F.uygun = false;
  $('settings').close();
  update();
  notify('Profil bilgileri silindi');
};

let selected = day(now);
const dateLabel = (d) => d.toLocaleDateString('tr-TR', { day: 'numeric', month: 'long' });
function calendar() {
  const y = selected.getFullYear(),
    m = selected.getMonth();
  const dates = new Map();
  D.forEach((x) => {
    const k = +day(new Date(x.end));
    if (!dates.has(k)) dates.set(k, []);
    dates.get(k).push(x);
  });
  $('month').textContent = selected.toLocaleDateString('tr-TR', { month: 'long', year: 'numeric' });
  let html = ['Pzt', 'Sal', 'Çar', 'Per', 'Cum', 'Cmt', 'Paz']
    .map((d) => '<span>' + d + '</span>')
    .join('');
  html += '<i></i>'.repeat((new Date(y, m, 1).getDay() + 6) % 7);
  for (let i = 1; i <= new Date(y, m + 1, 0).getDate(); i++) {
    const d = new Date(y, m, i),
      n = dates.get(+d)?.length || 0;
    html += `<button data-day="${i}" aria-pressed="${+selected === +d}" class="${+day(now) === +d ? 'today' : ''}" aria-label="${dateLabel(d)}, ${n} ilan">${i}${n ? `<small>${n}</small>` : ''}</button>`;
  }
  $('days').innerHTML = html;
  const central = D.filter((x) => x.tur === 'Merkezi yerleştirme' && x.status.k !== 'off').sort(
    byDeadline,
  )[0];
  $('central').innerHTML = central
    ? `<a href="#ilan-${encodeURIComponent(central.id)}">${esc(central.unvan)} · ${fd(central.bas)} – ${fd(central.bit)} ↗</a>`
    : '';
  const due = dates.get(+selected) || [];
  $('dateTitle').textContent = dateLabel(selected) + ' · ' + due.length + ' son başvuru';
  $('daily').innerHTML =
    due.sort(byDeadline).map(card).join('') ||
    '<div class="panel empty">Bu tarihte sona eren ilan yok.</div>';
}
$('today').onclick = () => {
  selected = day(now);
  calendar();
};
function render() {
  $('badge').hidden = !FAV.length;
  $('badge').textContent = FAV.length;
  if (view === 'ilanlar') renderList();
  if (view === 'takvim') calendar();
  if (view === 'kayitli') {
    const jobs = D.filter((x) => FAV.includes(x.id)).sort(byDeadline);
    const missing = FAV.filter((id) => !D.some((x) => x.id === id));
    $('savedList').innerHTML =
      jobs.map(card).join('') +
        missing
          .map(
            (id) =>
              `<div class="panel empty">${esc(id)} artık listede yok. <button data-fav="${esc(id)}">Kaydı kaldır</button></div>`,
          )
          .join('') ||
      '<div class="panel empty">Henüz kaydettiğin ilan yok. İlanın sağ üstündeki simgeye dokunarak buraya ekleyebilirsin.<br><a href="#ilanlar">İlanlara dön</a></div>';
  }
}
function route() {
  if (!D.length) return;
  let hash = location.hash.slice(1);
  const id = hash.startsWith('ilan-') ? hash.slice(5) : '';
  const target = id && view ? view : ['takvim', 'kayitli', 'rehber'].includes(hash) ? hash : 'ilanlar';
  if (target !== view) {
    view = target;
    for (const [k, v] of Object.entries({
      layout: 'ilanlar',
      hero: 'ilanlar',
      calendar: 'takvim',
      saved: 'kayitli',
      guide: 'rehber',
    }))
      $(k).hidden = v !== view;
    for (const a of all('nav a')) a.setAttribute('aria-current', a.hash === '#' + view ? 'page' : 'false');
    if (view === 'takvim') {
      const first = D.filter((x) => x.status.k !== 'off').sort(byDeadline)[0];
      selected = first ? day(new Date(first.end)) : day(now);
    }
    render();
    window.scrollTo(0, 0);
  }
  if (!id) {
    $('detail').close();
    return;
  }
  const x = D.find((x) => encodeURIComponent(x.id) === id);
  if (!x) {
    notify('Bu ilan artık listede yok.');
    return;
  }
  $('details').innerHTML =
    `<div class="jobhead" id="jobTitle">${heading(x)}</div>${facts(x)}${x.iptal ? '<p class="not">İptal duyurusunu kontrol et.</p>' : ''}${detailBody(x)}`;
  $('detail').showModal();
  $('detail').scrollTop = 0;
}
$('detail').onclose = () => {
  if (location.hash.startsWith('#ilan-')) history.replaceState(null, '', '#' + view);
};
$('copy').onclick = async () => {
  try {
    await navigator.clipboard.writeText(location.href);
    $('copy').textContent = 'Kopyalandı';
    setTimeout(() => ($('copy').innerHTML = icon('link') + 'Bağlantıyı kopyala'), 1800);
  } catch {
    prompt('İlan bağlantısı', location.href);
  }
};
window.onhashchange = route;
document.addEventListener('keydown', (e) => {
  if (
    e.key === '/' &&
    view === 'ilanlar' &&
    !document.querySelector('dialog[open]') &&
    !['INPUT', 'SELECT', 'TEXTAREA'].includes(document.activeElement.tagName)
  ) {
    e.preventDefault();
    $('q').focus();
  }
});
document.addEventListener('click', (e) => {
  const b = e.target.closest('button');
  if (e.target.tagName === 'DIALOG') {
    const { left, right, top, bottom } = e.target.getBoundingClientRect();
    if (e.clientX < left || e.clientX > right || e.clientY < top || e.clientY > bottom) e.target.close();
  }
  if (!b) return;
  const d = b.dataset;
  if ('close' in d) b.closest('dialog').close();
  if ('reset' in d) {
    F = { ...DEF, hiz: [] };
    update();
  }
  if ('stat' in d) {
    F = { ...DEF, hiz: d.stat ? [d.stat] : [] };
    update();
    $('layout').scrollIntoView({ block: 'start' });
  }
  if ('chip' in d) {
    const keep = F.hiz.filter(
      (h) => h === 'degisen' || (d.chip && (h === 'sinavsiz') !== (d.chip === 'sinavsiz')),
    );
    if (d.chip && !F.hiz.includes(d.chip)) keep.push(d.chip);
    F.hiz = keep;
    update();
  }
  if ('fav' in d) {
    const remove = FAV.includes(d.fav);
    FAV = remove ? FAV.filter((id) => id !== d.fav) : [...FAV, d.fav];
    if (b.closest('dialog')) {
      b.textContent = remove ? 'Kaydet' : 'Kaydı kaldır';
      b.setAttribute('aria-pressed', !remove);
    } else notify(remove ? 'Kayıt kaldırıldı' : 'İlan kaydedildi');
    save();
    render();
  }
  if (d.day) {
    selected.setDate(+d.day);
    calendar();
  }
  if (d.month) {
    selected.setMonth(selected.getMonth() + Number(d.month), 1);
    calendar();
  }
});
function tick() {
  now = turkiye();
  let changed = false;
  for (const x of D) {
    const s = st(x);
    if (x.status?.t !== s.t) changed = true;
    x.status = s;
  }
  meta();
  const active = D.filter((x) => x.status.k !== 'off');
  $('openCount').textContent = active.filter((x) => x.status.k === 'open').length;
  $('slots').textContent = nf(active.reduce((s, x) => s + (x.kisi || 0), 0));
  $('urgent').textContent = active.filter((x) => x.status.g <= 7).length;
  if (changed) render();
}
async function load(manual = false) {
  if (busy) return;
  busy = true;
  $('refresh').disabled = true;
  const ac = new AbortController(),
    timer = setTimeout(() => ac.abort(), 15000);
  try {
    const r = await fetch('data.json', { cache: 'no-store', signal: ac.signal });
    if (!r.ok) throw Error(r.status);
    const j = await r.json();
    if (!Array.isArray(j.ilanlar) || !j.ilanlar.some(okI)) throw Error('Veri eksik');
    $('error').hidden = true;
    ingest(j);
    indexJobs();
    if (!F.pt && !prOn()) F.uygun = false;
    if (F.hiz.includes('fav')) {
      F.hiz = F.hiz.filter((h) => h !== 'fav');
      save();
      if (!location.hash) history.replaceState(null, '', '#kayitli');
    }
    sync();
    tick();
    if (!view) route();
    if (!navigator.onLine || r.headers.get('X-Offline')) {
      $('error').textContent = 'Çevrimdışı kayıt gösteriliyor. Son güncelleme ' + fy(j.guncelleme);
      $('error').hidden = false;
    } else if (manual) notify('İlan listesi yenilendi');
    lastLoaded = Date.now();
  } catch (err) {
    console.error(err);
    $('error').innerHTML =
      (D.length ? 'Liste yenilenemedi. Son veriler gösteriliyor.' : 'İlanlar yüklenemedi.') +
      ' <button id="retry">Tekrar dene</button>';
    $('error').hidden = false;
    if (!D.length) {
      $('list').textContent = '';
      $('upd').textContent = 'Bağlantı kurulamadı';
    }
    $('retry').onclick = () => load(true);
  } finally {
    clearTimeout(timer);
    busy = false;
    $('refresh').disabled = false;
  }
}
$('refresh').onclick = () => load(true);
function resume() {
  if (document.hidden) return;
  if (D.length) tick();
  if (Date.now() - lastLoaded > 20 * 60000) load();
}
document.addEventListener('visibilitychange', resume);
window.addEventListener('online', () => load());
setInterval(resume, 60000);
load();
if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(console.warn);
