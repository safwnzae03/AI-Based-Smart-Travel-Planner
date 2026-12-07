"""
Look & feel: an iPhone-inspired design system (CSS + small HTML helpers).

Design rules
------------
* Soft grey canvas with white, rounded "widget" cards (18px corners,
  layered soft shadows instead of hard borders) - like iOS.
* Headings use Manrope; body text uses the device's own system font
  (SF Pro on iPhone and Mac, Segoe UI on Windows, Roboto on Android).
* Teal is the brand accent; green / amber / red only signal status, and
  colour is always paired with a text label.
* Gentle motion: the hero and widgets fade in, tab panels fade in on switch,
  cards lift on hover. Only cheap properties (opacity, transform) animate, and
  it all switches off when the device asks for reduced motion.

Every piece of text that comes from a user or an API goes through esc()
(html.escape) before it is placed inside HTML - this prevents broken
layouts and HTML injection.
"""

import html

import streamlit as st

from demo_data import CITY_ALIASES, resolve_city


# ----------------------------------
# PALETTE
# ----------------------------------

INK = "#1C1C1E"        # primary text (iOS label)
MUTED = "#5B5B63"      # secondary text
FAINT = "#8E8E93"      # tertiary text, meta (iOS secondary label)
LINE = "#E5E5EA"       # hairlines (iOS separator)
CANVAS = "#F2F2F7"     # page background (iOS grouped background)
TEAL = "#0F766E"       # brand accent (text-safe on white)
TEAL_BRIGHT = "#14B8A6"
AMBER = "#D97706"      # warnings
RED = "#DC2626"        # problems

# Status colours are always paired with a text label, never colour alone.
STATUS_COLORS = {
    "good": "#16A34A",
    "warning": "#F59E0B",
    "serious": "#F59E0B",
    "critical": RED,
    "info": FAINT,
}

HEADING_FONT = "'Manrope', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
BODY_FONT = ("-apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', Roboto, "
             "'Inter', 'Helvetica Neue', Arial, sans-serif")

# Hero banner gradients per destination: (deep, mid, glow).
# Colours are dark enough for white text on top.
FOREST = ("#052E16", "#166534", "#BBF7D0")          # rainforest and wildlife
SEA = ("#083344", "#0E7490", "#A5F3FC")             # coastal towns
MONSOON = ("#0F2A3D", "#1D4E89", "#93C5FD")         # waterfalls and ghats

DESTINATION_THEMES = {
    # the four offline-guide destinations
    "Madikeri": ("#0B3D2E", "#15803D", "#86EFAC"),   # misty coffee-hill green
    "Hampi": ("#6B210A", "#C2410C", "#FCD34D"),      # sunset over the boulders
    "Hosapete": ("#6B210A", "#C2410C", "#FCD34D"),   # gateway town to Hampi
    "Mysuru": ("#2E1065", "#7E22CE", "#F0ABFC"),     # royal palace purple
    "Gokarna": ("#082F49", "#0369A1", "#67E8F9"),    # Arabian Sea blue
    # other well-known places (used in live mode)
    "Chikkamagaluru": ("#3B2314", "#7C4A2D", "#F5C48B"),  # coffee brown
    "Udupi": ("#0C2D48", "#0E7490", "#7DD3FC"),           # coastal temple town
    "Badami": ("#5B1A12", "#B4432B", "#FDBA74"),          # red sandstone caves
    "Pattadakal": ("#5B1A12", "#B4432B", "#FDBA74"),
    "Aihole": ("#5B1A12", "#B4432B", "#FDBA74"),
    "Vijayapura": ("#422006", "#A16207", "#FDE68A"),      # Gol Gumbaz sandstone
    "Bidar": ("#422006", "#A16207", "#FDE68A"),
    "Belur": ("#1F2937", "#4B5563", "#D1D5DB"),           # Hoysala soapstone
    "Halebidu": ("#1F2937", "#4B5563", "#D1D5DB"),
    "Shravanabelagola": ("#1F2937", "#4B5563", "#D1D5DB"),
    "Chitradurga": ("#3F2D1E", "#8B6B4A", "#E7C9A0"),     # stone fort
    "Bengaluru": ("#1E1B4B", "#4338CA", "#A5B4FC"),       # city lights
    "Mangaluru": SEA, "Karwar": SEA, "Murudeshwar": SEA, "Malpe": SEA,
    "Sakleshpur": FOREST, "Agumbe": FOREST, "Dandeli": FOREST, "Kabini": FOREST,
    "Bandipur": FOREST, "Nagarhole": FOREST, "Kudremukh": FOREST,
    "Jog Falls": MONSOON, "Shivamogga": MONSOON,
}
DEFAULT_THEME = ("#042F2E", "#0F766E", "#5EEAD4")    # brand teal


def destination_theme(name):
    """
    Pick the hero gradient for a destination name, however it is spelled.
    'Mysore', 'Coorg', 'Kodagu' or 'Mysuru City' all find the right colours.
    """

    if not name:
        return DEFAULT_THEME

    city = resolve_city(name) or str(name).strip()
    if city in DESTINATION_THEMES:
        return DESTINATION_THEMES[city]

    # Longer labels from the map service, e.g. "Badami Cave Temples" or "Hampi, Karnataka".
    text = " " + " ".join(str(name).lower().replace(",", " ").split()) + " "
    for place, theme in DESTINATION_THEMES.items():
        if f" {place.lower()} " in text:
            return theme
    for alias, place in CITY_ALIASES.items():
        if f" {alias} " in text and place in DESTINATION_THEMES:
            return DESTINATION_THEMES[place]

    return DEFAULT_THEME


def esc(value):
    return html.escape(str(value if value is not None else ""))


# Simple line icons (24x24, drawn with the current text colour).
ICONS = {
    "wallet": '<path d="M3 7a2 2 0 0 1 2-2h12v4"/><path d="M3 7v10a2 2 0 0 0 2 2h14V9H5a2 2 0 0 1-2-2z"/>'
              '<circle cx="16" cy="14" r="1.2"/>',
    "pulse": '<path d="M3 12h4l3-8 4 16 3-8h4"/>',
    "people": '<circle cx="9" cy="8" r="3"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6"/>'
              '<path d="M16 4.5a3 3 0 0 1 0 7"/><path d="M18 14c2 .6 3 2.6 3 6"/>',
    "route": '<circle cx="6" cy="19" r="2"/><circle cx="18" cy="5" r="2"/>'
             '<path d="M8 19h7a3 3 0 0 0 0-6H9a3 3 0 0 1 0-6h7"/>',
    "bed": '<path d="M3 18V6"/><path d="M3 14h18v4"/><path d="M21 14v-2a3 3 0 0 0-3-3h-7v5"/>'
           '<circle cx="7" cy="11" r="2"/>',
    "signal": '<path d="M4 20v-3"/><path d="M9 20v-7"/><path d="M14 20V9"/><path d="M19 20V4"/>',
    "target": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "leaf": '<path d="M5 19c0-8 6-14 15-14 0 9-6 15-14 15"/><path d="M5 19l7-7"/>',
}


def icon(name, size=20):
    paths = ICONS.get(name, "")
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{paths}</svg>')


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@500;600;700;800&family=Inter:wght@400;500;600;700&display=swap');

:root {
    --ink: #1C1C1E; --muted: #5B5B63; --faint: #8E8E93; --line: #E5E5EA; --hair: rgba(60,60,67,.12);
    --canvas: #F2F2F7; --card: #FFFFFF; --fill: rgba(118,118,128,.12);
    --teal: #0F766E; --teal-bright: #14B8A6; --teal-soft: #E6F7F4;
    --green: #16A34A; --green-soft: #EAF8EE;
    --amber: #D97706; --amber-dot: #F59E0B; --amber-soft: #FFF6E5;
    --red: #DC2626; --red-soft: #FDEDED;
    --radius: 18px;
    --shadow: 0 1px 2px rgba(0,0,0,.04), 0 6px 20px rgba(0,0,0,.05);
    --shadow-lift: 0 2px 6px rgba(0,0,0,.06), 0 16px 36px rgba(0,0,0,.09);
    --ease: cubic-bezier(.2,.8,.2,1);
    --heading: 'Manrope', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    --body: -apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', Roboto, 'Inter', 'Helvetica Neue', Arial, sans-serif;
}

html, body, .stApp, .stMarkdown, button, input, textarea, select { font-family: var(--body); }
h1, h2, h3, .masthead h1, .hero h2, .section h3, .day-card .name, .kpi .value, .card .title, .brand {
    font-family: var(--heading) !important;
}
.stApp { background: var(--canvas); color: var(--ink); -webkit-font-smoothing: antialiased; }
.block-container { padding-top: 4.4rem; padding-bottom: 4rem; max-width: 1180px; }

/* ---------- motion ---------- */
@keyframes rise { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: none; } }
@keyframes pop { from { opacity: 0; transform: scale(.97); } to { opacity: 1; transform: none; } }
/* Only a few top-level pieces animate. Cards inside the tabs fade in with their
   tab panel instead of one by one, so a click never replays dozens of animations. */
.hero { animation: pop .6s var(--ease) both; }
.kpi { animation: rise .5s var(--ease) both; }
.kpi-grid > .kpi:nth-child(2) { animation-delay: .05s; } .kpi-grid > .kpi:nth-child(3) { animation-delay: .1s; }
.kpi-grid > .kpi:nth-child(4) { animation-delay: .15s; } .kpi-grid > .kpi:nth-child(5) { animation-delay: .2s; }
.kpi-grid > .kpi:nth-child(6) { animation-delay: .25s; }
.kpi, .card { transition: transform .25s var(--ease); }
.kpi:hover, .card:hover { transform: translateY(-3px); box-shadow: var(--shadow-lift); }
@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after { animation: none !important; transition: none !important; }
    .kpi:hover, .card:hover { transform: none; }
}

/* ---------- welcome header ---------- */
.masthead { padding: 8px 0 26px 0; margin-bottom: 18px; }
.masthead .eyebrow {
    color: var(--teal); font-size: .76rem; font-weight: 700; letter-spacing: .14em;
    text-transform: uppercase; margin-bottom: 12px;
}
.masthead h1 {
    color: var(--ink); font-size: 3.1rem; font-weight: 800; letter-spacing: -.035em;
    line-height: 1.04; margin: 0; padding: 0;
}
.masthead h1 .grad {
    background: linear-gradient(100deg, #0F766E 0%, #14B8A6 45%, #0EA5E9 100%);
    -webkit-background-clip: text; background-clip: text; color: transparent;
}
.masthead p { color: var(--muted); font-size: 1.12rem; margin: 14px 0 0 0; max-width: 640px; line-height: 1.55; }
.masthead.compact { padding: 0 0 12px 0; margin-bottom: 4px; }
.masthead.compact .eyebrow { margin-bottom: 0; }

/* ---------- destination hero ---------- */
.hero {
    position: relative; overflow: hidden; border-radius: 26px; padding: 34px 36px 30px 36px;
    color: #fff; box-shadow: 0 20px 50px -20px rgba(0,0,0,.45); margin: 6px 0 14px 0; isolation: isolate;
}
.hero::before, .hero::after { content: ""; position: absolute; border-radius: 50%; z-index: -1; pointer-events: none; }
.hero::before { width: 520px; height: 520px; right: -160px; top: -260px; opacity: .55;
                background: radial-gradient(circle, var(--glow) 0%, transparent 62%); }
.hero::after { width: 460px; height: 460px; left: 22%; bottom: -330px; opacity: .3;
               background: radial-gradient(circle, var(--glow) 0%, transparent 62%); }
.hero .kicker { font-size: .74rem; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; opacity: .8; }
.hero h2 {
    font-size: 2.9rem; font-weight: 800; letter-spacing: -.035em; line-height: 1.05;
    margin: 10px 0 0 0; padding: 0; color: #fff; text-shadow: 0 2px 18px rgba(0,0,0,.18);
}
.hero h2 .arrow { opacity: .6; font-weight: 500; margin: 0 .25em; }
.hero .tagline { font-size: 1.05rem; opacity: .88; margin-top: 8px; }
.hero .chips { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 20px; }
.hero .chips span {
    background: rgba(255,255,255,.16); border: 1px solid rgba(255,255,255,.22);
    padding: 6px 13px; border-radius: 999px; font-size: .86rem; font-weight: 600;
}
.hero .credit { position: absolute; right: 16px; bottom: 10px; font-size: .68rem; opacity: .65; }

/* ---------- status bar ---------- */
.statusbar {
    display: flex; justify-content: space-between; align-items: center; gap: 16px; flex-wrap: wrap;
    color: var(--muted); font-size: .85rem; padding: 6px 0;
}
.statusbar .left { display: flex; align-items: center; gap: 8px; }
.statusbar .right { color: var(--faint); }
.dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; flex: none; }

/* ---------- section titles ---------- */
.section { margin: 32px 0 14px 0; }
.section h3 {
    color: var(--ink); font-size: 1.45rem; font-weight: 800; letter-spacing: -.02em; margin: 0; padding: 0;
}
.section p { color: var(--muted); font-size: .95rem; margin: 5px 0 0 0; }
.subhead { color: var(--ink); font-family: var(--heading); font-size: 1.05rem; font-weight: 700; margin: 20px 0 10px 0; }

/* ---------- KPI widgets ---------- */
.kpi-wrap { container-type: inline-size; margin: 4px 0 8px 0; }
.kpi-grid { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 12px; }
.kpi-grid.k3 { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.kpi-grid.k4 { grid-template-columns: repeat(4, minmax(0, 1fr)); }
@container (max-width: 980px) { .kpi-grid, .kpi-grid.k4 { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
@container (max-width: 520px) { .kpi-grid, .kpi-grid.k3, .kpi-grid.k4 { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; } }
.kpi {
    --tone: var(--teal); --tone-soft: var(--teal-soft);
    position: relative; background: var(--card); border-radius: var(--radius); box-shadow: var(--shadow);
    padding: 14px 16px 14px 16px; height: 100%; overflow: hidden;
    background-image: linear-gradient(180deg, var(--tone-soft) 0%, rgba(255,255,255,0) 70%);
}
.kpi.good { --tone: var(--green); --tone-soft: var(--green-soft); }
.kpi.warning, .kpi.serious { --tone: var(--amber); --tone-soft: var(--amber-soft); }
.kpi.critical { --tone: var(--red); --tone-soft: var(--red-soft); }
.kpi.neutral { --tone: #2563EB; --tone-soft: #EEF4FF; }
.kpi .top { display: flex; align-items: center; gap: 8px; }
.kpi .ico {
    width: 30px; height: 30px; border-radius: 9px; display: grid; place-items: center; flex: none;
    color: #fff; background: var(--tone); box-shadow: 0 4px 10px -4px var(--tone);
}
.kpi .label {
    color: var(--muted); font-size: .72rem; font-weight: 700; text-transform: uppercase; letter-spacing: .07em;
}
.kpi .value {
    color: var(--ink); font-size: 1.36rem; font-weight: 800; letter-spacing: -.025em;
    margin-top: 12px; line-height: 1.15; font-variant-numeric: tabular-nums; white-space: nowrap;
}
.kpi .sub { color: var(--muted); font-size: .78rem; margin-top: 4px; line-height: 1.35; }

/* ---------- cards ---------- */
.card {
    background: var(--card); border-radius: var(--radius); box-shadow: var(--shadow);
    padding: 18px 20px; margin-bottom: 14px;
}
.card .row { display: flex; justify-content: space-between; align-items: baseline; gap: 14px; }
.card .title { color: var(--ink); font-size: 1.05rem; font-weight: 700; line-height: 1.3; letter-spacing: -.01em; }
.card .figure {
    color: var(--ink); font-size: 1rem; font-weight: 700; white-space: nowrap; font-variant-numeric: tabular-nums;
}
.card .figure small { color: var(--faint); font-weight: 500; font-size: .8rem; }
.card .tag { color: var(--muted); font-size: .74rem; font-weight: 650; letter-spacing: .05em;
             text-transform: uppercase; margin-top: 6px; }
.card .tag .hl { color: var(--teal); }
.card .note { color: var(--ink); font-size: .94rem; margin-top: 10px; line-height: 1.5; }
.card .fine { color: var(--muted); font-size: .83rem; margin-top: 6px; line-height: 1.5; }
.card .tip { color: var(--muted); font-size: .86rem; margin-top: 12px; padding: 10px 12px;
             background: #F7F7FA; border-radius: 12px; line-height: 1.5; }
.card .tip b { color: var(--ink); font-weight: 650; }
.card .tip + .tip { margin-top: 6px; }
.card .tip .dot { margin-right: 6px; }
.card .tip.net-critical { background: var(--red-soft); }
.card .tip.net-warning { background: var(--amber-soft); }
.card .tip.net-critical b { color: var(--red); }
.card .tip.net-warning b { color: var(--amber); }
.card a { color: var(--teal); text-decoration: none; font-size: .86rem; font-weight: 650; }
.card a:hover { text-decoration: underline; }
.card .kicker { color: var(--faint); font-size: .7rem; font-weight: 700; letter-spacing: .1em;
                text-transform: uppercase; margin-bottom: 4px; }
/* iOS grouped list: rows separated by inset hairlines */
.card ul { list-style: none; padding: 0; margin: 10px 0 0 0; }
.card li { color: var(--ink); font-size: .92rem; padding: 10px 0 10px 18px; line-height: 1.45; position: relative;
           border-bottom: 1px solid var(--hair); }
.card li:last-child { border-bottom: 0; padding-bottom: 2px; }
.card li::before { content: ""; position: absolute; left: 2px; top: 17px; width: 6px; height: 6px;
                   border-radius: 50%; background: var(--teal-bright); }

/* ---------- card grid (equal heights per row) ---------- */
.grid { display: grid; gap: 14px; margin-bottom: 14px; align-items: stretch; }
.grid.g2 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.grid.g3 { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.grid > .card { margin-bottom: 0; height: 100%; }
@media (max-width: 900px) { .grid.g3 { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 640px) { .grid.g2, .grid.g3 { grid-template-columns: 1fr; } }

/* ---------- itinerary: Calendar-style day view ---------- */
.day-card {
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 14px 28px;
    background: var(--card); border-radius: var(--radius); box-shadow: var(--shadow);
    padding: 16px 20px; margin: 36px 0 14px 0;
    background-image: linear-gradient(90deg, color-mix(in srgb, var(--day) 12%, white) 0%, #fff 55%);
}
.day-card .who { display: flex; align-items: center; gap: 14px; }
.day-card .badge {
    width: 44px; height: 44px; border-radius: 14px; background: var(--day); color: #fff;
    display: grid; place-items: center; font-family: var(--heading); font-weight: 800; font-size: 1.2rem;
    box-shadow: 0 8px 18px -8px var(--day);
}
.day-card .name { color: var(--ink); font-size: 1.3rem; font-weight: 800; letter-spacing: -.02em; line-height: 1.1; }
.day-card .name small { display: block; color: var(--muted); font-family: var(--body); font-size: .8rem;
                        font-weight: 500; letter-spacing: 0; margin-top: 3px; }
.day-stats { display: flex; flex-wrap: wrap; gap: 10px 26px; }
.day-stats > div { min-width: 70px; }
.day-stats span { display: block; color: var(--faint); font-size: .66rem; font-weight: 700;
                  letter-spacing: .09em; text-transform: uppercase; }
.day-stats b { display: flex; align-items: center; gap: 6px; color: var(--ink); font-size: .95rem;
               font-weight: 700; margin-top: 3px; font-variant-numeric: tabular-nums; white-space: nowrap; }

.tl { position: relative; padding-left: 30px; }
.tl::before { content: ""; position: absolute; left: 9px; top: 24px; bottom: 24px; width: 2px;
              background: linear-gradient(var(--day), color-mix(in srgb, var(--day) 15%, transparent));
              border-radius: 2px; opacity: .55; }
.tl-item { position: relative; margin-bottom: 10px; content-visibility: auto; contain-intrinsic-size: auto 190px; }
.tl-item::before {
    content: ""; position: absolute; left: -27px; top: 22px; width: 14px; height: 14px; border-radius: 50%;
    background: var(--day); border: 3px solid var(--canvas); box-shadow: 0 0 0 1px color-mix(in srgb, var(--day) 35%, transparent);
}
.tl-item > .card { margin-bottom: 0; box-shadow: var(--shadow), inset 4px 0 0 var(--day); }
.tl-gap { position: relative; color: var(--faint); font-size: .82rem; margin: 0 0 10px 0; padding: 2px 0 2px 6px; }
.tl-gap b { color: var(--muted); font-weight: 650; }
.stop { display: grid; grid-template-columns: 112px minmax(0, 1fr); gap: 18px; }
.stop.has-photo { grid-template-columns: 112px minmax(0, 1fr) 170px; }
.stop .time {
    color: color-mix(in srgb, var(--day) 80%, black); font-family: var(--heading); font-weight: 800; font-size: .95rem;
    font-variant-numeric: tabular-nums; background: color-mix(in srgb, var(--day) 10%, white);
    border-radius: 12px; padding: 10px 10px; align-self: start; text-align: center;
}
.stop .time small { display: block; color: var(--muted); font-family: var(--body); font-weight: 500;
                    font-size: .72rem; margin-top: 3px; white-space: nowrap; }
.stop .photo img { width: 100%; height: 124px; object-fit: cover; border-radius: 14px; display: block; }
.stop .photo small { display: block; color: var(--faint); font-size: .7rem; margin-top: 4px; }

/* ---------- callouts ---------- */
.callout {
    border-radius: 16px; padding: 13px 16px 13px 44px; font-size: .93rem; margin: 10px 0 14px 0;
    background: var(--card); color: var(--ink); line-height: 1.5; position: relative; box-shadow: var(--shadow);
}
.callout::before {
    content: ""; position: absolute; left: 16px; top: 15px; width: 18px; height: 18px; border-radius: 50%;
    background: var(--faint);
    -webkit-mask: radial-gradient(circle, #000 3px, transparent 3.5px), linear-gradient(#000 0 0);
    -webkit-mask-composite: xor; mask-composite: exclude; opacity: .9;
}
.callout.good { background: var(--green-soft); box-shadow: none; } .callout.good::before { background: var(--green); }
.callout.warning { background: var(--amber-soft); box-shadow: none; } .callout.warning::before { background: var(--amber-dot); }
.callout.critical { background: var(--red-soft); box-shadow: none; } .callout.critical::before { background: var(--red); }
.callout b { font-weight: 700; }

.scenario { color: var(--muted); font-size: .87rem; margin: 6px 0 0 0; line-height: 1.7; }
.scenario b { color: var(--ink); font-weight: 650; }

.legend { color: var(--muted); font-size: .86rem; display: flex; gap: 18px; flex-wrap: wrap; margin: 2px 0 12px 0; }
.legend span { display: inline-flex; align-items: center; gap: 7px; }

/* ---------- Streamlit widget polish ---------- */
[data-testid="stForm"], div.st-key-whatif_card {
    background: var(--card) !important; border: 0 !important; border-radius: 22px !important;
    box-shadow: var(--shadow);
}
[data-testid="stForm"] { padding: 24px 26px 20px 26px; }
[data-testid="stForm"] .section { margin-top: 0; }
div.st-key-whatif_card { padding: 6px 22px 16px 22px; }
.stButton > button, .stFormSubmitButton > button {
    font-weight: 650; letter-spacing: .01em; border-radius: 12px !important;
    transition: transform .15s var(--ease), box-shadow .2s var(--ease), background .2s;
}
.stButton > button:active, .stFormSubmitButton > button:active { transform: scale(.97); }
.stFormSubmitButton > button, .stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #14B8A6 0%, #0F766E 100%) !important; border: 0 !important;
    color: #fff !important; padding: .7rem 1rem; box-shadow: 0 10px 22px -12px rgba(15,118,110,.9);
}
.stFormSubmitButton > button:hover, .stButton > button[kind="primary"]:hover {
    box-shadow: 0 14px 26px -12px rgba(15,118,110,1); filter: brightness(1.05);
}
.stButton > button[kind="secondary"] { background: var(--card); color: var(--ink); border: 0;
                                       box-shadow: var(--shadow); }
.stButton > button[kind="secondary"]:hover { color: var(--teal); box-shadow: var(--shadow-lift); }

/* tabs: iOS segmented control, frosted and pinned below the header */
.stTabs [role="tablist"] {
    position: sticky !important; top: 62px; z-index: 50; gap: 2px; width: fit-content; max-width: 100%;
    padding: 3px; border-radius: 14px; border: 0;
    background: rgba(229,229,234,.78) !important;
    -webkit-backdrop-filter: blur(12px); backdrop-filter: blur(12px);
    box-shadow: 0 6px 20px -12px rgba(0,0,0,.25);
}
.stTabs [role="tab"] { padding: 7px 16px; border-radius: 11px; transition: background .25s var(--ease), box-shadow .25s; }
.stTabs [role="tab"] p { font-size: .95rem; font-weight: 650; color: var(--muted); white-space: nowrap; }
.stTabs [role="tab"]:hover p { color: var(--ink); }
.stTabs [role="tab"][aria-selected="true"] { background: #fff; box-shadow: 0 3px 8px rgba(0,0,0,.12), 0 1px 1px rgba(0,0,0,.04); }
.stTabs [role="tab"][aria-selected="true"] p { color: var(--ink); }
.stTabs .react-aria-SelectionIndicator { display: none; }
.stTabs [role="tabpanel"] { animation: rise .35s var(--ease) both; }

/* metric widgets */
[data-testid="stMetric"] { background: var(--card); border-radius: 16px; padding: 12px 16px; box-shadow: var(--shadow); }
[data-testid="stMetricValue"] { font-family: var(--heading); font-variant-numeric: tabular-nums; font-weight: 800; }

/* data tables and charts sit on white rounded cards */
[data-testid="stDataFrame"] { border-radius: 16px; overflow: hidden; box-shadow: var(--shadow); }

/* sidebar: frosted, like an iOS sheet */
[data-testid="stSidebar"] { background: #FFFFFF; }
[data-testid="stSidebar"] .side-title {
    color: var(--faint); font-size: .7rem; font-weight: 700; letter-spacing: .12em;
    text-transform: uppercase; margin: 20px 0 8px 2px;
}
[data-testid="stSidebar"] .brand { color: var(--ink); font-weight: 800; font-size: 1.15rem; letter-spacing: -.02em; }
[data-testid="stSidebar"] .brand span {
    background: linear-gradient(100deg, #0F766E, #14B8A6); -webkit-background-clip: text; background-clip: text; color: transparent;
}
[data-testid="stSidebar"] .stButton > button {
    justify-content: flex-start; text-align: left; background: var(--canvas); box-shadow: none; border-radius: 14px !important;
}
[data-testid="stSidebar"] .stButton > button:hover { background: var(--teal-soft); color: var(--teal); }
.preset-pitch { color: var(--faint); font-size: .78rem; margin: -4px 0 10px 4px; line-height: 1.4; }

hr { border-color: var(--line) !important; margin: 34px 0 8px 0 !important; }

/* presentation chrome: no Deploy button or developer menu; frosted header */
[data-testid="stAppDeployButton"], [data-testid="stMainMenu"], #MainMenu { display: none !important; }
[data-testid="stHeader"] { background: rgba(242,242,247,.96); }

/* ---------- phones ---------- */
@media (max-width: 640px) {
    .block-container { padding: 4.2rem 1rem 3rem 1rem; }
    .masthead h1 { font-size: 2.15rem; }
    .masthead p { font-size: 1rem; }
    .hero { padding: 24px 22px 22px 22px; border-radius: 22px; }
    .hero h2 { font-size: 1.95rem; }
    .hero .chips span { font-size: .8rem; padding: 5px 11px; }
    .statusbar { font-size: .8rem; }
    .statusbar .right { display: none; }
    .statusbar .left { display: block; line-height: 1.5; }
    .statusbar .left .dot { margin-right: 6px; }
    .kpi { padding: 12px 13px; }
    .kpi .value { font-size: 1.15rem; margin-top: 10px; }
    .card { padding: 16px; }
    .day-card { padding: 14px; gap: 12px; flex-direction: column; align-items: stretch; }
    .day-stats { display: grid; grid-template-columns: 1fr 1fr; gap: 10px 16px; }
    .tl { padding-left: 22px; }
    .tl::before { left: 5px; }
    .tl-item::before { left: -23px; }
    .stop, .stop.has-photo { grid-template-columns: 1fr; gap: 10px; }
    .stop .time { display: flex; gap: 8px; align-items: baseline; justify-content: flex-start; text-align: left; padding: 7px 12px; }
    .stop .time small { margin-top: 0; }
    .stop .photo { order: -1; }
    .stTabs [role="tab"] { padding: 6px 12px; }
    .stTabs [role="tab"] p { font-size: .88rem; }
    [data-testid="stForm"] { padding: 16px; }
    div.st-key-whatif_card { padding: 4px 14px 12px 14px; }
}
</style>
"""

def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


# ----------------------------------
# PAGE-LEVEL BLOCKS
# ----------------------------------

def masthead(eyebrow, title, subtitle, compact=False, highlight=""):
    """
    Large-title header on the welcome screen; just the eyebrow once a plan is shown.
    highlight: part of the title to paint with the teal gradient.
    """

    if compact:
        st.markdown(f'<div class="masthead compact"><div class="eyebrow">{esc(eyebrow)}</div></div>',
                    unsafe_allow_html=True)
        return

    title_html = esc(title)
    if highlight and highlight in title:
        title_html = title_html.replace(esc(highlight), f'<span class="grad">{esc(highlight)}</span>', 1)

    st.markdown(
        f'<div class="masthead"><div class="eyebrow">{esc(eyebrow)}</div>'
        f'<h1>{title_html}</h1><p>{esc(subtitle)}</p></div>',
        unsafe_allow_html=True,
    )


def hero(origin, destination, chips, tagline="", image=None):
    """
    Destination banner: big route title over a gradient themed to the place.
    image: optional {"url", "license"} photo (live mode) shown under a tinted overlay.
    """

    deep, mid, glow = destination_theme(destination)
    background = f"linear-gradient(135deg, {deep} 0%, {mid} 100%)"
    credit = ""
    if image:
        background = (f"linear-gradient(135deg, {deep}E6 0%, {mid}99 100%), "
                      f"url('{esc(image['url'])}') center / cover no-repeat")
        credit = f'<div class="credit">Photo: {esc(image.get("license", ""))}</div>'

    chip_html = "".join(f"<span>{esc(chip)}</span>" for chip in chips if chip)
    tag = f'<div class="tagline">{esc(tagline)}</div>' if tagline else ""

    st.markdown(
        f'<div class="hero" style="background:{background};--glow:{glow}">'
        f'<div class="kicker">Your trip</div>'
        f'<h2>{esc(origin)}<span class="arrow">→</span>{esc(destination)}</h2>'
        f'{tag}<div class="chips">{chip_html}</div>{credit}</div>',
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
        f'<b style="color:{INK};font-weight:650">{esc(label)}</b>'
        f' <span>· {esc(detail)}</span></div>'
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

def kpi(label, value, sub="", status=None, icon_name=None):
    """A home-screen-style widget. status tints it: good / warning / critical / None (neutral)."""

    tone = status if status in ("good", "warning", "serious", "critical") else "neutral"
    chip = f'<div class="ico">{icon(icon_name, 17)}</div>' if icon_name else ""
    return (
        f'<div class="kpi {tone}"><div class="top">{chip}<div class="label">{esc(label)}</div></div>'
        f'<div class="value">{esc(value)}</div>'
        f'<div class="sub">{esc(sub)}</div></div>'
    )


def kpi_strip(items):
    """items: list of (label, value, sub, status[, icon]). Lays out 6 / 3 / 2 across by width."""

    cards = "".join(kpi(*item) for item in items)
    size = "" if len(items) >= 6 else f" k{len(items)}"
    st.markdown(f'<div class="kpi-wrap"><div class="kpi-grid{size}">{cards}</div></div>', unsafe_allow_html=True)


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


def card_grid(cards, columns=2):
    """Show pre-built card_html() strings side by side, equal height per row."""

    if cards:
        st.markdown(f'<div class="grid g{columns}">{"".join(cards)}</div>', unsafe_allow_html=True)


def day_card(day_number, color, subtitle, stats):
    """Day summary header. stats: list of (label, value, status or None)."""

    stat_html = "".join(
        f'<div><span>{esc(label)}</span><b>{dot(status) if status else ""}{esc(value)}</b></div>'
        for label, value, status in stats
    )
    st.markdown(
        f'<div class="day-card" style="--day:{color}"><div class="who"><div class="badge">{day_number}</div>'
        f'<div class="name">Day {day_number}<small>{esc(subtitle)}</small></div></div>'
        f'<div class="day-stats">{stat_html}</div></div>',
        unsafe_allow_html=True,
    )


def timeline(color, items_html):
    """items_html: list of pre-built HTML strings ('tl-item' cards and 'tl-gap' lines)."""

    st.markdown(f'<div class="tl" style="--day:{color}">{"".join(items_html)}</div>', unsafe_allow_html=True)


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
