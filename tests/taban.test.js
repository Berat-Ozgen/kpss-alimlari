'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const { read, parse, select, stats, fmt } = require('../taban.js');
const totals = {
  // Program, kontenjan ve yerleşen sayıları. 2023/1 ile 2026/1 arası kronolojik sıra.
  P3: [
    [559, 1000, 997],
    [836, 2615, 2595],
    [504, 1046, 1046],
    [555, 1010, 1010],
    [798, 1593, 1575],
    [990, 1781, 1778],
    [555, 977, 976],
  ],
  P93: [
    [421, 728, 728],
    [541, 962, 961],
    [346, 615, 615],
    [268, 498, 498],
    [418, 689, 689],
    [570, 1262, 1262],
    [410, 828, 828],
  ],
  P94: [
    [56, 90, 90],
    [110, 165, 165],
    [69, 155, 155],
    [41, 107, 107],
    [175, 391, 391],
    [248, 689, 689],
    [141, 278, 278],
  ],
};
const terms = ['2023/1', '2023/2', '2024/1', '2024/2', '2025/1', '2025/2', '2026/1'];
const data = {};
for (const pt in totals) {
  const { rows, periods } = parse(require('../taban/' + pt + '.json'), pt);
  data[pt] = rows;
  test(pt + ' arşivi ÖSYM toplamlarına, dönemlerine ve program kodlarına uyuyor', () => {
    assert.deepEqual(periods.map((d) => d.donem).reverse(), terms);
    assert.equal(new Set(rows.map((r) => r.city)).has('YOZGAT (ET KOMBİNASI)'), false);
    for (const [i, t] of terms.entries()) {
      const group = rows.filter((r) => r.term === t);
      const s = stats(group);
      assert.deepEqual([group.length, s.seats, s.placed], totals[pt][i]);
      assert.equal(new Set(group.map((r) => r.code)).size, group.length);
      for (const r of group) {
        assert.match(String(r.code), /^[123]\d{8}$/);
        assert.ok(r.page >= 1 && r.city && r.title && r.org);
        assert.equal(String(r.code)[0], { P3: '3', P93: '2', P94: '1' }[pt]);
      }
    }
  });
}
const run = (filters) => select(data.P3, { query: '', sort: 'latest', ...filters });
test('Yerleşen yoksa taban üretilmez, kontenjan sayılır', () => {
  const all = Object.values(data).flat();
  assert.equal(new Set(all.map((r) => r.city)).size, 81);
  assert.equal(all.filter((r) => r.low == null).length, 20);
  const { filtered } = run({ query: '301017843', term: '2026/1' });
  assert.equal(filtered.length, 1);
  assert.equal(stats(filtered).seats, 1);
  assert.equal(stats(filtered).median, null);
  assert.equal(
    run({ query: '301017843', term: '2026/1', score: read('100'), below: true }).filtered.length,
    0,
  );
});
test('Program medyanı kişi sayısıyla ağırlıklandırılmaz', () => {
  const pair = [
    { low: 7000000, seats: 12 },
    { low: 8000000, seats: 1 },
  ];
  assert.equal(stats(pair).median, 7500000);
  assert.equal(stats([...pair, { low: 9000000 }]).median, 8000000);
});
test('Türkçe arama ve dönem filtresi bağımsız çalışır', () => {
  const { filtered, base } = run({
    city: 'ADIYAMAN',
    title: 'MÜHENDİS',
    query: 'il ozel idaresi',
    term: '2026/1',
  });
  assert.ok(base.length > filtered.length);
  assert.equal(filtered[0].code, 301013986);
  assert.equal(fmt(filtered[0].low), '80,85842');
});
test('Virgül, nokta, tam eşik ve beş basamaklı fark', () => {
  for (const s of ['100,01', '-1', 'x', '0.123456', '']) assert.equal(read(s), null);
  assert.equal(read('0'), 0);
  assert.equal(read('100,0'), 10000000);
  for (const [s, n] of [
    ['80,85842', 1],
    ['80.85841', 0],
  ]) {
    const { filtered } = run({ query: '301013986', term: '2026/1', score: read(s), below: true });
    assert.equal(filtered.length, n);
  }
});
test('Yakınlık ve taban sıralamasında boş puan sona gelir', () => {
  const score = read('80.85842');
  const nearest = run({ sort: 'near', score }).filtered;
  assert.equal(nearest[0].low, score);
  assert.equal(nearest.at(-1).low, null);
  assert.equal(run({ sort: 'low' }).filtered[0].low, stats(data.P3).min);
  assert.equal(run({ sort: 'high' }).filtered[0].low, Math.max(...data.P3.map((r) => r.low)));
});
test('Bozuk toplam, yanlış düzey ve harici bağlantı reddedilir', () => {
  const raw = structuredClone(require('../taban/P3.json'));
  assert.throws(() => parse(raw, 'P94'));
  raw.donemler[0].kontenjan++;
  assert.throws(() => parse(raw, 'P3'));
  raw.donemler[0].kontenjan--;
  raw.donemler[0].pdf = 'https://example.com/document.pdf';
  assert.throws(() => parse(raw, 'P3'));
});

test('Dönem karşılaştırması eşit puanı sayar, boş tabanları dışarıda bırakır', () => {
  const { byTerm } = require('../taban.js');
  const periods = ['2026/1', '2025/2'].map((donem) => ({ donem }));
  const rows = [7200000, 7200001, null].map((low) => ({ low, term: '2025/2' }));
  assert.deepEqual(byTerm(rows, periods, 'ratio', 7200000), [
    { term: '2025/2', y: 50, n: 2, hit: 1 },
    { term: '2026/1', y: null, n: 0, hit: 0 },
  ]);
  assert.equal(byTerm(rows, periods, 'min')[0].y, 7200000);
  assert.equal(byTerm(rows, periods, 'ratio', null)[0].y, null);
});
