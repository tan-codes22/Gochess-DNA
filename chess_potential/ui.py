"""Shared UI design system for the Gochess DNA web app.

A single source of truth for the brand look (light, minimal SaaS — in the
spirit of Linear / Notion / Stripe / Vercel) used by every page: landing,
dashboard, compare, scout and coach. Exposes:

  * BRAND            -> colour tokens
  * CSS              -> the full stylesheet (one string, no f-strings)
  * LOGO_SVG         -> inline brand mark
  * page(...)        -> wraps body HTML in the full document shell (nav+footer)
  * topnav / footer  -> shell pieces
"""

from __future__ import annotations

import os

# Static asset directory. Drop the official logo here as `logo.png` (or
# `logo.svg`) and it is used automatically everywhere the brand mark appears.
STATIC_DIR = os.path.normpath(
    os.environ.get("GOCHESS_STATIC_DIR",
                   os.path.join(os.path.dirname(__file__), "static")))


def _mark_file() -> str | None:
    """Glyph-only logo (shield, no wordmark) for the nav/footer brand lockup.

    Prefer an explicit glyph file; otherwise fall back to a full logo image.
    """
    for name in ("logo-mark.svg", "logo-mark.png", "logo.png", "logo.svg",
                 "logo.jpg", "logo.jpeg", "logo.webp"):
        if os.path.isfile(os.path.join(STATIC_DIR, name)):
            return "/static/" + name
    return None


def _full_logo_file() -> str | None:
    """Full logo with wordmark, used for favicon / standalone display."""
    for name in ("logo.png", "logo.svg", "logo.jpg", "logo.jpeg", "logo.webp"):
        if os.path.isfile(os.path.join(STATIC_DIR, name)):
            return "/static/" + name
    return None


BRAND = {
    "teal": "#14B8CC",
    "teal_strong": "#0E97A8",
    "teal_soft": "#E6F8FB",
    "ink": "#1B333B",
    "slate": "#2B4A54",
}

# Gochess enrollment contact (used in footer + every CTA).
CONTACT_PHONE = "+91 8762562549"
CONTACT_PHONE_TEL = "+918762562549"
CONTACT_EMAIL = "contact.gochess@gmail.com"

# Inline brand mark fallback: banner shield (double-line border, pointed base)
# with two facing crowned kings — slate left, teal right — echoing the Gochess
# logo. Used only when no real logo file is present in STATIC_DIR.
LOGO_SVG = """
<svg class="logo-mark" viewBox="0 0 60 70" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
  <path d="M7 6h46v42c0 1.5-.8 2.9-2 3.7L30 66 9 51.7C7.8 50.9 7 49.5 7 48V6z" fill="#fff" stroke="#2B4A54" stroke-width="2.4"/>
  <path d="M12 11h36v37c0 .8-.4 1.5-1.1 2L30 61 13.1 50c-.7-.5-1.1-1.2-1.1-2V11z" fill="none" stroke="#2B4A54" stroke-width="1.3"/>
  <!-- left king (slate), facing right -->
  <path d="M26 17l2.2 3.4 2.3-2-.5 4.6h-7.6l-.5-4.8 2.4 2.1L26 17z" fill="#2B4A54"/>
  <path d="M22.3 24h7.5v3.3h-7.5z" fill="#2B4A54"/>
  <path d="M23.1 28h6.7l-.7 12.6c-.1 1.5-.7 2.7-2.8 4.5-2.5-1.6-3.1-3.2-3.2-4.9L23.1 28z" fill="#2B4A54"/>
  <rect x="20.8" y="45" width="9.4" height="3.6" rx="1.2" fill="#2B4A54"/>
  <!-- right king (teal), facing left -->
  <path d="M34 17l1.4 3.3 2.4-2.1-.5 4.8h-7.6l-.5-4.6 2.3 2L34 17z" fill="#14B8CC"/>
  <path d="M30.2 24h7.5v3.3h-7.5z" fill="#14B8CC"/>
  <path d="M30.2 28h6.7l-.2 12.2c-.1 1.7-.7 3.3-3.2 4.9-2.1-1.8-2.7-3-2.8-4.5L30.2 28z" fill="#14B8CC"/>
  <rect x="29.8" y="45" width="9.4" height="3.6" rx="1.2" fill="#14B8CC"/>
</svg>
"""


def brand_mark() -> str:
    """The brand lockup for nav/footer.

    Priority:
      1. A full logo file the user dropped in static/ (logo.png/jpg/svg ...) —
         it already contains the wordmark, so we render it alone (the CSS hides
         the duplicate "GO CHESS" text via the `has-logo` class).
      2. A glyph-only file (logo-mark.svg) — paired with the text wordmark.
      3. The inline SVG fallback — paired with the text wordmark.
    """
    full = _full_logo_file()
    if full:
        return f'<img class="logo-mark logo-full" src="{full}" alt="Go Chess"/>'
    glyph = _mark_file()
    if glyph:
        return f'<img class="logo-mark" src="{glyph}" alt="Go Chess"/>'
    return LOGO_SVG

CSS = """
:root{
  --teal:#14B8CC; --teal-strong:#0E97A8; --teal-soft:#E6F8FB;
  --ink:#15303A; --slate:#2B4A54; --muted:#5C6B72; --muted-2:#8A979D;
  --bg:#F6F9FB; --surface:#FFFFFF; --surface-2:#FBFDFE; --border:#E6ECEF;
  --good:#15A47A; --good-bg:#E6F6F0; --warn:#C98A12; --warn-bg:#FCF3E2;
  --bad:#E0544B; --bad-bg:#FBECEA; --shadow:0 1px 2px rgba(20,40,50,.04),0 8px 24px rgba(20,40,50,.06);
  --shadow-lg:0 4px 12px rgba(20,40,50,.08),0 24px 48px rgba(20,40,50,.10);
  --radius:16px; --radius-sm:10px; --maxw:1180px;
  --font:"Inter",-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;font-family:var(--font);background:var(--bg);color:var(--ink);
  line-height:1.5;-webkit-font-smoothing:antialiased;font-size:15px}
h1,h2,h3,h4{margin:0;letter-spacing:-.02em;color:var(--ink);font-weight:700}
a{color:inherit;text-decoration:none}
.container{max-width:var(--maxw);margin:0 auto;padding:0 24px}
.muted{color:var(--muted)}
.tabular{font-variant-numeric:tabular-nums}

/* ---------- nav ---------- */
.nav{position:sticky;top:0;z-index:100;background:rgba(255,255,255,.82);
  backdrop-filter:saturate(180%) blur(12px);border-bottom:1px solid var(--border)}
.nav .container{display:flex;align-items:center;gap:20px;height:64px}
.brand{display:flex;align-items:center;gap:10px;font-weight:800;font-size:18px;letter-spacing:-.02em}
.brand .gc-go{color:var(--teal)}.brand .gc-chess{color:var(--slate)}
.logo-mark{width:32px;height:37px;flex-shrink:0;object-fit:contain}
/* A full logo image carries its own wordmark — show it bigger, drop the text. */
.logo-mark.logo-full{width:auto;height:42px}
.brand:has(.logo-full) .brand-word{display:none}
.nav .links{display:flex;gap:6px;margin-left:8px}
.nav .links a{padding:8px 12px;border-radius:8px;color:var(--muted);font-weight:600;font-size:14px}
.nav .links a:hover{color:var(--ink);background:var(--surface-2)}
.nav .links a.active{color:var(--teal-strong)}
.nav .spacer{flex:1}
.hamb{display:none;background:none;border:none;font-size:22px;color:var(--ink);cursor:pointer;padding:4px 8px}
.mobnav{display:none;flex-direction:column;background:var(--surface);border-bottom:1px solid var(--border);
  position:sticky;top:64px;z-index:99}
.mobnav.open{display:flex}
.mobnav a{padding:13px 24px;border-bottom:1px solid var(--border);color:var(--ink);font-weight:600;font-size:15px}
.mobnav a:active{background:var(--surface-2)}
@media(max-width:980px){.nav .links{display:none}.hamb{display:block}.hide-mob{display:none}}

/* ---------- buttons ---------- */
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;cursor:pointer;
  font-family:var(--font);font-weight:600;font-size:14px;padding:10px 16px;border-radius:10px;
  border:1px solid transparent;transition:all .15s ease;white-space:nowrap;text-decoration:none}
.btn:active{transform:translateY(1px)}
.btn-primary{background:var(--teal);color:#fff;box-shadow:0 1px 2px rgba(14,151,168,.3)}
.btn-primary:hover{background:var(--teal-strong)}
.btn-ghost{background:var(--surface);color:var(--ink);border-color:var(--border)}
.btn-ghost:hover{border-color:var(--teal);color:var(--teal-strong)}
.btn-sm{padding:7px 12px;font-size:13px;border-radius:9px}
.btn-block{width:100%}
.btn[disabled]{opacity:.55;cursor:default}

/* ---------- cards ---------- */
.card{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);
  padding:22px 24px;box-shadow:var(--shadow)}
.card.pad-lg{padding:28px 30px}
.card h2{font-size:18px;display:flex;align-items:center;gap:8px}
.card .desc{color:var(--muted);font-size:13.5px;margin:4px 0 16px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:20px}
.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}
.stack{display:flex;flex-direction:column;gap:20px}
@media(max-width:860px){.grid2,.grid3{grid-template-columns:1fr}}

/* ---------- section heading ---------- */
.section{padding:34px 0}
.eyebrow{color:var(--teal-strong);font-weight:700;font-size:12.5px;letter-spacing:.08em;text-transform:uppercase}
.section h2.big{font-size:30px;margin-top:6px}
.section .lead{color:var(--muted);font-size:16px;max-width:620px;margin-top:8px}

/* ---------- stat / kpi ---------- */
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:16px}
.kpi{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);padding:18px 20px;box-shadow:var(--shadow)}
.kpi .label{font-size:12px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted);font-weight:600}
.kpi .val{font-size:32px;font-weight:800;margin-top:6px;letter-spacing:-.03em}
.kpi .sub{font-size:12px;color:var(--muted-2);margin-top:2px}
.kpi .val .unit{font-size:15px;color:var(--muted);font-weight:600}

/* ---------- bars ---------- */
.rowbar{display:flex;align-items:center;gap:12px;margin:9px 0;font-size:13.5px}
.rowbar .lab{width:170px;color:var(--muted);flex-shrink:0}
.rowbar .track{flex:1;height:10px;background:#EEF2F4;border-radius:6px;overflow:hidden}
.rowbar .fill{height:100%;border-radius:6px;background:var(--teal);transition:width .8s cubic-bezier(.2,.8,.2,1)}
.rowbar .pct{width:72px;text-align:right;font-weight:600}

/* ---------- pills / badges ---------- */
.pill{display:inline-flex;align-items:center;gap:5px;padding:3px 10px;border-radius:999px;font-size:12px;font-weight:700}
.pill.good{background:var(--good-bg);color:var(--good)}
.pill.warn{background:var(--warn-bg);color:var(--warn)}
.pill.bad{background:var(--bad-bg);color:var(--bad)}
.pill.teal{background:var(--teal-soft);color:var(--teal-strong)}
.badges{display:flex;flex-wrap:wrap;gap:12px}
.badge{border:1px solid var(--border);border-radius:12px;padding:12px 14px;background:var(--surface-2);min-width:160px}
.badge .bn{font-weight:700;font-size:13.5px}.badge .bd{font-size:12px;color:var(--muted);margin-top:3px}
.badge.gold{border-color:#E7C65A;background:linear-gradient(180deg,#FFFBEF,#fff)}
.badge.silver{border-color:#C7D0D6}.badge.bronze{border-color:#E0B089}
.badge.special{border-color:var(--teal);background:linear-gradient(180deg,var(--teal-soft),#fff)}

/* ---------- tables ---------- */
table{width:100%;border-collapse:collapse;font-size:13.5px}
th,td{text-align:left;padding:10px 12px;border-bottom:1px solid var(--border)}
th{color:var(--muted);font-weight:600;text-transform:uppercase;font-size:11px;letter-spacing:.04em}
td.num{text-align:right;font-variant-numeric:tabular-nums}
tr:last-child td{border-bottom:none}

/* ---------- charts ---------- */
.chartbox{position:relative;height:320px;width:100%}

/* ---------- search ---------- */
.searchcard{background:var(--surface);border:1px solid var(--border);border-radius:20px;
  padding:22px;box-shadow:var(--shadow-lg)}
.seg{display:inline-flex;gap:4px;background:#EEF2F4;border-radius:11px;padding:4px;margin-bottom:14px}
.seg button{border:none;background:transparent;padding:9px 16px;border-radius:8px;cursor:pointer;
  font-weight:600;font-size:13.5px;color:var(--muted);font-family:var(--font)}
.seg button.active{background:var(--surface);color:var(--teal-strong);box-shadow:var(--shadow)}
.field{display:flex;gap:10px;flex-wrap:wrap}
.field input{flex:1;min-width:200px;padding:14px 16px;border:1px solid var(--border);border-radius:12px;
  font-size:15px;font-family:var(--font);background:var(--surface)}
.field input:focus{outline:none;border-color:var(--teal);box-shadow:0 0 0 3px var(--teal-soft)}
.searchcard .hint{font-size:12.5px;color:var(--muted-2);margin-top:10px}
.searchcard .err{display:none;margin-top:12px;padding:11px 14px;border-radius:10px;
  background:var(--bad-bg);color:var(--bad);font-size:13.5px;border:1px solid #f3cfca}

/* ---------- toolbar (report) ---------- */
.toolbar{position:sticky;top:64px;z-index:40;display:flex;flex-wrap:wrap;gap:8px;align-items:center;
  padding:12px 0;background:rgba(246,249,251,.9);backdrop-filter:blur(8px);margin-bottom:6px}
.toolbar .spacer{flex:1}
.toast{font-size:12.5px;color:var(--good);font-weight:700;opacity:0;transition:opacity .3s}
.toast.show{opacity:1}

/* ---------- hero ---------- */
.hero{position:relative;overflow:hidden;padding:64px 0 36px}
.hero:before{content:"";position:absolute;inset:0;z-index:0;
  background:radial-gradient(800px 380px at 78% -8%,rgba(20,184,204,.16),transparent 60%),
             radial-gradient(560px 300px at 10% 0%,rgba(43,74,84,.07),transparent 60%)}
.hero .container{position:relative;z-index:1}
.hero h1{font-size:52px;line-height:1.05;letter-spacing:-.035em;max-width:760px}
.hero h1 .grad{background:linear-gradient(100deg,var(--teal),var(--teal-strong));-webkit-background-clip:text;background-clip:text;color:transparent}
.hero p.sub{font-size:18px;color:var(--muted);max-width:560px;margin:18px 0 26px}
.hero .searchwrap{max-width:640px}
@media(max-width:760px){.hero h1{font-size:36px}.hero{padding:40px 0 20px}}

/* ---------- feature grid ---------- */
.feat{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);padding:22px;box-shadow:var(--shadow);transition:transform .15s,box-shadow .15s}
.feat:hover{transform:translateY(-3px);box-shadow:var(--shadow-lg)}
.feat .ico{width:42px;height:42px;border-radius:11px;display:flex;align-items:center;justify-content:center;
  background:var(--teal-soft);color:var(--teal-strong);font-size:20px;margin-bottom:12px}
.feat h3{font-size:16px}.feat p{color:var(--muted);font-size:13.5px;margin:6px 0 0}

/* ---------- steps ---------- */
.steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:14px}
.step-c{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius-sm);padding:16px;position:relative}
.step-c .n{width:26px;height:26px;border-radius:8px;background:var(--ink);color:#fff;font-weight:700;font-size:13px;display:flex;align-items:center;justify-content:center;margin-bottom:10px}
.step-c h4{font-size:14px}.step-c p{color:var(--muted);font-size:12.5px;margin:4px 0 0}

/* ---------- roadmap / misc ---------- */
.tabs{display:flex;gap:8px;margin-bottom:14px;flex-wrap:wrap}
.tabs button{padding:8px 14px;border-radius:9px;border:1px solid var(--border);background:var(--surface);
  color:var(--muted);cursor:pointer;font-weight:600;font-size:13px;font-family:var(--font)}
.tabs button.active{border-color:var(--teal);color:var(--teal-strong);background:var(--teal-soft)}
.road .ri{border-left:2px solid var(--teal);padding:2px 0 2px 14px;margin:0 0 14px}
.road .ri .ra{font-weight:700;font-size:13.5px}.road .ri .rt{font-size:13.5px;color:var(--muted);margin-top:2px}
.mist .why{color:var(--muted);font-size:12.5px;margin-top:4px;font-style:italic}
.fp-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:12px}
.fp-step{background:var(--surface-2);border:1px solid var(--border);border-radius:12px;padding:14px;text-align:center}
.fp-step .t{font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:var(--muted)}
.fp-step .v{font-size:26px;font-weight:800;margin:4px 0;letter-spacing:-.02em}
.fp-step .r{font-size:11px;color:var(--muted-2)}
.fp-step.peak{border-color:var(--teal);background:var(--teal-soft)}
.gauge{font-size:48px;font-weight:800;letter-spacing:-.03em}.gauge small{font-size:16px;color:var(--muted);font-weight:600}

/* ---------- heatmap ---------- */
.heat{display:grid;gap:5px}
.heat .hcell{padding:14px 8px;border-radius:8px;text-align:center;font-size:12.5px;font-weight:700;color:#0c2228}
.heat .hlabel{display:flex;align-items:center;font-size:12.5px;color:var(--muted);font-weight:600}
.heat .hhead{font-size:11px;color:var(--muted);text-align:center;text-transform:uppercase;letter-spacing:.03em;padding-bottom:2px}

/* ---------- simple english ---------- */
.simple{background:linear-gradient(135deg,#F0FBFD,#fff);border:1px solid var(--teal)}
.simple h2{font-size:22px}.simple p{font-size:15.5px;line-height:1.75;margin:12px 0;color:var(--ink)}
.qa{margin-top:18px;border-top:1px solid var(--border);padding-top:16px;display:grid;grid-template-columns:1fr 1fr;gap:16px}
.qa .q{font-weight:700;font-size:14px;color:var(--ink)}.qa .a{color:var(--muted);font-size:13.5px;margin-top:3px}
@media(max-width:760px){.qa{grid-template-columns:1fr}}
.report-note{margin:24px 0 4px;padding:16px 18px;border-left:3px solid var(--teal);background:var(--teal-soft);
  border-radius:0 10px 10px 0;color:var(--slate);font-size:13.5px;line-height:1.65}

/* ---------- about ---------- */
.about{background:linear-gradient(180deg,#fff,var(--surface-2));border-top:1px solid var(--border);border-bottom:1px solid var(--border)}
.about .vals{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:16px;margin-top:22px}
.about .val h4{font-size:15px;display:flex;gap:8px;align-items:center}
.about .val p{color:var(--muted);font-size:13.5px;margin-top:6px}

/* ---------- CTA band ---------- */
.ctaband{padding:28px 0 0}
.ctacard{background:linear-gradient(120deg,var(--slate),#173842);color:#fff;border-radius:20px;
  padding:28px 32px;display:flex;gap:24px;justify-content:space-between;align-items:center;flex-wrap:wrap;box-shadow:var(--shadow-lg)}
.ctacard h3{color:#fff;font-size:22px}
.ctacard p{color:rgba(255,255,255,.82);margin-top:6px;font-size:14px;max-width:420px}
.ctacard .btn-ghost{background:rgba(255,255,255,.12);color:#fff;border-color:rgba(255,255,255,.28)}
.ctacard .btn-ghost:hover{background:rgba(255,255,255,.2);color:#fff;border-color:#fff}
.ctacard .btn-primary{background:var(--teal)}
.ctabtns{display:flex;gap:10px;flex-wrap:wrap;max-width:560px}

/* ---------- footer ---------- */
footer.ft{border-top:1px solid var(--border);background:var(--surface);margin-top:40px}
footer.ft .enroll{background:var(--teal-soft);border:1px solid #bfeef4;border-radius:12px;padding:12px 14px;margin-top:12px}
footer.ft .enroll .lbl{font-size:11px;text-transform:uppercase;letter-spacing:.05em;color:var(--teal-strong);font-weight:700}
footer.ft .enroll a{display:block;color:var(--ink);font-weight:600;font-size:14px;padding:2px 0}
footer.ft .enroll a:hover{color:var(--teal-strong)}
footer.ft .container{display:flex;flex-wrap:wrap;gap:24px;justify-content:space-between;padding:30px 24px}
footer.ft .col h5{font-size:12px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted-2);margin-bottom:10px}
footer.ft .col a{display:block;color:var(--muted);font-size:13.5px;padding:3px 0}
footer.ft .col a:hover{color:var(--teal-strong)}
footer.ft .copy{color:var(--muted-2);font-size:12.5px;width:100%;border-top:1px solid var(--border);padding:16px 24px}

/* ---------- loading / empty / error ---------- */
#overlay{position:fixed;inset:0;z-index:200;background:rgba(246,249,251,.86);backdrop-filter:blur(4px);
  display:none;align-items:center;justify-content:center;flex-direction:column;gap:18px}
#overlay.show{display:flex}
.spinner{width:46px;height:46px;border-radius:50%;border:4px solid var(--teal-soft);border-top-color:var(--teal);animation:spin .8s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
#overlay .msg{font-weight:600;color:var(--ink)}#overlay .sub{color:var(--muted);font-size:13px}
.empty{text-align:center;padding:48px 20px;color:var(--muted)}
.empty .ico{font-size:40px;margin-bottom:10px}
.errpage{text-align:center;padding:60px 20px}
.errpage .ico{font-size:46px}.errpage h2{margin:12px 0 6px}

/* ---------- page hero band (sub-pages) ---------- */
.pagehero{position:relative;overflow:hidden;padding:50px 0 30px;border-bottom:1px solid var(--border);
  background:radial-gradient(700px 320px at 82% -20%,rgba(20,184,204,.14),transparent 60%),var(--surface)}
.pagehero h1{font-size:40px;letter-spacing:-.03em;max-width:720px}
.pagehero p{color:var(--muted);font-size:17px;max-width:600px;margin-top:12px}
@media(max-width:760px){.pagehero h1{font-size:30px}}

/* ---------- course cards ---------- */
.course{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);overflow:hidden;
  box-shadow:var(--shadow);transition:transform .15s,box-shadow .15s;display:flex;flex-direction:column}
.course:hover{transform:translateY(-4px);box-shadow:var(--shadow-lg)}
.course .top{padding:20px 22px;color:#fff;position:relative}
.course .top .lvl{font-size:11px;text-transform:uppercase;letter-spacing:.06em;font-weight:700;opacity:.9}
.course .top h3{color:#fff;font-size:20px;margin-top:6px}
.course .top .ico{position:absolute;right:18px;top:16px;font-size:30px;opacity:.85}
.course .body{padding:18px 22px;display:flex;flex-direction:column;gap:12px;flex:1}
.course .body p{color:var(--muted);font-size:13.5px}
.course ul{list-style:none;padding:0;margin:0;display:flex;flex-direction:column;gap:7px}
.course ul li{font-size:13px;color:var(--ink);display:flex;gap:8px;align-items:flex-start}
.course ul li:before{content:"♟";color:var(--teal-strong);font-size:12px;margin-top:1px}
.course .meta{display:flex;gap:14px;font-size:12px;color:var(--muted-2);margin-top:auto;padding-top:6px}
.course .foot{padding:0 22px 20px;display:flex;gap:10px;align-items:center;justify-content:space-between}
.course .price{font-weight:800;font-size:18px}.course .price small{font-weight:600;font-size:12px;color:var(--muted)}

/* ---------- pricing ---------- */
.plan{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);padding:26px 24px;
  box-shadow:var(--shadow);display:flex;flex-direction:column;gap:14px;position:relative}
.plan.popular{border-color:var(--teal);box-shadow:0 0 0 3px var(--teal-soft),var(--shadow-lg)}
.plan .tag{position:absolute;top:-12px;left:24px;background:var(--teal);color:#fff;font-size:11px;font-weight:700;
  padding:4px 12px;border-radius:999px;letter-spacing:.04em}
.plan h3{font-size:18px}.plan .amt{font-size:38px;font-weight:800;letter-spacing:-.03em}
.plan .amt small{font-size:14px;color:var(--muted);font-weight:600}
.plan ul{list-style:none;padding:0;margin:0;display:flex;flex-direction:column;gap:9px}
.plan ul li{font-size:13.5px;display:flex;gap:9px;align-items:flex-start;color:var(--ink)}
.plan ul li:before{content:"✓";color:var(--good);font-weight:800}
.plan ul li.no{color:var(--muted-2)}.plan ul li.no:before{content:"—";color:var(--muted-2)}

/* ---------- forms ---------- */
.form{display:grid;gap:16px;max-width:640px}
.form.two{grid-template-columns:1fr 1fr}
@media(max-width:620px){.form.two{grid-template-columns:1fr}}
.form .fg{display:flex;flex-direction:column;gap:6px}
.form .fg.full{grid-column:1/-1}
.form label{font-size:13px;font-weight:600;color:var(--ink)}
.form label .req{color:var(--bad)}
.form input,.form select,.form textarea{padding:12px 14px;border:1px solid var(--border);border-radius:10px;
  font-size:14.5px;font-family:var(--font);background:var(--surface);color:var(--ink);width:100%}
.form textarea{resize:vertical;min-height:110px}
.form input:focus,.form select:focus,.form textarea:focus{outline:none;border-color:var(--teal);box-shadow:0 0 0 3px var(--teal-soft)}
.form .ferr{font-size:12px;color:var(--bad);display:none}
.form .fg.bad input,.form .fg.bad select,.form .fg.bad textarea{border-color:var(--bad)}
.form .fg.bad .ferr{display:block}
.formok{display:none;padding:16px 18px;border-radius:12px;background:var(--good-bg);border:1px solid #b6e6d4;
  color:var(--good);font-size:14px;font-weight:600;margin-bottom:16px}
.formok.show{display:block;animation:rise .4s ease}

/* ---------- tutor / feature list rows ---------- */
.iconrow{display:flex;gap:14px;align-items:flex-start;padding:14px 0;border-bottom:1px solid var(--border)}
.iconrow:last-child{border-bottom:none}
.iconrow .ic{width:40px;height:40px;border-radius:11px;background:var(--teal-soft);color:var(--teal-strong);
  display:flex;align-items:center;justify-content:center;font-size:19px;flex-shrink:0}
.iconrow h4{font-size:15px}.iconrow p{color:var(--muted);font-size:13.5px;margin-top:3px}

/* ---------- progress dashboard ---------- */
.prog-hd{display:flex;gap:16px;align-items:center;flex-wrap:wrap}
.ring{--p:0;width:96px;height:96px;border-radius:50%;flex-shrink:0;
  background:conic-gradient(var(--teal) calc(var(--p)*1%),#EEF2F4 0);display:flex;align-items:center;justify-content:center}
.ring .inner{width:74px;height:74px;border-radius:50%;background:var(--surface);display:flex;flex-direction:column;
  align-items:center;justify-content:center}
.ring .inner b{font-size:22px;letter-spacing:-.02em}.ring .inner span{font-size:10px;color:var(--muted)}
.streak{display:flex;gap:6px;flex-wrap:wrap;margin-top:6px}
.streak .d{width:22px;height:22px;border-radius:6px;background:#EEF2F4;display:flex;align-items:center;justify-content:center;font-size:11px}
.streak .d.on{background:var(--teal);color:#fff}
.goal{display:flex;align-items:center;gap:12px;padding:12px 0;border-bottom:1px solid var(--border)}
.goal:last-child{border-bottom:none}
.goal .chk{width:24px;height:24px;border-radius:7px;border:2px solid var(--border);cursor:pointer;flex-shrink:0;
  display:flex;align-items:center;justify-content:center;font-size:13px;color:transparent}
.goal .chk.done{background:var(--teal);border-color:var(--teal);color:#fff}
.goal.done .gt{text-decoration:line-through;color:var(--muted-2)}
.goal .gt{flex:1;font-size:14px}

/* ---------- reveal animation ---------- */
.reveal{opacity:0;transform:translateY(14px);animation:rise .6s cubic-bezier(.2,.8,.2,1) forwards}
@keyframes rise{to{opacity:1;transform:none}}

@media print{.nav,.toolbar,footer.ft,#overlay,.ctaband{display:none!important}
  body{background:#fff}.card{box-shadow:none;break-inside:avoid}}
@media(max-width:760px){.ctacard{flex-direction:column;align-items:flex-start}.ctabtns .btn{flex:1}}
"""


def cta_band(title: str = "Interested in Chess Classes?",
             subtitle: str = "Tell us a little about the student and our team will reach out to help you find the right chess training program.") -> str:
    return f"""
<section class="ctaband"><div class="container">
  <div class="ctacard">
    <div>
      <h3>{title}</h3>
      <p>{subtitle}</p>
    </div>
    <div class="ctabtns">
      <a class="btn btn-primary" href="/join#form">Join as a Student</a>
      <a class="btn btn-ghost" href="tel:{CONTACT_PHONE_TEL}">📞 Call {CONTACT_PHONE}</a>
    </div>
  </div>
</div></section>
"""


def topnav(active: str = "") -> str:
    def lk(href, label, key):
        cls = "active" if key == active else ""
        return f'<a href="{href}" class="{cls}">{label}</a>'
    return f"""
<nav class="nav">
  <div class="container">
    <a class="brand" href="/">{brand_mark()}<span class="brand-word"><span class="gc-go">GO</span> <span class="gc-chess">CHESS</span></span></a>
    <div class="links">
      {lk('/', 'Home', 'home')}
      {lk('/#search', 'Chess DNA', 'dna')}
      {lk('/progress', 'My Progress', 'progress')}
      {lk('/about', 'About', 'about')}
      {lk('/contact', 'Contact', 'contact')}
    </div>
    <div class="spacer"></div>
    <a class="btn btn-ghost btn-sm hide-mob" href="/coach">Coach login</a>
    <a class="btn btn-primary btn-sm hide-mob" href="/join#form">Join as a Student</a>
    <button class="hamb" id="hamb" aria-label="Menu" onclick="document.getElementById('mobnav').classList.toggle('open')">☰</button>
  </div>
</nav>
<div class="mobnav" id="mobnav">
  <a href="/">Home</a><a href="/#search">Chess DNA</a><a href="/progress">My Progress</a>
  <a href="/about">About</a><a href="/contact">Contact</a>
  <a href="/join#form">Join as a Student</a><a href="/coach">Coach login</a>
</div>
"""


def footer() -> str:
    return f"""
<footer class="ft">
  <div class="container">
    <div class="col" style="max-width:300px">
      <a class="brand" href="/">{brand_mark()}<span class="brand-word"><span class="gc-go">GO</span> <span class="gc-chess">CHESS</span></span></a>
      <p class="muted" style="font-size:13px;margin-top:10px">Gochess is a chess coaching &amp; player-development company — helping students improve through personalized training, analysis and mentorship.</p>
      <div class="enroll">
        <div class="lbl">To enroll for classes</div>
        <a href="tel:{CONTACT_PHONE_TEL}">📞 {CONTACT_PHONE}</a>
        <a href="mailto:{CONTACT_EMAIL}">✉️ {CONTACT_EMAIL}</a>
      </div>
    </div>
    <div class="col">
      <h5>Product</h5>
      <a href="/#search">Analyze player</a>
      <a href="/compare">Compare players</a>
      <a href="/coach">Coach dashboard</a>
      <a href="/#features">Reports</a>
    </div>
    <div class="col">
      <h5>Classes</h5>
      <a href="/join#form">Join as a Student</a>
      <a href="/#search">Chess.com analysis</a>
      <a href="/#search">Lichess analysis</a>
      <a href="/progress">My Progress</a>
    </div>
    <div class="col">
      <h5>Company</h5>
      <a href="/about">About Gochess</a>
      <a href="/contact">Contact us</a>
      <a href="/join#form">Enroll for classes</a>
      <a href="mailto:{CONTACT_EMAIL}">Email a coach</a>
    </div>
  </div>
  <div class="copy container" style="display:block">© Gochess · Chess DNA. Coaching &amp; player development. Predictions are model estimates for guidance, not guarantees.</div>
</footer>
"""


def page(title: str, body: str, active: str = "", head_extra: str = "",
         with_charts: bool = False, with_cta: bool = True) -> str:
    charts = ('<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.3/dist/chart.umd.min.js"></script>'
              if with_charts else "")
    fonts = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
             '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
             '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">')
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{title}</title>
<link rel="icon" href="{_full_logo_file() or '/favicon.ico'}"/>
{fonts}
{charts}
<style>{CSS}</style>
{head_extra}
</head>
<body>
<div id="overlay"><div class="spinner"></div><div class="msg" id="ovMsg">Analyzing games…</div><div class="sub" id="ovSub">Fetching from the server and running the models</div></div>
{topnav(active)}
{body}
{cta_band() if with_cta else ""}
{footer()}
</body>
</html>"""
