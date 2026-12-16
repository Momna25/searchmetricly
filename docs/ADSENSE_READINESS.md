# AdSense readiness
Status: NOT applied, NOT approved. No publisher ID exists — none is invented anywhere.

## Ready already
- [x] Original, useful content (5 working tools + 3 guides; grow to 12+ articles)
- [x] Clear navigation; About, Contact, FAQ pages
- [x] Privacy Policy, Terms, Cookie Policy, Disclaimer
- [x] No prohibited content, no misleading navigation, no fake traffic
- [x] Reserved in-article ad slot, separated from content/buttons
- [x] Integration wired: set real `adsenseClientId` in assets/config.js after approval

## Before applying (human decisions)
- [ ] Site live on a domain you control, indexed, with real organic visitors
- [ ] Account holder is an eligible adult; details are theirs and accurate
- [ ] Review current AdSense program policies on Google's site (they change)
- [ ] Consent management for EEA/UK traffic if applicable

## After approval
1. Add the exact `ads.txt` line Google provides to the site root.
2. Set `ca-pub-…` in config.js; verify ads render on mobile + desktop.
3. Check CLS (reserve slot height), accidental-click distance from controls.
4. Monitor Page RPM / impressions in AdSense; report real numbers only.

Never: click your own ads, ask others to click, buy traffic, auto-refresh,
hide/disguise ads. Policy compliance beats revenue.
