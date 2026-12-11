"""All the CSS for the dashboard, in one place.

Colours are written as $TOKENS and swapped for the values in theme.py when the page loads, so changing the look of the
whole app means editing theme.py, not hunting through this file.
"""
from __future__ import annotations

import streamlit as st

from . import theme as t

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;700;800;900&display=swap');

/* ---------- page basics ---------- */
html, body, [class*="css"], .stApp { font-family: 'Nunito', 'Segoe UI', sans-serif; }
.stApp { background: $PAGE; }
header[data-testid="stHeader"] { background:#fff; border-bottom:1px solid $LINE; }   /* the top navigation menu lives here */
.block-container { padding-top: 1rem !important; max-width: 1280px; }
/* the Demo mode switch sits inside the top bar, so it never takes space from the page */
.stAppDeployButton, [data-testid="stAppDeployButton"] { display:none !important; }   /* no Deploy button in a student submission */
.st-key-demo_mode { position:fixed; top:14px; right:2rem; z-index:1000100; width:auto; }
.st-key-demo_mode label p { font-size:.82rem; color:$MUTED; }

/* ---------- page header (title banner + coloured stripe) ---------- */
.topbar { background: linear-gradient(180deg,$BRAND,$BRAND_DARK); color:#fff; border-radius:18px 18px 0 0; padding: 18px 24px 16px; display:flex; align-items:center; gap:16px; flex-wrap:wrap; }
.topbar .logo { width:52px; height:52px; border-radius:14px; background:#fff; color:$BRAND; display:grid; place-items:center; box-shadow:0 2px 8px rgba(0,0,0,.2); }
.topbar h1 { margin:0; font-size:1.45rem; font-weight:900; letter-spacing:-.01em; color:#fff; line-height:1.15; }
.topbar p { margin:2px 0 0; font-size:.88rem; opacity:.92; }
.topbar .right { margin-left:auto; display:flex; gap:8px; flex-wrap:wrap; }
.topbar .tag { background:rgba(255,255,255,.16); border:1px solid rgba(255,255,255,.35); border-radius:999px; padding:6px 13px; font-size:.78rem; font-weight:700; display:inline-flex; gap:6px; align-items:center; }
.stripe { height:6px; margin:0 0 18px; border-radius:0 0 18px 18px; background:linear-gradient(90deg,$BRAND_DARK 0 33.3%,$BRAND 33.3% 66.6%,#4FB3AE 66.6%); }

/* ---------- building blocks: icon tile, section heading, KPI card, card, badges ---------- */
.tile { display:inline-grid; place-items:center; border-radius:13px; flex:none; }
.sec { display:flex; gap:12px; align-items:center; margin: 22px 0 10px; }
.sec-t { font-weight:900; font-size:1.12rem; color:$INK; line-height:1.2; }
.sec-s { color:$MUTED; font-size:.84rem; }
.kpi { display:flex; gap:13px; align-items:center; background:#fff; border:1px solid $LINE; border-radius:16px; padding:15px 16px; height:100%; box-shadow:0 1px 2px rgba(0,40,40,.05); }
.kl { font-size:.74rem; font-weight:800; text-transform:uppercase; letter-spacing:.05em; color:$MUTED; }
.kv { font-size:1.75rem; font-weight:900; color:$INK; line-height:1.1; }
.ks { font-size:.76rem; color:$MUTED; }
.card { background:#fff; border:1px solid $LINE; border-radius:16px; padding:16px 18px; box-shadow:0 1px 2px rgba(0,40,40,.05); overflow-x:auto; }
.badge { display:inline-flex; align-items:center; gap:5px; padding:3px 10px 3px 8px; border-radius:999px; font-weight:800; font-size:.76rem; white-space:nowrap; }
.chip { display:inline-block; padding:2px 9px; border-radius:999px; border:1px solid; font-weight:700; font-size:.74rem; white-space:nowrap; }
.mini { display:inline-flex; gap:6px; align-items:center; background:$SOFT; border-radius:999px; padding:3px 10px; font-size:.78rem; font-weight:700; margin:2px 4px 2px 0; }

/* ---------- message boxes (callouts and notes) ---------- */
.callout { display:flex; gap:12px; align-items:flex-start; background:#fff; border:1px solid $LINE; border-radius:16px; padding:14px 16px; }
.callout.good { background:#E8F5E9; border-color:#B9DDBB; }
.callout.warn { background:#FFF3E0; border-color:#FFD3A1; }
.callout h4 { margin:0 0 2px; font-weight:900; }
.callout p { margin:0; font-size:.88rem; color:$MUTED; }
.watch { background:#FDECEA; border:1px solid #F3B9B5; border-left:6px solid $CRIT; border-radius:12px; padding:11px 15px; color:#7a1c1c; font-size:.9rem; display:flex; gap:10px; align-items:flex-start; margin-top:12px; }
.ok-note { background:#E8F5E9; border:1px solid #B9DDBB; border-left:6px solid $GREEN; border-radius:12px; padding:11px 15px; color:#1f5a23; font-size:.9rem; display:flex; gap:10px; align-items:center; margin-top:12px; }
.disc { background:#FFF8E1; border:1px solid #FFE08A; border-left:6px solid $AMBER; border-radius:12px; padding:11px 15px; color:#5d4400; font-size:.85rem; display:flex; gap:10px; align-items:center; margin-top:16px; }
.refbox { display:inline-block; font-weight:900; font-size:1.6rem; letter-spacing:.06em; color:$BRAND; background:$TINT; border:2px dashed $TINT_LINE; border-radius:14px; padding:8px 18px; }

/* ---------- priority legend and the stage / step cards ---------- */
.legend { display:flex; gap:10px; flex-wrap:wrap; }
.legend .lg { flex:1; min-width:150px; border-radius:14px; padding:10px 14px; display:flex; gap:10px; align-items:center; border:1px solid; }
.lg b { display:block; font-size:.9rem; } .lg span { font-size:.76rem; opacity:.85; }
.steps { display:flex; gap:8px; flex-wrap:wrap; }
.step { flex:1; min-width:135px; background:#fff; border:1px solid $LINE; border-radius:16px; padding:13px 12px; text-align:center; }
.step.on { border-color:$TINT_LINE; background:#EEF8F7; }
.step .n { font-size:1.6rem; font-weight:900; color:$INK; line-height:1; margin-top:6px; }
.step .t { font-weight:800; font-size:.8rem; margin-top:4px; color:$INK; }
.step .h { font-size:.7rem; color:$MUTED; }

/* ---------- alert queue table ---------- */
.queue { width:100%; border-collapse:collapse; font-size:.9rem; }
.queue th { text-align:left; color:$MUTED; font-size:.72rem; text-transform:uppercase; letter-spacing:.05em; padding:8px 10px; border-bottom:2px solid $LINE; white-space:nowrap; }
.queue td { padding:11px 10px; border-bottom:1px solid $SOFT; color:$INK; vertical-align:middle; }
.queue tr:hover td { background:#F1F9F8; }
.rank { display:inline-grid; place-items:center; width:28px; height:28px; border-radius:50%; background:$SOFT; font-weight:900; font-size:.8rem; }
.sig { display:flex; gap:9px; align-items:center; }
.bar { height:9px; border-radius:6px; background:#E1ECEB; width:110px; display:inline-block; vertical-align:middle; margin-right:8px; }
.bar i { display:block; height:100%; border-radius:6px; }

/* ---------- 7-1-7 gates and score explanation ---------- */
.gates { display:grid; grid-template-columns:repeat(auto-fit,minmax(250px,1fr)); gap:14px; }
.gate { background:#fff; border:1px solid $LINE; border-radius:18px; padding:18px; display:flex; gap:16px; align-items:center; }
.gate .gt { font-weight:900; font-size:1.05rem; color:$INK; } .gate .gs { font-size:.8rem; color:$MUTED; margin-top:2px; }
.gate .gn { font-size:.76rem; font-weight:800; color:$BRAND; text-transform:uppercase; letter-spacing:.05em; }
.ring { --p:0; --c:$GREEN; width:86px; height:86px; flex:none; border-radius:50%; background:conic-gradient(var(--c) calc(var(--p) * 1%), #E1ECEB 0); display:grid; place-items:center; position:relative; }
.ring:before { content:""; position:absolute; inset:9px; background:#fff; border-radius:50%; }
.ring span { position:relative; font-weight:900; font-size:1.2rem; color:$INK; }
.comp-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:12px; }
.comp { background:#fff; border:1px solid $LINE; border-radius:16px; padding:14px; }
.comp .ct { font-weight:900; margin-top:8px; } .comp .ch { font-size:.76rem; color:$MUTED; min-height:30px; }
.comp .cp { font-size:1.5rem; font-weight:900; color:$INK; }
.comp .pbar { height:8px; background:#E1ECEB; border-radius:6px; margin-top:6px; } .comp .pbar i { display:block; height:100%; border-radius:6px; background:$BRAND; }
.score-card { background:#fff; border:1px solid $LINE; border-radius:18px; padding:18px; display:flex; gap:18px; align-items:center; flex-wrap:wrap; }
.big { font-size:3rem; font-weight:900; line-height:1; }
.ico-ok { color:$GREEN; font-weight:800; display:inline-flex; gap:4px; align-items:center; }
.ico-no { color:$CRIT; font-weight:800; display:inline-flex; gap:4px; align-items:center; }
.ico-wait { color:$MUTED; font-weight:700; }

/* ---------- case screens: header card, history timeline, "what happens next" cards ---------- */
.case-head { background:#fff; border:1px solid $LINE; border-radius:18px; padding:16px; display:flex; gap:14px; align-items:center; flex-wrap:wrap; }
.tl { position:relative; margin:6px 0 0 8px; padding-left:26px; border-left:3px solid $LINE; }
.tl .ev { position:relative; margin-bottom:16px; }
.tl .dot { position:absolute; left:-43px; top:-2px; background:#fff; }
.tl .who { font-weight:800; } .tl .when { color:$MUTED; font-size:.76rem; }
.tl .note { background:$PAGE; border-radius:10px; padding:6px 10px; font-size:.86rem; margin-top:4px; }
.next { display:flex; gap:10px; flex-wrap:wrap; margin-top:10px; }
.next .n { flex:1; min-width:170px; background:#fff; border:1px solid $LINE; border-radius:14px; padding:12px; font-size:.84rem; }
.next .n b { display:block; margin:6px 0 2px; }

/* ---------- "you are here" journey strip ---------- */
.jr { display:flex; gap:6px; align-items:stretch; margin:0 0 14px; flex-wrap:wrap; }
.jr .j { flex:1; min-width:118px; background:#fff; border:1px solid $LINE; border-radius:14px; padding:10px 12px; position:relative; }
.jr .j.on { border:2px solid $BRAND; background:$TINT; }
.jr .j b { display:block; font-size:.82rem; margin-top:6px; } .jr .j span.s { font-size:.74rem; color:$MUTED; }
.jr .j.you::after { content:"YOU ARE HERE"; position:absolute; top:-9px; right:10px; background:$BRAND; color:#fff; font-size:.6rem; font-weight:800; padding:1px 8px; border-radius:999px; }
.jr.compact { margin-top:-6px; }
.jr.compact .j { padding:6px 10px; display:flex; gap:8px; align-items:center; }
.jr.compact .j b { margin:0; font-size:.76rem; } .jr.compact .j span.s { display:none; }

/* ---------- Streamlit's own widgets (tabs, sidebar, download button) ---------- */
.stTabs [data-baseweb="tab-list"] { gap:6px; border-bottom:2px solid $LINE; }
.stTabs [data-baseweb="tab"] { font-weight:800; padding:11px 18px; border-radius:12px 12px 0 0; color:$MUTED; }
.stTabs [aria-selected="true"] { color:$BRAND; background:$TINT; }
.stTabs [data-baseweb="tab-highlight"] { background:$BRAND; height:3px; }
section[data-testid="stSidebar"] { background:#fff; border-right:1px solid $LINE; }
section[data-testid="stSidebar"] .sb-h { display:flex; gap:9px; align-items:center; font-weight:900; color:$INK; margin:14px 0 4px; }
.sb-h { display:flex; gap:9px; align-items:center; font-weight:900; color:$INK; margin:14px 0 4px; }
.stDownloadButton button { background:$BRAND; color:#fff; border:0; border-radius:12px; font-weight:800; padding:.55rem 1.1rem; }
.stDownloadButton button:hover { background:$BRAND_DARK; color:#fff; }

/* ---------- small screens: tighter spacing so everything stacks neatly ---------- */
@media (max-width: 760px) {
  .topbar { padding-left:14px; padding-right:14px; }
  .topbar h1 { font-size:1.15rem; } .kv { font-size:1.4rem; } .queue { font-size:.78rem; } .queue th,.queue td { padding:7px 5px; }
  .bar { width:56px; } .stTabs [data-baseweb="tab"] { padding:8px 10px; font-size:.8rem; }
}
</style>"""

# Token name -> colour value. Longest names first so $BRAND_DARK is replaced before $BRAND.
_TOKENS = {"BRAND_DARK": t.BRAND_DARK, "TINT_LINE": t.TINT_LINE, "BRAND": t.BRAND, "TINT": t.TINT, "INK": t.INK, "MUTED": t.MUTED,
           "LINE": t.LINE, "SOFT": t.SOFT, "PAGE": t.PAGE, "CRIT": t.CRIT, "GREEN": t.GREEN, "AMBER": t.AMBER}


def inject_css() -> None:
    """Call once at the top of every page: loads the font and all the styles."""
    css = _CSS
    for name, value in _TOKENS.items():
        css = css.replace(f"${name}", value)
    st.markdown(css, unsafe_allow_html=True)
