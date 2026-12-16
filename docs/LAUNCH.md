# Launch checklist ($0 path)

## 1. GitHub (source + automation)
1. Create a free GitHub account/repo named `searchmetricly` (public = free Actions minutes;
   verify current free-tier limits before choosing private).
2. Push this folder. Workflows in `.github/workflows/` are picked up automatically.
3. Repo → Settings → Secrets and variables → Actions → Variables: add `SITE_URL`
   = your deployed URL (after step 2 below). Until then reports say "Data unavailable".

## 2. Cloudflare Pages (hosting)
1. Create a free Cloudflare account → Workers & Pages → Create → Pages →
   Connect to Git → select the repo.
2. Build command: `python3 build.py --site-url https://YOUR-DOMAIN` · Output dir: `/`
   (Or skip the build command and deploy as-is after running build.py locally with the real URL.)
3. You get a free `*.pages.dev` URL immediately — a real public launch at $0.
   A custom domain is optional and is the only likely cost; buy only with explicit budget approval.
4. HTTPS is automatic on Pages.

## 3. Before announcing
- [ ] Re-run `python3 build.py --site-url https://YOUR-DOMAIN` so canonicals/sitemap are real
- [ ] Set `contactEmail` (and later GA4/AdSense IDs) in `assets/config.js`
- [ ] `node tests/core.test.mjs` passes; click every nav/footer link on mobile + desktop
- [ ] Upload a real GSC export to each tool; confirm numbers match Search Console
- [ ] Check the 404 page and operations page (noindex) behave

## 4. Google Search Console
1. Add property (Domain property if you own a domain; URL-prefix for pages.dev).
2. Verify via DNS TXT (domain) or HTML tag/file (URL-prefix) — follow Google's instructions;
   never share account credentials with anyone to do this.
3. Sitemaps → submit `sitemap.xml`. Then monitor Pages (indexing) and Performance weekly.
   Indexing is Google's decision and takes time — no one can guarantee it.

## 5. Google Analytics 4 (optional, free)
Create a GA4 property, copy the `G-…` measurement ID into `assets/config.js`.
Respect consent requirements for your audience regions before enabling.

## 6. AdSense — only when ready
See ADSENSE_READINESS.md. Do not apply with placeholder content or no traffic history.
After approval: put the real `ca-pub-…` ID in config.js, create `ads.txt` with the exact
line Google provides, and test placements for layout shift and accidental-click risk.
