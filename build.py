#!/usr/bin/env python3
"""SearchMetricly static site generator. Run: python3 build.py [--site-url https://your-domain]
Regenerates all HTML, sitemap.xml and robots.txt. No dependencies."""
import argparse, json, os, html, re
ROOT = os.path.dirname(os.path.abspath(__file__))
p = argparse.ArgumentParser(); p.add_argument('--site-url', default='https://searchmetricly.example')
SITE = p.parse_args().site_url.rstrip('/')
NAV = [('index.html','Home'),('tools.html','Tools'),('seo-analyzer.html','SEO Analyzer'),
       ('blog/index.html','Blog'),('pricing.html','Pricing'),('about.html','About'),('contact.html','Contact')]
FOOT = NAV + [('faq.html','FAQ'),('privacy-policy.html','Privacy Policy'),('terms.html','Terms'),
              ('cookie-policy.html','Cookie Policy'),('disclaimer.html','Disclaimer'),('operations.html','Operations Center')]

def rel(depth, path): return ('../'*depth) + path
def clean(path):
    # Cloudflare Pages 308-redirects *.html to clean URLs, so canonical,
    # sitemap and schema URLs must use the clean form Google will land on.
    if path == 'index.html': return ''
    if path.endswith('/index.html'): return path[:-len('index.html')]
    return path[:-len('.html')] if path.endswith('.html') else path
def page(path, title, desc, body, depth=0, schema=None, crumb=None, noindex=False):
    canon = f"{SITE}/" + clean(path)
    nav = ''.join(f'<a href="{rel(depth,h)}"{" aria-current=\"page\"" if h==path else ""}>{t}</a>' for h,t in NAV)
    foot = ''.join(f'<a href="{rel(depth,h)}">{t}</a>' for h,t in FOOT)
    crumbs = ''
    if crumb:
        items = [('Home','index.html')] + crumb
        crumbs = '<nav class="breadcrumbs" aria-label="Breadcrumb">' + ' › '.join(
            f'<a href="{rel(depth,h)}">{t}</a>' if h else f'<span aria-current="page">{t}</span>' for t,h in items) + '</nav>'
        schema = (schema or []) + [{"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[
            {"@type":"ListItem","position":i+1,"name":t,"item":f"{SITE}/"+clean(h or path)} for i,(t,h) in enumerate(items)]}]
    ld = ''.join(f'<script type="application/ld+json">{json.dumps(s)}</script>' for s in (schema or []))
    doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{canon}">
{'<meta name="robots" content="noindex,follow">' if noindex else ''}
<meta property="og:type" content="website"><meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}"><meta property="og:url" content="{canon}">
<meta name="twitter:card" content="summary">
<link rel="icon" href="{rel(depth,'favicon.svg')}" type="image/svg+xml">
<link rel="stylesheet" href="{rel(depth,'assets/styles.css')}">{ld}</head>
<body><a class="skip" href="#main">Skip to content</a>
<header class="site"><div class="wrap nav"><a class="logo" href="{rel(depth,'index.html')}">Search<span>Metricly</span></a>
<button class="nav-toggle" aria-expanded="false" aria-label="Toggle navigation">Menu</button>
<nav class="nav-links" aria-label="Main">{nav}</nav></div></header>
<main id="main" class="wrap">{crumbs}{body}</main>
<footer class="site"><div class="wrap"><nav aria-label="Footer">{foot}</nav>
<p>SearchMetricly analyzes Google Search Console exports locally in your browser. Your uploaded data is not sent to our servers, this site has no analysis backend.</p>
<p>© <span data-year>2026</span> SearchMetricly. Not affiliated with Google. Search Console is a trademark of Google LLC.</p></div></footer>
<script src="{rel(depth,'assets/config.js')}"></script>
<script src="{rel(depth,'assets/core.js')}"></script>
<script src="{rel(depth,'assets/app.js')}"></script>
</body></html>"""
    # Internal links must use the final clean URL Cloudflare serves, not the
    # .html form it 308-redirects: x.html -> x, dir/index.html -> dir/,
    # index.html -> ./ (or ../ from a subdirectory).
    def _clean_href(m):
        target, frag = m.group(1), m.group(2) or ''
        if target.endswith('/index.html'): target = target[:-len('index.html')]
        elif target == 'index.html': target = './'
        elif target.endswith('.html'): target = target[:-len('.html')]
        return f'href="{target}{frag}"'
    doc = re.sub(r'href="([^"#]+\.html)(#[^"]*)?"', _clean_href, doc)
    full = os.path.join(ROOT, path); os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full,'w').write(doc); return path

ORG = {"@context":"https://schema.org","@type":"Organization","name":"SearchMetricly","url":SITE+"/"}
APP = {"@context":"https://schema.org","@type":"SoftwareApplication","name":"SearchMetricly",
 "applicationCategory":"BusinessApplication","operatingSystem":"Web",
 "offers":{"@type":"Offer","price":"0","priceCurrency":"USD"},
 "description":"Free local-first analysis of Google Search Console CSV exports: striking-distance keywords, low-CTR pages and keyword opportunities."}
TOOLS = [
 ('seo-analyzer.html','Search Console CSV Analyzer','Free Google Search Console data analyzer: upload your Performance CSV export to find SEO quick wins, clicks, impressions, CTR and weighted average position, analyzed locally in your browser.','analyzer'),
 ('striking-distance-analyzer.html','Striking Distance Keyword Finder','Free striking distance keyword finder: find page-two keywords ranking in positions 4 to 20 with real impressions, ranked by estimated extra clicks. No sign-up, nothing uploaded.','striking'),
 ('low-ctr-analyzer.html','Low CTR Finder for Search Console','Free low CTR finder: spot high-impression, low-click pages and zero-click queries in your Search Console export, ranked by estimated missed clicks.','lowctr'),
 ('keyword-opportunities.html','Keyword Opportunity Finder','Do keyword research with Google Search Console: score every query by demand, position headroom and CTR headroom to find your best SEO opportunities. No invented search volumes.','opportunities'),
]
def tool_section(tool, heading):
    return f"""<section data-tool="{tool}"><h2>{heading}</h2>
<div class="dropzone"><p><strong>Drop your Search Console CSV here</strong>, or choose a file.</p>
<p class="note">Export from Search Console → Performance → Export → CSV (Queries or Pages). Max 25 MB / 200,000 rows. Processing happens entirely in your browser; nothing is uploaded.</p>
<label for="file-{tool}">Choose CSV file</label><input id="file-{tool}" type="file" accept=".csv,text/csv">
<button type="button" class="btn btn-ghost demo-btn">Try with clearly-labeled demo data</button>
<p class="note">No file yet? <a href="sample-gsc-export.csv" download>Download a sample Search Console CSV</a> (demo data) and drop it in to test.</p></div>
<p class="tool-error" role="alert"></p><div class="tool-output" aria-live="polite"></div></section>"""

pages = []
# HOME
cards = ''.join(f'<article class="card"><h3><a href="{h}">{t}</a></h3><p>{d}</p></article>' for h,t,d,_ in TOOLS)
cards += """<article class="card"><h3><a href="content-optimization.html">Content Optimization Assistant</a></h3>
<p>Check a page's title, meta description, headings, keyword use and internal links against a transparent checklist.</p></article>"""
pages.append(page('index.html','SearchMetricly, Free Search Console CSV Analyzer & SEO Tools',
 'Free Search Console CSV analyzer: find striking-distance keywords, low-CTR and zero-click queries, and keyword quick wins from your Google Search Console export. Private, no sign-up, analyzed locally.',
 f"""<div class="hero"><p class="eyebrow">Free · Private · No sign-up</p>
<h1>Free Search Console CSV analyzer, turn GSC data into SEO quick wins</h1>
<p class="lede">SearchMetricly analyzes the CSV exports you already have from Google Search Console and shows you exactly where the opportunities are: keywords within striking distance of page one, pages earning impressions but not clicks, and queries worth expanding. Everything runs locally in your browser, your search data never leaves your device.</p>
<div class="cta-row"><a class="btn" href="seo-analyzer.html">Analyze Your Website</a>
<a class="btn btn-ghost" href="seo-analyzer.html">Upload GSC Data</a>
<a class="btn btn-ghost" href="tools.html">Explore Free Tools</a></div></div>
<section><h2>Who it's for</h2><p class="lede">Bloggers, freelancers, agencies and in-house SEOs who want actionable insight from their own Search Console data without paying for enterprise software or handing their data to another platform.</p>
<h2>The tools</h2><div class="grid">{cards}</div></section>
<section><h2>How it works</h2><ol class="prose">
<li>Open Google Search Console → Performance, choose a date range (28 days or longer works well).</li>
<li>Export the Queries or Pages table as CSV.</li>
<li>Drop the file into any SearchMetricly tool. Results, charts and a downloadable CSV report appear instantly.</li></ol>
<h2>Why trust it</h2><div class="grid">
<article class="card"><h3>Local-first privacy</h3><p>There is no analysis server. Your CSV is parsed by JavaScript on your own device and discarded when you close the tab.</p></article>
<article class="card"><h3>Transparent maths</h3><p>Every score and baseline is explained on the tool page. We never invent search volumes, rankings or traffic figures.</p></article>
<article class="card"><h3>Honestly free</h3><p>All core tools are free with no account. A future premium tier may add saved projects and historical comparisons, see <a href="pricing.html">Pricing</a>.</p></article></div>
<p>New to this? Read <a href="blog/export-search-console-data.html">how to export Search Console data</a>, then run the <a href="striking-distance-analyzer.html">Striking Distance Analyzer</a>.</p></section>""",
 schema=[ORG, {"@context":"https://schema.org","@type":"WebSite","name":"SearchMetricly","url":SITE+"/"}, APP]))

pages.append(page('tools.html','Free SEO Tools for Google Search Console, SearchMetricly',
 'Five free SEO tools for Google Search Console data: CSV analyzer, striking distance keyword finder, low CTR finder, keyword opportunities and content optimization. No sign-up, nothing uploaded.',
 f"""<h1>Free SEO tools for Google Search Console</h1><p class="lede">Every tool works on your own Google Search Console CSV export, runs in your browser, and explains its calculations. No account, no upload, no invented metrics.</p>
<div class="grid">{cards}</div>
<section class="prose"><h2>Which export should I use?</h2>
<p><strong>Queries</strong> export suits keyword tools (striking distance, opportunities). <strong>Pages</strong> export suits low-CTR and page-level review. If your export contains both query and page columns, SearchMetricly also flags queries appearing for multiple pages.</p>
<p>Start with the <a href="seo-analyzer.html">SEO Analyzer</a> for an overview, then drill into opportunities.</p></section>""",
 crumb=[('Tools',None)], schema=[APP]))

for path,title,desc,tool in TOOLS:
    extra = {
     'analyzer':"""<section class="prose"><h2>What you get</h2><p>Total clicks, impressions, overall CTR (clicks ÷ impressions) and impression-weighted average position, plus a sortable, filterable table and CSV export of every row. Invalid rows are counted and reported, never silently hidden.</p>
<h2>Supported columns</h2><p>Query or Page (required), Clicks and Impressions (required), CTR and Position (recommended). Common header variants such as “Top queries”, “Average position” and semicolon/tab-delimited files are detected automatically.</p></section>""",
     'striking':"""<section class="prose"><h2>What “striking distance” means here</h2><p>Average position between 4 and 20 with at least 50 impressions in your export period. These queries already earn visibility; small ranking gains can produce outsized click gains. Potential clicks estimates a three-position improvement using our disclosed CTR baseline, a prioritisation aid, not a forecast or guarantee.</p>
<p>Pair this with the <a href="content-optimization.html">Content Optimization Assistant</a> before rewriting the matching page.</p></section>""",
     'lowctr':"""<section class="prose"><h2>How low CTR is judged</h2><p>We compare each row's CTR with a transparent internal baseline for its average position (for example ~8% at position 4, ~2.5% at position 10). Rows at least 0.5 percentage points below baseline with 200+ impressions are flagged and ranked by estimated missed clicks. The baseline is a heuristic, real CTR varies by intent, SERP features and brand. Improving a title or meta description may help; it never guarantees a CTR increase.</p></section>""",
     'opportunities':"""<section class="prose"><h2>How the score works</h2><p>Each query scores out of 100: demand (40 points, log-scaled impressions so one huge query can't dominate), position headroom (35 points, highest in positions 4 to 10) and CTR headroom versus our baseline (25 points). We do not provide live keyword search volumes, because no legitimate volume source is connected, impressions from your own site are the demand signal.</p></section>""",
    }[tool]
    pages.append(page(path, f'{title}, Free | SearchMetricly', desc,
      f'<h1>{title}</h1><p class="lede">{desc}</p>' + tool_section(tool,'Run the analysis') + extra +
      '<p>See also: ' + ' · '.join(f'<a href="{h}">{t}</a>' for h,t,_,_ in TOOLS if h!=path) + '</p>',
      crumb=[('Tools','tools.html'),(title,None)], schema=[APP]))

pages.append(page('content-optimization.html','Content Optimization Assistant, Free | SearchMetricly',
 'Check title, meta description, headings, keyword use and internal links against a transparent on-page SEO checklist. Runs locally; nothing is uploaded or crawled.',
 """<h1>Content Optimization Assistant</h1>
<p class="lede">Paste your page details below. We check them against a transparent checklist in your browser, we do not crawl your website and nothing you paste is uploaded.</p>
<form id="content-form">
<label for="kw">Target keyword</label><input id="kw" name="keyword" type="text" placeholder="e.g. striking distance keywords">
<label for="ti">Page title</label><input id="ti" name="title" type="text">
<label for="me">Meta description</label><textarea id="me" name="meta" rows="3"></textarea>
<label for="he">Headings (one per line, H1 first)</label><textarea id="he" name="headings" rows="5"></textarea>
<label for="co">Main content (paste text)</label><textarea id="co" name="content" rows="10"></textarea>
<label for="il">Internal links pointing to this page (count)</label><input id="il" name="internalLinks" type="number" min="0" value="0">
<p><button class="btn" type="submit">Run checklist</button></p></form>
<div id="content-output" aria-live="polite"></div>
<section class="prose"><h2>How to use the results</h2><p>Fix “fail” items first, treat “warn” items as judgement calls, and always write for the searcher's intent before any checklist. There is no magic word count or keyword density that guarantees rankings.</p></section>""",
 crumb=[('Tools','tools.html'),('Content Optimization',None)], schema=[APP]))

pages.append(page('about.html','About SearchMetricly',
 'SearchMetricly is a free, privacy-first SEO toolset that turns Google Search Console exports into actionable opportunities, with transparent calculations and no fabricated metrics.',
 """<h1>About SearchMetricly</h1><div class="prose">
<p>SearchMetricly exists because most website owners already sit on excellent SEO data, their own Google Search Console performance data, but lack an affordable way to turn it into decisions.</p>
<p>Our approach is deliberately simple and honest:</p><ul>
<li><strong>Your data stays yours.</strong> Analysis runs locally in your browser. There is no analysis backend collecting your queries.</li>
<li><strong>No fabricated metrics.</strong> If we don't have a legitimate data source for something (such as live search volumes), we say so instead of inventing numbers.</li>
<li><strong>Transparent calculations.</strong> Every score, threshold and baseline is documented on the page where it's used.</li>
<li><strong>Free core tools.</strong> The tools that help you find opportunities are free, with no account required.</li></ul>
<p>Questions or feedback? <a href="contact.html">Contact us</a>. For how the tools work, start with the <a href="tools.html">tools overview</a> or our <a href="blog/index.html">guides</a>.</p></div>""",
 crumb=[('About',None)], schema=[ORG]))

pages.append(page('pricing.html','Pricing, SearchMetricly',
 'SearchMetricly core SEO tools are free with no account. Premium features such as saved projects and historical comparisons are planned, not yet sold.',
 """<h1>Pricing</h1><p class="lede">The core product is free. We would rather earn returning users than lock basic insight behind a paywall.</p>
<div class="grid">
<article class="card"><h3>Free, $0</h3><p>All five tools, unlimited local analyzes, CSV exports, no account, no data upload.</p>
<p><a class="btn" href="seo-analyzer.html">Start analyzing</a></p></article>
<article class="card"><h3>Premium, planned</h3><p>Under consideration: saved projects, historical period comparisons, scheduled reports and agency-ready exports. Nothing is for sale yet, and no price is being quoted until these features exist and are tested.</p></article>
<article class="card"><h3>Advertising</h3><p>To keep the tools free, this site may show advertising in clearly separated placements once approved by an ad network. Ads will never be disguised as navigation or results.</p></article></div>
<p class="note">If premium launches, free features will remain genuinely usable, we won't cripple them to force upgrades.</p>
<section class="prose"><h2>Premium waitlist</h2><p>Want saved projects or historical comparisons? Tell us what you'd use and we'll notify you if premium launches. No spam, no account needed today.</p>
<p><a class="btn" href="contact.html">Join the premium waitlist</a></p></section>""",
 crumb=[('Pricing',None)]))

FAQS = [
 ("Is SearchMetricly really free?","Yes. All core tools are free with no account. A premium tier is planned but nothing is for sale today."),
 ("Where does my uploaded CSV go?","Nowhere. It is parsed by JavaScript in your browser and discarded when you close the tab. There is no analysis server."),
 ("Which Search Console export should I use?","Queries for keyword tools, Pages for page-level and low-CTR review. Use 28 days or more for stable data."),
 ("Do you provide keyword search volumes?","No. We have no legitimate volume source connected, so we use your own impressions as the demand signal rather than inventing volumes."),
 ("What is a striking-distance keyword?","Here: average position 4 to 20 with at least 50 impressions, visible already, close enough that improvement can win meaningful clicks."),
 ("Will fixing low CTR guarantee more clicks?","No. CTR depends on intent, SERP features and brand. Our baseline only helps you prioritize which titles and descriptions to review."),
 ("Can I export results?","Yes, every tool offers a CSV export of its full result table."),
]
pages.append(page('faq.html','FAQ, SearchMetricly','Answers about SearchMetricly pricing, privacy, supported Search Console exports and how its SEO calculations work.',
 '<h1>Frequently asked questions</h1>' + ''.join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q,a in FAQS),
 crumb=[('FAQ',None)],
 schema=[{"@context":"https://schema.org","@type":"FAQPage","mainEntity":[
   {"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in FAQS]}]))

pages.append(page('contact.html','Contact SearchMetricly','Contact SearchMetricly with feedback, bug reports or questions about the free SEO tools.',
 """<h1>Contact</h1><p class="lede">Feedback, bug reports and feature requests are welcome, real user feedback decides what we build next.</p>
<form id="contact-form">
<label for="cn">Your name</label><input id="cn" name="name" type="text" required>
<label for="ce">Your email</label><input id="ce" name="email" type="email" required>
<label for="cs">Subject</label><input id="cs" name="subject" type="text" required>
<label for="cm">Message</label><textarea id="cm" name="message" rows="6" required></textarea>
<p><button class="btn" type="submit">Send via your email app</button></p>
<p id="contact-msg" class="note" role="status"></p>
<p class="note">This static site has no form backend, so submitting opens your own email app addressed to us. Nothing is stored on a server.</p></form>""",
 crumb=[('Contact',None)]))

LEGAL = {
 'privacy-policy.html': ('Privacy Policy','How SearchMetricly handles data: local-first CSV analysis, no accounts, and what analytics or advertising may collect if enabled.',
  """<h1>Privacy Policy</h1><div class="prose"><p><em>Last updated: 17 December 2026.</em></p>
<h2>Uploaded Search Console data</h2><p>CSV files you analyze are processed entirely in your browser. They are not transmitted to, stored by, or accessible to SearchMetricly. Closing the tab discards them.</p>
<h2>Accounts and personal data</h2><p>SearchMetricly has no user accounts and does not ask for personal data to use the tools. If you email us, we use your message only to reply.</p>
<h2>Analytics and advertising</h2><p>If the site owner enables Google Analytics or Google AdSense, those services may set cookies and collect usage data under Google's own policies. They are disabled until configured with the owner's real account IDs. See our <a href="cookie-policy.html">Cookie Policy</a>.</p>
<h2>Your rights</h2><p>Depending on your region you may have rights to access, correct or delete personal data held about you. Since tool data never reaches us, requests normally concern only email correspondence, contact us via the <a href="contact.html">contact page</a>.</p></div>"""),
 'terms.html': ('Terms and Conditions','Terms for using SearchMetricly free SEO tools, including acceptable use and the limits of SEO estimates.',
  """<h1>Terms and Conditions</h1><div class="prose"><p><em>Last updated: 17 December 2026.</em></p>
<h2>Service</h2><p>SearchMetricly provides free browser-based analysis of data you supply. Tools are provided “as is” without warranties of ranking, traffic or revenue outcomes.</p>
<h2>Estimates</h2><p>Scores, baselines and potential-click figures are heuristics for prioritisation, documented on each tool page. They are not predictions or guarantees.</p>
<h2>Acceptable use</h2><p>Do not use the site to process data you have no right to use, attempt to disrupt the service, or misrepresent outputs as Google data.</p>
<h2>Liability</h2><p>To the extent permitted by law, SearchMetricly is not liable for decisions made based on tool outputs. Always verify important figures in Google Search Console itself.</p></div>"""),
 'cookie-policy.html': ('Cookie Policy','Which cookies SearchMetricly uses: none for core tools; analytics/advertising cookies only if the owner enables those services.',
  """<h1>Cookie Policy</h1><div class="prose"><p><em>Last updated: 17 December 2026.</em></p>
<p>The core tools set no cookies and store nothing about your uploads. If Google Analytics or Google AdSense is enabled by the site owner, those services may set cookies for measurement and advertising, subject to applicable consent requirements in your region. You can block or delete cookies in your browser settings; the tools will continue to work.</p></div>"""),
 'disclaimer.html': ('Disclaimer','SearchMetricly disclaimer: not affiliated with Google; SEO estimates are heuristics, not guarantees.',
  """<h1>Disclaimer</h1><div class="prose">
<p>SearchMetricly is an independent tool and is not affiliated with, endorsed by, or sponsored by Google. Google Search Console is a trademark of Google LLC.</p>
<p>All opportunity scores, expected-CTR baselines and potential-click estimates are transparent heuristics based solely on data you provide. They do not guarantee rankings, traffic, clicks or revenue. SEO decisions remain your responsibility; verify figures in Search Console before acting.</p></div>"""),
}
for path,(t,d,body) in LEGAL.items():
    pages.append(page(path, f'{t}, SearchMetricly', d, body, crumb=[(t,None)]))

# OPERATIONS CENTER (owner page, noindex; shows real config state, no fake data)
pages.append(page('operations.html','SearchMetricly Operations Center',
 'Owner dashboard: integration status, automation schedules and daily report template. Unconnected data sources are shown as unavailable, never invented.',
 """<h1>SearchMetricly Operations Center</h1>
<p class="lede">Owner view. Anything not connected is labeled <strong>Data unavailable</strong>, this dashboard never displays invented traffic, revenue or rankings.</p>
<div class="grid">
<article class="card"><h3>Website health</h3><p>Checked by the scheduled health-check workflow once deployed (see docs/OPERATIONS.md). Status before deployment: <strong>Data unavailable</strong>.</p></article>
<article class="card"><h3>Search Console</h3><p>Not connected. Verify the domain and submit the sitemap after deployment, instructions in docs/LAUNCH.md. Status: <strong>Data unavailable</strong>.</p></article>
<article class="card"><h3>Analytics (GA4)</h3><p>Loads only when a real measurement ID is set in assets/config.js. Status: <strong>Data unavailable</strong> until then.</p></article>
<article class="card"><h3>Advertising</h3><p>AdSense code loads only after approval and a real publisher ID is configured. Revenue: <strong>Data unavailable</strong>, no earnings are claimed.</p></article>
<article class="card"><h3>Automation</h3><p>Daily / weekly / monthly GitHub Actions workflows are included in the repository. They run only after the repo is pushed to GitHub and the site URL variable is set.</p></article>
<article class="card"><h3>Content</h3><p>Editorial calendar: docs/CONTENT_CALENDAR.md, three quality articles per week, human-reviewed before publishing.</p></article></div>
<section class="prose"><h2>Daily report template</h2><pre>SEARCHMETRICLY, DAILY REPORT
Date:
1. Website status: 2. Performance: 3. Technical SEO: 4. Search Console:
5. Organic traffic: 6. Content published: 7. Content attention:
8. New opportunities: 9. Automation completed: 10. Automation failures:
11. Advertising: 12. Actual revenue: 13. Issues: 14. Actions taken:
15. Next priorities: 16. Human approval required:
(Unavailable data is written as "Data unavailable".)</pre></section>""",
 crumb=[('Operations Center',None)], noindex=True))

# BLOG
ARTICLES = [
 ('export-search-console-data.html','How to Export Google Search Console Data (Queries & Pages)',
  'Step-by-step: export Queries and Pages CSVs from Search Console Performance, choose a sensible date range, and analyze them free with SearchMetricly.',
  """<p>Google Search Console's Performance report is the most honest SEO data most sites have: the actual queries and pages earning impressions and clicks. Exporting it takes a minute.</p>
<h2>Step by step</h2><ol>
<li>Open Search Console and select your property.</li>
<li>Go to <strong>Performance → Search results</strong>.</li>
<li>Choose a date range. 28 days is a good default; use 3 months for low-traffic sites so rows have enough impressions to judge.</li>
<li>Open the <strong>Queries</strong> tab and click <strong>Export → Download CSV</strong>. Repeat on the <strong>Pages</strong> tab.</li></ol>
<h2>Queries vs Pages</h2><p>Queries exports power keyword analysis, feed them to the <a href="../striking-distance-analyzer.html">Striking Distance Analyzer</a> and <a href="../keyword-opportunities.html">Keyword Opportunity Finder</a>. Pages exports suit page-level review in the <a href="../low-ctr-analyzer.html">Low CTR Analyzer</a>.</p>
<h2>Caveats worth knowing</h2><p>Search Console anonymises some queries, so exported totals can be lower than the chart totals. Average position is an impression-weighted average across results, not a single rank. Treat exports as directional evidence, and compare like-for-like periods.</p>
<p>Ready? Run your file through the free <a href="../seo-analyzer.html">Search Console Analyzer</a>, it never leaves your browser.</p>"""),
 ('striking-distance-keywords.html','Striking Distance Keywords: Page-One Opportunities',
  'What striking-distance keywords are, how to find them in a Search Console export, and how to prioritize the pages most likely to win clicks.',
  """<p>A striking-distance keyword already ranks close to where clicks concentrate, commonly positions 4 to 20, and already earns impressions. Improving the matching page is usually faster than creating new content for a query you don't rank for at all.</p>
<h2>How to find them</h2><p>Export your Queries table (see <a href="export-search-console-data.html">our export guide</a>) and run it through the <a href="../striking-distance-analyzer.html">Striking Distance Analyzer</a>. We require at least 50 impressions so you are not chasing noise, and rank results by estimated potential clicks from a three-position gain.</p>
<h2>What to do with the list</h2><ul>
<li><strong>Check intent first.</strong> Does your page actually answer the query, or rank by accident?</li>
<li><strong>Strengthen the page:</strong> clearer title and H1, a section answering the exact question, updated examples.</li>
<li><strong>Add internal links</strong> from relevant pages with descriptive anchor text.</li>
<li><strong>Measure over a full period</strong> before judging, position and CTR move around daily.</li></ul>
<p>Estimates are prioritisation aids, not promises. The win is focusing effort where your own data shows demand already exists.</p>"""),
 ('low-ctr-pages.html','Low CTR Pages: Impressions That Are Not Clicks',
  'Use Search Console data to find pages whose click-through rate lags their position, then improve titles and meta descriptions without clickbait.',
  """<p>A page can rank respectably and still underperform if its title and meta description don't match what searchers want. The signal is in your own data: plenty of impressions, a position where clicks are available, and a CTR well below peers at that position.</p>
<h2>Finding them</h2><p>Export the Pages (or Queries) table and run the <a href="../low-ctr-analyzer.html">Low CTR Analyzer</a>. We flag rows with 200+ impressions whose CTR is more than half a percentage point below a transparent position baseline, ranked by estimated missed clicks.</p>
<h2>Improving CTR honestly</h2><ul>
<li>Put the specific benefit or answer in the title; remove vague filler.</li>
<li>Match the format searchers expect (guide, tool, price, comparison).</li>
<li>Write meta descriptions as a honest preview with a reason to click.</li>
<li>Avoid clickbait, mismatched expectations hurt engagement and trust.</li></ul>
<p>Real CTR varies with SERP features, brand strength and intent, so treat the baseline as a triage tool. Change one page at a time and compare equivalent periods in Search Console.</p>"""),
 ('average-position-search-console.html','Average Position in Search Console, Explained',
  'What average position in Google Search Console actually measures, why it can get worse while traffic grows, and how to read it alongside impressions and CTR.',
  """<p>Average position is the most misread number in Google Search Console. It looks like a rank tracker score, one clean number that should go down as your SEO improves. In reality it is a weighted average across every impression your site earned, and that distinction explains most of the confusing movements people see.</p>
<h2>What the number actually is</h2>
<p>For each search where one of your pages appeared, Google records the position of your topmost result on that results page. Average position is the average of those positions across all impressions in the period you selected. Because it is averaged over impressions, queries and pages with more impressions pull the number far more strongly than ones with only a handful.</p>
<p>A simple example shows why this matters. Suppose one query earns 900 impressions at position 3, and another earns 100 impressions at position 30. A plain average of 3 and 30 would be 16.5, but Search Console reports about 5.7, because the high-impression query dominates. Neither query changed, the weighting did the work.</p>
<p>That also means average position is almost never a whole number, and a position of, say, 4.2 does not mean you rank fourth for everything. It means the mix of your impressions landed there on average: some searches higher, some lower, across different countries, devices, and searchers.</p>
<h2>Why it can get worse while things improve</h2>
<p>The classic trap: your site starts appearing for many new queries, usually at modest positions on page two or three. Impressions and clicks grow, yet average position slips from 8 to 12 because the new, lower-position impressions dilute the average. Nothing you already ranked for got worse, you simply entered more searches.</p>
<p>The reverse happens too. If a page loses visibility for a broad set of low-position queries, average position can improve while total traffic falls. Judged alone, the metric rewards shrinking. That is why it should never be reported on its own.</p>
<h2>How to read it properly</h2>
<ul>
<li><strong>Always pair it with impressions, clicks, and CTR.</strong> Rising impressions with a slightly worse average position is often a sign of growing topical coverage, not decline.</li>
<li><strong>Segment before you conclude.</strong> Filter by a single page or query, and separate branded from non-branded queries where you can. Averages over the whole property hide the story; averages for one page tell it.</li>
<li><strong>Compare like-for-like periods.</strong> Use the same number of days, and be careful with seasonality, holidays, and one-off news spikes that change the query mix.</li>
<li><strong>Ignore tiny samples.</strong> A query with three impressions can swing from position 2 to 40 on a single search. Look for patterns among rows with enough impressions to mean something.</li>
<li><strong>Remember what it leaves out.</strong> Some queries are anonymized in the Queries table, and results vary by location and device, so no single average describes what every searcher saw.</li>
</ul>
<h2>Using position to find real opportunities</h2>
<p>Position becomes genuinely useful at row level. Queries sitting roughly between positions 4 and 20 with solid impressions are often the fastest wins, because demand is already proven and a better-matched page can move into click-rich territory. Our guide to <a href="striking-distance-keywords.html">striking-distance keywords</a> explains how to prioritize that list, and the <a href="../striking-distance-analyzer.html">Striking Distance Analyzer</a> builds it from your own export.</p>
<p>Position also gives context to click-through rate. A page at position 3 with a weak CTR suggests a title or intent problem, while the same CTR at position 9 may be unremarkable. If impressions are not turning into clicks, start with <a href="low-ctr-pages.html">how to spot low-CTR pages</a> before rewriting anything.</p>
<h2>A practical routine</h2>
<p>Once a month, <a href="export-search-console-data.html">export your Queries and Pages data</a> for a consistent date range and run it through the free <a href="../seo-analyzer.html">Search Console Analyzer</a>. Note total clicks and impressions first, then average position, then the individual rows that moved most. If the average slipped but impressions and clicks grew, look for new queries entering at lower positions before assuming a ranking loss. If all three fell together for the same pages, that is a real problem worth investigating.</p>
<p>Average position is a useful compass, not a scoreboard. Read it with the metrics around it, at the level of individual pages and queries, and it stops being confusing, and starts pointing at the work most likely to earn more clicks.</p>"""),
 ('how-to-read-search-console-performance-report.html','How to Read the Search Console Performance Report',
  'A practical walkthrough of the Google Search Console Performance report: clicks, impressions, CTR and average position, the Queries and Pages tabs, filters, and the mistakes that lead to wrong conclusions.',
  """<p>The Performance report in Google Search Console is the closest thing most sites have to ground truth about Google Search: the queries and pages that actually earned impressions and clicks. It is also easy to misread. Four headline numbers, several tabs and a set of filters can produce very different stories depending on how you slice them. This guide walks through what each part means and how to read them together.</p>
<h2>The four headline metrics</h2>
<ul>
<li><strong>Total clicks</strong>, how many times searchers clicked through to your site from Google Search results in the selected period. This is visits arriving, not people, and not sessions in your analytics tool; the two will rarely match exactly because they measure different things.</li>
<li><strong>Total impressions</strong>, how many times a link to your site appeared in search results that a user saw. One search can generate more than one impression for your site if several of your pages appear, and an impression is counted when the result is actually viewable, not merely present somewhere on a long page.</li>
<li><strong>Average CTR</strong>, clicks divided by impressions. It describes how often an appearance turned into a visit, and it is heavily influenced by position: results near the top naturally collect a larger share of clicks than results further down, whatever their titles say.</li>
<li><strong>Average position</strong>, the impression-weighted average position of your topmost result in each search where you appeared. It is not a single ranking, and it can move in the opposite direction to traffic. Our explainer on <a href="average-position-search-console.html">average position in Search Console</a> covers why in detail.</li>
</ul>
<p>Read the four as a set. Impressions rising while clicks stay flat points at position or click appeal. Clicks and impressions falling together for the same pages points at lost visibility. Average position moving on its own, without the other three, proves almost nothing.</p>
<h2>Choose the date range before you conclude anything</h2>
<p>The default view is a recent window, and the most recent days can still be incomplete, Search Console data typically lags a couple of days, and the freshest rows may be revised. For judging change, compare like with like: the same number of days, ideally covering the same weekdays, and be careful around holidays, launches and news events that change what people search for. A 28-day comparison smooths weekday patterns; low-traffic sites often need three months before individual rows carry enough impressions to judge. When you <a href="export-search-console-data.html">export the data</a>, use the same range every time so month-to-month comparisons stay honest.</p>
<h2>Queries tab vs Pages tab</h2>
<p>The tabs underneath the chart break the same totals down in different ways, and each answers a different question:</p>
<ul>
<li><strong>Queries</strong> shows the searches that surfaced your site. Use it to learn the language searchers actually use, spot demand you rank for by accident, and find queries sitting just below the click-rich positions.</li>
<li><strong>Pages</strong> shows which URLs earned the impressions and clicks. Use it for page-level decisions: which article is decaying, which landing page earns impressions it never converts into clicks.</li>
<li><strong>Countries and Devices</strong> show where and on what your visibility sits. A position drop confined to mobile, or to one country, is a different problem from a sitewide drop, and the fix differs too.</li>
<li><strong>Search appearance</strong> separates special result types where they apply, so rich-result impressions are not silently mixed into your reading of ordinary listings.</li>
</ul>
<p>One caveat applies to the Queries tab: Google anonymizes some queries, typically rare or potentially identifying ones, so the rows you can see do not always add up to the chart totals. The missing share is usually small for established sites but can be large for very small ones. Treat query-level data as a strong sample, not a complete ledger.</p>
<h2>Filters: where the real reading happens</h2>
<p>Property-wide averages hide more than they reveal. The filters at the top of the report, query, page, country, device, search type, let you isolate one slice at a time. A practical sequence:</p>
<ol>
<li>Filter to a single page you changed recently, and compare equal periods before and after the change.</li>
<li>Separate branded from non-branded queries where you can, using a query filter that excludes your brand name. Brand searches behave differently and can mask what is happening to the rest.</li>
<li>Check devices separately before concluding a redesign helped or hurt; mobile and desktop results can move independently.</li>
<li>When totals move unexpectedly, walk the tabs in order, Queries, then Pages, then Countries and Devices, to find which slice actually moved, instead of guessing.</li>
</ol>
<h2>Common misreadings</h2>
<ul>
<li><strong>Treating average position as a rank.</strong> A sitewide average mixes every query, country and device. Judge position at query or page level, with impressions beside it.</li>
<li><strong>Judging CTR without position.</strong> A low CTR at position 9 may be normal; the same CTR at position 2 suggests the title or the intent match needs work. Our guide to <a href="low-ctr-pages.html">spotting low-CTR pages</a> shows how to make that comparison fairly.</li>
<li><strong>Reacting to tiny samples.</strong> A query with a handful of impressions can swing wildly on a single search. Look for rows with enough impressions to mean something before you act.</li>
<li><strong>Comparing unequal periods.</strong> Fourteen days against twenty-eight, or a holiday week against an ordinary one, will manufacture trends that are not there.</li>
<li><strong>Expecting the export to match the chart.</strong> Anonymized queries and the export row limit mean totals can differ. That is expected behavior, not missing data you can recover.</li>
</ul>
<h2>A simple monthly routine</h2>
<p>Once a month, set a consistent date range, note total clicks and impressions first, then average CTR and position. Export the Queries and Pages tables and run them through the free <a href="../seo-analyzer.html">Search Console Analyzer</a>, it processes the file locally in your browser, to surface striking-distance queries and low-CTR pages without sorting spreadsheets by hand. Pick a small number of pages to improve, record what you changed and when, and judge the result over the next full period rather than day by day.</p>
<p>Read this way, metrics together, like-for-like periods, one slice at a time, the Performance report stops being four confusing numbers and becomes what it really is: a record of real demand for your site, and the best available guide to where your next hour of SEO work will pay off.</p>"""),
 ('keyword-cannibalization.html','Keyword Cannibalization: Real Problem or Myth?',
  'Keyword cannibalization explained with your own Search Console data: when two pages competing for one query is a real problem, when it is normal, and how to fix it without deleting good content.',
  """<p>Keyword cannibalization is one of the most repeated warnings in SEO, and one of the most over-diagnosed. The claim is simple: two or more of your pages target the same query, Google cannot decide which one to rank, and both end up weaker than one strong page would be. Sometimes that is exactly what is happening. Often, though, what looks like cannibalization in a tool is just a healthy site appearing for a query with more than one relevant page. The difference matters, because the usual fix, merging or deleting pages, is destructive when the diagnosis is wrong.</p>
<h2>What cannibalization actually is</h2>
<p>Cannibalization (spelled cannibalisation in British English) happens when multiple pages on your site match the same search intent for the same query, and Google keeps swapping which one it shows. Neither page builds a stable position, clicks get split between them, and internal links and anchor text point in two directions at once. The key phrase is same intent. A product page and a how-to guide can both appear for a broad query without competing, because they answer different needs behind that query. Two near-identical guides answering the same question in the same way are a different story.</p>
<p>It is also worth saying what cannibalization is not. It is not a penalty, and Google does not punish a site for having two pages about a topic. It is a relevance and clarity problem: when your own pages send mixed signals about which URL best answers a query, the result is usually a weaker, less stable ranking than one clear page would earn.</p>
<h2>Signs it is a real problem</h2>
<ul>
<li><strong>The ranking URL keeps flipping.</strong> In Search Console, filter to one query and look at the Pages tab over a few months. If two URLs trade places repeatedly and neither holds a strong position, that is the classic symptom.</li>
<li><strong>Both pages sit in mediocre positions.</strong> Two pages hovering around positions 8 to 20 for the same query, with decent impressions, often means the signals are split. One consolidated page might sit higher, although that is never guaranteed.</li>
<li><strong>The pages genuinely overlap.</strong> Same intent, similar headings, similar content, written at different times for the same keyword. This happens a lot on blogs that publish a new post instead of updating the old one.</li>
<li><strong>Clicks are split with no clear winner.</strong> If one page takes almost all the clicks, Google has already chosen, and there is little to fix.</li>
</ul>
<h2>Signs it is not a problem</h2>
<ul>
<li><strong>Different intents.</strong> A category page, a comparison article and a support page can all rank for related queries. Searchers want different things, and Google showing more than one of your results can mean more total clicks, not fewer.</li>
<li><strong>One page clearly dominates.</strong> A second page picking up a handful of impressions at position 30 is background noise, not competition.</li>
<li><strong>Branded and navigational queries.</strong> Your homepage, pricing page and contact page may all appear for your brand name. That is normal and usually helpful.</li>
<li><strong>Location or product variants.</strong> Pages for different cities, sizes or models may share query wording while serving different searchers. Check the intent before merging anything.</li>
</ul>
<h2>How to check with your own data</h2>
<p>You do not need an expensive tool to investigate. Start in the Performance report: filter by a query you suspect, then open the Pages tab to see which URLs earned impressions for it. Our guide on <a href="how-to-read-search-console-performance-report.html">reading the Performance report</a> walks through the filters. For a wider sweep, <a href="export-search-console-data.html">export your Queries and Pages data</a> for a consistent date range, 28 days or three months for smaller sites, and look for queries where more than one page earns meaningful impressions.</p>
<p>Judge by impressions and clicks, not by whether a keyword appears in two title tags. Plenty of healthy pages share words in their titles. What matters is whether Google is actually alternating between them for the same searches, and whether either page is performing as well as the topic deserves. While you have the export open, run it through the free <a href="../keyword-opportunities.html">Keyword Opportunity Finder</a> to see which of the competing queries are worth fighting for at all, based on your own impressions and position headroom.</p>
<h2>How to fix real cannibalization</h2>
<ol>
<li><strong>Pick the winner on evidence.</strong> Usually the page with more clicks, better position history, stronger internal links or the better match for the intent. Sometimes the newer, better-written page should win and the older one should redirect to it.</li>
<li><strong>Merge the useful parts.</strong> Move any sections, examples or answers from the losing page into the winner, so the combined page is genuinely the best answer you have on the topic. Do not just paste both articles together; edit it into one coherent page.</li>
<li><strong>Redirect the loser.</strong> A permanent redirect from the removed URL to the winner passes visitors and most ranking signals to the right place. Never leave the old URL returning a 404 if it earned traffic or links.</li>
<li><strong>Fix internal links.</strong> Point links that went to the losing page at the winner, with anchor text that matches the query intent. Internal links are one of the clearest signals you control about which page matters for a topic.</li>
<li><strong>Or differentiate instead of merging.</strong> If both pages deserve to exist, sharpen the split: one targets the beginner question, the other the advanced or commercial one, with titles, headings and introductions that make the difference obvious to readers and to Google.</li>
</ol>
<h2>What not to do</h2>
<p>Do not delete pages just because a tool flagged a shared keyword. Do not add canonical tags pointing one good page at another unrelated page and hope for the best; canonicals are hints, and misused ones create new confusion. And do not rewrite titles across the whole site to force one keyword per page. Real sites cover topics from several angles, and forcing artificial uniqueness can make pages worse for readers.</p>
<p>Also give any fix time. After a merge and redirect, compare equal periods in Search Console before judging, and expect some movement while Google reprocesses the change. Queries sitting just below the click-rich positions after a merge are good candidates for the approach in our <a href="striking-distance-keywords.html">striking-distance keywords guide</a>.</p>
<h2>The bottom line</h2>
<p>Keyword cannibalization is real, but it is narrower than the warnings suggest. It is a problem when two pages chase the same intent, Google keeps swapping them, and neither performs. It is a myth when it is used to describe any site with more than one page on a topic. Let your own Search Console data make the call: check which URLs actually earn impressions for the query, merge only where the overlap is genuine, and keep the pages that serve different searchers. You can review your export free with the <a href="../seo-analyzer.html">Search Console Analyzer</a>, which runs locally in your browser, so your data never leaves your device.</p>"""),
]
blog_cards = ''.join(f'<article class="card"><h3><a href="{h}">{t}</a></h3><p>{d}</p></article>' for h,t,d,_ in ARTICLES)
pages.append(page('blog/index.html','SEO Blog, SearchMetricly',
 'Practical guides on Google Search Console, striking-distance keywords, CTR optimization and SEO reporting. Written for people, checked for accuracy.',
 f"""<h1>SearchMetricly Blog</h1><p class="lede">Practical, honest SEO guides: Search Console tutorials, keyword opportunities, CTR optimization and reporting, no fluff, no invented statistics.</p>
<div class="grid">{blog_cards}</div>
<p class="note">Publishing cadence: up to three quality articles per week, each reviewed before publishing. See the editorial calendar in the project docs.</p>""",
 depth=1, crumb=[('Blog',None)]))
for path,title,desc,body in ARTICLES:
    pages.append(page('blog/'+path, title+' | SearchMetricly', desc,
      f'<article class="prose"><h1>{title}</h1>{body}</article>',
      depth=1, crumb=[('Blog','blog/index.html'),(title,None)],
      schema=[{"@context":"https://schema.org","@type":"Article","headline":title,"description":desc,
               "author":{"@type":"Organization","name":"SearchMetricly"}}]))

pages.append(page('404.html','Page Not Found, SearchMetricly','The page you requested does not exist. Explore SearchMetricly free SEO tools instead.',
 """<h1>Page not found</h1><p class="lede">That page doesn't exist (or moved). Try the <a href="tools.html">free tools</a> or the <a href="index.html">homepage</a>.</p>""",
 noindex=True))

# favicon, robots, sitemap, headers
open(os.path.join(ROOT,'favicon.svg'),'w').write(
 '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#0f1b3a"/><path d="M14 44 L26 30 L36 38 L50 18" stroke="#22c3aa" stroke-width="6" fill="none" stroke-linecap="round"/></svg>')
open(os.path.join(ROOT,'robots.txt'),'w').write(
 f"User-agent: *\nAllow: /\nDisallow: /operations\nDisallow: /operations.html\nSitemap: {SITE}/sitemap.xml\n")
urls = [p for p in pages if p not in ('404.html','operations.html')]
open(os.path.join(ROOT,'sitemap.xml'),'w').write(
 '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
 ''.join(f'<url><loc>{SITE}/{clean(u)}</loc></url>\n' for u in urls) + '</urlset>\n')
open(os.path.join(ROOT,'_headers'),'w').write(
 "/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n  X-Frame-Options: SAMEORIGIN\n  Permissions-Policy: camera=(), microphone=(), geolocation=()\n")
print(f"Generated {len(pages)} pages for {SITE}")
