/* SearchMetricly core — pure, dependency-free, testable in browser + Node.
   All analysis runs locally. No data leaves the device. */
(function (root, factory) {
  const api = factory();
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  root.SMCore = api;
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  const MAX_BYTES = 25 * 1024 * 1024; // 25 MB guard
  const MAX_ROWS = 200000;

  // --- CSV parsing (RFC4180-ish: quotes, escaped quotes, CRLF, , ; \t delimiters) ---
  function detectDelimiter(headerLine) {
    const counts = { ',': 0, ';': 0, '\t': 0 };
    let inQ = false;
    for (const ch of headerLine) {
      if (ch === '"') inQ = !inQ;
      else if (!inQ && counts[ch] !== undefined) counts[ch]++;
    }
    return Object.entries(counts).sort((a, b) => b[1] - a[1])[0][0];
  }
  function parseCSV(text) {
    if (typeof text !== 'string' || !text.trim()) throw new Error('The file is empty.');
    if (text.length > MAX_BYTES) throw new Error('File is larger than 25 MB. Split the export and try again.');
    text = text.replace(/^\uFEFF/, '');
    const firstLine = text.slice(0, text.search(/\r?\n/) === -1 ? text.length : text.search(/\r?\n/));
    const delim = detectDelimiter(firstLine);
    const rows = []; let row = [], field = '', inQ = false;
    for (let i = 0; i < text.length; i++) {
      const c = text[i], n = text[i + 1];
      if (inQ) {
        if (c === '"' && n === '"') { field += '"'; i++; }
        else if (c === '"') inQ = false;
        else field += c;
      } else if (c === '"') inQ = true;
      else if (c === delim) { row.push(field); field = ''; }
      else if (c === '\n' || c === '\r') {
        if (c === '\r' && n === '\n') i++;
        row.push(field); field = '';
        if (row.some(v => v.trim() !== '')) rows.push(row);
        row = [];
        if (rows.length > MAX_ROWS + 1) throw new Error('More than 200,000 rows. Narrow the date range or split the export.');
      } else field += c;
    }
    row.push(field);
    if (row.some(v => v.trim() !== '')) rows.push(row);
    if (rows.length < 2) throw new Error('No data rows found under the header.');
    const headers = rows[0].map(h => h.trim());
    return { headers, records: rows.slice(1).map(r => Object.fromEntries(headers.map((h, i) => [h, (r[i] ?? '').trim()]))) };
  }

  const ALIASES = {
    query: ['query', 'queries', 'top queries', 'keyword', 'keywords', 'search query'],
    page: ['page', 'pages', 'top pages', 'url', 'landing page', 'address'],
    clicks: ['clicks', 'click'],
    impressions: ['impressions', 'impression', 'impr.'],
    ctr: ['ctr', 'click through rate', 'click-through rate'],
    position: ['position', 'average position', 'avg. position', 'avg position', 'rank'],
    date: ['date', 'day'],
    country: ['country'], device: ['device'],
  };
  function mapColumns(headers) {
    const lower = headers.map(h => h.toLowerCase().trim());
    const map = {};
    for (const [key, names] of Object.entries(ALIASES)) {
      const idx = lower.findIndex(h => names.includes(h));
      if (idx !== -1) map[key] = headers[idx];
    }
    return map;
  }
  function num(v) {
    if (v === null || v === undefined || v === '') return null;
    const s = String(v).replace(/[,%\s]/g, '');
    const n = Number(s);
    return Number.isFinite(n) ? n : null;
  }
  function normalize(records, map) {
    const out = []; let skipped = 0;
    for (const r of records) {
      const clicks = num(r[map.clicks]), impressions = num(r[map.impressions]);
      let ctr = map.ctr ? num(r[map.ctr]) : null;
      if (ctr !== null && String(r[map.ctr]).includes('%')) ctr = ctr / 100;
      else if (ctr !== null && ctr > 1) ctr = ctr / 100; // "4.2" means 4.2%
      if (ctr === null && clicks !== null && impressions > 0) ctr = clicks / impressions;
      const position = map.position ? num(r[map.position]) : null;
      const label = (map.query && r[map.query]) || (map.page && r[map.page]) || '';
      if (!label && clicks === null && impressions === null) { skipped++; continue; }
      out.push({
        query: map.query ? r[map.query] : '', page: map.page ? r[map.page] : '',
        label, clicks: clicks ?? 0, impressions: impressions ?? 0,
        ctr: ctr ?? 0, position,
        date: map.date ? r[map.date] : '', country: map.country ? r[map.country] : '',
        device: map.device ? r[map.device] : '',
      });
    }
    return { rows: out, skipped };
  }
  function analyzeCSV(text) {
    const { headers, records } = parseCSV(text);
    const map = mapColumns(headers);
    const missing = ['clicks', 'impressions'].filter(k => !map[k]);
    if (!map.query && !map.page) missing.push('query or page');
    if (missing.length) throw new Error('Missing required column(s): ' + missing.join(', ') +
      '. Found: ' + headers.join(', ') + '. Export Queries or Pages from Search Console Performance.');
    const { rows, skipped } = normalize(records, map);
    if (!rows.length) throw new Error('No usable rows. Check the export contains clicks and impressions.');
    return { headers, map, rows, skipped, summary: summarize(rows) };
  }
  function summarize(rows) {
    const clicks = rows.reduce((s, r) => s + r.clicks, 0);
    const impressions = rows.reduce((s, r) => s + r.impressions, 0);
    const posRows = rows.filter(r => r.position !== null && r.impressions > 0);
    const weightedPosition = posRows.length
      ? posRows.reduce((s, r) => s + r.position * r.impressions, 0) / posRows.reduce((s, r) => s + r.impressions, 0)
      : null;
    return { rows: rows.length, clicks, impressions, ctr: impressions ? clicks / impressions : 0, weightedPosition };
  }

  /* Transparent internal CTR baseline by position bucket.
     This is a heuristic for prioritisation ONLY — not Google data, not a promise. */
  function expectedCTR(position) {
    if (position === null || position === undefined) return null;
    const table = [[1, .28], [2, .15], [3, .11], [4, .08], [5, .06], [6, .05], [7, .04], [8, .035], [9, .03], [10, .025], [20, .012], [50, .005]];
    for (const [max, v] of table) if (position <= max) return v;
    return .002;
  }

  function strikingDistance(rows, opts = {}) {
    const minImpr = opts.minImpressions ?? 50;
    return rows.filter(r => r.position !== null && r.position >= 4 && r.position <= 20 && r.impressions >= minImpr)
      .map(r => {
        const exp = expectedCTR(Math.max(1, Math.round(r.position) - 3));
        const potential = Math.max(0, Math.round(r.impressions * (exp ?? 0)) - r.clicks);
        const cls = r.position <= 10 ? 'Page 1 push' : r.position <= 15 ? 'Near page 1' : 'Page 2 opportunity';
        return { ...r, classification: cls, potentialClicks: potential,
          action: r.position <= 10
            ? 'Strengthen the page: match intent, improve title/H1, add internal links with relevant anchors.'
            : 'Expand or improve the matching content, then add internal links from related pages.' };
      })
      .sort((a, b) => b.potentialClicks - a.potentialClicks || b.impressions - a.impressions);
  }

  function lowCTR(rows, opts = {}) {
    const minImpr = opts.minImpressions ?? 200;
    return rows.filter(r => r.impressions >= minImpr && r.position !== null && r.position <= 20)
      .map(r => {
        const exp = expectedCTR(r.position);
        const gap = exp - r.ctr;
        return { ...r, expectedCTR: exp, ctrGap: gap,
          missedClicks: Math.max(0, Math.round(r.impressions * gap)),
          action: 'Review title and meta description against search intent. Make the benefit specific; do not stuff keywords. A rewrite does not guarantee higher CTR.' };
      })
      .filter(r => r.ctrGap > 0.005)
      .sort((a, b) => b.missedClicks - a.missedClicks);
  }

  function keywordOpportunities(rows, opts = {}) {
    const minImpr = opts.minImpressions ?? 50;
    const maxImpr = Math.max(1, ...rows.map(r => r.impressions));
    return rows.filter(r => r.impressions >= minImpr)
      .map(r => {
        // Disclosed score 0-100: demand 40 + position headroom 35 + CTR headroom 25
        const demand = 40 * Math.log10(1 + r.impressions) / Math.log10(1 + maxImpr);
        const pos = r.position === null ? 10 : r.position <= 3 ? 5 : r.position <= 10 ? 35 : r.position <= 20 ? 28 : r.position <= 50 ? 15 : 5;
        const exp = expectedCTR(r.position) ?? 0;
        const ctrHead = exp > 0 ? 25 * Math.min(1, Math.max(0, (exp - r.ctr) / exp)) : 0;
        const score = Math.round(demand + pos + ctrHead);
        const type = r.position !== null && r.position >= 4 && r.position <= 20 ? 'Striking distance'
          : r.ctr < (exp || 0) * 0.6 && r.impressions >= 200 ? 'Low CTR'
          : r.clicks === 0 ? 'Impressions, no clicks' : 'Grow winner';
        return { ...r, score, type,
          action: type === 'Grow winner' ? 'Protect and expand: refresh content, add supporting sections and internal links.'
            : type === 'Low CTR' ? 'Improve title/meta match to intent, then measure over a full period.'
            : 'Improve content depth and internal linking for this query.' };
      })
      .sort((a, b) => b.score - a.score || b.impressions - a.impressions);
  }

  function overlaps(rows) {
    // Same query appearing for multiple pages (needs query+page export)
    const byQuery = new Map();
    for (const r of rows) {
      if (!r.query || !r.page) continue;
      if (!byQuery.has(r.query)) byQuery.set(r.query, new Map());
      const m = byQuery.get(r.query);
      const cur = m.get(r.page) || { page: r.page, clicks: 0, impressions: 0 };
      cur.clicks += r.clicks; cur.impressions += r.impressions; m.set(r.page, cur);
    }
    return [...byQuery.entries()].filter(([, m]) => m.size > 1)
      .map(([query, m]) => ({ query, pages: [...m.values()].sort((a, b) => b.impressions - a.impressions) }))
      .sort((a, b) => b.pages.reduce((s, p) => s + p.impressions, 0) - a.pages.reduce((s, p) => s + p.impressions, 0));
  }

  function contentCheck(input) {
    const { keyword = '', title = '', meta = '', headings = '', content = '', internalLinks = 0 } = input;
    const checks = []; const kw = keyword.trim().toLowerCase();
    const words = content.trim() ? content.trim().split(/\s+/).length : 0;
    const add = (name, status, detail) => checks.push({ name, status, detail });
    const kwWords = kw.split(/[^a-z0-9]+/).filter(w => w.length > 2);
    const kwMatch = text => { const t = String(text).toLowerCase();
      if (kw && t.includes(kw)) return 'exact';
      if (!kwWords.length) return 'none';
      const hit = kwWords.filter(w => t.includes(w)).length;
      return hit / kwWords.length >= 0.6 ? 'partial' : 'none'; };
    add('Target keyword set', kw ? 'pass' : 'fail', kw ? `"${keyword}"` : 'Add one primary keyword per page.');
    add('Title length', title.length >= 30 && title.length <= 60 ? 'pass' : title ? 'warn' : 'fail',
      `${title.length} characters. Aim roughly 30–60 so it is less likely to be truncated; Google may rewrite titles.`);
    add('Keyword in title', kwMatch(title) !== 'none' ? 'pass' : 'warn',
      kwMatch(title) === 'partial' ? 'Most keyword words appear in the title — that counts; exact match is not required.'
        : 'Use it naturally, ideally early. Exact match is not required.');
    add('Meta description length', meta.length >= 120 && meta.length <= 160 ? 'pass' : meta ? 'warn' : 'fail',
      `${meta.length} characters. Aim roughly 120–160 with a specific benefit and call to action.`);
    add('Keyword in meta', kwMatch(meta) !== 'none' ? 'pass' : 'warn', 'Helps relevance signaling; write for the click, not stuffing.');
    const hs = headings.split('\n').map(s => s.trim()).filter(Boolean);
    add('Headings present', hs.length >= 3 ? 'pass' : hs.length ? 'warn' : 'fail',
      `${hs.length} heading(s) supplied. Use one H1 and descriptive H2/H3s that mirror subtopics.`);
    add('Keyword in a heading', hs.some(h => kwMatch(h) !== 'none') ? 'pass' : 'warn', 'At least one heading should reflect the main topic naturally.');
    add('Content depth', words >= 800 ? 'pass' : words >= 300 ? 'warn' : 'fail',
      `${words} words supplied. Depth should match intent — there is no magic word count.`);
    const kwCount = kw && content ? (content.toLowerCase().split(kw).length - 1) : 0;
    const density = words && kw ? (kwCount * kw.split(/\s+/).length / words) * 100 : 0;
    add('Keyword density', density > 3 ? 'warn' : 'pass',
      `${density.toFixed(2)}% (${kwCount} mentions). Above ~3% usually reads as stuffing; use synonyms and entities.`);
    add('Internal links', Number(internalLinks) >= 3 ? 'pass' : Number(internalLinks) > 0 ? 'warn' : 'fail',
      `${internalLinks || 0} internal link(s) declared. Link from relevant pages with descriptive anchors.`);
    const score = Math.round(checks.reduce((s, c) => s + (c.status === 'pass' ? 10 : c.status === 'warn' ? 5 : 0), 0) / checks.length * 10);
    return { checks, score, words };
  }

  function toCSV(rows, columns) {
    const esc = v => { const s = String(v ?? ''); return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
    return [columns.map(c => esc(c.label)).join(','),
      ...rows.map(r => columns.map(c => esc(typeof c.value === 'function' ? c.value(r) : r[c.value])).join(','))].join('\n');
  }

  const DEMO_CSV = [
    'Query,Clicks,Impressions,CTR,Position',
    'how to export search console data,412,9800,4.2%,6.4',
    'striking distance keywords,188,7200,2.6%,8.1',
    'low ctr pages seo,96,5400,1.8%,5.2',
    'google search console csv export,640,11200,5.7%,4.3',
    'seo reporting template,54,3900,1.4%,11.6',
    'keyword opportunity finder,121,4600,2.6%,9.4',
    'average position meaning,230,6100,3.8%,7.0',
    'improve organic ctr,88,4800,1.8%,6.9',
    'search console performance report,305,8900,3.4%,5.8',
    'content optimization checklist,47,3100,1.5%,13.2',
    'technical seo audit checklist,260,7700,3.4%,6.1',
    'free seo tools for bloggers,175,10200,1.7%,9.9',
  ].join('\n');

  return { parseCSV, mapColumns, analyzeCSV, summarize, expectedCTR, strikingDistance,
    lowCTR, keywordOpportunities, overlaps, contentCheck, toCSV, DEMO_CSV, MAX_BYTES };
});
