/* SearchMetricly UI — local-first. Uploaded files never leave the browser. */
(function () {
  'use strict';
  const C = window.SMCore;
  const $ = (s, el) => (el || document).querySelector(s);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = n => Number(n || 0).toLocaleString('en-US');
  const pct = n => (Number(n || 0) * 100).toFixed(2) + '%';
  const pos = n => n === null || n === undefined ? '—' : Number(n).toFixed(1);

  // Mobile nav + year
  const toggle = $('.nav-toggle'), nav = $('.nav-links');
  if (toggle && nav) toggle.addEventListener('click', () => {
    const open = nav.classList.toggle('open');
    toggle.setAttribute('aria-expanded', open);
  });
  document.querySelectorAll('[data-year]').forEach(e => e.textContent = new Date().getFullYear());

  // Optional integrations: only load when the site owner sets real IDs in config.js
  const cfg = window.SM_CONFIG || {};
  if (cfg.gaMeasurementId) {
    const s = document.createElement('script'); s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(cfg.gaMeasurementId);
    document.head.appendChild(s);
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { dataLayer.push(arguments); };
    gtag('js', new Date()); gtag('config', cfg.gaMeasurementId, { anonymize_ip: true });
  }
  if (cfg.adsenseClientId) {
    const s = document.createElement('script'); s.async = true; s.crossOrigin = 'anonymous';
    s.src = 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=' + encodeURIComponent(cfg.adsenseClientId);
    document.head.appendChild(s);
  }

  function download(name, text) {
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([text], { type: 'text/csv;charset=utf-8' }));
    a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  }
  function drawChart(canvas, rows) {
    if (!canvas) return;
    const top = rows.slice(0, 8); if (!top.length) return;
    const dpr = window.devicePixelRatio || 1, W = canvas.clientWidth || 720, H = 280;
    canvas.width = W * dpr; canvas.height = H * dpr; canvas.style.height = H + 'px';
    const ctx = canvas.getContext('2d'); ctx.scale(dpr, dpr);
    const max = Math.max(...top.map(r => r.impressions), 1), bw = (W - 40) / top.length;
    ctx.fillStyle = '#8ea2c9'; ctx.font = '11px system-ui';
    top.forEach((r, i) => {
      const h = (H - 110) * r.impressions / max, x = 20 + i * bw;
      ctx.fillStyle = '#2f6bff'; ctx.fillRect(x + 4, H - 90 - h, bw - 10, h);
      ctx.fillStyle = '#22c3aa';
      const ch = (H - 110) * r.clicks / max; ctx.fillRect(x + 4, H - 90 - ch, bw - 10, ch);
      ctx.fillStyle = '#c7d2e8';
      ctx.save(); ctx.translate(x + bw / 2, H - 82); ctx.rotate(-0.6); ctx.textAlign = 'right';
      const lab = String(r.label); ctx.fillText(lab.length > 26 ? lab.slice(0, 25) + '…' : lab, 0, 0); ctx.restore();
    });
    ctx.fillStyle = '#8ea2c9'; ctx.fillText('Impressions (blue) with clicks (teal), top 8 by impressions', 20, 16);
  }

  const COLS = {
    base: [
      { label: 'Query / Page', value: 'label' }, { label: 'Clicks', value: 'clicks' },
      { label: 'Impressions', value: 'impressions' }, { label: 'CTR', value: r => pct(r.ctr) },
      { label: 'Avg position', value: r => pos(r.position) }],
  };

  function renderTool(root, tool, data, isDemo) {
    const s = data.summary;
    let rows, extraCols = [], note = '';
    if (tool === 'striking') { rows = C.strikingDistance(data.rows);
      extraCols = [{ label: 'Class', value: 'classification' }, { label: 'Potential clicks*', value: 'potentialClicks' }, { label: 'Suggested action', value: 'action' }];
      note = 'Criteria: average position 4–20 and at least 50 impressions. *Potential clicks estimates moving up 3 positions using our disclosed CTR baseline — an estimate for prioritising, not a forecast.'; }
    else if (tool === 'lowctr') { rows = C.lowCTR(data.rows);
      extraCols = [{ label: 'Expected CTR*', value: r => pct(r.expectedCTR) }, { label: 'CTR gap', value: r => pct(r.ctrGap) }, { label: 'Missed clicks*', value: 'missedClicks' }, { label: 'Suggested action', value: 'action' }];
      note = 'Criteria: at least 200 impressions, position 1–20, CTR more than 0.5 points below our internal position baseline. *Baseline is a transparent heuristic, not Google data. No title change guarantees higher CTR.'; }
    else if (tool === 'opportunities') { rows = C.keywordOpportunities(data.rows);
      extraCols = [{ label: 'Score /100', value: 'score' }, { label: 'Type', value: 'type' }, { label: 'Suggested action', value: 'action' }];
      note = 'Score = demand (40, log-scaled impressions) + position headroom (35) + CTR headroom vs baseline (25). No live search-volume data is used or claimed.'; }
    else { rows = [...data.rows].sort((a, b) => b.impressions - a.impressions);
      note = 'CTR is clicks ÷ impressions. Average position is impression-weighted across rows. Verify totals in Search Console — exports can be sampled or filtered.'; }
    const cols = COLS.base.concat(extraCols);
    const shown = rows.slice(0, 200);
    root.innerHTML =
      (isDemo ? '<p class="demo-banner"><strong>Demo data</strong> — synthetic example rows so you can see the report. Upload your own export for real results.</p>' : '') +
      '<div class="stat-grid">' +
      [['Rows analyzed', fmt(s.rows)], ['Clicks', fmt(s.clicks)], ['Impressions', fmt(s.impressions)],
       ['Overall CTR', pct(s.ctr)], ['Weighted avg position', pos(s.weightedPosition)], ['Opportunities shown', fmt(rows.length)]]
        .map(([k, v]) => '<div class="stat"><span>' + k + '</span><strong>' + v + '</strong></div>').join('') + '</div>' +
      '<canvas class="chart" aria-label="Bar chart of top rows by impressions and clicks"></canvas>' +
      '<div class="tool-actions"><label>Filter <input type="search" class="filter" placeholder="Type to filter rows…"></label>' +
      '<button type="button" class="btn btn-ghost export">Export results (CSV)</button></div>' +
      '<p class="note">' + esc(note) + (data.skipped ? ' Skipped ' + data.skipped + ' unusable row(s).' : '') + '</p>' +
      '<div class="table-wrap"><table><thead><tr>' + cols.map(c => '<th>' + esc(c.label) + '</th>').join('') + '</tr></thead><tbody>' +
      (shown.length ? shown.map(r => '<tr>' + cols.map(c => '<td>' + esc(typeof c.value === 'function' ? c.value(r) : r[c.value]) + '</td>').join('') + '</tr>').join('')
        : '<tr><td colspan="' + cols.length + '">No rows match this tool\'s criteria in your file. Try a longer date range or lower-traffic export.</td></tr>') +
      '</tbody></table></div>' +
      (rows.length > shown.length ? '<p class="note">Showing first 200 rows. Export the CSV for the full list.</p>' : '');
    drawChart($('.chart', root), [...data.rows].sort((a, b) => b.impressions - a.impressions));
    $('.export', root).addEventListener('click', () => download('searchmetricly-' + tool + '.csv', C.toCSV(rows, cols)));
    $('.filter', root).addEventListener('input', e => {
      const q = e.target.value.toLowerCase();
      root.querySelectorAll('tbody tr').forEach(tr => tr.style.display = tr.textContent.toLowerCase().includes(q) ? '' : 'none');
    });
    const ov = C.overlaps(data.rows);
    if (ov.length) root.insertAdjacentHTML('beforeend',
      '<h3>Possible query overlap</h3><p class="note">These queries appear for more than one page in your export. Overlap is not automatically cannibalisation — check intent before merging anything.</p><ul>' +
      ov.slice(0, 10).map(o => '<li><strong>' + esc(o.query) + '</strong>: ' + o.pages.map(p => esc(p.page) + ' (' + fmt(p.impressions) + ' impr.)').join(' · ') + '</li>').join('') + '</ul>');
  }

  document.querySelectorAll('[data-tool]').forEach(section => {
    const tool = section.dataset.tool, out = $('.tool-output', section), err = $('.tool-error', section);
    const show = (text, isDemo) => {
      err.textContent = '';
      try { renderTool(out, tool, C.analyzeCSV(text), isDemo); out.scrollIntoView({ behavior: 'smooth', block: 'start' }); }
      catch (e) { err.textContent = e.message; out.innerHTML = ''; }
    };
    const file = $('input[type=file]', section);
    if (file) file.addEventListener('change', () => {
      const f = file.files[0]; if (!f) return;
      if (f.size > C.MAX_BYTES) { err.textContent = 'File is larger than 25 MB. Split the export and try again.'; return; }
      if (!/\.csv$/i.test(f.name)) { err.textContent = 'Please choose a .csv export from Search Console.'; return; }
      f.text().then(t => show(t, false)).catch(() => err.textContent = 'Could not read that file in your browser.');
    });
    const demo = $('.demo-btn', section);
    if (demo) demo.addEventListener('click', () => show(C.DEMO_CSV, true));
    const drop = $('.dropzone', section);
    if (drop) {
      ['dragover', 'dragleave', 'drop'].forEach(ev => drop.addEventListener(ev, e => {
        e.preventDefault(); drop.classList.toggle('drag', ev === 'dragover');
        if (ev === 'drop' && e.dataTransfer.files[0]) { file.files = e.dataTransfer.files; file.dispatchEvent(new Event('change')); }
      }));
    }
  });

  // Content Optimization Assistant
  const form = $('#content-form');
  if (form) form.addEventListener('submit', e => {
    e.preventDefault();
    const fd = new FormData(form);
    const res = C.contentCheck({ keyword: fd.get('keyword'), title: fd.get('title'), meta: fd.get('meta'),
      headings: fd.get('headings'), content: fd.get('content'), internalLinks: fd.get('internalLinks') });
    $('#content-output').innerHTML = '<div class="stat-grid"><div class="stat"><span>Checklist score</span><strong>' +
      res.score + '/100</strong></div><div class="stat"><span>Words supplied</span><strong>' + fmt(res.words) +
      '</strong></div></div><p class="note">A checklist score, not a ranking prediction. Nothing you paste is uploaded — analysis runs in your browser. We do not crawl your site.</p>' +
      '<div class="table-wrap"><table><thead><tr><th>Check</th><th>Status</th><th>Detail</th></tr></thead><tbody>' +
      res.checks.map(c => '<tr><td>' + esc(c.name) + '</td><td><span class="badge ' + c.status + '">' + c.status + '</span></td><td>' + esc(c.detail) + '</td></tr>').join('') +
      '</tbody></table></div>';
  });

  // Contact form: no backend — compose a mailto so nothing is silently lost
  const contact = $('#contact-form');
  if (contact) contact.addEventListener('submit', e => {
    e.preventDefault();
    const fd = new FormData(contact);
    const to = (window.SM_CONFIG || {}).contactEmail || '';
    const msg = $('#contact-msg');
    if (!to) { msg.textContent = 'Contact email is not configured yet by the site owner. See docs/LAUNCH.md in the project to set it.'; return; }
    location.href = 'mailto:' + to + '?subject=' + encodeURIComponent('SearchMetricly: ' + fd.get('subject')) +
      '&body=' + encodeURIComponent(fd.get('message') + '\n\n— ' + fd.get('name') + ' (' + fd.get('email') + ')');
  });
})();
