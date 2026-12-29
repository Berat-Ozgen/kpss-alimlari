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
  if (x.iptal) return { k: 'off', p: 100, t: 'İptal duyurusu', c: 'off' };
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
    p: Math.min(100, Math.round(((now - a) / Math.max(1, b - a)) * 100)),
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
  source: '',
  il: 'Tümü',
  dur: 'aktif',
  sort: 'bit',
  ogr: 'Tümü',
  pt: '',
  puan: '',
  uygun: false,
  group: '',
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
    localStorage.setItem('kpss-stages', JSON.stringify([...stages]));
    localStorage.setItem('kpss-saved-names', JSON.stringify([...savedNames]));
  } catch (e) {}
};

const lvl = () => ProfileMatch.level(F.pt);

const hz = (x, h) => {
  const s = x.status;
  if (h === 'bugun') return s.k === 'open' && s.g === 0;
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
  if (!ms.length) return x.tur.startsWith('Öğretmen') ? '' : 'Puanı kontrol et';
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
const norm = (v) =>
  String(v || '')
    .trim()
    .toLocaleLowerCase('tr');
const bolBul = (v) =>
  BOL.find((b) => ProfileMatch.normalize(b.ad) === ProfileMatch.normalize(v))?.ad || v.trim();
if (!Array.isArray(PR.scores)) PR.scores = [];
if (!Array.isArray(PR.cities)) PR.cities = [];
const prOn = () =>
  !!(
    PR.ogr ||
    PR.dogum ||
    PR.cins ||
    PR.bolum ||
    PR.ehl ||
    PR.words ||
    PR.cities?.length ||
    PR.scores?.length
  );
let match, matchInputs;
function refreshMatches() {
  const inputs = [PR, BOL, F.pt, F.puan];
  if (!matchInputs || inputs.some((v, i) => v !== matchInputs[i])) {
    matchInputs = inputs;
    const active = F.pt ? { ...PR, ogr: lvl(), scores: [{ pt: F.pt, value: F.puan }] } : PR;
    match = prOn() || F.pt ? ProfileMatch.create(active, BOL) : null;
  }
  if (!match) {
    F.group = '';
    F.uygun = false;
    if (F.sort === 'smart') F.sort = 'bit';
  }
  $('sort').querySelector('[value="smart"]').disabled = !match;
}
const GRADES = { ok: 'Eşleşen', bak: 'Kontrol et', no: 'Uyumsuz' };
const reason = (m) => m.it.find((i) => i.k === m.k && (m.k !== 'ok' || i.a === 'Puan')) || m.it[0];
function ozet(x) {
  const m = match(x);
  const n = m.count;
  return {
    k: m.k,
    t:
      m.k === 'ok'
        ? m.role
          ? n + ' kadro eşleşti'
          : 'Bilinen şartlar eşleşti'
        : m.k === 'no'
          ? 'Uyumsuz · ' + reason(m).a
          : 'Kontrol et · ' + reason(m).a,
    note: [m.role?.ad, ...m.prefs, m.it.find((i) => i.a === 'Puan' && i.k !== 'bak')?.t]
      .filter(Boolean)
      .join(' · '),
  };
}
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
  if (c.bolumAcik) t.push(c.bolumKismi ? 'Bölüm şartı kadroya göre değişebilir' : 'Bölüm şartı yok');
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
const okunur = (t) => {
  if (!t || /[|]/.test(t)) return false;
  const w = t.split(/\s+/);
  return w.length >= 4 && w.filter((x) => x.replace(/[^\p{L}]/gu, '').length <= 2).length / w.length < 0.3;
};
const knt = (i) => ((i.k === 'no' || i.k === 'bak') && okunur(i.kn) ? `<q>İlanda: ${esc(i.kn)}</q>` : '');
const explain = (row) =>
  `<ul>${row.it.map((i) => `<li class="${i.k}"><b>${i.a}</b><span>${esc(i.t)}${knt(i)}</span></li>`).join('')}</ul>`;
const uyKutu = (x) => {
  if (!match) return '';
  const m = match(x);
  const title = m.role ? 'En yakın kadro · ' + esc(m.role.ad) : 'Profil eşleşmesi';
  return `<section class="uy"><h4>${title}</h4>
 ${F.pt ? '<p class="small">Filtredeki puan türü ve puan kullanıldı.</p>' : ''}
 ${explain(m)}
 ${m.prefs.length ? `<p>Tercihlerinle örtüşüyor · ${esc(m.prefs.join(' · '))}</p>` : ''}
 <p class="small">Otomatik ön değerlendirme yalnızca okunabilen şartları kapsar. Başvurmadan önce resmî metni kontrol et.</p>
 <button type="button" data-edit>Profilimi düzenle</button></section>`;
};
const kadroTablo = (x) => {
  if (!x.kadrolar?.length) return '';
  const compare = match && !x.iptal;
  const rows = compare ? match(x).rows : x.kadrolar.map((role) => ({ role }));
  const pt = (k) =>
    [k.o, (k.pt || []).filter((t) => t !== '*').join('/'), k.min != null ? k.min + '+' : '']
      .filter(Boolean)
      .join(' · ');
  return `<details class="kd"><summary>${rows.length} kadro${compare ? ' · Eşleşme ayrıntıları' : ''}</summary>
 ${rows
   .map(
     (
       row,
     ) => `<details class="position"><summary><strong>${esc(row.role.ad)}${row.role.kisi ? ' · ' + esc(row.role.kisi) + ' kişi' : ''}</strong>
 <span>${esc(pt(row.role))}</span>${compare ? `<b class="${row.k}">${GRADES[row.k]} · ${reason(row).a}</b>` : ''}</summary>
 ${compare ? `<div class="uy">${explain(row)}</div>` : ''}
 <p>${esc(kosulTxt(row.role) || 'Ayrıntılar için resmî metne bak.')}</p></details>`,
   )
   .join('')}
 <p class="small">Kadro tablosu otomatik okundu. Eksik veya hatalı bilgi olabilir.</p></details>`;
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
  $('hero').classList.toggle('outdated', !navigator.onLine || !$('error').hidden || gun >= 1 || META.durum?.ulasildi === false);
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
      (k) =>
        !META.durum?.portallar?.[k] && kk[k] === false && (!se[k] || (day(now) - P(se[k])) / 864e5 >= 3),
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

const stageNames = ['İnceliyorum', 'Başvurdum', 'Sonuç bekliyorum', 'Olumlu', 'Olumsuz'];
let stages = new Map(), savedNames = new Map();
try {
  const names = JSON.parse(localStorage.getItem('kpss-saved-names') || '[]');
  savedNames = new Map(names.filter(([id, name]) => FAV.includes(id) && typeof name === 'string'));
} catch {}
try {
  const items = JSON.parse(localStorage.getItem('kpss-stages') || '[]');
  stages = new Map(items.filter(([id, value]) => FAV.includes(id) && stageNames.includes(value)));
} catch {}
const stageOptions = (value) => stageNames.map((name) =>
  `<option${value === name ? ' selected' : ''}>${name}</option>`).join('');
$('stageFilter').innerHTML = '<option value="">Tümü</option>' + stageOptions();
$('stageFilter').onchange = () => render();
function remember(id) {
  const item = D.find((x) => x.id === id);
  if (item) savedNames.set(id, item.kurum + ' · ' + item.unvan);
}
$('savedList').onchange = $('details').onchange = (e) => {
  const id = e.target.dataset.stage;
  if (!id || !stageNames.includes(e.target.value)) return;
  stages.set(id, e.target.value);
  if (!FAV.includes(id)) FAV.push(id);
  remember(id);
  if ($('savedList').contains(e.target)) {
    save();
    render();
    return;
  }
  const btn = $('details').querySelector('[data-fav]');
  btn.textContent = 'Kaydı kaldır';
  btn.setAttribute('aria-pressed', 'true');
  $('stageFilter').value = '';
  save();
  render();
};
function detailBody(x) {
  const s = st(x),
    fv = FAV.includes(x.id);
  return `<div class="body">
  <div class="trackTools"><label>Başvuru durumum
    <select data-stage="${esc(x.id)}"><option value="" disabled ${fv ? '' : 'selected'}>Durum seç</option>${stageOptions(fv ? stages.get(x.id) || stageNames[0] : '')}</select>
  </label><small>Seçimin Kaydedilenler’e eklenir.</small></div>
  ${x.iptal ? '' : uyKutu(x)}${kadroTablo(x)}${x.iptal ? '' : flow(x)}<dl>
  <dt>Başvuru tarihleri</dt><dd>${fy(x.bas)} – ${fy(x.bit)}${x.bitEski ? ` <small>(ilk ilanda son gün ${fy(x.bitEski)})</small>` : ''}</dd>
  <dt>Nereden</dt><dd>${esc(x.yer)}</dd>${x.il ? `<dt>İl</dt><dd>${esc(x.il)}</dd>` : ''}
  <dt>Puan şartı</dt><dd>${esc(x.puan)}${x.tur === 'Merkezi yerleştirme' ? ' <a href="#puanlar">Geçmiş taban puanları incele →</a>' : ''}</dd>
  <dt>Seçim / sınav</dt><dd>${esc(x.sinav)}</dd>${kosulTxt(x) ? `<dt>Kişisel şartlar</dt><dd>${esc(kosulTxt(x))}</dd>` : ''}</dl>

  <div class="two"><div><h4>Aranan şartlar</h4><ul>${x.sartlar.map((t) => `<li>${esc(t)}</li>`).join('')}<li>657 sayılı Kanun'un 48. maddesindeki genel şartlar (Rehber bölümünde).</li></ul></div>
  <div><h4>Nasıl başvurulur?</h4><ol class="steps">${(STEPS[x.pl] || STEPS.diger).map((t) => `<li><span>${esc(t)}</span></li>`).join('')}</ol></div></div>
  ${chg(x)}${x.not ? `<p class="not">${esc(x.not)}</p>` : ''}
  <div class="acts">${x.basvuru && s.k !== 'off' ? `<a class="btn pri" href="${esc(x.basvuru)}" target="_blank" rel="noopener">Başvuru sayfası ↗</a>` : ''}<a class="btn" href="${esc(x.kaynak)}" target="_blank" rel="noopener">İlan metni – ${esc(x.kAd)} ↗</a>${x.kaynak2 ? `<a class="btn" href="${esc(x.kaynak2)}" target="_blank" rel="noopener">${esc(x.k2Ad || 'Resmî metin')} ↗</a>` : ''}<button class="btn" type="button" data-fav="${esc(x.id)}" aria-pressed="${fv}">${fv ? 'Kaydı kaldır' : 'Kaydet'}</button></div>
</div>`;
}
const coreSources = {
  'ilan.gov.tr': 'https://www.ilan.gov.tr/ilan/tum-ilanlar/personel-alimi?ats=5',
  'Resmî Gazete': 'https://www.resmigazete.gov.tr/',
  'memurlar.net': 'https://www.memurlar.net/son-dakika-ilanlar',
  'ÖSYM': 'https://www.osym.gov.tr/Duyurular/Index',
  'Kariyer Kapısı': 'https://kariyerkapisi.gov.tr/isealim',
  'İŞKUR': 'https://www.iskur.gov.tr/ilanlar/kamu-memur-alim-ilanlari/',
};
let bulletins = [];
function drawNews() {
  const q = fold($('newsQuery').value).split(/\s+/);
  const org = $('newsOrg').value, type = $('newsType').value;
  const found = bulletins.filter((x) => (!org || x.org === org) && (!type || x.tur === type) &&
    q.every((word) => x.search.includes(word)));
  $('newsFound').textContent = found.length + ' duyuru';
  $('newsItems').innerHTML = found.map((x) =>
    `<a href="${esc(x.url)}" target="_blank" rel="noopener noreferrer">
      <span><em>${esc(x.tur)}</em>${esc(x.org)}</span>
      <strong>${esc(x.baslik)} ↗</strong>
      <small>${x.tarih ? 'Yayın · ' + fy(x.tarih) : 'Yayın tarihi belirtilmedi'}${x.old ? ' · Son kayıt' : ''}</small>
    </a>`).join('') || '<p>Bu seçimde duyuru yok. Kaynak durumundan kurum sayfalarını açabilirsin.</p>';
}
function renderPortals() {
  const status = META.durum || {}, info = status.portallar || {}, sources = status.kaynaklar || {};
  const stamp = (s) => s ? fy(s.slice(0, 16).replace('T', ' ')) : '';
  const boards = Object.entries(status.panolar || {}).filter(([, url]) =>
    /^https:\/\/[a-z0-9.-]+\.(gov|edu|bel)\.tr\//i.test(url));
  const names = [...Object.keys(coreSources), ...boards.map(([name]) => name)];
  const count = names.filter((name) => sources[name]).length;
  $('sourceSummary').textContent = count + '/' + names.length;
  $('sourceOpen').setAttribute('aria-label', 'Kaynaklar · ' + names.length + ' kaynaktan ' + count + ' tanesi okundu');
  $('health').textContent = names.length + ' kaynaktan ' + count +
    ' tanesi son kontrolde okundu. Erişim sorunu varsa son başarılı kayıt korunur.';
  const cities = Object.entries(info['İŞKUR']?.iller || {}).sort(([a], [b]) => a.localeCompare(b, 'tr'));
  const site = ([name, href]) => {
    const data = info[name], ok = sources[name];
    const last = data?.basari || status.basariSaatleri?.[name] || status.sonErisim?.[name];
    const note = data?.hata || (name === 'memurlar.net' ? status.not : '');
    const problem = /Timeout/i.test(note) ? 'Zaman aşımı' :
      /40[136]|izin vermedi/.test(note) ? 'Erişim reddedildi' :
      /429/.test(note) ? 'İstek sınırı' : 'Erişilemedi';
    const desc = name === 'memurlar.net' ? status.memSonBasari?.ortam :
      name === 'İŞKUR' ? cities.length + ' ilde ilan' :
      data?.incelenen ? data.incelenen + ' başlık tarandı' : '';
    return `<a href="${esc(href)}" target="_blank" rel="noopener noreferrer">
      <b>${esc(name)} ↗</b>
      <span class="${ok ? 'read' : 'unavailable'}">${ok ? 'Okundu' : ok === false ? problem : 'Bekleniyor'}</span>
      <small>${esc([last && (ok ? '' : 'Son başarı · ') + stamp(last), ok && desc].filter(Boolean).join(' · ') || 'Henüz başarılı kayıt yok')}</small></a>`;
  };
  $('primarySources').innerHTML = Object.entries(coreSources).map(site).join('');
  $('boardSources').innerHTML = boards.map(site).join('') || '<p>İlk tarama bekleniyor.</p>';
  $('cities').innerHTML = cities.map(([city, row]) => {
    const params = new URLSearchParams({ idId: row.kod, il: city });
    return `<a href="${coreSources['İŞKUR']}?${esc(params)}" target="_blank" rel="noopener">${esc(city)} <b>${esc(row.adet)}</b></a>`;
  }).join('');
  const prev = $('newsOrg').value;
  $('newsOrg').replaceChildren(new Option('Tüm kurumlar', ''));
  bulletins = [];
  for (const [org, base] of boards) {
    $('newsOrg').add(new Option(org, org));
    for (const x of info[org]?.duyurular || []) {
      if (!x.url?.startsWith(new URL(base).origin + '/')) continue;
      bulletins.push({ ...x, org, old: !sources[org], search: fold(org + ' ' + x.baslik) });
    }
  }
  if (boards.some(([name]) => name === prev)) $('newsOrg').value = prev;
  bulletins.sort((a, b) => (b.tarih || '').localeCompare(a.tarih || ''));
  $('newsCount').textContent = bulletins.length;
  if ($('news').open) drawNews();
}
$('newsOpen').onclick = () => {
  drawNews();
  $('news').showModal();
};
$('sourceOpen').onclick = $('footerSources').onclick = () => $('portals').showModal();
$('newsQuery').oninput = $('newsOrg').onchange = $('newsType').onchange = drawNews;
$('clearNews').onclick = () => {
  $('newsQuery').value = $('newsOrg').value = $('newsType').value = '';
  drawNews();
};

function ingest(j) {
  META = j || {};
  renderPortals();
  D = (Array.isArray(j.ilanlar) ? j.ilanlar : []).filter(okI).map((x) => ({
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
  const names = [...new Set(D.flatMap((x) => [x.kAd, x.k2Ad]).filter(Boolean))].sort((a,b) => a.localeCompare(b,'tr'));
  $('source').replaceChildren(new Option('Tüm kaynaklar', ''), ...names.map((n) => new Option(n,n)));
  if (!names.includes(F.source)) F.source = '';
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
  news: 'M4 4h14v15a2 2 0 0 0 4 0V8h-4M4 4v15q0 2 2 2h14M8 9h6m-6 4h6m-6 4h3',
  list: 'M3 6h1m4 0h13M3 12h1m4 0h13M3 18h1m4 0h13',
  trend: 'M3 3v18h18M6 15l5-6 4 3 6-8m-6 0h6v6',
  download: 'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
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
        x.kAd, x.k2Ad,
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
    f = match && !x.iptal ? ozet(x) : null;
  return `<article class="job panel">
 <div class="jobhead">${heading(x)}
 <button data-fav="${esc(x.id)}" aria-label="${saved ? 'Kaydı kaldır' : 'Kaydet'} · ${esc(x.kurum)}" aria-pressed="${saved}">${icon('bookmark')}</button></div>
 <a href="#ilan-${encodeURIComponent(x.id)}" class="hit" aria-label="${esc(x.kurum + ' · ' + x.unvan)}"></a>
 ${facts(x)}
 ${saved && stages.has(x.id) ? `<span class="progressTag">${esc(stages.get(x.id))}</span>` : ''}
 <div class="deadline"><span>${icon('calendar')}Son başvuru <strong>${fy(x.bit)}</strong></span><b class="${s.k} ${s.c}">${icon('clock')}${esc(s.t)}</b></div>
 ${x.iptal || yeniDeg(x) || f?.t ? `<div class="notes">${x.iptal ? '<b class="no">İptal duyurusu var</b>' : yeniDeg(x) ? '<b>İlan güncellendi</b>' : ''}${f?.t ? `<b class="${f.k}">${esc(f.t)}</b>${f.note ? `<span class="matchNote">${esc(f.note)}</span>` : ''}` : ''}</div>` : ''}
 </article>`;
}
const batch = 12;
function compact(on) {
  $('list').classList.toggle('compact', on);
  $('density').setAttribute('aria-pressed', String(on));
  $('density').title = on ? 'Kart görünümü' : 'Kompakt görünüm';
}
try { compact(localStorage.getItem('kpss-compact') === '1'); } catch {}
$('density').onclick = () => {
  const on = !$('list').classList.contains('compact');
  compact(on);
  try { localStorage.setItem('kpss-compact', on ? '1' : '0'); } catch {}
};
let limit = batch,
  view = '',
  matches = [],
  lastLoaded = 0,
  busy = false;
const byDeadline = (a, b) => (a.status.k === 'off') - (b.status.k === 'off') || a.end - b.end;
const sorters = {
  smart: (a, b) =>
    (a.status.k === 'off') - (b.status.k === 'off') ||
    Number(!!a.iptal) - Number(!!b.iptal) ||
    ProfileMatch.compare(match(a), match(b)) ||
    byDeadline(a, b),
  bit: byDeadline,
  bas: (a, b) => a.start - b.start,
  kisi: (a, b) => (b.kisi || 0) - (a.kisi || 0),
  yeni: (a, b) => b.start - a.start,
};
const sync = () => {
  $('puan').setCustomValidity('');
  for (const k of ['q', 'tur', 'il', 'source', 'sort', 'pt', 'puan']) $(k).value = F[k];
  $('uygun').checked = F.uygun;
  $('degisen').checked = F.hiz.includes('degisen');
  $('closed').checked = F.dur === 'hepsi';
};
function renderList() {
  const terms = fold(F.q).split(/\s+/);
  const base = D.filter(
    (x) =>
      (F.dur === 'hepsi' || x.status.k !== 'off') &&
      (!F.source || x.kAd === F.source || x.k2Ad === F.source) &&
      (F.tur === 'Tümü' || F.tur === x.tur) &&
      (F.il === 'Tümü' || F.il === x.il || x.il === 'Çeşitli iller') &&
      terms.every((t) => x.search.includes(t)) &&
      (!F.hiz.includes('degisen') || hz(x, 'degisen')),
  );
  const active = F.hiz.filter((h) => h !== 'degisen');
  const filtered = base.filter((x) => active.every((h) => hz(x, h)));
  const forLevel = (arr, o) => (o === 'Tümü' ? arr : arr.filter((x) => x.edu.includes(o)));
  const current = forLevel(filtered, F.ogr);
  renderSummary(current);
  const visible = (x) => {
    if (!match || (!F.group && !F.uygun)) return true;
    if (x.iptal) return false;
    const grade = match(x).k;
    return (!F.uygun || grade !== 'no') && (!F.group || grade === F.group);
  };
  matches = current.filter(visible).sort(sorters[F.sort] || byDeadline);
  $('total').textContent = forLevel(base, F.ogr).filter(visible).length;
  $('levels').innerHTML = ['Tümü', ...OG]
    .map(
      (o) =>
        `<label><input type="radio" name="ogr" value="${o}" ${o === F.ogr ? 'checked' : ''}>${o}<span>${forLevel(filtered, o).filter(visible).length}</span></label>`,
    )
    .join('');
  for (const el of all('[data-chip]'))
    el.setAttribute('aria-pressed', el.dataset.chip ? active.includes(el.dataset.chip) : !active.length);
  const filters = [
    F.ogr,
    F.il,
    F.tur,
    F.source,
    F.pt && [F.pt, F.puan].join(' '),
    F.uygun && 'Uyumsuzlar gizli',
    F.group && GRADES[F.group],
    F.hiz.includes('degisen') && 'Güncellenen',
    F.dur === 'hepsi' && 'Kapananlar dahil',
  ].filter((v) => v && v !== 'Tümü');
  $('fnum').hidden = !filters.length;
  $('fnum').textContent = filters.length;
  $('criteria').innerHTML =
    filters.length || F.q || active.length
      ? `<b>${matches.length} ilan</b> ${esc(filters.join(' · '))} <button data-reset>Tümünü temizle</button>`
      : '';
  $('scoreNote').hidden = !(F.puan || F.pt);
  $('scoreNote').textContent = F.pt
    ? 'Deneme puanı, profil puanlarının yerine kullanılır.'
    : 'Puan karşılaştırması için puan türünü seç.';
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
function renderSummary(list) {
  const box = $('recommend');
  box.hidden = false;
  if (!match) {
    box.innerHTML = `<button data-edit>${icon('user')} Profilini oluştur <span>Kadroları eşleştir</span> ${icon('right')}</button>`;
    return;
  }
  const counts = { ok: 0, bak: 0, no: 0 };
  for (const x of list) if (!x.iptal) counts[match(x).k]++;
  box.innerHTML = `<div class="row"><button data-smart aria-pressed="${F.sort === 'smart'}">${icon('sort')} Bana göre sırala</button><button data-edit>${icon('user')} Profilim</button></div>
 ${F.pt ? `<small>Deneme · ${esc(F.pt)} ${esc(F.puan)} <button data-end-trial>Denemeyi bitir</button></small>` : ''}
 <div class="buckets">${Object.keys(counts)
   .map(
     (key) =>
       `<button class="${key}" data-group="${key}" aria-pressed="${F.group === key}">${GRADES[key]} <b>${counts[key]}</b></button>`,
   )
   .join('')}</div>`;
}
function update(reset = true) {
  refreshMatches();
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
for (const k of ['il', 'tur', 'source', 'sort', 'pt', 'puan'])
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
    if (k === 'pt') F.ogr = lvl() || 'Tümü';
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
  F.group = '';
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
let matchOnSave = false,
  draftCities = [];
function drawCities() {
  $('chosenCities').innerHTML = draftCities
    .map(
      (city, i) =>
        `<button type="button" data-city="${i}" aria-label="${esc(city)} kaldır">${esc(city)} ×</button>`,
    )
    .join('');
  $('pCity').options[0].textContent = draftCities.length ? 'Şehir ekle' : 'Tüm şehirler';
  $('pCity').value = '';
}
$('pCity').onchange = (e) => {
  if (e.target.value && !draftCities.includes(e.target.value)) draftCities.push(e.target.value);
  drawCities();
};
$('chosenCities').onclick = (e) => {
  const b = e.target.closest('[data-city]');
  if (b) {
    draftCities.splice(+b.dataset.city, 1);
    drawCities();
  }
};
function scoreRow(s = {}) {
  const container = $('scores');
  const types = ['P94', 'P93', 'P3', 'AGS', ...Array.from({ length: 48 }, (_, i) => 'P' + (i + 1)), ...PTS];
  const row = document.createElement('div');
  row.className = 'scoreRow';
  row.innerHTML = `<label class="fld">Puan türü<select><option value="">Seç</option>${[...new Set(types)].map((t) => `<option>${esc(t)}</option>`).join('')}</select></label>
 <label class="fld">Puan<input inputmode="decimal" placeholder="0–100" maxlength="10"></label>
 <button type="button" aria-label="Puanı kaldır">${icon('x')}</button>`;
  const type = row.querySelector('select'),
    input = row.querySelector('input');
  type.value = s.pt || '';
  input.value = s.value ?? '';
  type.onchange = () => {
    if (!$('pOgr').value && type.value) $('pOgr').value = ProfileMatch.level(type.value);
  };
  row.querySelector('button').onclick = () => {
    row.remove();
    if (!container.children.length) scoreRow();
    clearErrors();
  };
  container.append(row);
  return type;
}
$('addScore').onclick = () => scoreRow().focus();
function clearErrors() {
  for (const field of $('profileForm').querySelectorAll('select,input')) field.setCustomValidity('');
}
$('profileForm').oninput = clearErrors;
$('profileForm').onchange = clearErrors;
function openProfile(requestMatch = false) {
  matchOnSave = requestMatch;
  clearErrors();
  for (const [id, key] of Object.entries({
    pOgr: 'ogr',
    pDog: 'dogum',
    pCin: 'cins',
    pBol: 'bolum',
    pEhl: 'ehl',
    pWords: 'words',
  }))
    $(id).value = PR[key] || '';
  $('pDog').max = [
    now.getFullYear(),
    String(now.getMonth() + 1).padStart(2, '0'),
    String(now.getDate()).padStart(2, '0'),
  ].join('-');
  $('extras').open = !!(PR.ehl || PR.cins || PR.dogum);
  $('bolList').innerHTML = BOL.map((b) => `<option value="${esc(b.ad)}"></option>`).join('');
  draftCities = [...(PR.cities || [])];
  drawCities();
  $('scores').replaceChildren();
  if (PR.scores?.length) PR.scores.forEach(scoreRow);
  else scoreRow({ pt: F.pt, value: F.puan });
  $('settings').showModal();
  $('settings').scrollTop = 0;
}
$('profile').onclick = () => openProfile();
function invalid(field, text) {
  field.setCustomValidity(text);
  field.reportValidity();
}
function applyProfile(message) {
  F.uygun = matchOnSave && prOn();
  F.sort = prOn() ? 'smart' : 'bit';
  F.group = '';
  if (F.pt || (PR.ogr && F.ogr !== PR.ogr)) F.ogr = 'Tümü';
  F.pt = F.puan = '';
  $('settings').close();
  update();
  if ($('detail').open) route();
  notify(message);
}
$('profileForm').onsubmit = (e) => {
  e.preventDefault();
  const scores = [];
  let ogr = $('pOgr').value;
  for (const row of all('.scoreRow')) {
    const type = row.querySelector('select'),
      input = row.querySelector('input');
    const pt = type.value,
      value = input.value.trim();
    if (!pt && !value) continue;
    if (!pt) return invalid(type, 'Puan türünü seç.');
    if (scores.some((s) => s.pt === pt)) return invalid(type, 'Bu puan türü zaten eklendi.');
    if (value && ProfileMatch.score(value) === null)
      return invalid(input, '0 ile 100 arasında bir puan gir.');
    ogr = ogr || ProfileMatch.level(pt);
    if (ogr !== ProfileMatch.level(pt))
      return invalid(
        type,
        pt + ' için mezuniyeti ' + ProfileMatch.level(pt) + ' olarak seç veya puan türünü değiştir.',
      );
    scores.push({ pt, value });
  }
  const next = {
    ogr,
    scores,
    cities: draftCities,
    words: $('pWords').value.trim(),
    dogum: $('pDog').value,
    cins: $('pCin').value,
    bolum: bolBul($('pBol').value),
    ehl: $('pEhl').value,
  };
  if (!scores.length && !draftCities.length && !Object.values(next).some((v) => typeof v === 'string' && v))
    return invalid($('pOgr'), 'Eşleştirme için en az bir bilgi ekle.');
  PR = next;
  let saved = true;
  try {
    localStorage.setItem('kpss-profil', JSON.stringify(PR));
  } catch {
    saved = false;
  }
  applyProfile(saved ? 'Profil kaydedildi' : 'Profil yalnızca bu oturum için geçerli');
};
$('erase').onclick = () => {
  try {
    localStorage.removeItem('kpss-profil');
  } catch {
    alert('Tarayıcı kayıtlarına erişilemedi.');
    return;
  }
  PR = {};
  draftCities = [];
  $('profileForm').reset();
  $('scores').replaceChildren();
  drawCities();
  applyProfile('Profil bilgileri silindi');
};

let selected = day(now);
const dateLabel = (d) => d.toLocaleDateString('tr-TR', { day: 'numeric', month: 'long' });
function calendar() {
  const y = selected.getFullYear(),
    m = selected.getMonth();
  const dates = new Map();
  D.forEach((x) => {
    if (x.iptal) return;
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
  if (view === 'puanlar') Taban.show(PR);
  if (view === 'takvim') calendar();
  if (view === 'kayitli') {
    const selectedStage = $('stageFilter').value;
    const jobs = D.filter((x) => FAV.includes(x.id) &&
      (!selectedStage || (stages.get(x.id) || stageNames[0]) === selectedStage)).sort(byDeadline);
    const missing = FAV.filter((id) => !D.some((x) => x.id === id) &&
      (!selectedStage || (stages.get(id) || stageNames[0]) === selectedStage));
    $('savedTotal').textContent = jobs.length + ' ilan' + (missing.length ? ' · ' + missing.length + ' arşiv' : '');
    $('savedList').innerHTML =
      jobs.map(card).join('') +
        missing
          .map(
            (id) =>
              `<div class="panel empty">${esc(savedNames.get(id) || id)} artık listede yok.
                <label>Başvuru durumum <select data-stage="${esc(id)}">${stageOptions(stages.get(id) || stageNames[0])}</select></label>
                <button data-fav="${esc(id)}">Kaydı kaldır</button></div>`,
          )
          .join('') ||
      (selectedStage ? '<div class="panel empty">Bu durumda kayıt yok.</div>' :
      '<div class="panel empty">Henüz kaydettiğin ilan yok. İlanın sağ üstündeki simgeye dokunarak buraya ekleyebilirsin.<br><a href="#ilanlar">İlanlara dön</a></div>');
  }
}
function route() {
  let hash = location.hash.slice(1);
  if (!D.length && !['puanlar', 'rehber'].includes(hash) && !view) return;
  const id = hash.startsWith('ilan-') ? hash.slice(5) : '';
  const target =
    id && view ? view : ['takvim', 'kayitli', 'rehber', 'puanlar'].includes(hash) ? hash : 'ilanlar';
  if (target !== view) {
    view = target;
    for (const [k, v] of Object.entries({
      layout: 'ilanlar',
      hero: 'ilanlar',
      archive: 'puanlar',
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
    if ($('detail').open) $('detail').close();
    return;
  }
  const x = D.find((x) => encodeURIComponent(x.id) === id);
  if (!x) {
    notify('Bu ilan artık listede yok.');
    return;
  }
  $('details').innerHTML =
    `<div class="jobhead" id="jobTitle">${heading(x)}</div>${facts(x)}${x.iptal ? '<p class="not">İptal duyurusunu kontrol et.</p>' : ''}${detailBody(x)}`;
  if (!$('detail').open) {
    $('detail').showModal();
    $('detail').scrollTop = 0;
  }
}
function clearDetailLink() {
  if (location.hash.startsWith('#ilan-')) history.replaceState(null, '', '#' + view);
}
$('detail').onclose = () => {
  if (!$('detail').open) clearDetailLink();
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
  if ('close' in d) {
    const dialog = b.closest('dialog');
    if (dialog === $('detail')) clearDetailLink();
    dialog.close();
  }
  if ('edit' in d) openProfile();
  if ('smart' in d) {
    F.sort = F.sort === 'smart' ? 'bit' : 'smart';
    update();
  }
  if ('group' in d) {
    F.uygun = false;
    F.group = F.group === d.group ? '' : d.group;
    update();
  }
  if ('endTrial' in d) {
    F.pt = F.puan = '';
    F.ogr = 'Tümü';
    F.group = '';
    update();
  }
  if ('reset' in d) {
    F = { ...DEF, sort: prOn() ? 'smart' : 'bit', hiz: [] };
    update();
  }
  if ('stat' in d) {
    F = { ...DEF, sort: prOn() ? 'smart' : 'bit', hiz: d.stat ? [d.stat] : [] };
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
    if (remove) {
      stages.delete(d.fav);
      savedNames.delete(d.fav);
    } else remember(d.fav);
    if (b.closest('dialog')) {
      const sel = $('details').querySelector('[data-stage]');
      if (sel) sel.value = remove ? '' : stageNames[0];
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
    if (FAV.length) {
      FAV.forEach(remember);
      save();
    }
    refreshMatches();
    if (F.hiz.includes('fav')) {
      F.hiz = F.hiz.filter((h) => h !== 'fav');
      save();
      if (!location.hash) history.replaceState(null, '', '#kayitli');
    }
    sync();
    tick();
    route();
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
    if (D.length) meta();
  }
}
$('refresh').onclick = () => load(true);
function resume() {
  if (document.hidden) return;
  if (D.length) tick();
  if (Date.now() - lastLoaded >= 20 * 60000) {
    load();
    if ('serviceWorker' in navigator)
      navigator.serviceWorker.getRegistration().then((reg) => reg?.update()).catch(() => {});
  }
}
document.addEventListener('visibilitychange', resume);
window.addEventListener('online', () => load());
window.addEventListener('offline', () => { if (D.length) meta(); });
setInterval(resume, 60000);
if (['#puanlar', '#rehber'].includes(location.hash)) route();
load();
if ('serviceWorker' in navigator)
  navigator.serviceWorker.register('sw.js', { updateViaCache: 'none' }).catch(console.warn);

// İsteğe bağlı ziyaret sayımı. Profil, arama, URL veya kimlik gönderilmez.
(function visits() {
  if (location.origin !== 'https://berat-ozgen.github.io' ||
      !location.pathname.startsWith('/kpss-alimlari/')) return;
  const pref = 'kpss-count-consent', last = 'kpss-count-day';
  const box = document.getElementById('visitChoice');
  const settings = document.getElementById('visitSettings');
  const yes = document.getElementById('visitYes'), no = document.getElementById('visitNo');
  if (!box || !settings || !yes || !no) return;
  let sent = false;
  const render = (edit = false) => {
    const value = localStorage.getItem(pref);
    box.hidden = !edit && ['yes', 'no'].includes(value);
    settings.hidden = false;
    settings.textContent = 'Ziyaret sayımı' + (value === 'yes' ? ' · Açık' : value === 'no' ? ' · Kapalı' : '');
    yes.setAttribute('aria-pressed', String(value === 'yes'));
    no.setAttribute('aria-pressed', String(value === 'no'));
  };
  async function count() {
    if (sent || document.hidden || !navigator.onLine || localStorage.getItem(pref) !== 'yes') return;
    sent = true;
    const today = new Date().toLocaleDateString('sv-SE', { timeZone: 'Europe/Istanbul' });
    const response = await fetch('https://kpss-sayac-berat.hospitabletiger128.chatgpt.site/count', {
      method: 'POST', body: localStorage.getItem(last) === today ? '0' : '1',
      credentials: 'omit', referrerPolicy: 'no-referrer', redirect: 'error', keepalive: true,
    });
    if (!response.ok) return;
    const day = await response.text();
    if (/^\d{4}-\d{2}-\d{2}$/.test(day) && localStorage.getItem(pref) === 'yes')
      localStorage.setItem(last, day);
  }
  async function check() {
    try {
      if (localStorage.getItem(pref) !== 'yes' || sent) return;
      if (navigator.locks) await navigator.locks.request(last, count);
      else await count();
    } catch { /* Sayaç çalışmasa da ilanlar kullanılabilir. */ }
  }
  function choose(value) {
    try {
      localStorage.setItem(pref, value);
      if (value === 'no') localStorage.removeItem(last);
      render();
      check();
    } catch { box.hidden = settings.hidden = true; }
  }
  try { render(); } catch { return; }
  yes.onclick = () => choose('yes');
  no.onclick = () => choose('no');
  settings.onclick = () => {
    render(true);
    box.scrollIntoView({ block: 'center' });
    no.focus({ preventScroll: true });
  };
  document.addEventListener('visibilitychange', check);
  window.addEventListener('online', check);
  window.addEventListener('storage', (event) => {
    if (event.key === pref || event.key === null) { render(); check(); }
  });
  check();
})();
