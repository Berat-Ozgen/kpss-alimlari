const test = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const source = fs.readFileSync('app.js', 'utf8');
const code = source.slice(source.indexOf('(function visits()'));
const tick = () => new Promise(resolve => setImmediate(resolve));

test('Sayaç yalnızca izinle çalışır, gün içinde aynı tarayıcıyı tekrar saymaz', async () => {
  const items = new Map(), calls = [];
  const today = new Date().toLocaleDateString('sv-SE', { timeZone: 'Europe/Istanbul' });
  const open = (origin = 'https://berat-ozgen.github.io') => {
    const elements = {};
    const context = {
      location: { origin, pathname: '/kpss-alimlari/' },
      document: {
        getElementById(id) { return elements[id] = { setAttribute() {}, scrollIntoView() {}, focus() {} }; },
        addEventListener(event, callback) { elements[event] = callback; },
      },
      navigator: { onLine: true, locks: { request: (_, fn) => fn() } },
      window: { addEventListener() {} },
      localStorage: {
        getItem: key => items.get(key), setItem: (key, value) => items.set(key, value),
        removeItem: key => items.delete(key),
      },
      fetch: async (url, options) => {
        calls.push(options);
        return { ok: true, text: async () => today };
      },
    };
    vm.runInNewContext(code, context);
    return elements;
  };
  const first = open();
  assert.equal(calls.length, 0);
  first.visitNo.onclick();
  const second = open();
  assert.equal(calls.length, 0);
  second.visitSettings.onclick();
  second.visitYes.onclick();
  await tick();
  second.visibilitychange();
  open('http://localhost');
  const third = open();
  await tick();
  assert.deepEqual(calls.map(x => x.body), ['1', '0']);
  assert.ok(calls.every(x => x.credentials === 'omit' && x.referrerPolicy === 'no-referrer'));
  items.set('kpss-count-day', '2001-01-01');
  open();
  await tick();
  third.visitNo.onclick();
  open();
  assert.deepEqual(calls.map(x => x.body), ['1', '0', '1']);
  assert.equal(items.has('kpss-count-day'), false);
});
