# SearchMetricly
Free, privacy-first SEO tools that analyse Google Search Console CSV exports
**locally in the browser** — no backend, no accounts, no fabricated metrics.

Tools: GSC Analyzer · Striking Distance · Low CTR · Keyword Opportunities ·
Content Optimization. Plus blog, legal pages and an Operations Center.

## Run locally
```bash
python3 build.py                 # regenerate HTML/sitemap/robots
python3 -m http.server 8000      # then open http://localhost:8000
node tests/core.test.mjs         # unit tests for all calculations
SITE_URL=https://your-domain node scripts/health-check.mjs daily
```

## Deploy ($0)
See `docs/LAUNCH.md` — GitHub + Cloudflare Pages, optional custom domain.
Rebuild with your real URL first: `python3 build.py --site-url https://your-domain`

## Configure
`assets/config.js` — contact email, GA4 ID, AdSense ID (only real, authorised values;
blank = disabled). Project state: `docs/PROJECT_STATUS.md`.
