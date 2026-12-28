'use strict';
const Taban = (() => {
  // Puanlar 100.000 ile çarpılmış tam sayılardır. Eşitlik sınırında yuvarlama yapılmaz.
  const levels = { P3: 'Lisans', P93: 'Önlisans', P94: 'Lise' };
  const units = 100000;
  const fold = (s) =>
    s.toLocaleLowerCase('tr').replaceAll('ı', 'i').normalize('NFD').replace(/\p{M}/gu, '');
  const pretty = (s) =>
    s
      .toLocaleLowerCase('tr')
      .replace(/(^|[\s(.-])(\p{L})/gu, (_, sep, c) => sep + c.toLocaleUpperCase('tr'))
      .replaceAll(' Ve ', ' ve ');
  const fmt = (n, digits = 5) =>
    n == null ? '—' : (Math.round(n / 10 ** (5 - digits)) / 10 ** digits).toFixed(digits).replace('.', ',');
  const read = (s) =>
    /^\d{1,3}([,.]\d{1,5})?$/.test(s.trim()) && +s.replace(',', '.') <= 100
      ? Math.round(+s.replace(',', '.') * units)
      : null;
  function parse(data, pt) {
    if (data.pt !== pt || !data.donemler?.length) throw Error('Puan tablosu eksik');
    const rows = [];
    for (const d of data.donemler) {
      if (![d.pdf, d.ozet].every((url) => /^https:\/\/dokuman\.osym\.gov\.tr\/[^?#]+\.pdf$/.test(url)))
        throw Error('Kaynak doğrulanamadı');
      let total = 0,
        filled = 0;
      for (const [code, k, y, u, seats, placed, low, high, page] of d.satir) {
        const org = data.kurum[k],
          place = data.yer[y],
          title = data.unvan[u],
          city = place.split(/-| \/ | \(/)[0].trim();
        if (
          !title ||
          !org ||
          !city ||
          !Number.isInteger(seats) ||
          seats < 1 ||
          !Number.isInteger(placed) ||
          placed < 0 ||
          placed > seats ||
          (placed
            ? !(
                Number.isInteger(low) &&
                Number.isInteger(high) &&
                low > 0 &&
                low <= high &&
                high <= 100 * units
              )
            : low !== null || high !== null)
        )
          throw Error('Geçersiz satır');
        total += seats;
        filled += placed;
        rows.push({
          code,
          org,
          place,
          city,
          title,
          seats,
          placed,
          low,
          high,
          page,
          term: d.donem,
          pdf: d.pdf,
          key: fold(`${org} ${place} ${title} ${code}`),
        });
      }
      if (total !== d.kontenjan || filled !== d.yerlesen) throw Error('Toplamlar uyuşmuyor');
    }
    return { rows, periods: data.donemler };
  }
  function stats(rows) {
    const scores = rows
      .map((r) => r.low)
      .filter((n) => n != null)
      .sort((a, b) => a - b);
    const mid = Math.floor(scores.length / 2);
    return {
      min: scores[0],
      median: !scores.length ? null : scores.length % 2 ? scores[mid] : (scores[mid - 1] + scores[mid]) / 2,
      count: scores.length,
      seats: rows.reduce((n, r) => n + r.seats, 0),
      placed: rows.reduce((n, r) => n + r.placed, 0),
    };
  }
  function select(rows, { city, title, query, term, below, score, sort }) {
    const words = fold(query).trim().split(/\s+/);
    const base = rows.filter(
      (r) =>
        (!city || r.city === city) &&
        (!title || r.title === title) &&
        words.every((w) => r.key.includes(w)),
    );
    const period = base.filter((r) => !term || term === r.term);
    const eligible = (r) => score != null && r.low != null && r.low <= score;
    const filtered = period.filter((r) => !below || eligible(r));
    const order = {
      low: (a, b) => a.low - b.low,
      high: (a, b) => b.low - a.low,
      seats: (a, b) => b.seats - a.seats,
      near: (a, b) => Math.abs(a.low - score) - Math.abs(b.low - score),
      latest: (a, b) => b.term.localeCompare(a.term),
    };
    filtered.sort(
      (a, b) =>
        (sort === 'seats' ? 0 : Number(a.low == null) - Number(b.low == null)) ||
        order[sort](a, b) ||
        order.latest(a, b) ||
        a.low - b.low ||
        a.code - b.code,
    );
    return {
      base,
      filtered,
      atScore: period.filter(eligible).length,
      scored: period.filter((r) => r.low != null).length,
    };
  }
  const cache = new Map();
  let profile,
    pt,
    table,
    results = [],
    limit,
    seq = 0,
    frame;
  const batch = 20;
  const el = (name) => document.getElementById('hist' + name);
  const value = (name) => el(name).value;
  const set = (name, v) => {
    el(name).value = v;
  };
  const stored = () => String(profile.scores?.find((x) => x.pt === pt)?.value ?? '');
  const link = (url, label) =>
    `<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${label} ↗</a>`;
  function options(name, list, allLabel) {
    el(name).replaceChildren(new Option(allLabel, ''));
    for (const v of list) el(name).add(new Option(pretty(v), v));
  }
  function useScore() {
    set('Score', read(stored()) == null ? '' : stored());
    set('Sort', value('Score') ? 'near' : 'latest');
    el('Below').checked = false;
  }
  // İlk doğrudan açılışta servis çalışanı henüz kurulmamış olabilir.
  async function loadLevel(key) {
    const path = 'taban/' + key + '.json';
    const firstVisit = navigator.serviceWorker && !navigator.serviceWorker.controller;
    const response = await fetch(path);
    if (!response.ok) throw Error(response.status);
    const copy = firstVisit ? response.clone() : null;
    const parsed = parse(await response.json(), key);
    if (copy) {
      navigator.serviceWorker.ready
        .then(async () => {
          const version = document.getElementById('release').textContent.trim();
          const local = await caches.open('kpss-alimlari-' + version);
          await local.put(path, copy);
        })
        .catch(() => {});
    }
    return parsed;
  }
  async function change(next) {
    const turn = ++seq;
    pt = next;
    table = null;
    for (const button of el('Levels').children)
      button.setAttribute('aria-pressed', String(pt === button.dataset.pt));
    el('Content').hidden = true;
    el('Status').textContent = 'ÖSYM sonuçları yükleniyor…';
    try {
      if (!cache.has(pt)) {
        const task = loadLevel(next);
        cache.set(pt, task);
        task.catch(() => cache.delete(next));
      }
      const data = await cache.get(pt);
      if (turn !== seq) return;
      table = data;
      const unique = (key) =>
        [...new Set(table.rows.map((r) => r[key]))].sort((a, b) => a.localeCompare(b, 'tr'));
      options('Title', unique('title'), 'Tüm unvanlar');
      options('City', unique('city'), 'Tüm şehirler');
      options(
        'Term',
        table.periods.map((d) => d.donem),
        'Tüm dönemler',
      );
      el('Sources').innerHTML = table.periods
        .map(
          (d) =>
            `<div><b>${esc(d.donem)} · ${pt}</b>${link(d.pdf, 'Puanlar')} ${link(d.ozet, 'Sayısal bilgiler')}</div>`,
        )
        .join('');
      set('Q', '');
      useScore();
      el('Content').hidden = false;
      el('Status').textContent = '';
      draw();
    } catch (e) {
      if (turn === seq)
        el('Status').innerHTML =
          'Bu düzeyin tablosu yüklenemedi. <button type="button">Yeniden dene</button>';
    }
  }
  function byTerm(rows, periods, metric, score) {
    const groups = new Map(periods.map((p) => [p.donem, []]));
    for (const row of rows) groups.get(row.term).push(row);
    return [...groups].reverse().map(([term, group]) => {
      if (metric !== 'ratio') {
        const s = stats(group);
        return { term, y: s[metric], n: s.count };
      }
      const scored = group.filter((r) => r.low != null);
      const n = scored.length;
      const hit = scored.filter((r) => r.low <= score).length;
      return { term, y: n && score != null ? 100 * hit / n : null, n, hit };
    });
  }
  function chart(base, score) {
    const metric = value('Metric');
    if (metric === 'ratio' && score == null) {
      el('Chart').innerHTML = '<p>Dönemleri karşılaştırmak için puanını gir.</p>';
      el('Legend').textContent = '';
      return;
    }
    const series = byTerm(base, table.periods, metric, score);
    const values = series.map((p) => p.y).filter((n) => n != null);
    if (!values.length) {
      el('Chart').innerHTML = '<p>Bu seçimde puan oluşan program yok.</p>';
      el('Legend').textContent = '';
      return;
    }
    if (metric === 'ratio') {
      el('Chart').innerHTML = series.map(({term, y, hit, n}) => {
        const desc = n ? nf(n) + ' programın ' + nf(hit) + ' tanesi' : 'Taban yok';
        const pct = y == null ? '—' : y > 0 && y < 1 ? '&lt;%1' : y > 99 && y < 100 ? '&gt;%99' : '%' + Math.round(y);
        return `<button data-period="${esc(term)}" title="${desc}" aria-pressed="${value('Term') === term}" aria-label="${esc(term)} · ${desc}">
          <em style="height:${(y || 0) * 0.76}%"><strong>${pct}</strong></em><span>${esc(term)}</span></button>`;
      }).join('');
      el('Legend').textContent = 'Puanının tabana eşit veya üstünde olduğu programların oranı. Yerleşme olasılığını göstermez.';
      return;
    }
    if (score != null) values.push(score);
    const max = Math.max(...values),
      min = Math.min(...values);
    const pos = (n) => (max === min ? 50 : 18 + ((max - n) * 66) / (max - min));
    let graph = '',
      labels = '';
    for (const [i, p] of series.entries()) {
      const x = ((i + 0.5) * 100) / series.length,
        prev = series[i - 1];
      if (p.y != null && prev?.y != null)
        graph += `<line x1="${((i - 0.5) * 100) / series.length}" y1="${pos(prev.y)}" x2="${x}" y2="${pos(p.y)}"/>`;
      const desc = p.y == null ? 'Taban yok' : fmt(p.y) + ' · ' + nf(p.n) + ' program';
      labels += `<button ${p.y == null ? 'data-missing' : ''} data-period="${esc(p.term)}" title="${desc}" aria-pressed="${value('Term') === p.term}" aria-label="${esc(p.term)} · ${desc}"><b style="top:${pos(p.y ?? min)}%">${fmt(p.y, 2)}</b><span>${esc(p.term)}</span></button>`;
    }
    el('Chart').innerHTML =
      `<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">${graph}</svg>${score == null ? '' : `<i style="top:${pos(score)}%"></i>`}${labels}`;
    el('Legend').innerHTML =
      `${score == null ? '' : `<strong>Puanım ${fmt(score)}</strong>`} <span>Listeyi süzmek için döneme dokun.</span>`;
  }
  function row(r, score) {
    const delta = score == null || r.low == null ? null : score - r.low;
    const gap =
      delta == null
        ? ''
        : `<span class="histGap ${delta >= 0 ? 'above' : 'under'}">${delta === 0 ? 'Eşit' : (delta > 0 ? '+' : '−') + fmt(Math.abs(delta))}</span>`;
    return `<details class="histEntry">
      <summary>
        <div><b>${esc(pretty(r.title))}</b> <span class="histChip">${esc(r.term)}</span>
          <p>${esc(pretty(r.org))}</p><small>${esc(pretty(r.city))} · ${r.placed} / ${r.seats} yerleşen</small></div>
        <div class="histValue"><small>${r.low == null ? 'Yerleşen yok' : 'Taban puan'}</small><b>${fmt(r.low)}</b>${gap}</div>${icon('down')}
      </summary>
      <div class="histExtra">
        <div><span>Program kodu</span><b>${r.code}</b></div>
        <div><span>En yüksek puan</span><b>${fmt(r.high)}</b></div>
        <div><span>Boş kontenjan</span><b>${r.seats - r.placed}</b></div>
        <p>${esc(r.org)} / ${esc(r.place)}</p>
        ${delta == null ? '' : `<p>${pt} puanın ${delta === 0 ? 'bu tabanla eşit.' : `tabanın ${fmt(Math.abs(delta))} puan ${delta > 0 ? 'üzerinde' : 'altında'}.`}</p>`}
        <div class="histLinks">${link(r.pdf + '#page=' + r.page, 'ÖSYM tablosu · s. ' + r.page)}<button data-similar="${r.code}" data-cycle="${esc(r.term)}">Bu unvan ve şehir · tüm dönemler</button></div>
      </div>
    </details>`;
  }
  function showRows(start = 0) {
    const html = results
      .slice(start, limit)
      .map((r) => row(r, read(value('Score'))))
      .join('');
    if (start) el('Rows').insertAdjacentHTML('beforeend', html);
    else
      el('Rows').innerHTML =
        html || '<div class="empty">Sonuç bulunamadı. <button data-clear>Filtreleri temizle</button></div>';
    el('More').hidden = limit >= results.length;
    el('More').textContent =
      `Daha fazla göster (${nf(Math.min(limit, results.length))} / ${nf(results.length)})`;
  }
  function draw() {
    if (!table) return;
    const score = read(value('Score'));
    const invalid = score == null && !!value('Score').trim();
    el('Score').setAttribute('aria-invalid', String(invalid));
    el('Score').setAttribute('aria-label', pt + ' puanım');
    el('Hint').textContent = invalid
      ? '0–100 arasında, en fazla 5 ondalıklı puan gir.'
      : score == null
        ? pt + ' puanınla karşılaştır.'
        : read(stored()) === score
          ? 'Profilindeki ' + pt + ' puanı kullanılıyor.'
          : 'Deneme puanı · Profilin değişmez.';
    el('Profile').hidden = read(stored()) == null || read(stored()) === score;
    el('Below').disabled = score == null;
    el('Sort').querySelector('[value="near"]').disabled = score == null;
    if (score == null) {
      el('Below').checked = false;
      if (value('Sort') === 'near') set('Sort', 'latest');
    }
    const { base, filtered, atScore, scored } = select(table.rows, {
      city: value('City'),
      title: value('Title'),
      term: value('Term'),
      query: value('Q'),
      sort: value('Sort'),
      below: el('Below').checked,
      score,
    });
    const s = stats(filtered);
    el('Summary').innerHTML = `<span>${esc(value('Term') || 'Tüm dönemler')} · ${pt}</span>
      <strong>${fmt(s.median, 2)}</strong><span>Medyan taban puan</span>
      <div><span>En düşük taban</span><b>${fmt(s.min)}</b></div>
      <div><span>Yerleşen / kontenjan</span><b>${nf(s.placed)} / ${nf(s.seats)}</b></div>
      ${score == null ? '' : `<div><span>Tabanı geçtiğin veya eşitlediğin</span><b>${nf(atScore)} / ${nf(scored)}</b></div>`}`;
    chart(base, score);
    results = filtered;
    el('Found').textContent = nf(results.length) + ' program';
    el('Csv').disabled = !results.length;
    limit = batch;
    showRows();
  }
  function reset() {
    for (const key of ['City', 'Title', 'Q', 'Term']) set(key, '');
    el('Below').checked = false;
    draw();
  }
  function exportRows() {
    const rows = [
      [
        'Dönem',
        'Puan türü',
        'Program kodu',
        'Kurum',
        'Yer',
        'Unvan',
        'Kontenjan',
        'Yerleşen',
        'Boş',
        'Taban',
        'Tavan',
        'ÖSYM',
      ],
    ];
    for (const r of results)
      rows.push([
        r.term,
        pt,
        r.code,
        r.org,
        r.place,
        r.title,
        r.seats,
        r.placed,
        r.seats - r.placed,
        fmt(r.low),
        fmt(r.high),
        r.pdf + '#page=' + r.page,
      ]);
    const text = rows
      .map((r) =>
        r
          .map(
            (v) =>
              '"' +
              String(v)
                .replace(/^[=+@-]/, "'$&")
                .replaceAll('"', '""') +
              '"',
          )
          .join(';'),
      )
      .join('\r\n');
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob(['\ufeff', text], { type: 'text/csv;charset=utf-8' }));
    a.download = 'KPSS-' + pt + '-taban-puanlar.csv';
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 30000);
  }
  function bind() {
    el('Levels').onclick = (e) => {
      const v = e.target.closest('button')?.dataset.pt;
      if (v && v !== pt) change(v);
    };
    el('Status').onclick = (e) => {
      if (e.target.closest('button')) change(pt);
    };
    el('Profile').onclick = () => {
      useScore();
      draw();
    };
    el('Reset').onclick = reset;
    el('Csv').onclick = exportRows;
    el('More').onclick = () => {
      limit += batch;
      showRows(limit - batch);
    };
    for (const key of ['City', 'Title', 'Metric', 'Term', 'Sort', 'Below']) el(key).onchange = draw;
    for (const key of ['Q', 'Score'])
      el(key).oninput = () => {
        cancelAnimationFrame(frame);
        frame = requestAnimationFrame(draw);
      };
    el('Chart').onclick = (e) => {
      const term = e.target.closest('button')?.dataset.period;
      if (term) {
        set('Term', value('Term') === term ? '' : term);
        draw();
        el('Chart').querySelector(`[data-period="${term}"]`).focus({ preventScroll: true });
      }
    };
    el('Rows').onclick = (e) => {
      const b = e.target.closest('button');
      if (!b) return;
      if (b.hasAttribute('data-clear')) return reset();
      const r = results.find((x) => x.code === +b.dataset.similar && x.term === b.dataset.cycle);
      if (!r) return;
      set('Title', r.title);
      set('City', r.city);
      set('Term', '');
      set('Q', '');
      el('Below').checked = false;
      draw();
      el('Overview').scrollIntoView({ block: 'start' });
    };
  }
  function show(user) {
    if (profile === user) return;
    if (!profile) bind();
    profile = user;
    change(Object.keys(levels).find((t) => levels[t] === user.ogr) || pt || 'P3');
  }
  return { show, read, parse, stats, select, fmt, byTerm };
})();
if (typeof module !== 'undefined') module.exports = Taban;
