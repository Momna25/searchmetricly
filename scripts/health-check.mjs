#!/usr/bin/env node
/* Daily/weekly/monthly site health check. Usage:
   SITE_URL=https://your-domain node scripts/health-check.mjs [daily|weekly|monthly]
   Writes reports/<date>-<mode>.md. Exits non-zero if a critical check fails.
   Route list is derived from the live sitemap so new pages are covered
   automatically. Every sitemap URL is requested WITHOUT following redirects:
   Cloudflare Pages 308-redirects *.html to clean URLs, and a check that
   follows redirects reports 200 while hiding a canonical/sitemap/internal
   link that still points at the redirecting form.
   No data is invented: unreachable/unconfigured sources are reported as such. */
import { mkdirSync, writeFileSync } from 'node:fs';
const mode = process.argv[2] || 'daily';
const base = (process.env.SITE_URL || '').replace(/\/$/, '');
const date = new Date().toISOString().slice(0, 10);
const lines = [`SEARCHMETRICLY — ${mode.toUpperCase()} REPORT`, `Date: ${date}`, ''];
let failures = 0;

async function fetchNoRedirect(url) {
  const t0 = Date.now();
  const r = await fetch(url, { redirect: 'manual', signal: AbortSignal.timeout(20000) });
  const text = await r.text();
  return { status: r.status, location: r.headers.get('location') || '', text, ms: Date.now() - t0 };
}

if (!base) {
  lines.push('1. Website status: Data unavailable — SITE_URL is not set (site not deployed yet).');
  lines.push('16. Human approval required: deploy the site and set SITE_URL (see docs/LAUNCH.md).');
} else {
  const results = [];
  let locs = [];
  try {
    const sm = await fetchNoRedirect(base + '/sitemap.xml');
    if (sm.status !== 200) { failures++; lines.push(`ISSUE: /sitemap.xml — HTTP ${sm.status}${sm.location ? ' -> ' + sm.location : ''}`); }
    locs = [...sm.text.matchAll(/<loc>([^<]+)<\/loc>/g)].map(m => m[1].trim());
    lines.push(`Sitemap URLs listed: ${locs.length}`);
    if (!locs.length) { failures++; lines.push('ISSUE: sitemap lists no URLs.'); }
    const robots = await fetchNoRedirect(base + '/robots.txt');
    if (robots.status !== 200) { failures++; lines.push(`ISSUE: /robots.txt — HTTP ${robots.status}`); }
    if (!robots.text.includes('sitemap.xml')) { failures++; lines.push('ISSUE: robots.txt does not reference the sitemap.'); }
    results.push(`- /sitemap.xml — ${sm.status}, ${sm.ms}ms — ${sm.status === 200 ? 'ok' : 'ISSUES: see above'}`);
    results.push(`- /robots.txt — ${robots.status}, ${robots.ms}ms — ${robots.status === 200 ? 'ok' : 'ISSUES: see above'}`);
  } catch (e) { failures++; lines.push('ISSUE: sitemap/robots check failed: ' + e.message); }

  for (const url of locs) {
    const p = url.startsWith(base) ? (url.slice(base.length) || '/') : url;
    try {
      const { status, location, text, ms } = await fetchNoRedirect(url);
      const issues = [];
      if (status !== 200) issues.push(`HTTP ${status}${location ? ' -> ' + location : ''} (advertised URL must be final, non-redirecting)`);
      if (url.endsWith('.html')) issues.push('sitemap URL uses redirecting .html form');
      if (status === 200) {
        if (!/<title>[^<]{10,}<\/title>/.test(text)) issues.push('missing/short title');
        if (!/name="description"/.test(text)) issues.push('missing meta description');
        const canon = (text.match(/rel="canonical" href="([^"]+)"/) || [])[1] || '';
        if (!canon) issues.push('missing canonical');
        else if (canon !== url) issues.push(`canonical mismatch: ${canon} != sitemap URL ${url}`);
        if ((text.match(/<h1[\s>]/g) || []).length !== 1) issues.push('H1 count != 1');
        // Internal links must use the final clean form, not *.html.
        const badLinks = [...new Set([...text.matchAll(/href="([^"]+)"/g)].map(m => m[1])
          .filter(h => (h.startsWith('/') && !h.startsWith('//')) || h.startsWith(base + '/'))
          .map(h => h.split('#')[0].split('?')[0])
          .filter(h => h.endsWith('.html')))];
        if (badLinks.length) issues.push('internal link(s) use redirecting .html form: ' + badLinks.slice(0, 3).join(', '));
      }
      if (issues.length) failures++;
      results.push(`- ${p} — ${status}, ${ms}ms${issues.length ? ' — ISSUES: ' + issues.join('; ') : ' — ok'}`);
    } catch (e) { failures++; results.push(`- ${p} — FAILED: ${e.message}`); }
  }
  lines.push('1. Website status (sitemap URLs, redirects not followed):', ...results, '');
  lines.push('3. Technical SEO status: see per-page checks above (canonical = sitemap URL, internal links clean).');
  lines.push('4. Search Console status: Data unavailable — requires authorised GSC API access.');
  lines.push('5. Organic traffic: Data unavailable — requires authorised GA4/GSC access.');
  lines.push('11. Advertising status: Data unavailable — requires approved AdSense + authorised reporting.');
  lines.push('12. Actual revenue: Data unavailable.');
  lines.push(`13. Important issues: ${failures} failing check(s).`);
  lines.push('16. Human approval required: ' + (failures ? 'review failing checks above.' : 'none.'));
}
mkdirSync('reports', { recursive: true });
const file = `reports/${date}-${mode}.md`;
writeFileSync(file, lines.join('\n') + '\n');
console.log(lines.join('\n')); console.log(`\nWrote ${file}`);
process.exit(failures ? 1 : 0);
