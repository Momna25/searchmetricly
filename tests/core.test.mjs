import assert from 'node:assert';
import { createRequire } from 'node:module';
const C = createRequire(import.meta.url)('../assets/core.js');
let n = 0; const ok = (c, m) => { assert.ok(c, m); n++; };

// Parsing: quoted commas, % CTR, header aliases
const a = C.analyzeCSV('Top queries,Clicks,Impressions,CTR,Average position\n"seo, tools",50,1000,5.0%,6.2\nblog seo,10,2000,0.5%,9.0\n');
ok(a.rows[0].query === 'seo, tools', 'quoted comma');
ok(Math.abs(a.rows[0].ctr - 0.05) < 1e-9, 'percent ctr');
ok(a.summary.clicks === 60 && a.summary.impressions === 3000, 'summary totals');
ok(Math.abs(a.summary.ctr - 0.02) < 1e-9, 'overall ctr');
ok(Math.abs(a.summary.weightedPosition - (6.2*1000 + 9*2000)/3000) < 1e-9, 'weighted position');

// Semicolon delimiter + CTR derived when absent
const b = C.analyzeCSV('Query;Clicks;Impressions;Position\nx;5;100;8\n');
ok(Math.abs(b.rows[0].ctr - 0.05) < 1e-9, 'derived ctr');

// Errors are explicit
assert.throws(() => C.analyzeCSV('Foo,Bar\n1,2\n'), /Missing required/); n++;
assert.throws(() => C.parseCSV(''), /empty/); n++;

// Tools
const demo = C.analyzeCSV(C.DEMO_CSV);
ok(C.strikingDistance(demo.rows).every(r => r.position >= 4 && r.position <= 20), 'striking range');
ok(C.strikingDistance(demo.rows).length > 0, 'striking finds rows');
const low = C.lowCTR(demo.rows);
ok(low.every(r => r.ctrGap > 0.005 && r.impressions >= 200), 'low ctr criteria');
const opp = C.keywordOpportunities(demo.rows);
ok(opp.every(r => r.score >= 0 && r.score <= 100), 'score bounds');
ok(opp[0].score >= opp[opp.length-1].score, 'score sorted');
ok(C.expectedCTR(1) > C.expectedCTR(10), 'baseline monotonic-ish');

// Overlap detection
const ov = C.overlaps(C.analyzeCSV('Query,Page,Clicks,Impressions,CTR,Position\nseo,https://a.example/1,5,100,5%,5\nseo,https://a.example/2,3,80,3.8%,7\n').rows);
ok(ov.length === 1 && ov[0].pages.length === 2, 'overlap');

// Content checker
const cc = C.contentCheck({ keyword:'seo tools', title:'Best SEO Tools for Bloggers in 2026', meta:'x'.repeat(140),
  headings:'SEO Tools\nHow to choose\nPricing', content:('seo tools help bloggers grow. '.repeat(150)), internalLinks:5 });
ok(cc.score > 60, 'content score sane: ' + cc.score);
ok(cc.checks.length === 10, 'content checks count');

// CSV export escaping
ok(C.toCSV([{label:'a,"b"',clicks:1}],[{label:'Q',value:'label'},{label:'C',value:'clicks'}]).includes('"a,""b"""'), 'export escape');

console.log(`All ${n} core tests passed.`);
