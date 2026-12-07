"""
Look & feel: a light, editorial design system (CSS + small HTML helpers).

Design rules
------------
* Warm off-white canvas, white cards with a 1px slate border and soft shadow.
* Slate text (#0F172A / #475569), deep teal (#0F766E) as the one accent,
  amber (#D97706) only for warnings, red (#B91C1C) only for real problems.
* Hierarchy comes from typography (size, weight, spacing) - not emojis,
  gradients or coloured pills.

Every piece of text that comes from a user or an API goes through esc()
(html.escape) before it is placed inside HTML - this prevents broken
layouts and HTML injection.
"""

import html

import streamlit as st


# ----------------------------------
# PALETTE
# ----------------------------------

INK = "#0F172A"        # primary text
MUTED = "#475569"      # secondary text
FAINT = "#94A3B8"      # tertiary text, meta
LINE = "#E2E8F0"       # borders
CANVAS = "#FAF9F6"     # page background
TEAL = "#0F766E"       # primary accent
AMBER = "#D97706"      # warnings / highlights
RED = "#B91C1C"        # problems

# Status colours are always paired with a text label, never colour alone.
STATUS_COLORS = {
    "good": TEAL,
    "warning": AMBER,
    "serious": AMBER,
    "critical": RED,
    "info": MUTED,
}


def esc(value):
    return html.escape(str(value if value is not None else ""))


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
    --ink: #0F172A; --muted: #475569; --faint: #94A3B8; --line: #E2E8F0;
    --canvas: #FAF9F6; --card: #FFFFFF; --teal: #0F766E; --teal-soft: #F0FDFA;
    --amber: #D97706; --amber-soft: #FFFBEB; --red: #B91C1C; --red-soft: #FEF2F2;
    --shadow: 0 1px 2px rgba(15,23,42,.04), 0 4px 16px rgba(15,23,42,.05);
}

html, body, .stApp, .stMarkdown, button, input, textarea, select {
    font-family: 'Inter', 'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', sans-serif;
    font-feature-settings: "cv11", "ss01";
}
.stApp { background: var(--canvas); color: var(--ink); }
.block-container { padding-top: 2.2rem; padding-bottom: 4rem; max-width: 1180px; }

/* ---------- editorial header ---------- */
.masthead { padding: 8px 0 22px 0; border-bottom: 1px solid var(--line); margin-bottom: 26px; }
.masthead .eyebrow {
    color: var(--teal); font-size: .74rem; font-weight: 700;
    letter-spacing: .14em; text-transform: uppercase; margin-bottom: 10px;
}
.masthead h1 {
    color: var(--ink); font-size: 2.55rem; font-weight: 800; letter-spacing: -.025em;
    line-height: 1.08; margin: 0; padding: 0;
}
.masthead p { color: var(--muted); font-size: 1.08rem; margin: 10px 0 0 0; max-width: 680px; line-height: 1.55; }

/* ---------- trip headline ---------- */
.trip-head { margin: 34px 0 6px 0; }
.trip-head h2 {
    color: var(--ink); font-size: 1.9rem; font-weight: 800; letter-spacing: -.02em;
    margin: 0; padding: 0; line-height: 1.15;
}
.trip-head .route-arrow { color: var(--faint); font-weight: 400; margin: 0 .3em; }
.trip-head .meta { color: var(--muted); font-size: .95rem; margin-top: 8px; }
.trip-head .tagline { color: var(--faint); font-size: .92rem; margin-top: 2px; font-style: italic; }

/* ---------- status bar ---------- */
.statusbar {
    display: flex; justify-content: space-between; align-items: center; gap: 16px; flex-wrap: wrap;
    color: var(--muted); font-size: .84rem; padding: 10px 0 18px 0;
}
.statusbar .left { display: flex; align-items: center; gap: 8px; }
.statusbar .right { color: var(--faint); }
.dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; flex: none; }

/* ---------- section titles ---------- */
.section { margin: 26px 0 14px 0; }
.section h3 {
    color: var(--ink); font-size: 1.28rem; font-weight: 700; letter-spacing: -.01em;
    margin: 0; padding: 0;
}
.section p { color: var(--muted); font-size: .93rem; margin: 4px 0 0 0; }
.subhead { color: var(--ink); font-size: 1rem; font-weight: 700; margin: 18px 0 8px 0; }

/* ---------- KPI cards ---------- */
.kpi {
    background: var(--card); border: 1px solid var(--line); border-radius: 12px;
    box-shadow: var(--shadow); padding: 16px 18px 15px 18px; height: 100%;
}
.kpi .label {
    color: var(--faint); font-size: .7rem; font-weight: 700;
    text-transform: uppercase; letter-spacing: .09em;
}
.kpi .value {
    color: var(--ink); font-size: 1.6rem; font-weight: 750; letter-spacing: -.02em;
    margin-top: 6px; line-height: 1.15; font-variant-numeric: tabular-nums;
}
.kpi .sub { color: var(--muted); font-size: .8rem; margin-top: 6px; display: flex; align-items: center; gap: 6px; }

/* ---------- cards ---------- */
.card {
    background: var(--card); border: 1px solid var(--line); border-radius: 12px;
    box-shadow: var(--shadow); padding: 18px 20px; margin-bottom: 14px;
}
.card .row { display: flex; justify-content: space-between; align-items: baseline; gap: 14px; }
.card .title { color: var(--ink); font-size: 1.02rem; font-weight: 700; line-height: 1.3; }
.card .figure {
    color: var(--ink); font-size: .98rem; font-weight: 700; white-space: nowrap;
    font-variant-numeric: tabular-nums;
}
.card .figure small { color: var(--faint); font-weight: 500; font-size: .8rem; }
.card .tag {
    color: var(--muted); font-size: .76rem; font-weight: 600; letter-spacing: .04em;
    text-transform: uppercase; margin-top: 6px;
}
.card .tag .hl { color: var(--teal); }
.card .note { color: var(--ink); font-size: .92rem; margin-top: 10px; line-height: 1.5; }
.card .fine { color: var(--muted); font-size: .82rem; margin-top: 6px; line-height: 1.5; }
.card .tip { color: var(--muted); font-size: .85rem; margin-top: 10px; padding-top: 10px;
             border-top: 1px dashed var(--line); line-height: 1.5; }
.card .tip b { color: var(--ink); font-weight: 600; }
.card .tip + .tip { border-top: 0; padding-top: 0; margin-top: 6px; }
.card .tip .dot { margin-right: 6px; }
.card .tip.net-critical b { color: var(--red); }
.card .tip.net-warning b { color: var(--amber); }
.card a { color: var(--teal); text-decoration: none; font-size: .85rem; font-weight: 600; }
.card a:hover { text-decoration: underline; }
.card ul { padding-left: 18px; margin: 10px 0 0 0; }
.card li { color: var(--muted); font-size: .9rem; margin: 5px 0; line-height: 1.5; }
.card .kicker { color: var(--faint); font-size: .7rem; font-weight: 700; letter-spacing: .1em;
                text-transform: uppercase; margin-bottom: 4px; }

/* ---------- itinerary timeline ---------- */
.day-head {
    display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; gap: 8px;
    margin: 30px 0 12px 0; padding-bottom: 10px; border-bottom: 1px solid var(--line);
}
.day-head .name { color: var(--ink); font-size: 1.25rem; font-weight: 750; display: flex; align-items: center; gap: 10px; }
.day-head .facts { color: var(--muted); font-size: .85rem; display: flex; align-items: center; gap: 7px; }
.stop { display: grid; grid-template-columns: 92px 1fr; gap: 18px; }
.stop .time { color: var(--teal); font-weight: 700; font-size: .88rem; padding-top: 2px;
              font-variant-numeric: tabular-nums; }
.stop .time small { display: block; color: var(--faint); font-weight: 500; font-size: .76rem; margin-top: 2px; }
.connector { color: var(--faint); font-size: .8rem; margin: -6px 0 8px 110px; }
.connector b { color: var(--muted); font-weight: 600; }

/* ---------- callouts ---------- */
.callout {
    border-radius: 10px; padding: 12px 16px; font-size: .92rem; margin: 10px 0 14px 0;
    border: 1px solid var(--line); background: var(--card); color: var(--ink); line-height: 1.5;
}
.callout.good { border-left: 3px solid var(--teal); background: var(--teal-soft); }
.callout.warning { border-left: 3px solid var(--amber); background: var(--amber-soft); }
.callout.critical { border-left: 3px solid var(--red); background: var(--red-soft); }
.callout.info { border-left: 3px solid var(--muted); }
.callout b { font-weight: 650; }

.scenario { color: var(--muted); font-size: .86rem; margin: 6px 0 0 0; line-height: 1.7; }
.scenario b { color: var(--ink); font-weight: 600; }

.legend { color: var(--muted); font-size: .85rem; display: flex; gap: 18px; flex-wrap: wrap; margin: 2px 0 12px 0; }
.legend span { display: inline-flex; align-items: center; gap: 7px; }

/* ---------- Streamlit widget polish ---------- */
[data-testid="stForm"], .st-key-whatif_card {
    background: var(--card); border: 1px solid var(--line) !important;
    border-radius: 14px; box-shadow: var(--shadow);
}
[data-testid="stForm"] { padding: 22px 24px 18px 24px; }
div.st-key-whatif_card {
    background: var(--card) !important; border-radius: 14px !important;
    box-shadow: var(--shadow); padding: 6px 22px 16px 22px;
}
.stButton > button, .stFormSubmitButton > button { font-weight: 600; letter-spacing: .01em; }
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primaryFormSubmit"],
.stFormSubmitButton > button[kind="primary"] {
    background: var(--teal); border-color: var(--teal); color: #fff; padding: .62rem 1rem;
}
.stButton > button[kind="primary"]:hover, .stFormSubmitButton > button:hover {
    background: #115E59; border-color: #115E59; color: #fff;
}
.stButton > button[kind="secondary"] { background: var(--card); color: var(--ink); }
.stButton > button[kind="secondary"]:hover { border-color: var(--teal); color: var(--teal); }

/* tabs: quiet underline style */
.stTabs [data-baseweb="tab-list"] { gap: 26px; border-bottom: 1px solid var(--line); }
.stTabs [data-baseweb="tab"] { padding: 10px 0; font-weight: 600; color: var(--muted); }
.stTabs [aria-selected="true"] { color: var(--ink); }

/* metric widgets */
[data-testid="stMetric"] {
    background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 12px 16px;
}
[data-testid="stMetricValue"] { font-variant-numeric: tabular-nums; font-weight: 700; }

/* sidebar */
[data-testid="stSidebar"] { background: #FFFFFF; }
[data-testid="stSidebar"] .side-title {
    color: var(--faint); font-size: .7rem; font-weight: 700; letter-spacing: .12em;
    text-transform: uppercase; margin: 18px 0 8px 0;
}
[data-testid="stSidebar"] .brand { color: var(--ink); font-weight: 800; font-size: 1.05rem; letter-spacing: -.01em; }
[data-testid="stSidebar"] .brand span { color: var(--teal); }
[data-testid="stSidebar"] .stButton > button { justify-content: flex-start; text-align: left; }
.preset-pitch { color: var(--faint); font-size: .78rem; margin: -4px 0 10px 2px; line-height: 1.4; }

hr { border-color: var(--line) !important; }
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


# ----------------------------------
# PAGE-LEVEL BLOCKS
# ----------------------------------

def masthead(eyebrow, title, subtitle):
    st.markdown(
        f'<div class="masthead"><div class="eyebrow">{esc(eyebrow)}</div>'
        f'<h1>{esc(title)}</h1><p>{esc(subtitle)}</p></div>',
        unsafe_allow_html=True,
    )


def trip_headline(origin, destination, meta_items, tagline=""):
    meta = " &nbsp;·&nbsp; ".join(esc(item) for item in meta_items)
    tag = f'<div class="tagline">{esc(tagline)}</div>' if tagline else ""
    st.markdown(
        f'<div class="trip-head"><h2>{esc(origin)}<span class="route-arrow">→</span>{esc(destination)}</h2>'
        f'<div class="meta">{meta}</div>{tag}</div>',
        unsafe_allow_html=True,
    )


def status_bar(mode, detail, right_text=""):
    """One understated line: coloured dot + data mode + short detail."""

    labels = {
        "live": (TEAL, "Live data"),
        "hybrid": (TEAL, "Live data with offline fallback"),
        "demo": (AMBER, "Offline demo mode"),
    }
    color, label = labels.get(mode, labels["demo"])

    st.markdown(
        f'<div class="statusbar"><div class="left"><span class="dot" style="background:{color}"></span>'
        f'<b style="color:{INK};font-weight:600">{esc(label)}</b>'
        f'<span>· {esc(detail)}</span></div>'
        f'<div class="right">{esc(right_text)}</div></div>',
        unsafe_allow_html=True,
    )


def section(title, subtitle=""):
    sub = f"<p>{esc(subtitle)}</p>" if subtitle else ""
    st.markdown(f'<div class="section"><h3>{esc(title)}</h3>{sub}</div>', unsafe_allow_html=True)


def subhead(text):
    st.markdown(f'<div class="subhead">{esc(text)}</div>', unsafe_allow_html=True)


def callout(text_html, tone="info"):
    """text_html must already be escaped by the caller (simple <b> tags allowed)."""
    st.markdown(f'<div class="callout {tone}">{text_html}</div>', unsafe_allow_html=True)


def dot(status):
    return f'<span class="dot" style="background:{STATUS_COLORS.get(status, MUTED)}"></span>'


# ----------------------------------
# KPI CARDS
# ----------------------------------

def kpi(label, value, sub="", status=None):
    marker = dot(status) if status else ""
    return (
        f'<div class="kpi"><div class="label">{esc(label)}</div>'
        f'<div class="value">{esc(value)}</div>'
        f'<div class="sub">{marker}{esc(sub)}</div></div>'
    )


def kpi_strip(items):
    """items: list of (label, value, sub, status)"""

    columns = st.columns(len(items))
    for column, item in zip(columns, items):
        column.markdown(kpi(*item), unsafe_allow_html=True)


# ----------------------------------
# CARDS
# ----------------------------------

def card_html(title, figure="", tag="", note="", fine="", link=None, body="", kicker=""):
    """
    Build an editorial card.

    title   bold name (left)            figure  right-aligned number, e.g. price
    tag     one understated uppercase line, e.g. "Top pick · Standard · 4.1 ★"
    note    one-line description        fine    small muted detail line
    link    (label, url)                body    extra pre-escaped HTML
    All plain-text arguments are escaped here.
    """

    parts = []
    if kicker:
        parts.append(f'<div class="kicker">{esc(kicker)}</div>')

    figure_html = f'<div class="figure">{figure}</div>' if figure else ""
    parts.append(f'<div class="row"><div class="title">{esc(title)}</div>{figure_html}</div>')

    if tag:
        parts.append(f'<div class="tag">{tag}</div>')
    if note:
        parts.append(f'<div class="note">{esc(note)}</div>')
    if fine:
        parts.append(f'<div class="fine">{esc(fine)}</div>')
    if body:
        parts.append(body)
    if link:
        label, url = link
        parts.append(f'<div class="fine"><a href="{esc(url)}" target="_blank">{esc(label)} →</a></div>')

    return f'<div class="card">{"".join(parts)}</div>'


def card(title, **kwargs):
    st.markdown(card_html(title, **kwargs), unsafe_allow_html=True)


def tag_line(*items, highlight_first=False):
    """'Top pick · Standard · 4.1 ★' - plain-text items, escaped here."""

    items = [str(i) for i in items if i]
    if not items:
        return ""

    first = f'<span class="hl">{esc(items[0])}</span>' if highlight_first else esc(items[0])
    return " · ".join([first] + [esc(i) for i in items[1:]])


def bullet_list(items):
    return "<ul>" + "".join(f"<li>{esc(item)}</li>" for item in items) + "</ul>"


def legend(items):
    """items: list of (color, label)"""

    html_items = "".join(
        f'<span><span class="dot" style="background:{color}"></span>{esc(label)}</span>'
        for color, label in items
    )
    st.markdown(f'<div class="legend">{html_items}</div>', unsafe_allow_html=True)


def sidebar_title(text):
    st.markdown(f'<div class="side-title">{esc(text)}</div>', unsafe_allow_html=True)
