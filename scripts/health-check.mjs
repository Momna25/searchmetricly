#!/usr/bin/env node
/* Daily/weekly/monthly site health check. Usage:
   SITE_URL=https://your-domain node scripts/health-check.mjs [daily|weekly|monthly]
   Writes reports/<date>-<mode>.md. Exits non-zero if a critical check fails.
   No data is invented: unreachable/unconfigured sources are reported as such. */
import { mkdirSync, writeFileSync, existsSync, readFileSync } from 'node:fs';
const mode = process.argv[2] || 'daily';
const base = (process.env.SITE_URL || '').replace(/\/$/, '');
const date = new Date().toISOString().slice(0, 10);
const lines = [`SEARCHMETRICLY — ${mode.toUpperCase()} REPORT`, `Date: ${date}`, ''];
let failures = 0;
const paths = ['/', '/tools.html', '/seo-analyzer.html', '/striking-distance-analyzer.html',
  '/low-ctr-analyzer.html', '/keyword-opportunities.html', '/content-optimization.html',
  '/pricing.html', '/blog/', '/about.html', '/contact.html', '/faq.html',
  '/privacy-policy.html', '/terms.html', '/sitemap.xml', '/robots.txt'];

if (!base) {
  lines.push('1. Website status: Data unavailable — SITE_URL is not set (site not deployed yet).');
  lines.push('16. Human approval required: deploy the site and set SITE_URL (see docs/LAUNCH.md).');
} else {
  const results = [];
  for (const p of paths) {
    try {
      const t0 = Date.now();
      const r = await fetch(base + p, { redirect: 'follow', signal: AbortSignal.timeout(20000) });
      const text = await r.text();
      const ms = Date.now() - t0;
      const issues = [];
      if (r.status !== 200) issues.push(`HTTP ${r.status}`);
      if (p.endsWith('.html') || p === '/' || p === '/blog/') {
        if (!/<title>[^<]{10,}<\/title>/.test(text)) issues.push('missing/short title');
        if (!/name="description"/.test(text)) issues.push('missing meta description');
        if (!/rel="canonical"/.test(text)) issues.push('missing canonical');
        // Pages 308-redirects *.html to clean URLs; a canonical pointing at
        // the .html form sends Google a conflicting signal.
        const canon = (text.match(/rel="canonical" href="([^"]+)"/) || [])[1] || '';
        if (canon.endsWith('.html')) issues.push('canonical uses redirecting .html URL: ' + canon);
        if ((text.match(/<h1[\s>]/g) || []).length !== 1) issues.push('H1 count != 1');
      }
      if (issues.length) failures++;
      results.push(`- ${p} — ${r.status}, ${ms}ms${issues.length ? ' — ISSUES: ' + issues.join('; ') : ' — ok'}`);
    } catch (e) { failures++; results.push(`- ${p} — FAILED: ${e.message}`); }
  }
  // Sitemap URLs reachable + robots references sitemap
  try {
    const sm = await (await fetch(base + '/sitemap.xml')).text();
    const locs = [...sm.matchAll(/<loc>([^<]+)<\/loc>/g)].map(m => m[1]);
    lines.push(`Sitemap URLs listed: ${locs.length}`);
    const redirecting = locs.filter(u => u.endsWith('.html'));
    if (redirecting.length) { failures++; lines.push(`ISSUE: ${redirecting.length} sitemap URL(s) use redirecting .html form, e.g. ${redirecting[0]}`); }
    const robots = await (await fetch(base + '/robots.txt')).text();
    if (!robots.includes('sitemap.xml')) { failures++; lines.push('ISSUE: robots.txt does not reference the sitemap.'); }
  } catch (e) { failures++; lines.push('ISSUE: sitemap/robots check failed: ' + e.message); }
  lines.push('1. Website status:', ...results, '');
  lines.push('3. Technical SEO status: see per-page checks above.');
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
