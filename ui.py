"""
Look & feel: custom CSS + small helpers that draw styled HTML cards.

Every piece of text that comes from a user or an API goes through esc()
(html.escape) before it is placed inside HTML - this prevents broken
layouts and HTML injection.
"""

import html

import streamlit as st


# Status colours (always paired with an icon + label, never colour alone)
STATUS_COLORS = {
    "good": "#0aac23",
    "warning": "#fbb315",
    "serious": "#f18a59",
    "critical": "#dc3c3d",
    "info": "#338ced",
}

STATUS_ICONS = {
    "good": "✅",
    "warning": "⚠️",
    "serious": "🟠",
    "critical": "🚨",
    "info": "ℹ️",
}


def esc(value):
    return html.escape(str(value if value is not None else ""))


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700;800&display=swap');

html, body, [class*="css"], .stMarkdown, .stText, button, input, textarea, select {
    font-family: 'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', sans-serif;
}

.stApp {
    background:
        radial-gradient(1200px 600px at 10% -10%, rgba(99,102,241,.25), transparent 60%),
        radial-gradient(900px 500px at 100% 0%, rgba(236,72,153,.18), transparent 60%),
        #0b1020;
}

.block-container { padding-top: 1.6rem; max-width: 1250px; }

/* ---------- hero ---------- */
.hero {
    position: relative; overflow: hidden;
    border-radius: 24px; padding: 34px 36px;
    background: linear-gradient(120deg, #4f46e5 0%, #9333ea 45%, #ec4899 100%);
    box-shadow: 0 20px 60px rgba(147,51,234,.35);
    margin-bottom: 18px;
}
.hero:after {
    content: ""; position: absolute; right: -80px; top: -80px;
    width: 320px; height: 320px; border-radius: 50%;
    background: radial-gradient(circle, rgba(255,255,255,.25), transparent 70%);
}
.hero h1 { color: #fff; font-size: 2.4rem; font-weight: 800; margin: 0 0 6px 0; line-height: 1.15; }
.hero p  { color: rgba(255,255,255,.9); font-size: 1.05rem; margin: 0; }
.hero .chips { margin-top: 16px; }

/* ---------- chips & badges ---------- */
.chip {
    display: inline-block; padding: 5px 12px; margin: 3px 6px 3px 0;
    border-radius: 999px; font-size: .78rem; font-weight: 700;
    background: rgba(255,255,255,.14); color: #fff;
    border: 1px solid rgba(255,255,255,.22);
}
.badge {
    display: inline-flex; align-items: center; gap: 8px;
    padding: 8px 16px; border-radius: 999px; font-weight: 800; font-size: .85rem;
    letter-spacing: .04em;
}
.badge-live { background: rgba(10,172,35,.15); color: #4ade80; border: 1px solid rgba(74,222,128,.5); }
.badge-hybrid { background: rgba(51,140,237,.15); color: #7cb8ff; border: 1px solid rgba(124,184,255,.5); }
.badge-demo { background: rgba(251,179,21,.14); color: #fbb315; border: 1px solid rgba(251,179,21,.55); }
.dot { width: 9px; height: 9px; border-radius: 50%; background: currentColor;
       box-shadow: 0 0 0 4px rgba(255,255,255,.06); animation: pulse 1.6s infinite; }
@keyframes pulse { 0%{opacity:1} 50%{opacity:.35} 100%{opacity:1} }

/* ---------- cards ---------- */
.card {
    background: rgba(255,255,255,.045);
    border: 1px solid rgba(255,255,255,.09);
    border-radius: 18px; padding: 16px 18px; margin-bottom: 12px;
    backdrop-filter: blur(6px);
}
.card h4 { margin: 0 0 6px 0; color: #f3f4f6; font-size: 1.02rem; }
.card p, .card li { color: #c9d1e0; font-size: .9rem; margin: 2px 0; }
.card .muted { color: #8b93a7; font-size: .8rem; }
.card-accent { border-left: 4px solid var(--accent, #338ced); }

/* ---------- KPI strip ---------- */
.kpi {
    background: linear-gradient(160deg, rgba(255,255,255,.07), rgba(255,255,255,.02));
    border: 1px solid rgba(255,255,255,.1);
    border-radius: 18px; padding: 14px 16px; height: 100%;
}
.kpi .label { color: #9aa3b8; font-size: .75rem; font-weight: 700; text-transform: uppercase; letter-spacing: .06em; }
.kpi .value { color: #fff; font-size: 1.55rem; font-weight: 800; margin-top: 4px; }
.kpi .sub   { font-size: .78rem; margin-top: 2px; font-weight: 600; }

/* ---------- timeline ---------- */
.stop { display: flex; gap: 14px; }
.stop .time {
    min-width: 86px; text-align: right; color: #a5b4fc; font-weight: 800; font-size: .9rem; padding-top: 2px;
}
.connector { color: #8b93a7; font-size: .8rem; margin: -4px 0 8px 100px; }
.meter { letter-spacing: 2px; }

/* ---------- section titles ---------- */
.section-title { font-size: 1.35rem; font-weight: 800; color: #fff; margin: 8px 0 2px 0; }
.section-sub { color: #9aa3b8; margin-bottom: 12px; font-size: .9rem; }

/* tabs */
button[data-baseweb="tab"] { font-weight: 700; }
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def hero(title, subtitle, chips=()):
    chip_html = "".join(f'<span class="chip">{esc(c)}</span>' for c in chips)
    st.markdown(
        f'<div class="hero"><h1>{esc(title)}</h1><p>{esc(subtitle)}</p>'
        f'<div class="chips">{chip_html}</div></div>',
        unsafe_allow_html=True,
    )


def mode_badge(mode):
    """mode: 'live' | 'hybrid' | 'demo'"""

    labels = {
        "live": ("badge-live", "LIVE DATA"),
        "hybrid": ("badge-hybrid", "HYBRID · LIVE + FALLBACK"),
        "demo": ("badge-demo", "DEMO / FALLBACK MODE"),
    }
    css_class, text = labels.get(mode, labels["demo"])

    return f'<span class="badge {css_class}"><span class="dot"></span>{text}</span>'


def kpi(label, value, sub="", status=None):
    color = STATUS_COLORS.get(status, "#9aa3b8")
    icon = STATUS_ICONS.get(status, "") if status else ""
    return (
        f'<div class="kpi"><div class="label">{esc(label)}</div>'
        f'<div class="value">{esc(value)}</div>'
        f'<div class="sub" style="color:{color}">{icon} {esc(sub)}</div></div>'
    )


def kpi_strip(items):
    """items: list of (label, value, sub, status)"""

    columns = st.columns(len(items))
    for column, item in zip(columns, items):
        column.markdown(kpi(*item), unsafe_allow_html=True)


def card(title, body_html, accent=None, icon=""):
    """body_html must already be escaped by the caller."""

    style = f' style="--accent:{accent}"' if accent else ""
    css_class = "card card-accent" if accent else "card"
    st.markdown(
        f'<div class="{css_class}"{style}><h4>{esc(icon)} {esc(title)}</h4>{body_html}</div>',
        unsafe_allow_html=True,
    )


def bullet_list(items):
    return "<ul style='padding-left:18px;margin:4px 0'>" + "".join(
        f"<li>{esc(item)}</li>" for item in items
    ) + "</ul>"


def section(title, subtitle=""):
    st.markdown(f'<div class="section-title">{esc(title)}</div>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<div class="section-sub">{esc(subtitle)}</div>', unsafe_allow_html=True)


def meter(value, maximum=5, on="●", off="○"):
    value = max(0, min(maximum, int(round(float(value)))))
    return f'<span class="meter">{on * value}{off * (maximum - value)}</span>'
