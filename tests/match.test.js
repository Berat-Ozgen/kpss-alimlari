'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const { create, compare, score } = require('../match.js');
const departments = [{ ad: 'İşletme', grup: 'iibf' }, { ad: 'Hukuk' }];
const req = { o: 'Lisans', pt: ['P3'], min: 70 };
const job = {
  kosul: { bolumAcik: true },
  req: [req],
  bit: '2026-12-23 23:59',
  il: 'Ankara',
  unvan: 'Büro personeli',
};
const base = { ogr: 'Lisans', scores: [{ pt: 'P3', value: '70,00' }] };
const run = (p = {}, x = {}) => create({ ...base, ...p }, departments)({ ...job, ...x });
const rule = (kosul, p) => run(p, { kosul: { bolumAcik: !kosul.bolum, ...kosul } }).k;

test('Puan sınırları, ondalık ayırıcılar ve kesin puan farkı', () => {
  assert.equal(score('0'), 0);
  assert.equal(score('100,0'), 100);
  for (const s of [null, undefined, ' ', 101, '-1', '1e2', '70x']) assert.equal(score(s), null);
  assert.equal(run().k, 'ok');
  const m = run({ scores: [{ pt: 'P3', value: 69.99999 }] });
  assert.equal(m.k, 'no');
  assert.match(m.it[1].t, /0,00001 puan eksik/);
});
test('Boş taban puan, bilinmeyen tür ve eksik profil onay sayılmaz', () => {
  for (const r of [{ ...req, min: null }, { ...req, pt: ['*'] }, { ...req, pt: [] }, {}])
    assert.equal(run({}, { req: [r] }).k, 'bak');
  assert.equal(run({ scores: [] }).k, 'bak');
  assert.equal(run({}, { kosul: {} }).k, 'bak');
  assert.equal(run({ scores: [{ pt: 'P3', value: '' }] }).k, 'bak');
  assert.equal(create({ cities: ['Ankara'] })(job).k, 'bak');
  assert.equal(run({}, { req: [] }).k, 'bak');
});
test('Yalnız kabul edilen puan türlerinden en iyisi kullanılır', () => {
  const scores = [
    { pt: 'P3', value: 69 },
    { pt: 'P48', value: 85 },
  ];
  assert.equal(run({ scores }).k, 'no');
  const m = run({ scores }, { req: [{ ...req, pt: ['P3', 'P48'] }] });
  assert.equal(m.k, 'ok');
  assert.match(m.it[1].t, /P48/);
  assert.equal(run({ scores: [scores[1]] }).k, 'no');
});
test('Öğrenim düzeyleri birbirinin puan sınırını kullanmaz', () => {
  const low = { o: 'Lise', pt: ['P94'], min: 50 };
  assert.equal(run({ scores: [{ pt: 'P3', value: 65 }] }, { req: [low, req] }).k, 'no');
  assert.equal(run({}, { req: [low] }).k, 'bak');
  assert.equal(run({ ogr: 'Lise', scores: [{ pt: 'P94', value: '77' }] }).k, 'no');
  assert.equal(run({}, { req: [{ ...low, o: 'Önlisans' }] }).k, 'bak');
});
test('Türkçe bölüm adı, fakülte grubu ve eksik bölüm listesi', () => {
  const p = { bolum: 'isletme' };
  for (const b of ['İŞLETME', '#iibf']) assert.equal(rule({ bolum: [b] }, p), 'ok');
  assert.equal(rule({ bolum: ['Hukuk'], bolumKismi: true }, p), 'bak');
  assert.equal(rule({ bolum: ['İşletme'] }, {}), 'bak');
  assert.equal(rule({ bolum: ['Hukuk'] }, { bolum: 'Bilinmeyen' }), 'bak');
  assert.equal(rule({ bolumAcik: true }, p), 'ok');
});
test('Yaş tam günle ve varsa ilan referans tarihiyle sınanır', () => {
  const c = { yasMax: 35, yasRef: '2026-01-01' };
  assert.equal(rule(c, { dogum: '1991-01-01' }), 'no');
  assert.equal(rule(c, { dogum: '1991-01-02' }), 'ok');
  assert.equal(rule(c, {}), 'bak');
  assert.equal(rule({ yasMin: 18 }, { dogum: '2008-12-23' }), 'ok');
  assert.equal(
    rule({ yasMax: 35, kanit: { yas: 'sınav tarihi itibarıyla' } }, { dogum: '1991-01-02' }),
    'bak',
  );
});
test('Ehliyet sınıfı ve kısmi koşullar doğrulanmadan elenmez', () => {
  assert.equal(rule({ ehliyet: 'B' }, { ehl: 'yok' }), 'no');
  assert.equal(rule({ ehliyet: 'B' }, { ehl: 'B' }), 'ok');
  assert.equal(rule({ ehliyet: 'B' }, { ehl: 'var' }), 'bak');
  assert.equal(rule({ ehliyet: 'B', ehliyetKismi: true }, { ehl: 'yok' }), 'bak');
  assert.equal(rule({ cinsiyet: 'kadin', cinsiyetKismi: true }, { cins: 'erkek' }), 'bak');
  assert.equal(rule({ cinsiyet: 'kadin' }, { cins: 'erkek' }), 'no');
  assert.equal(rule({ cinsiyet: 'kadin' }, {}), 'bak');
});
test('Bir kadronun bölümü diğerinin puanıyla eşleştirilmez', () => {
  const a = { ...req, ad: 'A', kosul: { bolum: ['Hukuk'] } };
  const b = { ...req, ad: 'B', min: 80, kosul: { bolum: ['İşletme'] } };
  const p = { bolum: 'İşletme' };
  assert.equal(run(p, { kadrolar: [a, b] }).k, 'no');
  const m = run(p, { kadrolar: [a, b, { ...b, min: 70 }], kosul: { bolum: ['Hukuk'], bolumKismi: true } });
  assert.equal(m.k, 'ok');
  assert.equal(m.role.ad, 'B');
  assert.deepEqual(
    m.rows.map((r) => r.k),
    ['ok', 'no', 'no'],
  );
  assert.equal(run(p, { kadrolar: [{ ad: 'Eksik' }] }).k, 'bak');
});
test('İptal, alan ve nitelik kodları incelemeye ayrılır', () => {
  for (const x of [{ iptal: true }, { tur: 'Merkezi yerleştirme' }, { tur: 'Öğretmen alımı' }])
    assert.equal(run({}, x).k, 'bak');
});
test('Tercihler eşit durumdaki ilanları sıralar, uyumsuzluğu geçersiz kılmaz', () => {
  const m = create({ ...base, cities: ['Ankara'], words: 'mühendis, buro' });
  const a = m(job),
    b = m({ ...job, il: 'Bursa' }),
    c = m({ ...job, req: [{ ...req, min: 90 }] });
  assert.equal(a.pref, 2);
  assert.equal(b.pref, 1);
  assert.deepEqual([c, b, a].sort(compare), [a, b, c]);
});
test('Önbellek tek profile ve tek ilan nesnesine aittir', () => {
  const m = create(base);
  assert.equal(m(job), m(job));
  assert.notEqual(m(job), m({ ...job }));
  assert.equal(create({})(job).k, 'bak');
});
test('Güncel ilandaki her kadro değerlendirilir ve ham veriler korunur', () => {
  const data = require('../data.json');
  const original = JSON.stringify(data);
  for (const profile of [
    base,
    {},
    { scores: [{ pt: 'P93', value: 81 }], bolum: 'Muhasebe', cities: ['Ankara'] },
  ]) {
    const m = create(profile, data.bolumler);
    for (const x of data.ilanlar) {
      const best = m(x);
      assert.equal(best.rows.length, x.kadrolar?.length || 1);
      for (const row of best.rows) {
        assert.ok(['ok', 'bak', 'no'].includes(row.k));
        assert.ok(row.it.length > 0);
        assert.ok(compare(best, row) <= 0);
        if (row.k === 'ok') assert.ok(row.it.every((i) => i.k === 'ok'));
      }
    }
  }
  assert.equal(JSON.stringify(data), original);
});
