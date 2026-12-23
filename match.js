'use strict';

// Profil verileri yalnız tarayıcıda işlenir. Bir kadronun koşulları başka bir
// kadronun puanıyla birleştirilmez. Tercihler sadece sıralamayı etkiler.
const ProfileMatch = (() => {
  const levels = ['Lise', 'Önlisans', 'Lisans'];
  const level = (pt) => (pt === 'P94' ? 'Lise' : pt === 'P93' ? 'Önlisans' : pt ? 'Lisans' : '');
  const normalize = (value) =>
    String(value || '')
      .trim()
      .toLocaleLowerCase('tr')
      .replaceAll('ı', 'i')
      .normalize('NFD')
      .replace(/\p{M}/gu, '')
      .replace(/[\s-]+/g, ' ');
  const score = (v) => {
    const text = String(v ?? '')
      .trim()
      .replace(',', '.');
    return /^\d{1,3}(\.\d+)?$/.test(text) && +text <= 100 ? +text : null;
  };
  const rank = { ok: 2, bak: 1, no: 0 };
  const item = (k, a, t, kn) => ({ k, a, t, kn });
  const compare = (a, b) =>
    rank[b.k] - rank[a.k] || b.pref - a.pref || b.specific - a.specific || a.unknown - b.unknown;
  const format = (v) => String(v).replace('.', ',');

  // Bir ilandaki alternatif puan türlerinden tek başına yeterli olanı seç.
  function exam(req, scores) {
    const types = req.pt || [];
    const accepted = scores.filter((s) => types.includes(s.pt));
    const threshold = score(req.min);
    const rule = types.filter((t) => t !== '*').join(', ');
    if (!accepted.length) {
      if (types.includes('*') || !rule)
        return item(
          'bak',
          'Puan',
          'Puan türü net değil.' + (threshold === null ? '' : ' İlanda alt sınır ' + threshold + '.'),
        );
      if (!scores.length) return item('bak', 'Puan', rule + ' için puanını ekle.');
      return item('no', 'Puan', 'İstenen puan türü ' + rule + '. Profilinde bu tür yok.');
    }
    const best = accepted.reduce((a, b) => ((b.value ?? -1) > (a.value ?? -1) ? b : a));
    if (threshold === null)
      return item('bak', 'Puan', best.pt + ' kabul ediliyor. Taban puanı ve sıralama şartını doğrula.');
    if (best.value === null)
      return item('bak', 'Puan', best.pt + ' puanını ekle. Alt sınır ' + threshold + '.');
    const result = best.pt + ' puanın ' + format(best.value) + ', alt sınır ' + format(threshold) + '.';
    if (best.value >= threshold) return item('ok', 'Puan', result);
    if (accepted.some((s) => s.value === null)) return item('bak', 'Puan', result + ' Diğer puanını ekle.');
    return item('no', 'Puan', result + ' ' + format(+(threshold - best.value).toFixed(7)) + ' puan eksik.');
  }

  function education(options, p) {
    if (p.ogr && options.some((r) => r.o === p.ogr)) options = options.filter((r) => !r.o || r.o === p.ogr);
    const list = options.length ? options : [{}];
    const results = list.map((req) => {
      const required = req.o;
      const checks = [];
      if (required && req.pt?.some((t) => t !== '*' && level(t) !== required))
        return [item('bak', 'Öğrenim', 'Öğrenim düzeyi ve puan türü çelişiyor. Resmî metni kontrol et.')];
      if (!required || !levels.includes(required))
        checks.push(item('bak', 'Öğrenim', 'Mezuniyet düzeyini ilandan doğrula.'));
      else if (!p.ogr)
        checks.push(item('bak', 'Öğrenim', 'Bu seçenek ' + required + ' düzeyi için. Mezuniyetini ekle.'));
      else if (required === p.ogr) checks.push(item('ok', 'Öğrenim', required + ' düzeyi eşleşiyor.'));
      else if (levels.indexOf(p.ogr) > levels.indexOf(required))
        return [
          item('bak', 'Öğrenim', required + ' düzeyinde alım. Üst öğrenim ve puan şartını kontrol et.'),
        ];
      else return [item('no', 'Öğrenim', required + ' mezuniyeti isteniyor.')];
      checks.push(exam(req, p.scores));
      return checks;
    });
    const grade = (checks) =>
      checks.some((i) => i.k === 'no') ? 0 : checks.some((i) => i.k === 'bak') ? 1 : 2;
    return results.sort(
      (a, b) => grade(b) - grade(a) || Number(b[0].k === 'ok') - Number(a[0].k === 'ok'),
    )[0];
  }

  function personal(x, c, p, role) {
    const result = [],
      kn = c.kanit || {};
    if (c.yasMax || c.yasMin || c.dogumSonra) {
      const ref = (c.yasRef || x.bit || '').slice(0, 10);
      const rule = [
        c.yasMin && 'En az ' + c.yasMin + ' yaş',
        c.yasMax && c.yasMax + ' yaşını doldurmamış olmak',
        c.dogumSonra && c.dogumSonra + ' veya sonrasında doğmak',
      ]
        .filter(Boolean)
        .join(' · ');
      if (!p.dogum) result.push(item('bak', 'Yaş', rule + '. Doğum tarihini ekleyebilirsin.', kn.yas));
      else if (!/^\d{4}-\d{2}-\d{2}$/.test(ref))
        result.push(item('bak', 'Yaş', 'Yaşın hesaplanacağı tarihi kontrol et.', kn.yas));
      else {
        const age =
          Number(ref.slice(0, 4)) - Number(p.dogum.slice(0, 4)) - Number(ref.slice(5) < p.dogum.slice(5));
        const fails =
          (c.dogumSonra && p.dogum < c.dogumSonra) ||
          (c.yasMax && age >= c.yasMax) ||
          (c.yasMin && age < c.yasMin);
        const uncertain =
          !c.yasRef && !c.dogumSonra && /sınavın|sınav tarihi|ilan tarihi|ocak ayı/i.test(kn.yas || '');
        result.push(
          item(
            uncertain ? 'bak' : fails ? 'no' : 'ok',
            'Yaş',
            rule +
              '. ' +
              (uncertain
                ? 'Esas alınan tarihi doğrula.'
                : ref.split('-').reverse().join('.') + ' tarihinde yaşın ' + age + '.'),
            kn.yas,
          ),
        );
      }
    }
    const majors = c.bolum || [];
    if (x.tur === 'Merkezi yerleştirme' || x.tur?.startsWith('Öğretmen'))
      result.push(item('bak', 'Alan', 'Alan ve nitelik kodlarını kılavuzdan kontrol et.'));
    else if (c.bolumAcik && !c.bolumKismi)
      result.push(item('ok', 'Bölüm', 'Özette her bölümden başvuru kabul ediliyor.'));
    else if (majors.length) {
      const hit = majors.some((b) => normalize(b) === p.major || (p.group && b === '#' + p.group));
      const partial = c.bolumKismi || c.bolumAcik || p.ogr === 'Lise';
      const k =
        partial || !p.major
          ? 'bak'
          : hit
            ? 'ok'
            : p.known && (role || x.tur?.startsWith('Uzman'))
              ? 'no'
              : 'bak';
      const text = !p.major
        ? 'Bölümünü ekle.'
        : hit
          ? partial
            ? 'Bölümün geçiyor. İlgili kadroyu doğrula.'
            : 'Bölümün veya bölüm grubun listede.'
          : !p.known
            ? 'Bölüm adını listeden doğrula.'
            : 'Bölümün özette yer almıyor.';
      result.push(item(k, 'Bölüm', text, kn.bolum));
    } else result.push(item('bak', 'Bölüm', 'Bölüm şartı özette belirtilmemiş.'));
    if (c.ehliyet) {
      const license = c.ehliyet === 'var' ? 'Sürücü belgesi' : c.ehliyet + ' sınıfı ehliyet';
      const uncertain =
        c.ehliyetKismi || !p.ehl || (role && /pozisyonları için|kadroları için/i.test(kn.ehliyet || ''));
      const k = uncertain
        ? 'bak'
        : p.ehl === 'yok'
          ? 'no'
          : p.ehl === c.ehliyet || c.ehliyet === 'var'
            ? 'ok'
            : 'bak';
      result.push(
        item(
          k,
          'Ehliyet',
          license +
            (c.ehliyetKismi ? ' bazı kadrolarda isteniyor.' : ' isteniyor.') +
            (k === 'bak' ? ' Kadroyu ve belge sınıfını doğrula.' : ''),
          kn.ehliyet,
        ),
      );
    }
    if (c.cinsiyet) {
      const label = c.cinsiyet === 'erkek' ? 'erkek' : 'kadın';
      const uncertain =
        !p.cins || c.cinsiyetKismi || (kn.cinsiyet && !normalize(kn.cinsiyet).includes(normalize(label)));
      result.push(
        item(
          uncertain ? 'bak' : p.cins === c.cinsiyet ? 'ok' : 'no',
          'Cinsiyet',
          (c.cinsiyetKismi ? 'Bazı kadrolarda ' : 'Özette ') + label + ' aday şartı var.',
          kn.cinsiyet,
        ),
      );
    }
    return result;
  }

  function create(profile, departments = []) {
    const p = { ...profile };
    p.scores = (p.scores || []).map((s) => ({ pt: s.pt, value: score(s.value) }));
    p.ogr = p.ogr || level(p.scores[0]?.pt);
    p.major = normalize(p.bolum);
    const dep = departments.find((d) => normalize(d.ad) === p.major);
    p.known = !!dep;
    p.group = dep?.grup;
    const cities = new Set(p.cities || []);
    const words = (p.words || '').split(',').map(normalize).filter(Boolean);
    const cache = new WeakMap();
    function evaluate(x, role) {
      const common = x.kosul || {},
        local = role?.kosul || {};
      const c = { ...common, ...local, kanit: { ...common.kanit, ...local.kanit } };
      // Bir kadronun kendi şartı varsa ilan genelindeki karma listeyi miras almasın.
      for (const key of ['bolum', 'ehliyet', 'cinsiyet']) {
        if (local[key] || (key === 'bolum' && local.bolumAcik)) {
          c.kanit[key] = local.kanit?.[key];
          c[key + 'Kismi'] = local[key + 'Kismi'];
          if (key === 'bolum') {
            c.bolumAcik = local.bolumAcik;
            c.bolum = local.bolum;
          }
        } else if (role && (common[key] || (key === 'bolum' && common.bolumAcik))) c[key + 'Kismi'] = true;
      }
      let options = x.req || [];
      if (role) {
        const specific = role.o || role.pt?.length || role.min != null;
        if (specific) options = [{ o: role.o, pt: role.pt || [], min: role.min }];
        else options = [];
      }
      const it = [...education(options, p), ...personal(x, c, p, !!role)];
      if (x.iptal) it.unshift(item('bak', 'Duyuru', 'İptal duyurusu var. Etkilenen kadroları kontrol et.'));
      const prefs = [];
      if (cities.has(x.il)) prefs.push(x.il);
      const title = normalize(role?.ad || x.unvan);
      const word = words.find((w) => title.includes(w));
      if (word) prefs.push('Unvan tercihin');
      const unknown = it.filter((i) => i.k === 'bak').length;
      const k = it.some((i) => i.k === 'no') ? 'no' : unknown ? 'bak' : 'ok';
      const specific =
        Number(it.some((i) => i.a === 'Puan' && i.k === 'ok')) * 2 +
        Number(it.some((i) => i.a === 'Bölüm' && i.k === 'ok' && !c.bolumAcik));
      return { role, it, k, unknown, prefs, pref: prefs.length, specific };
    }
    return (x) => {
      if (!cache.has(x)) {
        const rows = x.kadrolar?.length
          ? x.kadrolar.map((r) => evaluate(x, r)).sort(compare)
          : [evaluate(x)];
        cache.set(x, { ...rows[0], rows, count: rows.filter((row) => row.k === 'ok').length });
      }
      return cache.get(x);
    };
  }
  return { create, compare, level, score, normalize };
})();
if (typeof module !== 'undefined') module.exports = ProfileMatch;
