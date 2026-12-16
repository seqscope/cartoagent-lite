# Provenance: authored for cartoagent-lite 2026-12-15 (the look and the fixed script of the pages report.py
#   writes: the Editorial design agreed with the user). Transform: author.
"""report_page: the style sheet and the script that report.py puts into every page it writes.

Three texts, the same for every session:

    CSS      the look of both pages (the summary page and the record page), light and dark, screen and print.
    BOOT     a few lines at the top of a page that choose light or dark before the page is drawn.
    SCRIPT   what makes the page respond: the theme button, the contents bar, the enlarged figure, the figure
             switcher, sorting and filtering a table, the copy buttons, and opening a fold that a link points into.

Nothing here names a session, a Dataset or a file, and nothing is loaded from the network: the script reads only
what the page already holds (data attributes, the rows of a table, the pictures). A page stays readable with the
script switched off: folds are <details>, a table is a real table, and the switcher shows its first set.
report.page_problems() accepts exactly these two scripts in a page and no other.
"""

CSS = r"""
/* ---------- colour and type tokens ---------- */
:root {
  --paper: #fbfaf6;  --paper-2: #f2f0e8;  --card: #ffffff;
  --ink: #1b1a17;    --ink-2: #57534b;    --rule: #dcd8cc;  --rule-strong: #1b1a17;
  --accent: #3538a8; --accent-wash: #e4e5fa;
  --holds: #1c6b43;   --holds-bg: #e0f0e6;
  --part: #855600;    --part-bg: #f6ead0;
  --against: #a5271e; --against-bg: #f8e2de;
  --unknown: #535a63; --unknown-bg: #e8eaed;
  --up: #b3470f;  --down: #1d5f9e;  --flat: #6b675f;
  --plate-edge: #dcd8cc; --shadow: 0 1px 2px rgba(30,25,10,.06), 0 12px 32px -18px rgba(30,25,10,.25);
  --serif: "Iowan Old Style", Charter, "Bitstream Charter", "Sitka Text", Cambria, Georgia, serif;
  --sans: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace;
  --page: 1176px; --gap: 24px; --pad: 32px;
  color-scheme: light;
}
:root[data-theme="dark"] {
  --paper: #121316;  --paper-2: #181a1e;  --card: #ffffff;
  --ink: #ece9e2;    --ink-2: #aca89f;    --rule: #32343a;  --rule-strong: #ece9e2;
  --accent: #aeb3ff; --accent-wash: #272b5c;
  --holds: #7bd6a4;   --holds-bg: #16301f;
  --part: #e9b95e;    --part-bg: #382b10;
  --against: #ff9a8b; --against-bg: #401f1b;
  --unknown: #b6bcc6; --unknown-bg: #2a2d33;
  --up: #f29a66;  --down: #82b9ec;  --flat: #9a968d;
  --plate-edge: #000; --shadow: 0 0 0 1px rgba(255,255,255,.06), 0 18px 40px -20px rgba(0,0,0,.9);
  color-scheme: dark;
}

/* ---------- base ---------- */
* { box-sizing: border-box; }
html { scroll-behavior: smooth; scroll-padding-top: 72px; -webkit-text-size-adjust: 100%; }
body { margin: 0; background: var(--paper); color: var(--ink); font: 18px/1.62 var(--serif);
  text-rendering: optimizeLegibility; -webkit-font-smoothing: antialiased; overflow-x: hidden; }
img { max-width: 100%; height: auto; display: block; }
a { color: inherit; text-decoration-color: var(--rule); text-underline-offset: 3px; }
a:hover { text-decoration-color: var(--accent); color: var(--accent); }
:focus-visible { outline: 3px solid var(--accent); outline-offset: 3px; border-radius: 3px; }
button, select, input { font: inherit; color: inherit; }
code, pre { font-family: var(--mono); font-size: .9em; }
main:not(.rec) code, main:not(.rec) ~ .wrap code { font-size: max(.9em, 14px); }
body { overflow-wrap: break-word; }
code { overflow-wrap: anywhere; }
p { margin: 0 0 1em; }
h1, h2, h3 { font-family: var(--serif); font-weight: 700; margin: 0; letter-spacing: -.012em; text-wrap: balance; }
.wrap { max-width: calc(var(--page) + 2 * var(--pad)); margin: 0 auto; padding: 0 var(--pad); }
.grid { display: grid; grid-template-columns: repeat(12, minmax(0, 1fr)); column-gap: var(--gap); }
.c-margin { grid-column: 1 / 3; }
.c-prose { grid-column: 3 / 10; max-width: 34em; }
.c-wide { grid-column: 3 / 13; }
.c-full { grid-column: 1 / 13; }
.label { font: 600 14px/1.3 var(--sans); letter-spacing: .09em; text-transform: uppercase; color: var(--ink-2); }
strong.key { color: var(--accent); font-weight: 700;
  background: linear-gradient(transparent 64%, var(--accent-wash) 64%, var(--accent-wash) 94%, transparent 94%); }

/* ---------- contents bar ---------- */
.bar { position: sticky; top: 0; z-index: 20; background: color-mix(in srgb, var(--paper) 92%, transparent);
  -webkit-backdrop-filter: blur(10px); backdrop-filter: blur(10px); border-bottom: 1px solid var(--rule); }
.bar-in { display: flex; align-items: center; gap: 20px; height: 52px; }
.bar nav { flex: 1; min-width: 0; display: flex; gap: 4px; overflow-x: auto; scrollbar-width: none; }
.bar nav::-webkit-scrollbar { display: none; }
.bar nav a { font: 500 14px/1 var(--sans); color: var(--ink-2); text-decoration: none; white-space: nowrap;
  padding: 19px 10px 17px; border-bottom: 2px solid transparent; }
.bar nav a:first-child { padding-left: 0; }
.bar nav a:hover { color: var(--ink); }
.bar nav a[aria-current="true"] { color: var(--ink); border-bottom-color: var(--accent); }
.theme-btn { flex: none; font: 500 14px/1 var(--sans); background: none; border: 1px solid var(--rule); border-radius: 999px;
  padding: 8px 14px 8px 11px; cursor: pointer; display: inline-flex; align-items: center; gap: 8px; color: var(--ink); }
.theme-btn:hover { border-color: var(--ink-2); }
.theme-btn .dot { width: 12px; height: 12px; border-radius: 50%; border: 1.5px solid var(--ink);
  background: linear-gradient(90deg, var(--ink) 50%, transparent 50%); }

/* ---------- hero: question, answer, verdicts ---------- */
.hero { padding: 44px 0 0; }
.kicker { margin-bottom: 14px; color: var(--accent); }
h1 { font-size: clamp(34px, 4.35vw, 58px); line-height: 1.06; letter-spacing: -.022em; max-width: 19em; }
.hero-cols { margin-top: 34px; align-items: start; }
.lead { grid-column: 1 / 7; font-size: 23px; line-height: 1.46; padding-right: 20px; }
.lead p { margin: 0; }
.verdicts { grid-column: 7 / 13; }
.verdicts .label { display: block; padding-bottom: 10px; border-bottom: 2px solid var(--rule-strong); }
.verdicts ol { list-style: none; margin: 0; padding: 0; }
.verdicts li { border-bottom: 1px solid var(--rule); }
.verdicts a, .verdicts .v-row { display: grid; grid-template-columns: 26px minmax(0, 1fr) auto; column-gap: 10px; align-items: start;
  padding: 11px 0 12px; text-decoration: none; color: var(--ink); }
.verdicts a:hover .v-claim { color: var(--accent); }
.v-n { font: 700 18px/1.35 var(--serif); color: var(--ink-2); font-variant-numeric: tabular-nums; }
.v-claim { display: block; font: 700 18px/1.35 var(--serif); }
.v-line { display: block; font: 400 15px/1.4 var(--sans); color: var(--ink-2); margin-top: 2px; }
.verdicts .tag { margin-top: 1px; }

.counts { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); column-gap: var(--gap); margin: 38px 0 0;
  padding: 0; border-top: 1px solid var(--rule); border-bottom: 1px solid var(--rule); }
.counts div { padding: 16px 0 15px; }
.counts div + div { border-left: 1px solid var(--rule); padding-left: var(--gap); }
.counts dt { font: 700 34px/1 var(--serif); letter-spacing: -.02em; font-variant-numeric: lining-nums; }
.counts dd { margin: 7px 0 0; font: 400 15px/1.35 var(--sans); color: var(--ink-2); }
.source { margin: 14px 0 0; font: 400 14px/1.5 var(--sans); color: var(--ink-2); max-width: 62em; }

/* ---------- tags: verdict (colour + sign + word) and strength (dots + word) ---------- */
.tag { display: inline-flex; align-items: center; gap: 7px; font: 600 14px/1 var(--sans); white-space: nowrap;
  padding: 6px 11px 6px 8px; border-radius: 999px; color: var(--tc); background: var(--tb); }
.tag::before { content: var(--sign); display: inline-grid; place-items: center; width: 17px; height: 17px; border-radius: 50%;
  background: var(--tc); color: var(--tb); font: 700 11px/1 var(--sans); }
.tag[data-verdict="holds"]   { --tc: var(--holds);   --tb: var(--holds-bg);   --sign: "\2713"; }
.tag[data-verdict="part"]    { --tc: var(--part);    --tb: var(--part-bg);    --sign: "\00BD"; }
.tag[data-verdict="against"] { --tc: var(--against); --tb: var(--against-bg); --sign: "\21C4"; }
.tag[data-verdict="unknown"] { --tc: var(--unknown); --tb: var(--unknown-bg); --sign: "?"; }
.tag[data-verdict="new"]     { --tc: var(--ink);     --tb: var(--paper);       --sign: "+"; box-shadow: inset 0 0 0 1px var(--ink-2); }
.strength { display: inline-flex; align-items: center; gap: 8px; font: 600 14px/1 var(--sans); color: var(--ink);
  padding: 5px 11px 5px 10px; border: 1px solid var(--rule); border-radius: 999px; white-space: nowrap; }
.strength .dots { display: inline-flex; gap: 3px; }
.strength .dots i { width: 8px; height: 8px; border-radius: 50%; border: 1.5px solid var(--ink); }
.strength[data-strength="solid"] .dots i,
.strength[data-strength="suggestive"] .dots i:nth-child(-n+2),
.strength[data-strength="exploratory"] .dots i:first-child { background: var(--ink); }
.sec-head .deck.strength-key { max-width: none; }
.strength-key { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; font: 400 15px/1.4 var(--sans); color: var(--ink-2); }

/* ---------- sections ---------- */
.section { padding-top: 84px; }
.section > .wrap > h2, .sec-head h2 { font-size: clamp(28px, 3vw, 38px); line-height: 1.12; }
.sec-head { border-top: 2px solid var(--rule-strong); padding-top: 18px; margin-bottom: 30px; }
.sec-head .label { display: block; margin-bottom: 8px; }
.sec-head .deck { margin: 10px 0 0; font: 400 16px/1.5 var(--sans); color: var(--ink-2); max-width: 44em; }

/* ---------- findings ---------- */
.finding { padding: 48px 0 52px; border-top: 1px solid var(--rule); }
.finding:first-of-type { border-top: 0; padding-top: 6px; }
.finding:last-of-type { padding-bottom: 0; }
.f-no { display: block; font: 700 64px/.9 var(--serif); letter-spacing: -.03em; color: var(--ink); }
.f-ref { display: block; margin-top: 10px; font: 500 14px/1.4 var(--sans); color: var(--ink-2); }
.f-head h3 { font-size: clamp(26px, 2.7vw, 34px); line-height: 1.14; max-width: 26em; }
.f-tags { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 10px; margin-top: 14px; }
.f-tags .note { font: 400 15px/1.4 var(--sans); color: var(--ink-2); }
.f-lede { max-width: 34em; margin-top: 22px; }
.f-lede p { margin: 0; }
.f-body { margin-top: 4px; }

/* ---------- figures: always on a white plate ---------- */
.plate { margin: 26px 0 0; }
.plate .frame { position: relative; background: var(--card); border: 1px solid var(--plate-edge); border-radius: 6px; padding: 16px;
  box-shadow: var(--shadow); }
.plate.narrow { max-width: 880px; }
.zoom { display: block; width: 100%; padding: 0; border: 0; background: none; cursor: zoom-in; border-radius: 2px; }
.zoom img { width: 100%; }
.frame .hint { position: absolute; right: 14px; top: 14px; font: 600 14px/1 var(--sans); color: #1b1a17; background: rgba(255,255,255,.92);
  border: 1px solid #cfcabd; border-radius: 999px; padding: 6px 11px; pointer-events: none; opacity: 0; transition: opacity .15s; }
.frame:hover .hint, .zoom:focus-visible + .hint { opacity: 1; }
figcaption { margin-top: 12px; font: 400 15px/1.5 var(--sans); color: var(--ink-2); display: flex; flex-wrap: wrap; gap: 4px 18px; }
figcaption span { display: inline-flex; align-items: baseline; gap: 7px; }
.sw { display: inline-block; flex: none; width: 12px; height: 12px; border-radius: 3px; background: var(--c); align-self: center;
  box-shadow: 0 0 0 1px color-mix(in srgb, var(--ink) 35%, transparent); }

/* ---------- folds ---------- */
details.fold { margin-top: 18px; border-top: 1px solid var(--rule); border-bottom: 1px solid var(--rule); }
details.fold + details.fold { margin-top: -1px; }
details.fold > summary { list-style: none; cursor: pointer; display: block; position: relative; padding: 11px 0 11px 24px;
  font: 600 15px/1.4 var(--sans); color: var(--ink); }
details.fold > summary::-webkit-details-marker { display: none; }
details.fold > summary::before { content: "+"; position: absolute; left: 0; top: 11px; width: 14px; font: 400 18px/1.15 var(--sans); color: var(--accent); }
details.fold[open] > summary::before { content: "\2212"; }
details.fold > summary:hover { color: var(--accent); }
details.fold > summary span { font-weight: 400; color: var(--ink-2); margin-left: 6px; }
.fold-body { padding: 2px 0 16px 24px; font: 400 16px/1.55 var(--sans); }
.fold-body ul { margin: 0; padding-left: 1.1em; }
.fold-body li { margin: 0 0 .45em; }
.fold-body li::marker { color: var(--ink-2); }

/* ---------- figure switcher ---------- */
.widget { margin-top: 12px; }
.widget h3 { font-size: 24px; margin-bottom: 14px; }
.sw-controls { display: flex; flex-wrap: wrap; gap: 12px 28px; align-items: center; font-family: var(--sans); }
.seg { display: inline-flex; flex-wrap: wrap; gap: 6px; }
.seg:empty { display: none; }
.seg button { font: 500 15px/1 var(--sans); padding: 9px 14px; border: 1px solid var(--rule); border-radius: 999px; background: none; cursor: pointer; }
.seg button:hover { border-color: var(--ink-2); }
.seg button[aria-pressed="true"] { background: var(--ink); color: var(--paper); border-color: var(--ink); }
.sw-legend { display: flex; flex-wrap: wrap; gap: 6px 18px; margin: 16px 0 4px; font: 400 15px/1.4 var(--sans); color: var(--ink-2); }
.sw-legend span { display: inline-flex; align-items: center; gap: 7px; }
.sw-legend .sw { background: var(--c); }
.sw-row { margin-top: 16px; }
.sw-row > .label { display: block; margin-bottom: 8px; }
.sw-tiles { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 10px; }
.tile figcaption, .big figcaption { margin-top: 6px; font-size: 14px; display: block; }
.tile { margin: 0; }
.tile .zoom img, .big .zoom img { border-radius: 4px; background: #000; aspect-ratio: 1; }
.sw-pair { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: var(--gap); margin-top: 16px; }
.big { margin: 0; }
.big select { width: 100%; margin-bottom: 10px; padding: 9px 10px; border: 1px solid var(--rule); border-radius: 6px; background: var(--paper);
  font: 500 15px/1.2 var(--sans); }
[hidden] { display: none !important; }

/* ---------- table ---------- */
.tbl-tools { display: flex; flex-wrap: wrap; gap: 10px 18px; align-items: center; margin-bottom: 12px; font: 400 15px/1.4 var(--sans); color: var(--ink-2); }
.tbl-tools input { width: min(320px, 100%); padding: 9px 12px; border: 1px solid var(--rule); border-radius: 6px; background: var(--paper); font: 400 15px/1.2 var(--sans); }
.tbl-box { max-height: 560px; overflow: auto; border-top: 2px solid var(--rule-strong); border-bottom: 1px solid var(--rule); }
table.data { width: 100%; min-width: 860px; border-collapse: collapse; font: 400 15px/1.35 var(--sans); font-variant-numeric: tabular-nums lining-nums; }
table.data th { position: sticky; top: 0; z-index: 1; background: var(--paper); text-align: left; vertical-align: bottom; padding: 0;
  box-shadow: inset 0 -1px 0 var(--rule-strong); }
table.data th button { all: unset; box-sizing: border-box; display: flex; align-items: flex-end; gap: 6px; width: 100%; padding: 10px 12px 9px;
  font: 600 14px/1.25 var(--sans); cursor: pointer; color: var(--ink); }
table.data th button:focus-visible { outline: 3px solid var(--accent); outline-offset: -3px; }
table.data th.num button { justify-content: flex-end; text-align: right; min-width: 104px; }
table.data th.short button { white-space: nowrap; min-width: 0; }
table.data th button::after { content: "\2195"; color: var(--ink-2); opacity: .55; font-size: 13px; }
table.data th[aria-sort="ascending"] button::after, table.data th[aria-sort="descending"] button::after { opacity: 1; }
table.data th[aria-sort="ascending"] button::after { content: "\2191"; color: var(--accent); }
table.data th[aria-sort="descending"] button::after { content: "\2193"; color: var(--accent); }
table.data td { padding: 9px 12px; border-bottom: 1px solid var(--rule); white-space: nowrap; }
table.data td.num { text-align: right; }
table.data td.name { font-weight: 600; }
table.data tr:hover td { background: var(--paper-2); }
.bar-cell { display: grid; grid-template-columns: 112px 64px; gap: 10px; align-items: center; justify-content: end; }
.dbar { position: relative; height: 12px; }
.dbar::before { content: ""; position: absolute; left: 50%; top: -3px; bottom: -3px; width: 1px; background: var(--ink-2); }
.dbar i { position: absolute; top: 1px; height: 10px; background: var(--dc); border-radius: 1px; }
.bar-cell b { color: var(--dc); font-weight: 600; text-align: right; }
.tbl-cap { margin: 12px 0 0; font: 400 15px/1.5 var(--sans); color: var(--ink-2); }

/* ---------- limits ---------- */
.limits { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); column-gap: calc(var(--gap) * 2); }
.limits li { border-top: 1px solid var(--rule); padding: 18px 0 20px; font-size: 17px; line-height: 1.55; }
.limits strong { display: block; font-size: 20px; line-height: 1.25; margin-bottom: 6px; }

/* ---------- next steps ---------- */
.steps { list-style: none; margin: 0; padding: 0; counter-reset: s; }
.steps > li { counter-increment: s; display: grid; grid-template-columns: repeat(12, minmax(0, 1fr)); column-gap: var(--gap);
  border-top: 1px solid var(--rule); padding: 22px 0 24px; }
.steps .settles { grid-column: 1 / 5; font: 700 20px/1.3 var(--serif); }
.steps .settles::before { content: counter(s); display: block; font: 600 14px/1 var(--sans); color: var(--accent); margin-bottom: 8px; }
.steps .settles small { display: block; font: 600 14px/1.3 var(--sans); letter-spacing: .09em; text-transform: uppercase; color: var(--ink-2); margin-bottom: 4px; }
.prompt { grid-column: 5 / 13; align-self: start; display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 14px; align-items: start;
  background: var(--paper-2); border-left: 3px solid var(--accent); border-radius: 0 6px 6px 0; padding: 14px 14px 14px 18px; }
.prompt code { font-size: 15px; line-height: 1.55; white-space: pre-wrap; overflow-wrap: anywhere; }
.copy { font: 600 14px/1 var(--sans); padding: 9px 13px; border: 1px solid var(--ink-2); border-radius: 6px; background: var(--paper); cursor: pointer; min-width: 78px; }
.copy:hover { border-color: var(--accent); color: var(--accent); }
.copy[data-done] { background: var(--holds-bg); color: var(--holds); border-color: var(--holds); }

/* ---------- enlarge overlay ---------- */
.overlay { position: fixed; inset: 0; z-index: 50; background: rgba(10,10,12,.86); display: flex; flex-direction: column; }
.ov-bar { flex: none; display: flex; align-items: center; gap: 10px; padding: 10px 16px; background: #0a0a0c; margin-bottom: 12px; color: #f2f0ea; font: 400 15px/1.3 var(--sans); }
.ov-bar .t { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ov-bar button { font: 600 14px/1 var(--sans); color: #f2f0ea; background: rgba(255,255,255,.1); border: 1px solid rgba(255,255,255,.3);
  border-radius: 999px; padding: 9px 14px; cursor: pointer; }
.ov-bar button:hover { background: rgba(255,255,255,.2); }
.ov-bar button:focus-visible { outline-color: #fff; }
.ov-stage { flex: 1; overflow: auto; display: grid; place-items: center; padding: 0 16px 16px; cursor: zoom-out; }
.ov-stage img { background: #fff; border-radius: 4px; padding: 10px; max-width: 100%; max-height: 100%; object-fit: contain; cursor: zoom-in; }
.overlay.full .ov-stage { place-items: start; }
.overlay.full .ov-stage img { max-width: none; max-height: none; cursor: zoom-out; }

/* ---------- narrower screens ---------- */
@media (max-width: 1020px) {
  :root { --pad: 24px; }
  .c-margin, .c-prose, .c-wide { grid-column: 1 / 13; }
  .lead, .verdicts { grid-column: 1 / 13; }
  .verdicts { margin-top: 30px; }
  .f-margin { display: flex; align-items: baseline; gap: 14px; margin-bottom: 10px; }
  .f-no { font-size: 44px; } .f-ref { margin: 0; }
  .steps .settles, .prompt { grid-column: 1 / 13; }
  .prompt { margin-top: 12px; }
}
@media (max-width: 720px) {
  :root { --pad: 18px; --gap: 16px; }
  body { font-size: 17px; }
  .hero { padding-top: 28px; } .lead { font-size: 20px; }
  .section { padding-top: 60px; }
  .counts { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .counts div:nth-child(3) { border-left: 0; padding-left: 0; }
  .counts div:nth-child(n+3) { border-top: 1px solid var(--rule); }
  .verdicts a, .verdicts .v-row { grid-template-columns: 22px minmax(0, 1fr); }
  .verdicts .tag { grid-column: 2; justify-self: start; margin-top: 8px; }
  .plate .frame { padding: 8px; }
  .plate.pan .frame { overflow-x: auto; }
  .plate.pan .zoom { width: 900px; }
  .plate.pan::before { content: "Scroll sideways, or tap to enlarge"; display: block; margin-bottom: 6px; font: 400 14px/1.3 var(--sans); color: var(--ink-2); }
  .frame .hint { display: none; }
  .limits { grid-template-columns: 1fr; }
  .prompt { grid-template-columns: 1fr; }
  .copy { justify-self: start; }
  .sw-tiles { grid-template-columns: none; grid-auto-flow: column; grid-auto-columns: 44%; overflow-x: auto; padding-bottom: 6px; scroll-snap-type: x proximity; }
  .sw-tiles .tile { scroll-snap-align: start; }
  .theme-btn span.w { display: none; } .theme-btn { padding: 8px 10px; }
}
@media (max-width: 460px) { .sw-pair { grid-template-columns: 1fr; } }

/* ---------- print ---------- */
@media print {
  :root, :root[data-theme="dark"] { --paper: #fff; --paper-2: #f4f4f1; --ink: #000; --ink-2: #444; --rule: #bbb; --rule-strong: #000;
    --accent: #2b2e8f; --accent-wash: #e4e5fa; --holds: #1c6b43; --holds-bg: #e0f0e6; --part: #855600; --part-bg: #f6ead0;
    --against: #a5271e; --against-bg: #f8e2de; --unknown: #535a63; --unknown-bg: #e8eaed; --up: #b3470f; --down: #1d5f9e; --shadow: none; }
  body { font-size: 11pt; }
  .bar, .copy, .hint, .overlay, .sw-controls, .tbl-tools { display: none !important; }
  .plate.pan::before { display: none; }
  .tbl-box { max-height: none; overflow: visible; }
  .tbl-box.more-right { box-shadow: none !important; }
  table.data { font-size: 9pt !important; } table.data td, table.data th button { white-space: normal !important; padding: 4px 6px !important; }
  table.data th button::after { display: none; } table.data td.name { min-width: 0; overflow-wrap: anywhere; }
  .finding, .plate, .steps > li, .limits li { break-inside: avoid; }
  .section { padding-top: 36px; }
  * { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
}
@media (prefers-reduced-motion: reduce) { html { scroll-behavior: auto; } }

/* ---------- two-page: link to page two ---------- */
.to-record { margin: 72px 0 0; padding: 22px 0 64px; border-top: 1px solid var(--rule); font: 400 15px/1.5 var(--sans); color: var(--ink-2); }
.to-record a { font-weight: 600; color: var(--ink); }
.to-record a::after { content: " \2192"; color: var(--accent); }
.to-record a:hover { color: var(--accent); }
@media print { .to-record { display: none; } }

details.terms { margin-top: 0; border-top: 0; }
details.terms dl { margin: 4px 0 14px; display: grid; grid-template-columns: max-content minmax(0, 1fr); gap: 6px 18px; font: 400 15px/1.5 var(--sans); max-width: 62em; }
details.terms dt { font-weight: 600; }
details.terms dd { margin: 0; color: var(--ink-2); }

/* standfirst under the headline; introduction after the summary */
.standfirst { margin: 22px 0 0; max-width: 46em; font: 400 19px/1.5 var(--sans); color: var(--ink-2); }
.intro-part { padding: 22px 0 24px; border-top: 1px solid var(--rule); }
.intro-part:first-of-type { border-top: 0; padding-top: 0; }
.intro-part .label { display: block; padding-top: 6px; }
.intro-part p { margin: 0 0 14px; max-width: 37em; }
.intro-part p:last-child { margin-bottom: 0; }
.intro-part .aside { font: 400 14px/1.5 var(--sans); color: var(--ink-2); }
.intro-part a { text-decoration-color: var(--accent); }

/* ---------- two-page: the record as its own page ---------- */
.rec-hero { padding: 44px 0 0; }
.back { display: inline-block; font: 500 15px/1.3 var(--sans); color: var(--ink-2); text-decoration: none; margin-bottom: 22px; }
.back::before { content: "\2190  "; color: var(--accent); }
.back:hover { color: var(--accent); }
.rec-hero h1 { font-size: clamp(30px, 3.4vw, 44px); max-width: 24em; }
.rec-hero .sub { margin: 14px 0 0; font: 400 16px/1.5 var(--sans); color: var(--ink-2); max-width: 44em; }
.rec dl.facts { margin: 0; display: grid; grid-template-columns: 110px minmax(0, 1fr); gap: 10px 20px; font: 400 16px/1.55 var(--sans); }
.rec dl.facts dt { font-weight: 600; } .rec dl.facts dd { margin: 0; }
.rec ul.rules { margin: 0; padding-left: 1.1em; font: 400 16px/1.55 var(--sans); max-width: 52em; }
.rec ul.rules li { margin: 0 0 .5em; } .rec ul.rules li::marker { color: var(--ink-2); }
.rstep { display: grid; grid-template-columns: 56px minmax(0, 1fr); column-gap: var(--gap); border-top: 1px solid var(--rule); padding: 22px 0 20px; }
.rstep:first-child { border-top: 0; padding-top: 4px; }
.rstep .n { font: 700 28px/1.1 var(--serif); color: var(--ink-2); font-variant-numeric: tabular-nums lining-nums; }
.rstep h3 { font-size: 21px; line-height: 1.3; max-width: 40em; }
.rstep .folder { display: block; margin-top: 4px; font: 400 13px/1.4 var(--mono); color: var(--ink-2); overflow-wrap: anywhere; }
.rstep .note { margin: 10px 0 0; font: 400 16px/1.6 var(--sans); max-width: 52em; color: var(--ink); }
.rstep .note code { font-size: 14px; background: var(--paper-2); padding: 1px 2px; border-radius: 3px; }
.bar nav a.to-sum { color: var(--ink); margin-right: 14px; }
.bar nav a.to-sum::before { content: "\2190  "; color: var(--accent); }
.rstep details.fold { margin-top: 12px; max-width: 62em; }
.rstep details.fold > summary { font-size: 14px; color: var(--ink-2); }
.rstep .fold-body { padding-left: 24px; }
.rstep pre { margin: 8px 0 0; padding: 10px 12px; background: var(--paper-2); border: 1px solid var(--rule); border-radius: 6px;
  white-space: pre-wrap; overflow-wrap: anywhere; font-size: 13px; line-height: 1.5; color: var(--ink); }
.rec-foot { margin-top: 72px; padding: 22px 0 64px; border-top: 1px solid var(--rule); }
@media (max-width: 720px) {
  .rstep { grid-template-columns: 1fr; } .rstep .n { font-size: 22px; margin-bottom: 4px; }
  .rec dl.facts { grid-template-columns: 1fr; gap: 2px; } .rec dl.facts dd { margin-bottom: 10px; }
}
@media print { .back, .rec-foot { display: none; } .rstep { break-inside: avoid; } }

/* ======== merged from the other approved mockups, and what a built page needs (all generic) ======== */

/* script off: the system setting chooses the colours; controls that need the script are not shown */
@media (prefers-color-scheme: dark) {
  :root:not([data-theme]) {
    --paper: #121316;  --paper-2: #181a1e;  --card: #ffffff;
    --ink: #ece9e2;    --ink-2: #aca89f;    --rule: #32343a;  --rule-strong: #ece9e2;
    --accent: #aeb3ff; --accent-wash: #272b5c;
    --holds: #7bd6a4;   --holds-bg: #16301f;
    --part: #e9b95e;    --part-bg: #382b10;
    --against: #ff9a8b; --against-bg: #401f1b;
    --unknown: #b6bcc6; --unknown-bg: #2a2d33;
    --up: #f29a66;  --down: #82b9ec;  --flat: #9a968d;
    --plate-edge: #000; --shadow: 0 0 0 1px rgba(255,255,255,.06), 0 18px 40px -20px rgba(0,0,0,.9);
    color-scheme: dark;
  }
}
.no-js .theme-btn, .no-js .hint, .no-js .copy { display: none; }
.no-js table.data th button::after { content: none; }
.no-js table.data th button { cursor: default; }
.no-js .zoom { cursor: default; }
[data-dir="up"] { --dc: var(--up); } [data-dir="down"] { --dc: var(--down); } [data-dir="flat"] { --dc: var(--flat); }

/* a long headline (over about 90 characters) steps down one size */
h1.long { font-size: clamp(30px, 3.5vw, 47px); line-height: 1.08; max-width: 25em; }
/* the answer of notes in the earlier format: plain text at the width of the page */
.lead.plain { grid-column: 1 / 13; font-size: 19px; line-height: 1.6; max-width: 46em; padding-right: 0; }
.lead.plain p { margin: 0 0 .8em; } .lead.plain h3, .lead.plain h4 { font-size: 21px; margin: 1.2em 0 .4em; }
.lead.plain li { margin: 0 0 .5em; }
.lead.alone { grid-column: 1 / 10; }
.hero .to-record { margin-top: 34px; padding-bottom: 0; border-top: 0; }

/* findings at a glance: the same rows as the list of claims, with the strength tag in place of a verdict */
.verdicts.glance .v-claim { font-weight: 600; font-size: 17px; line-height: 1.38; }
.verdicts .strength, .verdicts .tag { margin-top: 1px; }
.verdicts .v-tags { display: flex; flex-direction: column; align-items: flex-end; gap: 6px; margin-top: 1px; }

/* tags: strength carries the colour when the page has no verdicts; any other tag is a quiet outlined one */
.strength.filled { color: var(--tc); background: var(--tb); border-color: transparent; }
.strength.filled .dots i { border-color: var(--tc); }
.strength.filled[data-strength="solid"]       { --tc: var(--holds);   --tb: var(--holds-bg); }
.strength.filled[data-strength="suggestive"]  { --tc: var(--part);    --tb: var(--part-bg); }
.strength.filled[data-strength="exploratory"] { --tc: var(--unknown); --tb: var(--unknown-bg); }
.strength.filled[data-strength="solid"] .dots i,
.strength.filled[data-strength="suggestive"] .dots i:nth-child(-n+2),
.strength.filled[data-strength="exploratory"] .dots i:first-child { background: var(--tc); }
.tag.quiet { color: var(--ink); background: none; padding: 5px 11px; border: 1px solid var(--rule); }
.tag.quiet::before { content: none; }
.f-tags .strength + .note { margin-right: 8px; }

/* key counts: any number of items (style="--n:5") */
.counts { grid-template-columns: repeat(var(--n, 4), minmax(0, 1fr)); }
.counts dd { overflow-wrap: anywhere; }

/* figures */
.plate.narrow.tall { max-width: 760px; }
.plate.narrow.small { max-width: 620px; }
figcaption.legend { display: block; max-width: 62em; }
.fig-off { margin: 22px 0 0; font: 400 15px/1.5 var(--sans); color: var(--ink-2); max-width: 52em; }
.sec-head h2 + .plate { margin-top: 0; }
/* a figure shown as a slice of a wider figure: --x0 and --span are fractions of the image width, --ar is the
   shape of the slice. A click opens the whole figure. */
.zoom .crop { display: block; position: relative; overflow: hidden; aspect-ratio: var(--ar); }
.zoom .crop img { position: absolute; top: 0; left: calc(-100% * var(--x0) / var(--span)); width: calc(100% / var(--span)); height: 100%; max-width: none; }
.ov-crop { position: relative; overflow: hidden; background: #fff; border-radius: 4px; max-width: 100%; cursor: zoom-out; }
.overlay.full .ov-stage { overflow: auto; }

/* the request, word for word; a plainly stated note */
.said { margin: 0; padding: 14px 18px; background: var(--paper-2); border-left: 3px solid var(--rule); border-radius: 0 6px 6px 0;
  font: 400 16px/1.6 var(--sans); color: var(--ink); white-space: pre-wrap; overflow-wrap: anywhere; max-width: 52em; }
.callout { margin: 0 0 18px; padding: 12px 16px; border-left: 3px solid var(--part); background: var(--part-bg); color: var(--ink);
  font: 400 16px/1.55 var(--sans); max-width: 52em; border-radius: 0 6px 6px 0; }
details.terms .fold-body { padding-left: 24px; }
.intro .fold-row { margin-top: 26px; }
.intro details.fold + details.fold { margin-top: -1px; }

/* switcher: tile shape and row length come from the page (--ar, --cols) */
.sw-tiles { grid-template-columns: repeat(var(--cols, 5), minmax(0, 1fr)); }
.tile .zoom img, .big .zoom img { aspect-ratio: var(--ar, 1); object-fit: contain; }
.sw-set > .label { display: block; margin-top: 18px; color: var(--ink); }
.sw-note { margin: 14px 0 0; font: 400 15px/1.5 var(--sans); color: var(--ink-2); max-width: 62em; }
.big figcaption { font: 400 14px/1.4 var(--sans); color: var(--ink); }

/* table: a real table in the page; the script adds sorting and the filter */
table.data td.na { color: var(--ink-2); }
table.data td.name { white-space: normal; min-width: 10em; }
table.data { min-width: 0; }
table.data.many { min-width: 860px; }
.tbl-side { font-size: 14px; color: var(--ink-2); }
.tbl-side::after { content: " \2192"; color: var(--accent); }
.tbl-box { position: relative; }
.tbl-box.more-right { box-shadow: inset -18px 0 14px -14px color-mix(in srgb, var(--ink) 30%, transparent); }
.widget + .widget { margin-top: 64px; }
.more-figs .fold-body { padding-left: 0; }
.more-figs .plate { margin-top: 6px; }

/* limits and next steps written as plain text */
.limits-text, .steps-text { max-width: 37em; }
.steps .settles.bare::before { margin-bottom: 8px; }
.prompt.none { background: none; border-left-color: var(--rule); font: 400 15px/1.5 var(--sans); color: var(--ink-2); }

/* ---------- the record page: what the steps wrote, quiet ---------- */
.rec { font-family: var(--sans); }
.rec .sub, .rec .meta { margin: 8px 0 10px; font: 400 15px/1.55 var(--sans); color: var(--ink-2); max-width: 62em; }
.rec .section { padding-top: 64px; }
.rec .sec-head h2 { font-size: clamp(24px, 2.4vw, 30px); }
.rec ul.plain, .rec ol.plain { margin: 0; padding-left: 1.2em; font: 400 16px/1.55 var(--sans); max-width: 62em; }
.rec ul.plain li, .rec ol.plain li { margin: 0 0 .35em; }
.rec ol.plain { list-style: none; padding-left: 0; }
.rec .out { color: var(--ink-2); font-size: 14px; }
.rec .rules-text { font: 400 16px/1.55 var(--sans); max-width: 52em; }
.rec .rules-text ul { margin: 0; padding-left: 1.1em; } .rec .rules-text li { margin: 0 0 .5em; }
.rec .rules-text li::marker { color: var(--ink-2); }
.rec .more-text { font: 400 16px/1.6 var(--sans); max-width: 52em; }
.rstep > div { min-width: 0; }
.rstep div.note { margin: 10px 0 0; }
.rstep div.note p { margin: 0 0 .7em; } .rstep div.note p:last-child { margin-bottom: 0; }
.rstep div.note h4, .rstep div.note h5, .rstep div.note h6 { font: 600 16px/1.4 var(--sans); margin: 1em 0 .3em; }
.rstep figure.rfig { margin: 18px 0 0; max-width: 620px; }
.rstep figure.rfig.main { max-width: none; }
.rstep figure.rfig .frame { position: relative; background: var(--card); border: 1px solid var(--plate-edge); border-radius: 6px; padding: 10px;
  margin-top: 6px; }
.rstep figure.rfig figcaption { display: block; font: 400 15px/1.55 var(--sans); color: var(--ink-2); max-width: 62em; }
.rstep figure.rfig figcaption p { margin: 0 0 .6em; }
.fig-label { margin: 14px 0 0; font: 600 15px/1.4 var(--sans); color: var(--ink); }
.fig-label code { font-weight: 400; }
.fig-label, .rec p, .rec li, .rec summary, .rstep h3 { overflow-wrap: anywhere; }
.fig-label .path { display: block; font-weight: 400; font-size: 13px; color: var(--ink-2); }
.rstep details.working { margin-top: 14px; border: 1px dashed var(--rule); border-radius: 6px; padding: 6px 14px 10px; }
.rstep details.working > summary { cursor: pointer; font: 600 14px/1.5 var(--sans); color: var(--ink-2); }
.rstep details.plain { margin-top: 10px; }
.rstep details.plain > summary { cursor: pointer; font: 400 14px/1.5 var(--sans); color: var(--ink-2); }
.rec .scroll { overflow-x: auto; margin: 6px 0 12px; max-width: 100%; }
.rec .scroll table { border-collapse: collapse; font: 400 14px/1.4 var(--sans); }
.rec .scroll th, .rec .scroll td { border: 1px solid var(--rule); padding: 4px 9px; text-align: left; vertical-align: top; }
.rec .scroll th { background: var(--paper-2); font-weight: 600; }
.rec .scroll table.rows th, .rec .scroll table.rows td { white-space: nowrap; }
.rec ul.files { list-style: none; margin: 0; padding: 0; font: 400 14px/1.5 var(--sans); }
.rec ul.files li { padding: 2px 0; } .rec ul.files span { color: var(--ink-2); }
.rec pre { margin: 8px 0 0; padding: 10px 12px; background: var(--paper-2); border: 1px solid var(--rule); border-radius: 6px;
  overflow-x: auto; font-size: 13px; line-height: 1.5; color: var(--ink); }
.rec pre.wrap { white-space: pre-wrap; overflow-wrap: anywhere; }
.rec blockquote { margin: .5em 0; padding-left: .9em; border-left: 3px solid var(--rule); color: var(--ink-2); }
.rec .about p { margin: 0 0 12px; font: 400 15px/1.55 var(--sans); color: var(--ink-2); max-width: 62em; }
.rec .about p.callout { color: var(--ink); }
.rec .steps-list { margin-bottom: 26px; }

@media (max-width: 1020px) {
  .lead.alone { grid-column: 1 / 13; }
  .verdicts .v-tags { flex-direction: row; flex-wrap: wrap; align-items: center; }
}
@media (max-width: 720px) {
  .counts { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .counts div { border-left: 0 !important; padding-left: 0 !important; border-top: 1px solid var(--rule); }
  .counts div:nth-child(even) { border-left: 1px solid var(--rule) !important; padding-left: var(--gap) !important; }
  .counts div:nth-child(-n+2) { border-top: 0; }
  .verdicts .strength, .verdicts .v-tags { grid-column: 2; justify-self: start; margin-top: 8px; }
  .sw-tiles { grid-template-columns: none; grid-auto-columns: 62%; }
  .lead.plain { font-size: 17px; }
}
@media print {
  .tbl-side, .rec-foot, .bar { display: none !important; }
  .sw-set[hidden] { display: block !important; }
  details.working, .rstep { break-inside: auto; }
}
.lead p + p { margin-top: .7em; }
.f-claim { margin: 14px 0 0; font: 400 16px/1.5 var(--sans); color: var(--ink-2); max-width: 44em; }
.f-claim .label { margin-right: 8px; }
.to-record .files { display: block; margin-top: 6px; }
.tbl-cap p, .sw-note p { margin: 0 0 .4em; }
.intro-part h4, .f-lede h4, .fold-body h4 { font: 600 17px/1.4 var(--sans); margin: 1em 0 .3em; }
.fold-body p { margin: 0 0 .6em; }
"""

BOOT = r"""
/* Theme: ?theme=dark|light in the address, then the saved choice, then the system setting. */
(function () {
  var d = document.documentElement, t = null;
  d.classList.remove('no-js');
  try { t = new URLSearchParams(location.search).get('theme'); } catch (e) {}
  if (t !== 'dark' && t !== 'light') { try { t = localStorage.getItem('report-theme'); } catch (e) { t = null; } }
  if (t !== 'dark' && t !== 'light') t = (window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches) ? 'dark' : 'light';
  d.setAttribute('data-theme', t);
})();
"""

SCRIPT = r"""
/* The fixed script of the page: the same for every session. It reads only what the page holds (data attributes,
   the table and the pictures that are already there) and loads nothing. */
(function () {
  'use strict';
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var el = function (tag, attrs, kids) {
    var n = document.createElement(tag);
    for (var k in (attrs || {})) { if (k === 'text') n.textContent = attrs[k]; else n.setAttribute(k, attrs[k]); }
    (kids || []).forEach(function (c) { if (c) n.appendChild(c); });
    return n;
  };
  var root = document.documentElement;

  /* ---- theme: the button switches, the choice is kept, links to the other page carry it ---- */
  var tBtn = $('[data-theme-toggle]'), tLab = $('[data-theme-label]');
  function showTheme() { if (tLab) tLab.textContent = root.getAttribute('data-theme') === 'dark' ? 'Light' : 'Dark'; }
  function keepTheme() {
    $$('a[data-keep-theme]').forEach(function (a) {
      var h = a.getAttribute('href').split('#'), base = h[0].split('?')[0];
      a.setAttribute('href', base + '?theme=' + root.getAttribute('data-theme') + (h[1] ? '#' + h[1] : ''));
    });
  }
  if (tBtn) tBtn.addEventListener('click', function () {
    var t = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    root.setAttribute('data-theme', t);
    try { localStorage.setItem('report-theme', t); } catch (e) {}
    showTheme(); keepTheme();
  });
  showTheme(); keepTheme();

  /* ---- contents bar: one link per [data-nav] section, the one in view is marked ---- */
  var nav = $('[data-contents]'), links = {}, secs = $$('[data-nav]');
  if (nav && secs.length) {
    secs.forEach(function (sec) {
      var a = $$('a', nav).filter(function (x) { return x.getAttribute('href') === '#' + sec.id; })[0];
      if (!a) { a = el('a', { href: '#' + sec.id, text: sec.getAttribute('data-nav') }); nav.appendChild(a); }
      links[sec.id] = a;
    });
    var mark = function () {
      var line = window.innerHeight * 0.3, cur = null;
      secs.forEach(function (sec) { if (sec.getBoundingClientRect().top <= line) cur = sec.id; });
      if (window.scrollY > 0 && window.innerHeight + window.scrollY >= root.scrollHeight - 4) cur = secs[secs.length - 1].id;
      for (var id in links) {
        var on = id === cur;
        if (on && links[id].getAttribute('aria-current') !== 'true' && nav.scrollWidth > nav.clientWidth) {
          nav.scrollLeft = links[id].offsetLeft - nav.offsetLeft - 16;
        }
        links[id].setAttribute('aria-current', on ? 'true' : 'false');
      }
    };
    window.addEventListener('scroll', mark, { passive: true }); window.addEventListener('resize', mark); mark();
  }

  /* ---- enlarge: any [data-zoom] opens its picture; Esc, Close or a click outside closes ---- */
  var ov = null, lastFocus = null;
  function closeOv() { if (ov) { ov.remove(); ov = null; document.body.style.overflow = ''; if (lastFocus) lastFocus.focus(); } }
  function openOv(src, title, crop) {
    closeOv(); lastFocus = document.activeElement;
    var img = el('img', { src: src, alt: title || '' }), part = null;
    if (crop) {
      var c = crop.split(/\s+/).map(parseFloat), span = c[1] - c[0];
      img.style.cssText = 'position:absolute;top:0;height:100%;max-width:none;max-height:none;padding:0;border-radius:0;width:' +
        (100 / span) + '%;left:' + (-100 * c[0] / span) + '%';
      part = el('div', { 'class': 'ov-crop' }, [img]);
      img.addEventListener('load', function () {
        var ar = span * img.naturalWidth / img.naturalHeight;
        part.style.aspectRatio = ar; part.style.width = 'min(100%, calc((100vh - 90px) * ' + ar.toFixed(4) + '))';
      });
    }
    var size = el('button', { type: 'button', text: 'Actual size' });
    var close = el('button', { type: 'button', text: 'Close (Esc)' });
    var stage = el('div', { 'class': 'ov-stage' }, [part || img]);
    if (part) size.hidden = true;
    ov = el('div', { 'class': 'overlay', role: 'dialog', 'aria-modal': 'true', 'aria-label': title || 'Figure' },
      [el('div', { 'class': 'ov-bar' }, [el('span', { 'class': 't', text: title || '' }), size, close]), stage]);
    var flip = function (e) {
      if (e) e.stopPropagation();
      if (part) { closeOv(); return; }
      var full = ov.classList.toggle('full'); size.textContent = full ? 'Fit to window' : 'Actual size';
    };
    size.addEventListener('click', flip); img.addEventListener('click', flip);
    close.addEventListener('click', closeOv);
    stage.addEventListener('click', function (e) { if (e.target === stage) closeOv(); });
    document.body.appendChild(ov); document.body.style.overflow = 'hidden'; close.focus();
  }
  document.addEventListener('click', function (e) {
    var z = e.target.closest ? e.target.closest('[data-zoom]') : null; if (!z) return;
    var ref = z.getAttribute('data-zoom'), im = ref ? document.getElementById(ref) : $('img', z);
    if (im) openOv(im.currentSrc || im.src, z.getAttribute('data-title') || im.alt || '', z.getAttribute('data-crop'));
  });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeOv(); });

  /* ---- copy buttons: the text of the <code> beside the button ---- */
  document.addEventListener('click', function (e) {
    var b = e.target.closest ? e.target.closest('[data-copy]') : null; if (!b) return;
    var text = $('code', b.parentNode).textContent;
    var done = function () { b.textContent = 'Copied'; b.setAttribute('data-done', ''); setTimeout(function () { b.textContent = 'Copy'; b.removeAttribute('data-done'); }, 1600); };
    var fallback = function () {
      var ta = el('textarea'); ta.value = text; ta.style.position = 'fixed'; ta.style.opacity = '0'; document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy'); done(); } catch (err) { b.textContent = 'Select and copy'; }
      ta.remove();
    };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, fallback); else fallback();
  });

  /* ---- figure switcher: every set is in the page ([data-set]); buttons choose the set, and all of its
          pictures in rows or two of them side by side ---- */
  $$('[data-switcher]').forEach(function (box) {
    var sets = $$('[data-set]', box); if (!sets.length) return;
    var state = { set: 0, mode: 'all', pick: [null, null] };
    var controls = $('[data-controls]', box), setSeg = el('div', { 'class': 'seg', role: 'group', 'aria-label': 'What to show' });
    var modeSeg = el('div', { 'class': 'seg', role: 'group', 'aria-label': 'Layout' }), pair = el('div', { 'class': 'sw-pair' });
    controls.appendChild(setSeg); controls.appendChild(modeSeg); controls.hidden = false;
    box.appendChild(pair);
    function units(set) {
      return $$('[data-unit]', set).map(function (t) {
        var row = t.closest('[data-group]');
        return { name: t.getAttribute('data-unit'), group: row ? row.getAttribute('data-group') : '', tile: t };
      });
    }
    function label(u) { return (u.group ? u.group + ' · ' : '') + u.name; }
    function key(u) { return u.group + '\u0001' + u.name; }
    function draw() {
      var set = sets[state.set], us = units(set), groups = [];
      us.forEach(function (u) { if (groups.indexOf(u.group) < 0) groups.push(u.group); });
      sets.forEach(function (s, i) { s.hidden = i !== state.set; var n = $('[data-set-name]', s); if (n) n.hidden = true; });
      setSeg.textContent = ''; modeSeg.textContent = ''; pair.textContent = '';
      if (sets.length > 1) sets.forEach(function (s, i) {
        var b = el('button', { type: 'button', 'aria-pressed': String(i === state.set), text: s.getAttribute('data-label') });
        b.addEventListener('click', function () { state.set = i; draw(); }); setSeg.appendChild(b);
      });
      if (us.length > 1) [['all', box.getAttribute('data-word-all')], ['pair', box.getAttribute('data-word-pair')]].forEach(function (m) {
        var b = el('button', { type: 'button', 'aria-pressed': String(m[0] === state.mode), text: m[1] });
        b.addEventListener('click', function () { state.mode = m[0]; draw(); }); modeSeg.appendChild(b);
      });
      var all = $('[data-all]', set), two = state.mode === 'pair' && us.length > 1;
      all.hidden = two; pair.hidden = !two;
      if (!two) return;
      [0, 1].forEach(function (side) {
        var want = state.pick[side], cur = us.filter(function (u) { return key(u) === want; })[0];
        if (!cur) {
          var g = groups.length > 1 ? groups[Math.min(side, groups.length - 1)] : null;
          cur = g !== null ? us.filter(function (u) { return u.group === g; })[0] : us[Math.min(side, us.length - 1)];
        }
        state.pick[side] = key(cur);
        var sel = el('select', { 'aria-label': side ? 'Right picture' : 'Left picture' });
        groups.forEach(function (g) {
          var home = g ? sel.appendChild(el('optgroup', { label: g })) : sel;
          us.filter(function (u) { return u.group === g; }).forEach(function (u) {
            var o = el('option', { value: key(u), text: label(u) }); if (key(u) === key(cur)) o.selected = true; home.appendChild(o);
          });
        });
        sel.addEventListener('change', function () { state.pick[side] = sel.value; draw(); });
        var from = $('img', cur.tile), im = el('img', { src: from.src, alt: from.alt });
        if (from.getAttribute('width')) { im.setAttribute('width', from.getAttribute('width')); im.setAttribute('height', from.getAttribute('height')); }
        var zoom = el('button', { 'class': 'zoom', type: 'button', 'data-zoom': '', 'data-title': $('[data-zoom]', cur.tile).getAttribute('data-title') || label(cur) }, [im]);
        pair.appendChild(el('figure', { 'class': 'big' }, [sel, zoom, el('figcaption', { text: label(cur) })]));
      });
      pair.style.cssText = set.querySelector('.sw-tiles') ? set.querySelector('.sw-tiles').style.cssText : '';
    }
    draw();
  });

  /* ---- table: the rows are in the page; a click on a column head sorts, the box filters ---- */
  $$('[data-table]').forEach(function (box) {
    var table = $('table', box), tbody = table && $('tbody', table); if (!tbody) return;
    var heads = $$('thead th', table), rows = $$('tr', tbody), sort = { col: -1, dir: 1 }, q = '';
    var tools = $('[data-tools]', box), scroller = $('.tbl-box', box), count = el('span');
    var words = function (k, d) { return box.getAttribute('data-word-' + k) || d; };
    heads.forEach(function (th, i) {
      var st = th.getAttribute('aria-sort');
      if (st === 'ascending' || st === 'descending') sort = { col: i, dir: st === 'ascending' ? 1 : -1 };
      var b = $('button', th); if (!b) return;
      b.disabled = false;
      b.addEventListener('click', function () {
        sort = { col: i, dir: sort.col === i ? -sort.dir : (th.hasAttribute('data-num') ? -1 : 1) }; draw(true);
      });
    });
    var value = function (tr, i, num) {
      var td = tr.children[i], v = td ? (td.hasAttribute('data-v') ? td.getAttribute('data-v') : td.textContent) : '';
      if (!num) return v.toLowerCase();
      return v === '' ? NaN : parseFloat(v);
    };
    if (tools) {
      if (rows.length > 8) {
        var input = el('input', { type: 'search', placeholder: words('filter', 'Filter'), 'aria-label': words('filter', 'Filter') });
        input.addEventListener('input', function () { q = input.value.trim().toLowerCase(); draw(false); });
        tools.appendChild(input);
      }
      tools.appendChild(count);
      var side = el('span', { 'class': 'tbl-side', text: words('side', 'Scroll sideways for more columns') });
      tools.appendChild(side); tools.hidden = false;
      var edge = function () {
        var more = scroller.scrollWidth > scroller.clientWidth + 2;
        side.hidden = !more;
        scroller.classList.toggle('more-right', more && scroller.scrollLeft + scroller.clientWidth < scroller.scrollWidth - 2);
      };
      scroller.addEventListener('scroll', edge, { passive: true }); window.addEventListener('resize', edge); setTimeout(edge, 0);
    }
    function draw(sorted) {
      if (sorted && sort.col >= 0) {
        var num = heads[sort.col].hasAttribute('data-num');
        rows.sort(function (a, b) {
          var x = value(a, sort.col, num), y = value(b, sort.col, num);
          if (num) {
            if (isNaN(x) || isNaN(y)) return isNaN(x) && isNaN(y) ? 0 : isNaN(x) ? 1 : -1;
            return (x - y) * sort.dir;
          }
          if ((x === '') !== (y === '')) return x === '' ? 1 : -1;
          return (x < y ? -1 : x > y ? 1 : 0) * sort.dir;
        });
        rows.forEach(function (tr) { tbody.appendChild(tr); });
      }
      heads.forEach(function (th, i) { th.setAttribute('aria-sort', i === sort.col ? (sort.dir > 0 ? 'ascending' : 'descending') : 'none'); });
      var shown = 0;
      rows.forEach(function (tr) { var on = !q || tr.textContent.toLowerCase().indexOf(q) >= 0; tr.hidden = !on; shown += on; });
      count.textContent = shown + ' ' + words('of', 'of') + ' ' + rows.length + ' ' + words('rows', 'rows');
    }
    draw(false);
  });

  /* ---- a link to something inside a fold opens the fold; printing opens every fold ---- */
  function openAround(t) { for (var n = t; n; n = n.parentElement) if (n.tagName === 'DETAILS') n.open = true; }
  function openTarget() {
    var id = decodeURIComponent(location.hash.slice(1)); if (!id) return;
    var t = document.getElementById(id); if (t) { openAround(t); t.scrollIntoView(); }
  }
  window.addEventListener('hashchange', openTarget); openTarget();
  document.addEventListener('click', function (e) {
    var a = e.target.closest ? e.target.closest('a[href^="#"]') : null; if (!a) return;
    openAround(document.getElementById(decodeURIComponent(a.getAttribute('href').slice(1))));
  });
  window.addEventListener('beforeprint', function () { $$('details').forEach(function (x) { x.open = true; }); });
})();
"""
