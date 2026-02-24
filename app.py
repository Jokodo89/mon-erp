"""
app.py — ERP Line Office SA V3
Design Aureus ERP-inspired. Refonte UI/UX complète.
"""
import streamlit as st
import pandas as pd
from database import init_db, get_conn, prochain_numero_cc, creer_commandes_auto_depuis_document
from import_obx import lire_obx
from pdf_generator import generer_pdf
from import_clients_excel import importer_clients_excel
from import_pdf_pcon import extraire_donnees_pdf_pcon, taux_conversion_eur_to_chf
from styles import (MATERIAL_CSS, LUCIDE_CDN, PATCH_CSS, icon, icon_circle, pill,
                    STATUT_CMD_PILL, STATUT_DOS_PILL, action_icons, avatar, breadcrumb)
from datetime import date, datetime
import base64
import os

# --- CONFIGURATION ---
st.set_page_config(
    page_title="Line Office SA | ERP",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Injecter CSS + Lucide Icons CDN
st.markdown(MATERIAL_CSS, unsafe_allow_html=True)
st.markdown(LUCIDE_CDN, unsafe_allow_html=True)
st.markdown(PATCH_CSS, unsafe_allow_html=True)
st.markdown("""
<style>
/* ── KPI cards hauteur uniforme ── */
.lo-kpi {
    min-height: 90px !important;
    height: 90px !important;
    display: flex !important;
    flex-direction: column !important;
    justify-content: center !important;
    box-sizing: border-box !important;
}
/* ── Upload widget dans la zone KPI : même hauteur ── */
[data-testid="stFileUploader"] {
    min-height: 90px !important;
    max-height: 90px !important;
    display: flex !important;
    flex-direction: column !important;
    justify-content: center !important;
    overflow: hidden !important;
}
/* ── Dataframes dans lo-card : visible et pas tronqué ── */
.lo-card [data-testid="stDataFrame"],
.lo-card [data-testid="stDataFrame"] > div {
    background: white !important;
    border: none !important;
}
/* ── Inputs : fond blanc, pas de loupe ── */
[data-testid="stTextInput"] > div > div > input {
    background: #ffffff !important;
    border: 1px solid #E5E7EB !important;
    border-radius: 8px !important;
}
[data-testid="stTextInput"] [data-testid="InputInstructionsButton"] { display:none !important; }
/* Supprimer icône loupe dans les search inputs */
[data-testid="stTextInput"] > div::before { display:none !important; }
/* Selectbox fond blanc */
[data-baseweb="select"] > div { background: #ffffff !important; border-color: #E5E7EB !important; }
/* Textarea fond blanc */
[data-baseweb="textarea"] { background: #ffffff !important; }
</style>
""", unsafe_allow_html=True)

# Initialiser la base de données
init_db()

# --- HELPERS ---
def generer_lien_telechargement(pdf_bytes: bytes, filename: str) -> str:
    b64 = base64.b64encode(pdf_bytes).decode()
    return f'<a href="data:application/pdf;base64,{b64}" download="{filename}">Télécharger {filename}</a>'

def stat_card(icon_name: str, icon_color: str, icon_bg: str,
              label: str, value: str,
              delta: str = None, delta_type: str = "neutral") -> str:
    """Stat card — sans icône, juste label + valeur + delta."""
    delta_html = ""
    if delta:
        delta_html = f'<span class="stat-delta {delta_type}">{delta}</span>'
    return f"""
    <div class="stat-card">
      <div class="stat-card-top">
        <span class="stat-title">{label}</span>
      </div>
      <div class="stat-value">{value}</div>
      {delta_html}
    </div>"""

# ── Helpers tableaux universels ──────────────────────────────────────────
# Compatibilité : STATUT_CMD_BADGE mappe vers les nouvelles pill
STATUT_CMD_BADGE = {k: f"pill pill-{v[1]}" for k, v in STATUT_CMD_PILL.items()}

def badge(text: str, css_class: str = "pill pill-grey") -> str:
    return f'<span class="{css_class}">{text}</span>'


# ── Fonctions de rendu de lignes alignées ────────────────────────────────────

def render_header(col_defs: str, headers: list[str], has_action: bool = False) -> None:
    """En-tête de tableau. Si has_action, utilise st.columns([30,1]) pour s'aligner avec render_row."""
    cells = "".join(
        f'<span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">{h}</span>'
        for h in headers
    )
    header_html = (
        f'<div style="display:grid;grid-template-columns:{col_defs};'
        'padding:8px 14px;background:#F7F8FA;'
        'border-radius:10px 10px 0 0;font-size:0.7rem;font-weight:700;'
        'color:#6B7280;text-transform:uppercase;letter-spacing:0.06em;'
        'align-items:center;column-gap:8px">' 
        + cells + '</div>'
    )
    if has_action:
        col_h, _ = st.columns([30, 1])
        with col_h:
            st.markdown(header_html, unsafe_allow_html=True)
    else:
        st.markdown(header_html, unsafe_allow_html=True)

def render_row(col_defs: str, cells: list[str], btn_key: str = None,
               btn_label: str = "→", btn_label2: str = None, btn_key2: str = None,
               last: bool = False, clickable: bool = False) -> tuple:
    """
    Ligne de tableau avec bouton sur la même ligne via st.columns([30, 1]).
    clickable=True : la zone données est un bouton invisible (ouvrir client/dossier).
    btn_key2 : bouton 🗑 compact à droite.
    btn_key sans clickable : bouton ✏️ compact à droite.
    """
    border_b = "none" if last else "1px solid #F0F2F5"
    cells_html = "".join(
        f'<span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;'
        f'padding-right:4px;display:block">{c}</span>'
        for c in cells
    )
    row_html = (
        f'<div style="display:grid;grid-template-columns:{col_defs};'
        f'padding:4px 14px;background:white;border-bottom:{border_b};'
        f'font-size:0.82rem;color:#111827;align-items:center;'
        f'min-height:36px;column-gap:8px">'
        + cells_html + '</div>'
    )

    btn1, btn2 = False, False
    has_action = btn_key2 or (btn_key and not clickable)

    if has_action or (clickable and btn_key):
        col_data, col_act = st.columns([30, 1])
        with col_data:
            if clickable and btn_key:
                # Bouton invisible pleine largeur + HTML superposé
                btn1 = st.button("ㅤ", key=btn_key, use_container_width=True)
                st.markdown(
                    f'<div style="margin-top:-48px;pointer-events:none;position:relative">'
                    f'{row_html}</div>', unsafe_allow_html=True)
            else:
                st.markdown(row_html, unsafe_allow_html=True)
        with col_act:
            if btn_key2:
                btn2 = st.button(btn_label2 or "🗑", key=btn_key2)
            elif btn_key and not clickable:
                btn1 = st.button(btn_label, key=btn_key)
    else:
        st.markdown(row_html, unsafe_allow_html=True)

    return btn1, btn2

def render_table_open() -> None:
    """Ouvre le wrapper du tableau (border + radius)."""
    st.markdown('<div style="border:1px solid #E5E7EB;border-radius:12px;overflow:hidden;background:white;box-shadow:0 1px 4px rgba(0,0,0,0.04)">', unsafe_allow_html=True)

def render_table_close() -> None:
    st.markdown('</div>', unsafe_allow_html=True)


def tbl_open(col_widths: list[str], headers: list[str]) -> str:
    cols = "".join(f'<col style="width:{w}">' for w in col_widths)
    ths  = "".join(f'<th>{h}</th>' for h in headers)
    return f'<table class="lo-table"><colgroup>{cols}</colgroup><thead><tr>{ths}</tr></thead><tbody>'

def tbl_row(cells: list[str], css_classes: list[str] = None) -> str:
    """Génère une ligne de tableau. css_classes = liste de classes CSS par cellule."""
    tds = ""
    for i, cell in enumerate(cells):
        cls = (css_classes[i] if css_classes and i < len(css_classes) else "")
        tds += f'<td class="{cls}">{cell}</td>'
    return f'<tr>{tds}</tr>'

def tbl_close() -> str:
    return '</tbody></table>'

def fmt_date(d) -> str:
    if not d: return "—"
    try: return date.fromisoformat(str(d)).strftime("%d.%m.%y")
    except: return str(d)

# --- SÉCURITÉ — Comptes utilisateurs ---
USERS = {
    "Jean-Charles Migotto":  "LineOffice2026",
    "Frédéric Carbonnel":    "LineOffice2026",
    "Barbara Grollimund":    "LineOffice2026",
    "admin":                 "LineOffice2026",  # compte de secours
}

if "auth" not in st.session_state:
    st.session_state["auth"] = False
    st.session_state["user"] = ""

if not st.session_state["auth"]:
    # Page de connexion centrée
    st.markdown("""
    <style>
    .main { background: linear-gradient(135deg, #0F172A 0%, #1E3A5F 100%) !important; }
    </style>
    """, unsafe_allow_html=True)
    # CSS spécifique login
    st.markdown("""
    <style>
    /* Inputs login sur fond blanc avec style carte */
    [data-baseweb="select"] > div,
    [data-baseweb="input"] > div { background:#fff !important; border-color:#E5E7EB !important; border-radius:10px !important; }
    /* Conteneur selectbox et text_input : apparence carte blanche */
    section[data-testid="stMain"] [data-testid="stSelectbox"],
    section[data-testid="stMain"] [data-testid="stTextInput"] {
        background: white !important;
        border-radius: 14px !important;
        padding: 10px 14px 10px 14px !important;
        box-shadow: 0 4px 24px rgba(0,0,0,.06) !important;
        border: 1px solid #E5E7EB !important;
        margin-bottom: 4px !important;
    }
    /* Enlever la bordure redondante des inputs internes */
    section[data-testid="stMain"] [data-testid="stSelectbox"] [data-baseweb="select"] > div,
    section[data-testid="stMain"] [data-testid="stTextInput"] input {
        border: none !important;
        box-shadow: none !important;
        background: transparent !important;
    }
    </style>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1.5, 1, 1.5])
    with col2:
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.markdown("""
        <div style="background:white;border-radius:14px;padding:2rem 1.8rem 1.2rem 1.8rem;
                    box-shadow:0 4px 24px rgba(0,0,0,.08);margin-bottom:16px">
            <div style="text-align:center">
                <div style="display:inline-flex;align-items:center;justify-content:center;
                            width:44px;height:44px;border-radius:10px;background:#4F46E5;
                            color:white;font-weight:700;font-size:16px;margin-bottom:14px">LO</div>
                <div style="font-size:1.5rem;font-weight:700;color:#0F172A;letter-spacing:-0.02em;
                            font-family:Inter,sans-serif">Line Office</div>
                <div style="color:#6B7280;font-size:0.82rem;margin-top:4px;
                            font-family:Inter,sans-serif">ERP — Espace de travail</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown('<p style="font-size:0.72rem;font-weight:700;color:#4F46E5;text-transform:uppercase;letter-spacing:0.08em;margin:0 0 2px 4px;font-family:Inter,sans-serif">Compte</p>', unsafe_allow_html=True)
        user_choice = st.selectbox("Utilisateur", list(USERS.keys()), label_visibility="collapsed")

        st.markdown('<div style="height:8px"></div>', unsafe_allow_html=True)

        st.markdown('<p style="font-size:0.72rem;font-weight:700;color:#4F46E5;text-transform:uppercase;letter-spacing:0.08em;margin:0 0 2px 4px;font-family:Inter,sans-serif">Mot de passe</p>', unsafe_allow_html=True)
        pwd = st.text_input("Mot de passe", type="password", placeholder="••••••••••", label_visibility="collapsed")

        st.markdown('<div style="height:8px"></div>', unsafe_allow_html=True)
        login_clicked = st.button("Se connecter", use_container_width=True, type="primary")

        if login_clicked or pwd:
            if USERS.get(user_choice) == pwd:
                st.session_state["auth"] = True
                st.session_state["user"] = user_choice
                st.rerun()
            elif pwd and len(pwd) >= 1:
                st.markdown('<p style="color:#EF4444;font-size:0.82rem;text-align:center;font-family:Inter,sans-serif">Mot de passe incorrect</p>', unsafe_allow_html=True)
    st.stop()

NAV_ITEMS = [
    ("Dashboard",    "layout-grid"),
    ("Clients",      "user-2"),
    ("Fournisseurs", "box"),
    ("Livraisons",   "truck"),
    ("Commandes",    "shopping-cart"),
    ("Documents",    "file-text"),
    ("Compta",       "calculator"),
]

NAV_SVG = {
    "layout-grid":   '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="__C__" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/></svg>',
    "user-2":        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="__C__" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="4"/><path d="M4 20c0-4 3.6-7 8-7s8 3 8 7"/></svg>',
    "box":           '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="__C__" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/></svg>',
    "truck":         '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="__C__" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="1" y="3" width="15" height="13"/><polygon points="16 8 20 8 23 11 23 16 16 16 16 8"/><circle cx="5.5" cy="18.5" r="2.5"/><circle cx="18.5" cy="18.5" r="2.5"/></svg>',
    "shopping-cart": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="__C__" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="9" cy="21" r="1"/><circle cx="20" cy="21" r="1"/><path d="M1 1h4l2.68 13.39a2 2 0 0 0 2 1.61h9.72a2 2 0 0 0 2-1.61L23 6H6"/></svg>',
    "file-text":     '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="__C__" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>',
    "calculator":    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="__C__" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="2" width="16" height="20" rx="2"/><line x1="8" y1="6" x2="16" y2="6"/><line x1="8" y1="10" x2="8" y2="10"/><line x1="12" y1="10" x2="12" y2="10"/><line x1="16" y1="10" x2="16" y2="10"/><line x1="8" y1="14" x2="8" y2="14"/><line x1="12" y1="14" x2="12" y2="14"/><line x1="16" y1="14" x2="16" y2="14"/><line x1="8" y1="18" x2="12" y2="18"/></svg>',
}

if "page" not in st.session_state:
    st.session_state["page"] = "Dashboard"



# ── NAVIGATION ──────────────────────────────────────────────────────────────
_user_name = st.session_state.get("user", "")
_active_pg = st.session_state.get("page", "Dashboard")
_page_names = [p for p, _ in NAV_ITEMS]

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"],
[data-testid="stSidebarCollapseButton"],
[data-testid="stSidebarNav"],
[data-testid="stSidebarNavSeparator"],
button[kind="headerNoPadding"],
[data-testid="stHeader"],#MainMenu,footer { display:none !important; visibility:hidden !important; pointer-events:none !important; height:0 !important; overflow:hidden !important; }

/* Cacher tout bouton Streamlit natif dans le header sidebar (keyboard_double_arrow) */
section[data-testid="stSidebar"] > button,
section[data-testid="stSidebar"] > div > button[kind="headerNoPadding"],
section[data-testid="stSidebar"] [data-testid*="Collapse"],
section[data-testid="stSidebar"] [data-testid*="collapse"] {
    display:none !important; visibility:hidden !important;
    pointer-events:none !important; height:0 !important; width:0 !important;
    position:absolute !important; top:-9999px !important;
}

/* Sidebar — TOUJOURS visible, peu importe l'état Streamlit */
section[data-testid="stSidebar"],
section[data-testid="stSidebar"][aria-expanded="false"],
section[data-testid="stSidebar"][aria-expanded="true"],
section[data-testid="stSidebar"][data-collapsed="true"],
section[data-testid="stSidebar"][data-collapsed="false"],
section[data-testid="stSidebar"][style] {
    width:80px !important; min-width:80px !important;
    transition:width 400ms cubic-bezier(.25,.46,.45,.94),min-width 400ms cubic-bezier(.25,.46,.45,.94) !important;
    background:#fff !important; border-right:1px solid #E5E7EB !important;
    overflow:hidden !important; z-index:100 !important;
    display:flex !important;
    visibility:visible !important;
    transform:none !important;
    margin-left:0 !important;
    left:0 !important;
    opacity:1 !important;
    position:relative !important;
    flex-shrink:0 !important;
}
/* Empêcher Streamlit de cacher la sidebar via ses classes internes */
section[data-testid="stSidebar"][aria-expanded="false"],
section[data-testid="stSidebar"][data-collapsed="true"] {
    width:80px !important; min-width:80px !important;
    display:flex !important;
    visibility:visible !important;
    transform:none !important;
    margin-left:0 !important;
}
section[data-testid="stSidebar"].lo-open,
section[data-testid="stSidebar"].lo-open[aria-expanded="false"],
section[data-testid="stSidebar"].lo-open[data-collapsed="true"] {
    width:240px !important; min-width:240px !important;
}
section[data-testid="stSidebar"] > div:first-child {
    width:240px !important; background:#fff !important; padding:0 !important; overflow:hidden !important;
}
.main .block-container {
    padding-left:20px !important; padding-right:28px !important;
    padding-top:20px !important; max-width:100% !important;
}

/* Header */
.lo-head {
    display:flex; align-items:center; gap:10px;
    padding:14px 0 12px 22px; border-bottom:1px solid #F3F4F6;
    min-height:62px; overflow:hidden; white-space:nowrap;
}
.lo-logo {
    width:36px; height:36px; border-radius:8px;
    display:flex; align-items:center; justify-content:center;
    flex-shrink:0; overflow:hidden;
}
.lo-logo img {
    width:100%; height:100%; object-fit:contain;
}
.lo-meta { opacity:0; transition:opacity 320ms ease 60ms; overflow:hidden; white-space:nowrap; }
section[data-testid="stSidebar"].lo-open .lo-meta { opacity:1; }
.lo-appname { font-size:14px; font-weight:700; color:#111827; }
.lo-username { font-size:11px; color:#6B7280; }

/* Cacher label principal du radio */
[data-testid="stSidebar"] .stRadio > label { display:none !important; }

/* Conteneur radio */
[data-testid="stSidebar"] .stRadio > div {
    display:flex !important; flex-direction:column !important;
    gap:2px !important; padding:8px !important;
}

/* Chaque label = item nav */
[data-testid="stSidebar"] .stRadio > div label {
    display:flex !important; align-items:center !important;
    height:44px !important; padding:0 !important; margin:0 !important;
    border-radius:9px !important; border-left:3px solid transparent !important;
    cursor:pointer !important; overflow:hidden !important;
    transition:background 120ms,border-color 120ms !important;
    white-space:nowrap !important; position:relative !important;
}
[data-testid="stSidebar"] .stRadio > div label:hover {
    background:#F3F4F6 !important; border-left-color:#D1D5DB !important;
}
[data-testid="stSidebar"] .stRadio > div label:has(input:checked) {
    background:#F3F4F6 !important; border-left-color:#6B7280 !important;
}

/* Cacher les éléments NATIFS Streamlit dans le label (radio circle, texte natif) */
/* IMPORTANT: ne PAS cacher .lo-ring et .lo-lbl injectés par JS */
/* L'input radio DOIT rester cliquable même s'il est invisible */
[data-testid="stSidebar"] .stRadio > div label > div {
    position:absolute !important;
    opacity:0 !important;
    width:100% !important; height:100% !important;
    top:0 !important; left:0 !important;
    margin:0 !important; padding:0 !important;
    z-index:2 !important;
    cursor:pointer !important;
}
[data-testid="stSidebar"] .stRadio > div label > div > * {
    width:100% !important; height:100% !important;
    opacity:0 !important; cursor:pointer !important;
}
[data-testid="stSidebar"] .stRadio > div label input[type="radio"] {
    position:absolute !important;
    width:100% !important; height:100% !important;
    opacity:0 !important; cursor:pointer !important;
    margin:0 !important; z-index:3 !important;
}
[data-testid="stSidebar"] .stRadio > div label > span:not(.lo-ring):not(.lo-lbl),
[data-testid="stSidebar"] .stRadio > div label > p {
    display:none !important;
    width:0 !important; height:0 !important;
}

/* Icône injectée par JS : cercle + SVG background */
[data-testid="stSidebar"] .stRadio > div label .lo-ring {
    display:inline-flex !important;
    width:32px !important; height:32px !important; min-width:32px !important;
    border-radius:50% !important; border:1.5px solid #E5E7EB !important;
    background-color:#F9FAFB !important;
    background-repeat:no-repeat !important; background-position:center !important;
    background-size:16px 16px !important;
    flex-shrink:0 !important;
    margin:0 0 0 14px !important;
}
[data-testid="stSidebar"] .stRadio > div label:has(input:checked) .lo-ring {
    background-color:#EBEBEB !important; border-color:#D1D5DB !important;
}
[data-testid="stSidebar"] .stRadio > div label:hover .lo-ring {
    background-color:#F0F0F0 !important; border-color:#D1D5DB !important;
}


[data-testid="stSidebar"] .stRadio > div label:nth-child(1) .lo-ring {
    background-image: url("data:image/svg+xml,%3Csvg%20width%3D%2216%22%20height%3D%2216%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22%239CA3AF%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%3E%3Crect%20x%3D%223%22%20y%3D%223%22%20width%3D%227%22%20height%3D%227%22/%3E%3Crect%20x%3D%2214%22%20y%3D%223%22%20width%3D%227%22%20height%3D%227%22/%3E%3Crect%20x%3D%223%22%20y%3D%2214%22%20width%3D%227%22%20height%3D%227%22/%3E%3Crect%20x%3D%2214%22%20y%3D%2214%22%20width%3D%227%22%20height%3D%227%22/%3E%3C/svg%3E") !important;
}
[data-testid="stSidebar"] .stRadio > div label:nth-child(1):has(input:checked) .lo-ring {
    background-image: url("data:image/svg+xml,%3Csvg%20width%3D%2216%22%20height%3D%2216%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22%23374151%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%3E%3Crect%20x%3D%223%22%20y%3D%223%22%20width%3D%227%22%20height%3D%227%22/%3E%3Crect%20x%3D%2214%22%20y%3D%223%22%20width%3D%227%22%20height%3D%227%22/%3E%3Crect%20x%3D%223%22%20y%3D%2214%22%20width%3D%227%22%20height%3D%227%22/%3E%3Crect%20x%3D%2214%22%20y%3D%2214%22%20width%3D%227%22%20height%3D%227%22/%3E%3C/svg%3E") !important;
    background-color: #EBEBEB !important; border-color: #D1D5DB !important;
}
[data-testid="stSidebar"] .stRadio > div label:nth-child(2) .lo-ring {
    background-image: url("data:image/svg+xml,%3Csvg%20width%3D%2216%22%20height%3D%2216%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22%239CA3AF%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%3E%3Ccircle%20cx%3D%2212%22%20cy%3D%228%22%20r%3D%224%22/%3E%3Cpath%20d%3D%22M4%2020c0-4%203.6-7%208-7s8%203%208%207%22/%3E%3C/svg%3E") !important;
}
[data-testid="stSidebar"] .stRadio > div label:nth-child(2):has(input:checked) .lo-ring {
    background-image: url("data:image/svg+xml,%3Csvg%20width%3D%2216%22%20height%3D%2216%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22%23374151%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%3E%3Ccircle%20cx%3D%2212%22%20cy%3D%228%22%20r%3D%224%22/%3E%3Cpath%20d%3D%22M4%2020c0-4%203.6-7%208-7s8%203%208%207%22/%3E%3C/svg%3E") !important;
    background-color: #EBEBEB !important; border-color: #D1D5DB !important;
}
[data-testid="stSidebar"] .stRadio > div label:nth-child(3) .lo-ring {
    background-image: url("data:image/svg+xml,%3Csvg%20width%3D%2216%22%20height%3D%2216%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22%239CA3AF%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%3E%3Cpath%20d%3D%22M21%2016V8a2%202%200%200%200-1-1.73l-7-4a2%202%200%200%200-2%200l-7%204A2%202%200%200%200%203%208v8a2%202%200%200%200%201%201.73l7%204a2%202%200%200%200%202%200l7-4A2%202%200%200%200%2021%2016z%22/%3E%3C/svg%3E") !important;
}
[data-testid="stSidebar"] .stRadio > div label:nth-child(3):has(input:checked) .lo-ring {
    background-image: url("data:image/svg+xml,%3Csvg%20width%3D%2216%22%20height%3D%2216%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22%23374151%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%3E%3Cpath%20d%3D%22M21%2016V8a2%202%200%200%200-1-1.73l-7-4a2%202%200%200%200-2%200l-7%204A2%202%200%200%200%203%208v8a2%202%200%200%200%201%201.73l7%204a2%202%200%200%200%202%200l7-4A2%202%200%200%200%2021%2016z%22/%3E%3C/svg%3E") !important;
    background-color: #EBEBEB !important; border-color: #D1D5DB !important;
}
[data-testid="stSidebar"] .stRadio > div label:nth-child(4) .lo-ring {
    background-image: url("data:image/svg+xml,%3Csvg%20width%3D%2216%22%20height%3D%2216%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22%239CA3AF%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%3E%3Crect%20x%3D%221%22%20y%3D%223%22%20width%3D%2215%22%20height%3D%2213%22/%3E%3Cpolygon%20points%3D%2216%208%2020%208%2023%2011%2023%2016%2016%2016%2016%208%22/%3E%3Ccircle%20cx%3D%225.5%22%20cy%3D%2218.5%22%20r%3D%222.5%22/%3E%3Ccircle%20cx%3D%2218.5%22%20cy%3D%2218.5%22%20r%3D%222.5%22/%3E%3C/svg%3E") !important;
}
[data-testid="stSidebar"] .stRadio > div label:nth-child(4):has(input:checked) .lo-ring {
    background-image: url("data:image/svg+xml,%3Csvg%20width%3D%2216%22%20height%3D%2216%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22%23374151%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%3E%3Crect%20x%3D%221%22%20y%3D%223%22%20width%3D%2215%22%20height%3D%2213%22/%3E%3Cpolygon%20points%3D%2216%208%2020%208%2023%2011%2023%2016%2016%2016%2016%208%22/%3E%3Ccircle%20cx%3D%225.5%22%20cy%3D%2218.5%22%20r%3D%222.5%22/%3E%3Ccircle%20cx%3D%2218.5%22%20cy%3D%2218.5%22%20r%3D%222.5%22/%3E%3C/svg%3E") !important;
    background-color: #EBEBEB !important; border-color: #D1D5DB !important;
}
[data-testid="stSidebar"] .stRadio > div label:nth-child(5) .lo-ring {
    background-image: url("data:image/svg+xml,%3Csvg%20width%3D%2216%22%20height%3D%2216%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22%239CA3AF%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%3E%3Ccircle%20cx%3D%229%22%20cy%3D%2221%22%20r%3D%221%22/%3E%3Ccircle%20cx%3D%2220%22%20cy%3D%2221%22%20r%3D%221%22/%3E%3Cpath%20d%3D%22M1%201h4l2.68%2013.39a2%202%200%200%200%202%201.61h9.72a2%202%200%200%200%202-1.61L23%206H6%22/%3E%3C/svg%3E") !important;
}
[data-testid="stSidebar"] .stRadio > div label:nth-child(5):has(input:checked) .lo-ring {
    background-image: url("data:image/svg+xml,%3Csvg%20width%3D%2216%22%20height%3D%2216%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22%23374151%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%3E%3Ccircle%20cx%3D%229%22%20cy%3D%2221%22%20r%3D%221%22/%3E%3Ccircle%20cx%3D%2220%22%20cy%3D%2221%22%20r%3D%221%22/%3E%3Cpath%20d%3D%22M1%201h4l2.68%2013.39a2%202%200%200%200%202%201.61h9.72a2%202%200%200%200%202-1.61L23%206H6%22/%3E%3C/svg%3E") !important;
    background-color: #EBEBEB !important; border-color: #D1D5DB !important;
}
[data-testid="stSidebar"] .stRadio > div label:nth-child(6) .lo-ring {
    background-image: url("data:image/svg+xml,%3Csvg%20width%3D%2216%22%20height%3D%2216%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22%239CA3AF%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%3E%3Cpath%20d%3D%22M14%202H6a2%202%200%200%200-2%202v16a2%202%200%200%200%202%202h12a2%202%200%200%200%202-2V8z%22/%3E%3Cpolyline%20points%3D%2214%202%2014%208%2020%208%22/%3E%3Cline%20x1%3D%2216%22%20y1%3D%2213%22%20x2%3D%228%22%20y2%3D%2213%22/%3E%3Cline%20x1%3D%2216%22%20y1%3D%2217%22%20x2%3D%228%22%20y2%3D%2217%22/%3E%3C/svg%3E") !important;
}
[data-testid="stSidebar"] .stRadio > div label:nth-child(6):has(input:checked) .lo-ring {
    background-image: url("data:image/svg+xml,%3Csvg%20width%3D%2216%22%20height%3D%2216%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22%23374151%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%3E%3Cpath%20d%3D%22M14%202H6a2%202%200%200%200-2%202v16a2%202%200%200%200%202%202h12a2%202%200%200%200%202-2V8z%22/%3E%3Cpolyline%20points%3D%2214%202%2014%208%2020%208%22/%3E%3Cline%20x1%3D%2216%22%20y1%3D%2213%22%20x2%3D%228%22%20y2%3D%2213%22/%3E%3Cline%20x1%3D%2216%22%20y1%3D%2217%22%20x2%3D%228%22%20y2%3D%2217%22/%3E%3C/svg%3E") !important;
    background-color: #EBEBEB !important; border-color: #D1D5DB !important;
}
[data-testid="stSidebar"] .stRadio > div label:nth-child(7) .lo-ring {
    background-image: url("data:image/svg+xml,%3Csvg%20width%3D%2216%22%20height%3D%2216%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22%239CA3AF%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%3E%3Crect%20x%3D%224%22%20y%3D%222%22%20width%3D%2216%22%20height%3D%2220%22%20rx%3D%222%22/%3E%3Cline%20x1%3D%228%22%20y1%3D%226%22%20x2%3D%2216%22%20y2%3D%226%22/%3E%3Cline%20x1%3D%228%22%20y1%3D%2210%22%20x2%3D%228%22%20y2%3D%2210%22/%3E%3Cline%20x1%3D%2212%22%20y1%3D%2210%22%20x2%3D%2212%22%20y2%3D%2210%22/%3E%3Cline%20x1%3D%2216%22%20y1%3D%2210%22%20x2%3D%2216%22%20y2%3D%2210%22/%3E%3Cline%20x1%3D%228%22%20y1%3D%2214%22%20x2%3D%228%22%20y2%3D%2214%22/%3E%3Cline%20x1%3D%2212%22%20y1%3D%2214%22%20x2%3D%2212%22%20y2%3D%2214%22/%3E%3Cline%20x1%3D%2216%22%20y1%3D%2214%22%20x2%3D%2216%22%20y2%3D%2214%22/%3E%3Cline%20x1%3D%228%22%20y1%3D%2218%22%20x2%3D%2212%22%20y2%3D%2218%22/%3E%3C/svg%3E") !important;
}
[data-testid="stSidebar"] .stRadio > div label:nth-child(7):has(input:checked) .lo-ring {
    background-image: url("data:image/svg+xml,%3Csvg%20width%3D%2216%22%20height%3D%2216%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22%23374151%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%3E%3Crect%20x%3D%224%22%20y%3D%222%22%20width%3D%2216%22%20height%3D%2220%22%20rx%3D%222%22/%3E%3Cline%20x1%3D%228%22%20y1%3D%226%22%20x2%3D%2216%22%20y2%3D%226%22/%3E%3Cline%20x1%3D%228%22%20y1%3D%2210%22%20x2%3D%228%22%20y2%3D%2210%22/%3E%3Cline%20x1%3D%2212%22%20y1%3D%2210%22%20x2%3D%2212%22%20y2%3D%2210%22/%3E%3Cline%20x1%3D%2216%22%20y1%3D%2210%22%20x2%3D%2216%22%20y2%3D%2210%22/%3E%3Cline%20x1%3D%228%22%20y1%3D%2214%22%20x2%3D%228%22%20y2%3D%2214%22/%3E%3Cline%20x1%3D%2212%22%20y1%3D%2214%22%20x2%3D%2212%22%20y2%3D%2214%22/%3E%3Cline%20x1%3D%2216%22%20y1%3D%2214%22%20x2%3D%2216%22%20y2%3D%2214%22/%3E%3Cline%20x1%3D%228%22%20y1%3D%2218%22%20x2%3D%2212%22%20y2%3D%2218%22/%3E%3C/svg%3E") !important;
    background-color: #EBEBEB !important; border-color: #D1D5DB !important;
}

/* Texte injecté par JS */
[data-testid="stSidebar"] .stRadio > div label .lo-lbl {
    display:inline-block !important;
    font-size:14px !important; font-weight:500 !important; color:#374151 !important;
    margin:0 !important; font-family:Inter,sans-serif !important;
    white-space:nowrap !important; overflow:hidden !important;
    max-width:0 !important; padding-left:10px !important;
    transition:max-width 400ms cubic-bezier(.25,.46,.45,.94) !important;
}
section[data-testid="stSidebar"].lo-open .stRadio > div label .lo-lbl {
    max-width:160px !important;
}
[data-testid="stSidebar"] .stRadio > div label:has(input:checked) .lo-lbl {
    font-weight:600 !important; color:#111827 !important;
}

/* Heure */
.lo-time {
    font-size:11px; color:#9CA3AF; padding:8px 0 4px 22px;
    white-space:nowrap; overflow:hidden;
    max-width:0; transition:max-width 400ms cubic-bezier(.25,.46,.45,.94);
}
section[data-testid="stSidebar"].lo-open .lo-time { max-width:200px; }

/* Bouton déconnexion */
[data-testid="stSidebar"] .stButton {
    padding:0 8px !important; border-top:1px solid #F3F4F6; padding-top:4px !important;
}
[data-testid="stSidebar"] .stButton button {
    background:transparent !important; border:none !important;
    border-left:3px solid transparent !important; border-radius:9px !important;
    width:100% !important; height:44px !important; padding:0 !important;
    display:flex !important; align-items:center !important;
    overflow:hidden !important; cursor:pointer !important;
    transition:background 120ms,border-color 120ms !important;
    white-space:nowrap !important;
}
[data-testid="stSidebar"] .stButton button:hover {
    background:#F3F4F6 !important; border-left-color:#D1D5DB !important;
}
[data-testid="stSidebar"] .stButton button::before {
    content:"" !important; display:inline-block !important;
    width:32px !important; height:32px !important; min-width:32px !important;
    border-radius:50% !important; border:1.5px solid #E5E7EB !important;
    background-color:#F9FAFB !important;
    background-image:url("data:image/svg+xml,%3Csvg%20width%3D%2215%22%20height%3D%2215%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22%239CA3AF%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%3E%3Cpath%20d%3D%22M9%2021H5a2%202%200%200%201-2-2V5a2%202%200%200%201%202-2h4%22/%3E%3Cpolyline%20points%3D%2216%2017%2021%2012%2016%207%22/%3E%3Cline%20x1%3D%2221%22%20y1%3D%2212%22%20x2%3D%229%22%20y2%3D%2212%22/%3E%3C/svg%3E") !important;
    background-repeat:no-repeat !important; background-position:center !important;
    background-size:15px 15px !important;
    margin:0 0 0 14px !important; flex-shrink:0 !important;
}
[data-testid="stSidebar"] .stButton button:hover::before {
    background-color:#EBEBEB !important; background-image:url("data:image/svg+xml,%3Csvg%20width%3D%2215%22%20height%3D%2215%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22%23374151%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%3E%3Cpath%20d%3D%22M9%2021H5a2%202%200%200%201-2-2V5a2%202%200%200%201%202-2h4%22/%3E%3Cpolyline%20points%3D%2216%2017%2021%2012%2016%207%22/%3E%3Cline%20x1%3D%2221%22%20y1%3D%2212%22%20x2%3D%229%22%20y2%3D%2212%22/%3E%3C/svg%3E") !important;
    border-color:#D1D5DB !important;
}
[data-testid="stSidebar"] .stButton button p {
    font-size:13px !important; color:#6B7280 !important;
    font-family:Inter,sans-serif !important; margin:0 !important;
    white-space:nowrap !important; overflow:hidden !important;
    max-width:0 !important; padding-left:10px !important;
    transition:max-width 400ms cubic-bezier(.25,.46,.45,.94) !important;
}
section[data-testid="stSidebar"].lo-open .stButton button p { max-width:150px !important; }

/* Bouton action compact dans les lignes de tableau */
div[data-testid="stHorizontalBlock"] > div:last-child button[data-testid="stBaseButton-secondary"] {
    padding: 4px 6px !important;
    min-height: 30px !important;
    border: none !important;
    background: transparent !important;
    color: #9CA3AF !important;
    box-shadow: none !important;
}
div[data-testid="stHorizontalBlock"] > div:last-child button[data-testid="stBaseButton-secondary"]:hover {
    color: #EF4444 !important;
    background: #FEF2F2 !important;
    border-radius: 6px !important;
}
</style>
""", unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────────────────────
import base64 as _b64
_logo_b64 = ""
try:
    with open("logo.png", "rb") as _lf:
        _logo_b64 = _b64.b64encode(_lf.read()).decode()
except FileNotFoundError:
    pass

if _logo_b64:
    _logo_html = f'<img src="data:image/png;base64,{_logo_b64}" alt="Logo">'
else:
    _logo_html = '<span style="color:#fff;font-weight:700;font-size:13px">LO</span>'

st.sidebar.markdown(f"""
<div class="lo-head">
  <div class="lo-logo">{_logo_html}</div>
  <div class="lo-meta">
    <div class="lo-appname">Line Office</div>
    <div class="lo-username">{_user_name}</div>
  </div>
</div>
""", unsafe_allow_html=True)

# ── Radio navigation ──────────────────────────────────────────────────────────
with st.sidebar:
    _idx = _page_names.index(_active_pg) if _active_pg in _page_names else 0
    _sel = st.radio("nav", _page_names, index=_idx,
                    key="__nav__", label_visibility="collapsed")
    if _sel != _active_pg:
        st.session_state["page"] = _sel
        st.rerun()

# ── Footer ────────────────────────────────────────────────────────────────────
from datetime import datetime as _dt
st.sidebar.markdown(
    f'<div class="lo-time">{_dt.now().strftime("%d.%m.%Y  %H:%M")}</div>',
    unsafe_allow_html=True
)
with st.sidebar:
    if st.button("Déconnexion", key="__logout__", use_container_width=True):
        st.session_state["auth"] = False
        st.session_state["user"] = ""
        st.session_state["page"] = "Dashboard"
        st.rerun()

# ── JS collapse : mouseenter/mouseleave sur la sidebar native ─────────────────
st.components.v1.html("""<!DOCTYPE html><html><head><meta charset="utf-8"></head>
<body style="margin:0;padding:0;background:transparent;overflow:hidden">
<script>
(function() {
  var PAGES = ["Dashboard","Clients","Fournisseurs","Livraisons","Commandes","Documents","Compta"];
  var doc   = window.parent.document;
  var leaveT = null;

  function removeCollapseButtons() {
    var selectors = [
      '[data-testid="stSidebarCollapsedControl"]',
      '[data-testid="collapsedControl"]',
      '[data-testid="stSidebarCollapseButton"]',
      'button[kind="headerNoPadding"]',
      '[data-testid*="ollapse"]'
    ];
    selectors.forEach(function(sel) {
      doc.querySelectorAll(sel).forEach(function(el) { el.remove(); });
    });
    var sb = doc.querySelector('section[data-testid="stSidebar"]');
    if (sb) {
      sb.querySelectorAll('button').forEach(function(btn) {
        var txt = (btn.textContent || '').toLowerCase();
        if (txt.indexOf('keyboard') >= 0) { btn.remove(); }
      });
    }
  }

  function injectItems() {
    var labels = doc.querySelectorAll('[data-testid="stSidebar"] .stRadio > div label');
    labels.forEach(function(lbl, i) {
      // Si déjà injecté ET que le lo-ring est bien là → skip
      if (lbl.dataset.loInject === '1' && lbl.querySelector('.lo-ring')) return;
      lbl.dataset.loInject = '1';

      // Supprimer les éléments lo- existants (évite le doublon au rerender)
      lbl.querySelectorAll('.lo-ring,.lo-lbl').forEach(function(el){ el.remove(); });

      var page = PAGES[i];
      if (!page) return;

      var ring = doc.createElement('span');
      ring.className = 'lo-ring';
      ring.style.pointerEvents = 'none';  // ne pas bloquer le clic
      lbl.appendChild(ring);

      var lspan = doc.createElement('span');
      lspan.className = 'lo-lbl';
      lspan.style.pointerEvents = 'none';  // ne pas bloquer le clic
      lspan.textContent = page;
      lbl.appendChild(lspan);
    });
  }


  function init() {
    var sb = doc.querySelector('section[data-testid="stSidebar"]');
    if (!sb) { setTimeout(init, 100); return; }

    removeCollapseButtons();
    injectItems();

    // Réinjecter après chaque rerender Streamlit (labels recréés)
    var obs = new MutationObserver(function(mutations) {
      removeCollapseButtons();
      // Vérifier si les labels ont perdu leurs lo-ring (rerender)
      var labels = doc.querySelectorAll('[data-testid="stSidebar"] .stRadio > div label');
      var needsReinject = false;
      labels.forEach(function(lbl) {
        if (!lbl.querySelector('.lo-ring')) needsReinject = true;
      });
      if (needsReinject) injectItems();
    });
    obs.observe(sb, { childList: true, subtree: true, attributes: true });
    // Observer aussi le body au cas où Streamlit recréerait la sidebar
    obs.observe(doc.body, { childList: true, subtree: false });

    // Filet de sécurité : vérifier toutes les 500ms pendant 10s
    var checks = 0;
    var safetyInterval = setInterval(function() {
      removeCollapseButtons();
      checks++;
      if (checks > 20) clearInterval(safetyInterval);
    }, 500);

    // Collapse/expand
    sb.addEventListener('mouseenter', function() {
      clearTimeout(leaveT); sb.classList.add('lo-open');
    });
    sb.addEventListener('mouseleave', function() {
      leaveT = setTimeout(function() { sb.classList.remove('lo-open'); }, 400);
    });

    // Heure
    function tick() {
      var el = doc.querySelector('.lo-time');
      if (!el) return;
      var n = new Date();
      el.textContent = n.toLocaleDateString('fr-CH') + '  ' +
        n.toLocaleTimeString('fr-CH', {hour:'2-digit', minute:'2-digit'});
    }
    tick(); setInterval(tick, 30000);
  }

  setTimeout(init, 200);
})();
</script>
</body></html>""", height=0, scrolling=False)


page = st.session_state.get("page", "Dashboard")

# Redirection depuis la recherche dashboard
if st.session_state.get("_nav"):
    page = st.session_state.pop("_nav")

# Taux EUR/CHF du jour (à mettre à jour manuellement)
TAUX_EUR_CHF = 0.916  # 1 EUR = 0.916 CHF (18/02/2026)

# Redirection prioritaire vers Import PDF si demandé depuis le dashboard
if st.session_state.get("show_import_pdf"):
    if page == "Dashboard":
        page = "Import PDF pCon"
    else:
        st.session_state["show_import_pdf"] = False

# =============================================================================
# PAGE : DASHBOARD
# =============================================================================
if page == "Dashboard":
    conn = get_conn()

    # ── Titre ───────────────────────────────────────────────────────────
    st.markdown('<h1 class="lo-page-title">Vue d&#39;ensemble</h1>', unsafe_allow_html=True)

    # ── Recherche ───────────────────────────────────────────────────────
    recherche = st.text_input("", placeholder="Rechercher client, fournisseur, N° commande...",
                               label_visibility="collapsed", key="dash_search")
    if recherche and len(recherche) >= 2:
        rlike = f"%{recherche}%"
        cl_rows  = conn.execute("SELECT id, nom, ville FROM clients WHERE nom LIKE ? LIMIT 5", (rlike,)).fetchall()
        fo_rows  = conn.execute("SELECT id, nom, pays FROM fournisseurs WHERE nom LIKE ? LIMIT 5", (rlike,)).fetchall()
        dos_rows = conn.execute("""SELECT dos.id, dos.nom, c.nom AS client, cf.numero_cc
               FROM dossiers dos JOIN clients c ON c.id=dos.client_id
               LEFT JOIN commandes_fournisseurs cf ON cf.dossier_id=dos.id
               WHERE dos.nom LIKE ? OR c.nom LIKE ? OR CAST(cf.numero_cc AS TEXT) LIKE ?
               GROUP BY dos.id LIMIT 5""", (rlike, rlike, rlike)).fetchall()
        if not cl_rows and not fo_rows and not dos_rows:
            st.info(f"Aucun résultat pour « {recherche} »")
        else:
            rc1, rc2, rc3 = st.columns(3)
            with rc1:
                if cl_rows:
                    st.markdown("**Clients**")
                    for r in cl_rows:
                        r = dict(r)
                        if st.button(r['nom'] + (f" · {r['ville']}" if r.get('ville') else ""),
                                     key=f"srch_cl_{r['id']}", use_container_width=True):
                            st.session_state["client_view_id"] = r["id"]
                            st.session_state["page"] = "Clients"
                            st.rerun()
            with rc2:
                if fo_rows:
                    st.markdown("**Fournisseurs**")
                    for r in fo_rows:
                        r = dict(r)
                        if st.button(r['nom'] + (f" · {r['pays']}" if r.get('pays') else ""),
                                     key=f"srch_fo_{r['id']}", use_container_width=True):
                            st.session_state["four_view_id"] = r["id"]
                            st.session_state["page"] = "Fournisseurs"
                            st.rerun()
            with rc3:
                if dos_rows:
                    st.markdown("**Dossiers**")
                    for r in dos_rows:
                        r = dict(r)
                        lbl = f"CC {r['numero_cc']} — {r['nom']}" if r.get('numero_cc') else r['nom']
                        if st.button(lbl, key=f"srch_dos_{r['id']}", use_container_width=True):
                            st.session_state["dossier_view_id"] = r["id"]
                            st.session_state["page"] = "Clients"
                            st.rerun()

    # ── Données KPI ─────────────────────────────────────────────────────
    nb_clients  = conn.execute("SELECT COUNT(*) FROM clients").fetchone()[0]
    nb_dossiers = conn.execute("SELECT COUNT(*) FROM dossiers WHERE statut != 'archivé'").fetchone()[0]
    nb_cmd      = conn.execute("SELECT COUNT(*) FROM commandes_fournisseurs WHERE statut NOT IN ('livrée','annulée')").fetchone()[0]
    a_encaisser = conn.execute("""
        SELECT COALESCE(SUM(
            ((SELECT COALESCE(SUM(l.qte*l.prix_unit_chf),0) FROM lignes l WHERE l.document_id=d.id)
            *(1-d.remise_pct/100.0)+d.remise_montant)*(1+d.tva_pct/100.0)
            -COALESCE((SELECT SUM(p.montant) FROM paiements p WHERE p.document_id=d.id),0)
        ),0) FROM documents d WHERE d.type='facture' AND d.statut NOT IN ('payé','annulé')
    """).fetchone()[0] or 0
    total_factures_ttc = conn.execute("""
        SELECT COALESCE(SUM(((SELECT COALESCE(SUM(l.qte*l.prix_unit_chf),0) FROM lignes l WHERE l.document_id=d.id)
        *(1-d.remise_pct/100.0)+d.remise_montant)*(1+d.tva_pct/100.0)),0)
        FROM documents d WHERE d.type='facture' AND d.statut!='annulé'
    """).fetchone()[0] or 0
    total_commandes_chf = conn.execute(f"""
        SELECT COALESCE(SUM(CASE cf.devise WHEN 'EUR' THEN cf.montant_eur*{TAUX_EUR_CHF} ELSE cf.montant_chf END),0)
        FROM commandes_fournisseurs cf WHERE cf.statut!='annulée'
    """).fetchone()[0] or 0
    marge_brute = total_factures_ttc - total_commandes_chf
    marge_pct   = (marge_brute / total_factures_ttc * 100) if total_factures_ttc > 0 else 0

    # ── LIGNE 1 : 3 KPI opérationnels + zone import ──────────────────────
    r1c1, r1c2, r1c3, r1c4 = st.columns(4)
    with r1c1:
        st.markdown(f'''<div class="lo-kpi">
          <p class="lo-kpi-lbl">Clients actifs</p>
          <p class="lo-kpi-val">{nb_clients}</p>
        </div>''', unsafe_allow_html=True)
    with r1c2:
        st.markdown(f'''<div class="lo-kpi">
          <p class="lo-kpi-lbl">Dossiers en cours</p>
          <p class="lo-kpi-val">{nb_dossiers}</p>
        </div>''', unsafe_allow_html=True)
    with r1c3:
        st.markdown(f'''<div class="lo-kpi">
          <p class="lo-kpi-lbl">Commandes actives</p>
          <p class="lo-kpi-val">{nb_cmd}</p>
        </div>''', unsafe_allow_html=True)
    with r1c4:
        # La zone upload doit visuellement ressembler à une lo-kpi card
        # On ne peut pas wrapper st.file_uploader dans un div HTML pur
        # mais on peut styler son container via CSS
        pdf_dashboard = st.file_uploader("Offre pCon (PDF)", type=["pdf"],
                                          key="pdf_dashboard_upload",
                                          label_visibility="visible")
        if pdf_dashboard is not None:
            st.session_state["pdf_from_dashboard_bytes"] = pdf_dashboard.read()
            st.session_state["pdf_from_dashboard_name"] = pdf_dashboard.name
            st.session_state["show_import_pdf"] = True
            st.rerun()

    st.markdown('<div style="height:10px"></div>', unsafe_allow_html=True)

    # ── LIGNE 2 : 4 KPI financiers ───────────────────────────────────────
    r2c1, r2c2, r2c3, r2c4 = st.columns(4)
    with r2c1:
        st.markdown(f'''<div class="lo-kpi">
          <p class="lo-kpi-lbl">À encaisser (CHF)</p>
          <p class="lo-kpi-val">{a_encaisser:,.0f}</p>
        </div>''', unsafe_allow_html=True)
    with r2c2:
        st.markdown(f'''<div class="lo-kpi">
          <p class="lo-kpi-lbl">Factures TTC</p>
          <p class="lo-kpi-val">CHF {total_factures_ttc:,.0f}</p>
        </div>''', unsafe_allow_html=True)
    with r2c3:
        col = "#10B981" if marge_brute >= 0 else "#EF4444"
        st.markdown(f'''<div class="lo-kpi">
          <p class="lo-kpi-lbl">Marge brute</p>
          <p class="lo-kpi-val">CHF {marge_brute:,.0f}</p>
          <p style="font-size:12px;color:{col};margin:2px 0 0 0;font-family:Inter,sans-serif">{marge_pct:.1f}%</p>
        </div>''', unsafe_allow_html=True)
    with r2c4:
        st.markdown(f'''<div class="lo-kpi">
          <p class="lo-kpi-lbl">Taux EUR / CHF</p>
          <p class="lo-kpi-val">1€ = {TAUX_EUR_CHF}</p>
        </div>''', unsafe_allow_html=True)

    st.markdown('<div style="height:16px"></div>', unsafe_allow_html=True)

    # ── LIGNE 3 : Tableaux opérationnels ─────────────────────────────────
    col_left, col_right = st.columns(2)

    with col_left:
        st.markdown('<p class="lo-card-title" style="background:#fff;border:1px solid #E5E7EB;border-radius:12px 12px 0 0;padding:14px 18px 10px 18px;margin:0">Prochaines livraisons</p>', unsafe_allow_html=True)
        cmd_df = pd.read_sql_query(f"""
            SELECT cf.numero_cc||'.'||cf.position AS N°,
                   c.nom AS client, f.nom AS fournisseur,
                   cf.date_livraison_prev AS livraison,
                   CASE cf.adresse_livraison WHEN 'magasin' THEN 'Genève' ELSE 'Vernier' END AS lieu,
                   CASE cf.devise WHEN 'EUR' THEN 'EUR '||ROUND(cf.montant_eur,0)
                                  ELSE 'CHF '||ROUND(cf.montant_chf,0) END AS montant
            FROM commandes_fournisseurs cf
            JOIN fournisseurs f ON f.id=cf.fournisseur_id
            JOIN dossiers dos ON dos.id=cf.dossier_id
            JOIN clients c ON c.id=dos.client_id
            WHERE cf.statut NOT IN ('livrée','annulée')
            ORDER BY cf.date_livraison_prev ASC NULLS LAST LIMIT 12
        """, conn)
        if cmd_df.empty:
            st.markdown('<p style="color:#9CA3AF;font-size:13px;padding:12px 18px;background:white;border:1px solid #E5E7EB;border-top:none;border-radius:0 0 12px 12px;margin:0">Aucune livraison en cours</p>', unsafe_allow_html=True)
        else:
            st.dataframe(cmd_df, use_container_width=True, hide_index=True, height=280)

    with col_right:
        st.markdown('<p class="lo-card-title" style="background:#fff;border:1px solid #E5E7EB;border-radius:12px 12px 0 0;padding:14px 18px 10px 18px;margin:0">Factures à encaisser</p>', unsafe_allow_html=True)
        fac_df = pd.read_sql_query("""
            SELECT d.numero AS N°, c.nom AS client, d.date_doc AS date,
                ROUND(((SELECT COALESCE(SUM(l.qte*l.prix_unit_chf),0) FROM lignes l WHERE l.document_id=d.id)
                *(1-d.remise_pct/100.0)+d.remise_montant)*(1+d.tva_pct/100.0)
                -COALESCE((SELECT SUM(p.montant) FROM paiements p WHERE p.document_id=d.id),0),0) AS solde_CHF
            FROM documents d JOIN dossiers dos ON dos.id=d.dossier_id JOIN clients c ON c.id=dos.client_id
            WHERE d.type='facture' AND d.statut NOT IN ('payé','annulé')
            ORDER BY d.date_doc ASC LIMIT 12
        """, conn)
        if fac_df.empty:
            st.markdown('<p style="color:#9CA3AF;font-size:13px;padding:12px 18px;background:white;border:1px solid #E5E7EB;border-top:none;border-radius:0 0 12px 12px;margin:0">Aucune facture en attente</p>', unsafe_allow_html=True)
        else:
            st.dataframe(fac_df, use_container_width=True, hide_index=True, height=280)

    st.markdown('<div style="height:12px"></div>', unsafe_allow_html=True)

    # ── LIGNE 4 : Top 5 ──────────────────────────────────────────────────
    col_tc, col_tf = st.columns(2)

    with col_tc:
        st.markdown('<p class="lo-card-title" style="background:#fff;border:1px solid #E5E7EB;border-radius:12px 12px 0 0;padding:14px 18px 10px 18px;margin:0">Top 5 Clients — CA année</p>', unsafe_allow_html=True)
        top_clients = pd.read_sql_query("""
            SELECT c.nom AS client,
                ROUND(SUM((SELECT COALESCE(SUM(l.qte*l.prix_unit_chf),0) FROM lignes l WHERE l.document_id=d.id)
                *(1-d.remise_pct/100.0)+d.remise_montant),0) AS ca_chf
            FROM documents d JOIN dossiers dos ON dos.id=d.dossier_id JOIN clients c ON c.id=dos.client_id
            WHERE d.type IN ('confirmation','facture') AND strftime('%Y',d.date_doc)=strftime('%Y','now')
            GROUP BY c.id ORDER BY ca_chf DESC LIMIT 5
        """, conn)
        if not top_clients.empty:
            st.dataframe(top_clients, use_container_width=True, hide_index=True)
        else:
            st.markdown('<p style="color:#9CA3AF;font-size:13px;padding:12px 18px;background:white;border:1px solid #E5E7EB;border-top:none;border-radius:0 0 12px 12px;margin:0">Pas encore de CA cette année</p>', unsafe_allow_html=True)

    with col_tf:
        st.markdown('<p class="lo-card-title" style="background:#fff;border:1px solid #E5E7EB;border-radius:12px 12px 0 0;padding:14px 18px 10px 18px;margin:0">Top 5 Fournisseurs — volume CHF</p>', unsafe_allow_html=True)
        top_fours = conn.execute(f"""
            SELECT f.nom AS fournisseur, COUNT(*) AS commandes,
                   ROUND(SUM(CASE cf.devise WHEN 'EUR' THEN cf.montant_eur*{TAUX_EUR_CHF} ELSE cf.montant_chf END),0) AS volume_chf
            FROM commandes_fournisseurs cf JOIN fournisseurs f ON f.id=cf.fournisseur_id
            WHERE strftime('%Y',cf.date_commande)=strftime('%Y','now') OR cf.date_commande IS NULL
            GROUP BY f.id ORDER BY volume_chf DESC LIMIT 5
        """).fetchall()
        if top_fours:
            st.dataframe(pd.DataFrame([dict(r) for r in top_fours]), use_container_width=True, hide_index=True)
        else:
            st.markdown('<p style="color:#9CA3AF;font-size:13px;padding:12px 18px;background:white;border:1px solid #E5E7EB;border-top:none;border-radius:0 0 12px 12px;margin:0">Pas encore de commandes</p>', unsafe_allow_html=True)

    conn.close()

elif page == "Clients":
    st.markdown('<h1 class="lo-page-title">Clients</h1>', unsafe_allow_html=True)

    conn = get_conn()


    # ── ÉTAT DE NAVIGATION ──────────────────────────────────────────
    for _k in ("client_view_id", "dossier_view_id", "doc_view_id"):
        if _k not in st.session_state:
            st.session_state[_k] = None

    cview = st.session_state["client_view_id"]
    dview = st.session_state["dossier_view_id"]
    docview = st.session_state["doc_view_id"]

    _STATUT_COLORS = {"en_cours":"#3B82F6","commande":"#F59E0B","livré":"#10B981","facturé":"#8B5CF6","archivé":"#6B7280"}
    _TYPE_LABELS = {"offre":"Offre","confirmation":"Confirmation de commande","bl":"Bulletin de livraison","facture":"Facture"}

    # ════════════════════════════════════════════════════════════════
    # VUE 4 : PRÉVISUALISATION DOCUMENT
    # ════════════════════════════════════════════════════════════════
    if cview and dview and docview:
        doc_row = conn.execute("SELECT * FROM documents WHERE id=?", (docview,)).fetchone()
        dos_row = conn.execute("SELECT nom FROM dossiers WHERE id=?", (dview,)).fetchone()
        cl_row  = conn.execute("SELECT * FROM clients WHERE id=?", (cview,)).fetchone()
        if not doc_row or not cl_row:
            st.session_state["doc_view_id"] = None
            st.rerun()
        doc_data = dict(doc_row)
        client = dict(cl_row)
        lbl = _TYPE_LABELS.get(doc_data["type"], doc_data["type"])
        num = f" n°{doc_data['numero']}" if doc_data["numero"] else ""

        if st.button("← Retour au dossier"):
            st.session_state["doc_view_id"] = None
            st.rerun()
        st.markdown(
            f'<span style="color:#6B7280;font-size:0.85rem">'
            f'Clients › {client["nom"]} › {dict(dos_row)["nom"]} › '
            f'<b style="color:#111827">{lbl}{num}</b></span>',
            unsafe_allow_html=True)

        st.markdown(f"### {lbl}{num}")
        st.markdown(f'<span style="color:#6B7280">Date : {doc_data["date_doc"] or "—"} · Statut : {doc_data["statut"]}</span>', unsafe_allow_html=True)

        lignes_pdf = [dict(r) for r in conn.execute("""
            SELECT l.*, f.nom AS fournisseur_nom FROM lignes l
            LEFT JOIN fournisseurs f ON f.id = l.fournisseur_id
            WHERE l.document_id=? ORDER BY l.position
        """, (docview,)).fetchall()]

        try:
            pdf_bytes = generer_pdf(
                type_doc=doc_data["type"], numero=doc_data["numero"],
                date_doc=doc_data["date_doc"] or str(date.today()),
                client={"nom": client["nom"],
                        "contact": client.get("notes","").replace("Contact: ",""),
                        "adresse": client.get("adresse",""), "npa": client.get("npa",""),
                        "ville": client.get("ville",""), "telephone": client.get("telephone",""),
                        "email": client.get("email","")},
                lignes=lignes_pdf,
                remise_pct=doc_data.get("remise_pct",0) or 0,
                remise_montant=doc_data.get("remise_montant",0) or 0,
                tva_pct=doc_data.get("tva_pct",8.1) or 8.1,
                acompte_verse=doc_data.get("acompte_verse",0) or 0,
                logo_path="logo.png",
            )
            tl = {"offre":"OFFRE","confirmation":f"CC_N_{doc_data['numero']}",
                  "bl":f"BL_N_{doc_data['numero']}","facture":f"FACTURE_N_{doc_data['numero']}"}
            fname = f"{tl[doc_data['type']]}_{client['nom'].replace(' ','_')}_{doc_data['date_doc']}.pdf"
            st.download_button("Télécharger le PDF", data=pdf_bytes,
                file_name=fname, mime="application/pdf", key="dl_preview")
        except Exception as e:
            st.error(f"Erreur PDF : {e}")

        st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
        st.markdown("#### Détail des lignes")
        if lignes_pdf:
            lignes_df = pd.DataFrame(lignes_pdf)
            cols_show = [c for c in ["ref","nom","serie","description","fournisseur_nom","qte","prix_unit_chf"] if c in lignes_df.columns]
            rename = {"ref":"Réf","nom":"Article","serie":"Série","description":"Description",
                     "fournisseur_nom":"Fournisseur","qte":"Qté","prix_unit_chf":"Prix unit. CHF"}
            st.dataframe(lignes_df[cols_show].rename(columns=rename), use_container_width=True, hide_index=True)
        else:
            st.info("Aucune ligne dans ce document.")

    # ════════════════════════════════════════════════════════════════
    # VUE 3 : PAGE DOSSIER
    # ════════════════════════════════════════════════════════════════
    elif cview and dview:
        dos_row = conn.execute("SELECT dos.*, c.nom AS client_nom FROM dossiers dos JOIN clients c ON c.id=dos.client_id WHERE dos.id=?", (dview,)).fetchone()
        cl_row = conn.execute("SELECT * FROM clients WHERE id=?", (cview,)).fetchone()
        if not dos_row or not cl_row:
            st.session_state["dossier_view_id"] = None
            st.rerun()
        dos = dict(dos_row)
        client = dict(cl_row)

        if st.button("← Retour au client"):
            st.session_state["dossier_view_id"] = None
            st.session_state["doc_view_id"] = None
            st.rerun()
        st.markdown(
            f'<span style="color:#6B7280;font-size:0.85rem">'
            f'Clients › {client["nom"]} › <b style="color:#111827">{dos["nom"]}</b></span>',
            unsafe_allow_html=True)

        color_s = _STATUT_COLORS.get(dos["statut"], "#9CA3AF")
        st.markdown(f"### {dos['nom']}")
        col_info, col_statut = st.columns([3, 1])
        with col_info:
            st.markdown(
                f'<span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:{color_s};margin-right:6px"></span>'
                f'<span style="color:#6B7280">{dos["statut"]}</span>',
                unsafe_allow_html=True)
        with col_statut:
            statuts_list = ["en_cours","commande","livré","facturé","archivé"]
            idx_s = statuts_list.index(dos["statut"]) if dos["statut"] in statuts_list else 0
            new_st_dos = st.selectbox("Statut", statuts_list, index=idx_s, key=f"stf_{dos['id']}")
            if st.button("Sauver", key=f"svdos_{dos['id']}", use_container_width=True):
                conn.execute("UPDATE dossiers SET statut=? WHERE id=?", (new_st_dos, dos["id"]))
                conn.commit()
                st.rerun()

        st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
        st.markdown("#### Documents")
        docs = conn.execute("""
            SELECT d.id, d.type, d.numero, d.date_doc, d.statut,
                ROUND((SELECT COALESCE(SUM(l.qte*l.prix_unit_chf),0) FROM lignes l WHERE l.document_id=d.id)
                *(1-d.remise_pct/100.0)+d.remise_montant, 2) AS total_ht
            FROM documents d WHERE d.dossier_id=?
            ORDER BY CASE d.type WHEN 'offre' THEN 1 WHEN 'confirmation' THEN 2
                                 WHEN 'bl' THEN 3 WHEN 'facture' THEN 4 END
        """, (dview,)).fetchall()

        if not docs:
            st.info("Aucun document.")
        else:
            for doc in docs:
                doc = dict(doc)
                lbl = _TYPE_LABELS.get(doc["type"], doc["type"])
                num = f" n°{doc['numero']}" if doc["numero"] else ""
                ttl = f"  ·  CHF {doc['total_ht']:,.2f}" if doc["total_ht"] else ""
                col_doc, col_del = st.columns([30, 1])
                with col_doc:
                    if st.button(f"{lbl}{num}     {doc['date_doc'] or ''}  {ttl}", key=f"opendoc_{doc['id']}", use_container_width=True):
                        st.session_state["doc_view_id"] = doc["id"]
                        st.rerun()
                with col_del:
                    if st.button("🗑", key=f"deldoc_{doc['id']}", help="Supprimer"):
                        st.session_state[f"confirm_del_doc_{doc['id']}"] = True
                if st.session_state.get(f"confirm_del_doc_{doc['id']}"):
                    st.warning(f"Supprimer {lbl}{num} ?")
                    c1, c2 = st.columns(2)
                    with c1:
                        if st.button("Confirmer", key=f"delokdoc_{doc['id']}", type="primary"):
                            conn.execute("DELETE FROM documents WHERE id=?", (doc["id"],))
                            conn.commit()
                            st.session_state[f"confirm_del_doc_{doc['id']}"] = False
                            st.rerun()
                    with c2:
                        if st.button("Annuler", key=f"delnodoc_{doc['id']}"):
                            st.session_state[f"confirm_del_doc_{doc['id']}"] = False

        st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
        st.markdown("#### Commandes fournisseurs")
        cmds = conn.execute("""
            SELECT cf.id, cf.numero_cc || '.' || cf.position AS numero,
                   f.nom AS fournisseur, cf.date_commande, cf.statut, cf.devise,
                   ROUND(CASE cf.devise WHEN 'EUR' THEN cf.montant_eur ELSE cf.montant_chf END, 2) AS montant,
                   cf.adresse_livraison
            FROM commandes_fournisseurs cf JOIN fournisseurs f ON f.id=cf.fournisseur_id
            WHERE cf.dossier_id=? ORDER BY cf.position
        """, (dview,)).fetchall()

        if not cmds:
            st.info("Aucune commande fournisseur.")
        else:
            for cmd in cmds:
                cmd = dict(cmd)
                adr_lbl = "Genève" if cmd["adresse_livraison"] == "magasin" else "Vernier"
                st.markdown(
                    f'<div style="padding:8px 12px;background:white;border:1px solid #E5E7EB;border-radius:8px;margin-bottom:4px;font-size:0.86rem">'
                    f'<b>{cmd["numero"]}</b> — {cmd["fournisseur"]} — {cmd["devise"]} {cmd["montant"]:,.2f} · {adr_lbl} · <i>{cmd["statut"]}</i>'
                    f'</div>', unsafe_allow_html=True)
                col_cmd1, col_cmd2, col_cmd3 = st.columns(3)
                with col_cmd1:
                    st_list = ["à_envoyer","envoyée","accusé_reception","en_production","expédiée","livrée","annulée"]
                    st_i = st_list.index(cmd["statut"]) if cmd["statut"] in st_list else 0
                    new_st_cmd = st.selectbox("Statut", st_list, index=st_i, key=f"cst_{cmd['id']}")
                with col_cmd2:
                    date_liv_r = st.date_input("Date livraison réelle", value=None, key=f"dlr_{cmd['id']}")
                with col_cmd3:
                    if st.button("Sauver", key=f"ucmd_{cmd['id']}", use_container_width=True):
                        conn.execute("""UPDATE commandes_fournisseurs
                            SET statut=?, date_livraison_reel=? WHERE id=?""",
                            (new_st_cmd, str(date_liv_r) if date_liv_r else None, cmd["id"]))
                        conn.commit()
                        st.rerun()

    # ════════════════════════════════════════════════════════════════
    # VUE 2 : FICHE CLIENT
    # ════════════════════════════════════════════════════════════════
    elif cview:
        cl_row = conn.execute("SELECT * FROM clients WHERE id=?", (cview,)).fetchone()
        if not cl_row:
            st.session_state["client_view_id"] = None
            st.rerun()
        client = dict(cl_row)

        if st.button("← Tous les clients"):
            st.session_state["client_view_id"] = None
            st.session_state["dossier_view_id"] = None
            st.session_state["doc_view_id"] = None
            st.rerun()
        st.markdown(
            f'<span style="color:#6B7280;font-size:0.85rem">Clients › <b style="color:#111827">{client["nom"]}</b></span>',
            unsafe_allow_html=True)

        col_coord, col_edit = st.columns([3, 1])
        with col_coord:
            st.subheader(client["nom"])
            if client.get("adresse") or client.get("ville"):
                adr = f"{client.get('adresse','')}{',' if client.get('adresse') and client.get('ville') else ''} {client.get('npa','')} {client.get('ville','')}".strip()
                st.markdown(adr)
            if client.get("telephone"):
                st.markdown(client["telephone"])
            if client.get("email"):
                st.markdown(client["email"])
        with col_edit:
            with st.expander("Modifier"):
                with st.form(f"form_edit_client_{cview}"):
                    nom = st.text_input("Nom", value=client["nom"])
                    adresse = st.text_input("Adresse", value=client.get("adresse","") or "")
                    npa = st.text_input("NPA", value=client.get("npa","") or "")
                    ville = st.text_input("Ville", value=client.get("ville","") or "")
                    tel = st.text_input("Téléphone", value=client.get("telephone","") or "")
                    email = st.text_input("Email", value=client.get("email","") or "")
                    notes = st.text_area("Notes", value=client.get("notes","") or "")
                    if st.form_submit_button("Enregistrer"):
                        conn.execute("""UPDATE clients SET nom=?,adresse=?,npa=?,ville=?,telephone=?,email=?,notes=?
                            WHERE id=?""", (nom, adresse, npa, ville, tel, email, notes, cview))
                        conn.commit()
                        st.success("Mis à jour")
                        st.rerun()

        st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
        st.markdown("#### Acomptes à réclamer")
        rows_ac = conn.execute("""
            SELECT dos.nom AS dossier,
                   (SELECT COALESCE(SUM(l.qte*l.prix_unit_chf),0) FROM lignes l
                    JOIN documents dd ON dd.id=l.document_id
                    WHERE dd.dossier_id=dos.id AND dd.type='confirmation') AS total_ht,
                   d.tva_pct,
                   COALESCE(d.acompte_verse, 0) AS deja_paye
            FROM dossiers dos
            JOIN documents d ON d.dossier_id=dos.id AND d.type='confirmation'
            WHERE dos.client_id=?
        """, (cview,)).fetchall()
        rows_acomptes = []
        for row in rows_ac:
            row = dict(row)
            total_ht = row["total_ht"] or 0
            tva = row.get("tva_pct", 8.1) or 8.1
            total_ttc = total_ht * (1 + tva / 100)
            acompte_du = round(total_ttc * 0.5, 2)
            deja_paye = round(row["deja_paye"] or 0, 2)
            restant = max(0, round(acompte_du - deja_paye, 2))
            if restant > 0.01:
                rows_acomptes.append({
                    "Dossier": row["dossier"],
                    "Total TTC CC": f"CHF {total_ttc:,.2f}",
                    "Acompte 50%": f"CHF {acompte_du:,.2f}",
                    "Déjà reçu": f"CHF {deja_paye:,.2f}",
                    "Restant dû": f"CHF {restant:,.2f}",
                })
        if rows_acomptes:
            st.dataframe(pd.DataFrame(rows_acomptes), use_container_width=True, hide_index=True)
        else:
            st.info("Aucun acompte à réclamer.")

        st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
        st.markdown("#### Livraisons à venir")
        livs = conn.execute("""
            SELECT cf.numero_cc || '.' || cf.position AS numero, f.nom AS fournisseur,
                   cf.date_livraison_min, cf.adresse_livraison, cf.statut
            FROM commandes_fournisseurs cf
            JOIN fournisseurs f ON f.id=cf.fournisseur_id
            JOIN dossiers dos ON dos.id=cf.dossier_id
            WHERE dos.client_id=? AND cf.statut NOT IN ('livrée','annulée')
            ORDER BY cf.date_livraison_min ASC NULLS LAST
        """, (cview,)).fetchall()
        if livs:
            st.dataframe(pd.DataFrame([dict(r) for r in livs]), use_container_width=True, hide_index=True)
        else:
            st.info("Aucune livraison en attente.")

        st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
        col_dos_t, col_dos_b = st.columns([3, 1])
        with col_dos_t:
            st.markdown("### Dossiers")
        with col_dos_b:
            with st.expander("+ Nouveau dossier"):
                with st.form("form_new_dos"):
                    nom_d = st.text_input("Nom du dossier *")
                    notes_d = st.text_area("Notes", height=60)
                    if st.form_submit_button("Créer", use_container_width=True):
                        if nom_d:
                            conn.execute("INSERT INTO dossiers (client_id, nom, notes) VALUES (?,?,?)",
                                        (cview, nom_d, notes_d))
                            conn.commit()
                            st.rerun()

        dossiers = conn.execute("""
            SELECT dos.id, dos.nom, dos.statut, dos.created_at, dos.notes,
                COUNT(DISTINCT d.id) AS nb_docs,
                COUNT(DISTINCT cf.id) AS nb_cmds,
                ROUND(COALESCE(SUM(
                    (SELECT SUM(l.qte*l.prix_unit_chf) FROM lignes l WHERE l.document_id=d.id)
                ),0),0) AS total_chf
            FROM dossiers dos
            LEFT JOIN documents d ON d.dossier_id=dos.id
            LEFT JOIN commandes_fournisseurs cf ON cf.dossier_id=dos.id
            WHERE dos.client_id=?
            GROUP BY dos.id ORDER BY dos.created_at DESC
        """, (cview,)).fetchall()

        if not dossiers:
            st.info("Aucun dossier pour ce client.")
        else:
            for dos in dossiers:
                dos = dict(dos)
                color_s = _STATUT_COLORS.get(dos["statut"], "#9CA3AF")
                total_str = f"CHF {dos['total_chf']:,.0f}" if dos["total_chf"] else "—"
                col_dos, col_del = st.columns([30, 1])
                with col_dos:
                    if st.button(
                        f"{dos['nom']}   · {dos['nb_docs']} doc · {dos['nb_cmds']} cmd · {total_str} · {dos['statut']}",
                        key=f"opendos_{dos['id']}", use_container_width=True):
                        st.session_state["dossier_view_id"] = dos["id"]
                        st.session_state["doc_view_id"] = None
                        st.rerun()
                with col_del:
                    if st.button("🗑", key=f"deldos_{dos['id']}", help="Supprimer"):
                        st.session_state[f"confirm_del_dos_{dos['id']}"] = True
                if st.session_state.get(f"confirm_del_dos_{dos['id']}"):
                    st.warning("Supprimer ce dossier et tous ses documents ?")
                    c1, c2 = st.columns(2)
                    with c1:
                        if st.button("Confirmer", key=f"delokdos_{dos['id']}", type="primary"):
                            conn.execute("DELETE FROM dossiers WHERE id=?", (dos["id"],))
                            conn.commit()
                            st.session_state[f"confirm_del_dos_{dos['id']}"] = False
                            st.rerun()
                    with c2:
                        if st.button("Annuler", key=f"delnodos_{dos['id']}"):
                            st.session_state[f"confirm_del_dos_{dos['id']}"] = False
                            st.rerun()

    # ════════════════════════════════════════════════════════════════
    # VUE 1 : LISTE DES CLIENTS
    # ════════════════════════════════════════════════════════════════
    else:
        tab_liste, tab_ajouter, tab_import = st.tabs(["Liste", "Ajouter / Modifier", "📥 Import Excel"])

        with tab_liste:
            col_tri1, col_search = st.columns([1, 2])
            with col_tri1:
                tri = st.selectbox("Trier par", ["Nom A→Z", "Nom Z→A", "Date récent", "CA décroissant"], label_visibility="collapsed")
            with col_search:
                search = st.text_input("Rechercher", placeholder="Nom, ville, email...", label_visibility="collapsed")

            order = {
                "Nom A→Z": "c.nom ASC", "Nom Z→A": "c.nom DESC",
                "Date récent": "c.created_at DESC", "CA décroissant": "ca_total_chf DESC"
            }[tri]

            where = ""
            params = []
            if search:
                where = "WHERE c.nom LIKE ? OR c.ville LIKE ? OR c.email LIKE ?"
                params = [f"%{search}%", f"%{search}%", f"%{search}%"]

            clients_df = pd.read_sql_query(f"""
                SELECT c.id, c.nom, c.ville, c.telephone, c.email,
                    COUNT(DISTINCT dos.id) AS dossiers,
                    ROUND(COALESCE(SUM(
                        (SELECT SUM(l.qte*l.prix_unit_chf) FROM lignes l WHERE l.document_id=doc.id)
                    ),0),0) AS ca_total_chf
                FROM clients c
                LEFT JOIN dossiers dos ON dos.client_id=c.id
                LEFT JOIN documents doc ON doc.dossier_id=dos.id AND doc.type IN ('confirmation','facture')
                {where}
                GROUP BY c.id
                ORDER BY {order}
            """, conn, params=params if params else None)

            if clients_df.empty:
                st.info("Aucun client." if not search else f"Aucun résultat pour '{search}'")
            else:
                st.caption(f"{len(clients_df)} client(s)")
                COLS_CL = "2fr 90px 140px 180px 70px 100px"
                render_table_open()
                render_header(COLS_CL, ["Nom","Ville","Téléphone","Email","Dossiers","CA (CHF)"], has_action=True)
                for i, (_, row) in enumerate(clients_df.iterrows()):
                    ca = f'{row["ca_total_chf"]:,.0f}' if row["ca_total_chf"] else "—"
                    cells = [
                        f'<span style="font-weight:600;color:#111827">{row["nom"]}</span>',
                        f'<span style="color:#6B7280">{row.get("ville") or "—"}</span>',
                        f'<span style="color:#6B7280">{row.get("telephone") or "—"}</span>',
                        f'<span style="color:#6B7280;font-size:0.78rem">{row.get("email") or "—"}</span>',
                        str(row["dossiers"]),
                        f'<span style="font-weight:600">{ca}</span>',
                    ]
                    opened, deleted = render_row(
                        COLS_CL, cells,
                        btn_key=f"cl_{row['id']}",
                        btn_key2=f"cldel_{row['id']}", btn_label2="🗑",
                        last=(i == len(clients_df)-1), clickable=True
                    )
                    if opened:
                        st.session_state["client_view_id"] = int(row["id"])
                        st.session_state["dossier_view_id"] = None
                        st.rerun()
                    if deleted:
                        st.session_state[f"confirm_del_cl_{row['id']}"] = True
                    if st.session_state.get(f"confirm_del_cl_{row['id']}"):
                        st.warning(f"Supprimer **{row['nom']}** et tous ses dossiers ?")
                        c1, c2 = st.columns(2)
                        with c1:
                            if st.button("Confirmer", key=f"delok_cl_{row['id']}", type="primary"):
                                conn.execute("DELETE FROM clients WHERE id=?", (int(row["id"]),))
                                conn.commit()
                                st.session_state[f"confirm_del_cl_{row['id']}"] = False
                                st.rerun()
                        with c2:
                            if st.button("Annuler", key=f"delno_cl_{row['id']}"):
                                st.session_state[f"confirm_del_cl_{row['id']}"] = False
                                st.rerun()
                render_table_close()

        with tab_ajouter:
            clients_list = pd.read_sql_query("SELECT id, nom FROM clients ORDER BY nom", conn)
            choix = st.selectbox("Modifier un client existant",
                ["➕ Nouveau client"] + [f"{r['id']} — {r['nom']}" for _, r in clients_list.iterrows()])
            data = {}
            if choix != "➕ Nouveau client":
                cid2 = int(choix.split(" — ")[0])
                data = dict(conn.execute("SELECT * FROM clients WHERE id=?", (cid2,)).fetchone())
            with st.form("form_client"):
                col1, col2 = st.columns(2)
                with col1:
                    nom = st.text_input("Nom *", value=data.get("nom",""))
                    adresse = st.text_input("Adresse", value=data.get("adresse",""))
                    npa = st.text_input("NPA", value=data.get("npa",""))
                    ville = st.text_input("Ville", value=data.get("ville",""))
                with col2:
                    telephone = st.text_input("Téléphone", value=data.get("telephone",""))
                    email = st.text_input("Email", value=data.get("email",""))
                    tva_num = st.text_input("N° TVA", value=data.get("tva_num",""))
                    conditions = st.text_input("Conditions paiement", value=data.get("conditions","30 jours net"))
                notes = st.text_area("Notes", value=data.get("notes",""))
                submitted = st.form_submit_button("💾 Enregistrer", use_container_width=True)
                if submitted:
                    if not nom:
                        st.error("Le nom est obligatoire")
                    elif choix == "➕ Nouveau client":
                        conn.execute("""INSERT INTO clients (nom,adresse,npa,ville,telephone,email,tva_num,conditions,notes)
                            VALUES (?,?,?,?,?,?,?,?,?)""",
                            (nom,adresse,npa,ville,telephone,email,tva_num,conditions,notes))
                        conn.commit()
                        st.success(f"✅ Client '{nom}' ajouté !")
                        st.rerun()
                    else:
                        conn.execute("""UPDATE clients SET nom=?,adresse=?,npa=?,ville=?,telephone=?,
                            email=?,tva_num=?,conditions=?,notes=? WHERE id=?""",
                            (nom,adresse,npa,ville,telephone,email,tva_num,conditions,notes,data["id"]))
                        conn.commit()
                        st.success(f"✅ Client '{nom}' mis à jour !")
                        st.rerun()

        with tab_import:
            st.markdown("""<div class="section-header">
                <div class="section-header-icon">📥</div>
                <h3 class="section-header-title">Importer des clients depuis Excel/CSV</h3>
            </div>""", unsafe_allow_html=True)
            st.info("**Formats supportés :** .xls, .xlsx, .csv\n\nLes doublons (même nom) sont ignorés automatiquement.")
            fichier = st.file_uploader("Choisir un fichier Excel ou CSV", type=["xls","xlsx","csv"])
            if fichier:
                import tempfile
                with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(fichier.name)[1]) as tmp:
                    tmp.write(fichier.getvalue())
                    tmp_path = tmp.name
                st.success(f"✅ Fichier '{fichier.name}' chargé")
                col_prev, col_imp = st.columns([2,1])
                with col_prev:
                    try:
                        df_preview = pd.read_csv(tmp_path, nrows=5) if fichier.name.endswith('.csv') else pd.read_excel(tmp_path, nrows=5)
                        st.dataframe(df_preview, use_container_width=True)
                    except Exception as e:
                        st.error(f"Erreur : {e}")
                with col_imp:
                    skip_dupes = st.checkbox("Ignorer les doublons", value=True)
                    if st.button("🚀 Lancer l'import", type="primary", use_container_width=True):
                        with st.spinner("Import en cours..."):
                            try:
                                resultat = importer_clients_excel(tmp_path, skip_duplicates=skip_dupes)
                                if resultat["success"]:
                                    st.success(f"✅ {resultat['imported']} importés, {resultat['skipped']} ignorés")
                                    os.unlink(tmp_path)
                                    import time; time.sleep(1); st.rerun()
                                else:
                                    for err in resultat["errors"]: st.error(err)
                            except Exception as e:
                                st.error(f"❌ {e}")

    conn.close()

# =============================================================================
# PAGE : FOURNISSEURS
# =============================================================================
elif page == "Fournisseurs":
    st.markdown('<h1 class="lo-page-title">Fournisseurs</h1>', unsafe_allow_html=True)

    conn = get_conn()

    if "four_view_id" not in st.session_state:
        st.session_state["four_view_id"] = None

    # ════════════════════════════════════════════════════════════════
    # VUE 2 : FICHE FOURNISSEUR
    # ════════════════════════════════════════════════════════════════
    if st.session_state["four_view_id"]:
        # ── BREADCRUMB ───────────────────────────────────────────────
        col_b1, col_b2 = st.columns([1, 5])
        with col_b1:
            if st.button("← Tous les fournisseurs"):
                st.session_state["four_view_id"] = None
                st.rerun()
        four_nom = conn.execute("SELECT nom FROM fournisseurs WHERE id=?", (st.session_state["four_view_id"],)).fetchone()
        with col_b2:
            st.markdown(f"<span style='color:#616161;line-height:2.2rem'>Fournisseurs → **{dict(four_nom)['nom'] if four_nom else ''}**</span>", unsafe_allow_html=True)

        fid = st.session_state["four_view_id"]
        four = dict(conn.execute("SELECT * FROM fournisseurs WHERE id=?", (fid,)).fetchone())

        # ── COORDONNÉES + ÉDITION ────────────────────────────────────
        col_info, col_edit = st.columns([3, 1])
        with col_info:
            st.subheader(f"🏭 {four['nom']}")
            if four.get("adresse") or four.get("ville"):
                st.markdown(f"📍 {four.get('adresse','')} {four.get('npa','')} {four.get('ville','')} {four.get('pays','')}")
            if four.get("telephone"):  st.markdown(f"📞 {four['telephone']}")
            if four.get("email"):      st.markdown(f"✉️ {four['email']}")
            if four.get("contact_nom"):st.markdown(f"👤 Contact : {four['contact_nom']}")
            col_i1, col_i2, col_i3 = st.columns(3)
            with col_i1: st.markdown(f"💱 **Devise :** {four.get('devise','CHF')}")
            with col_i2: st.markdown(f"⏱️ **Délai :** {four.get('delai_semaines','—')} sem.")
            with col_i3: st.markdown(f"🏷️ **Rabais :** {four.get('rabais_pct',0)}%")

        with col_edit:
            with st.expander("✏️ Modifier"):
                with st.form(f"form_four_{fid}"):
                    nom_e   = st.text_input("Nom",       value=four.get("nom",""))
                    adr_e   = st.text_input("Adresse",   value=four.get("adresse",""))
                    npa_e   = st.text_input("NPA",       value=four.get("npa",""))
                    ville_e = st.text_input("Ville",     value=four.get("ville",""))
                    pays_e  = st.text_input("Pays",      value=four.get("pays",""))
                    tel_e   = st.text_input("Téléphone", value=four.get("telephone",""))
                    email_e = st.text_input("Email",     value=four.get("email",""))
                    cont_e  = st.text_input("Contact",   value=four.get("contact_nom",""))
                    dev_e   = st.selectbox("Devise", ["CHF","EUR"], index=0 if four.get("devise","CHF")=="CHF" else 1)
                    del_e   = st.number_input("Délai (sem.)", value=int(four.get("delai_semaines",8)), min_value=1, max_value=52)
                    rab_e   = st.number_input("Rabais %", value=float(four.get("rabais_pct",0)), min_value=0.0, max_value=100.0, step=0.5)
                    cond_e  = st.text_input("Conditions", value=four.get("conditions","30 jours net"))
                    notes_e = st.text_area("Notes", value=four.get("notes",""), height=60)
                    if st.form_submit_button("💾 Enregistrer"):
                        conn.execute("""UPDATE fournisseurs SET nom=?,adresse=?,npa=?,ville=?,pays=?,
                            telephone=?,email=?,contact_nom=?,devise=?,delai_semaines=?,rabais_pct=?,
                            conditions=?,notes=? WHERE id=?""",
                            (nom_e,adr_e,npa_e,ville_e,pays_e,tel_e,email_e,cont_e,
                             dev_e,del_e,rab_e,cond_e,notes_e,fid))
                        conn.commit()
                        st.success("✅ Mis à jour")
                        st.rerun()

        st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

        # ── KPIs FOURNISSEUR ─────────────────────────────────────────
        stats = conn.execute("""
            SELECT COUNT(*) AS nb_cmd,
                   ROUND(COALESCE(SUM(montant_chf),0),0) AS total_chf,
                   ROUND(COALESCE(SUM(montant_eur),0),0) AS total_eur,
                   COUNT(CASE WHEN statut NOT IN ('livrée','annulée') THEN 1 END) AS en_cours
            FROM commandes_fournisseurs WHERE fournisseur_id=?
        """, (fid,)).fetchone()
        stats = dict(stats)

        k1, k2, k3 = st.columns(3)
        with k1:
            st.markdown(f"""<div class="metric-card">
                <div style="font-size:1.6rem;font-weight:700;color:#1976D2">{stats['nb_cmd']}</div>
                <div style="color:#616161;font-size:0.85rem">Commandes total</div>
            </div>""", unsafe_allow_html=True)
        with k2:
            montant_str = f"CHF {stats['total_chf']:,.0f}" if four.get("devise") == "CHF" else f"EUR {stats['total_eur']:,.0f}"
            st.markdown(f"""<div class="metric-card">
                <div style="font-size:1.6rem;font-weight:700;color:#388E3C">{montant_str}</div>
                <div style="color:#616161;font-size:0.85rem">Volume commandé</div>
            </div>""", unsafe_allow_html=True)
        with k3:
            color = "#F57C00" if stats['en_cours'] > 0 else "#616161"
            st.markdown(f"""<div class="metric-card">
                <div style="font-size:1.6rem;font-weight:700;color:{color}">{stats['en_cours']}</div>
                <div style="color:#616161;font-size:0.85rem">Commandes en cours</div>
            </div>""", unsafe_allow_html=True)

        # ── HISTORIQUE DES COMMANDES ─────────────────────────────────
        st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
        st.markdown("### 📦 Historique des commandes")

        cmds = conn.execute("""
            SELECT cf.numero_cc || '.' || cf.position AS numéro,
                   c.nom AS client,
                   dos.nom AS dossier,
                   cf.date_commande,
                   cf.date_livraison_prev AS liv_prévue,
                   cf.date_livraison_reel AS liv_réelle,
                   cf.statut,
                   cf.devise,
                   ROUND(CASE cf.devise WHEN 'EUR' THEN cf.montant_eur ELSE cf.montant_chf END, 2) AS montant,
                   cf.adresse_livraison,
                   cf.notes AS délai
            FROM commandes_fournisseurs cf
            JOIN dossiers dos ON dos.id = cf.dossier_id
            JOIN clients c ON c.id = dos.client_id
            WHERE cf.fournisseur_id = ?
            ORDER BY cf.date_commande DESC NULLS LAST
        """, (fid,)).fetchall()

        if not cmds:
            st.info("Aucune commande passée avec ce fournisseur.")
        else:
            statut_colors = {
                "à_envoyer": "⚪", "envoyée": "🔵", "accusé_reception": "🟡",
                "en_production": "🟠", "expédiée": "🟣", "livrée": "🟢", "annulée": "⚫"
            }
            for cmd in cmds:
                cmd = dict(cmd)
                ic = statut_colors.get(cmd["statut"], "⚪")
                adr = "🏪 Genève" if cmd["adresse_livraison"] == "magasin" else "🏭 Vernier"
                with st.expander(f"{ic} **{cmd['numéro']}** — {cmd['client']} — {cmd['devise']} {cmd['montant']:,.2f} — *{cmd['statut']}*"):
                    col_d1, col_d2, col_d3 = st.columns(3)
                    with col_d1:
                        st.write(f"**Dossier :** {cmd['dossier']}")
                        st.write(f"**Date commande :** {cmd['date_commande'] or '—'}")
                        st.write(f"**Délai demandé :** {cmd['délai'] or '—'}")
                    with col_d2:
                        st.write(f"**Livraison prévue :** {cmd['liv_prévue'] or '—'}")
                        st.write(f"**Livraison réelle :** {cmd['liv_réelle'] or '—'}")
                        st.write(f"**Adresse :** {adr}")
                    with col_d3:
                        st_list = ["à_envoyer","envoyée","accusé_reception","en_production","expédiée","livrée","annulée"]
                        st_i = st_list.index(cmd["statut"]) if cmd["statut"] in st_list else 0
                        new_st = st.selectbox("Statut", st_list, index=st_i, key=f"fst_{cmd['numéro']}")
                        date_lr = st.date_input("Date livraison réelle", value=None, key=f"fdlr_{cmd['numéro']}")
                        if st.button("💾 Màj", key=f"fupd_{cmd['numéro']}", use_container_width=True):
                            conn.execute("""UPDATE commandes_fournisseurs SET statut=?, date_livraison_reel=?
                                WHERE numero_cc=? AND position=?""",
                                (new_st, str(date_lr) if date_lr else None,
                                 int(cmd["numéro"].split(".")[0]), int(cmd["numéro"].split(".")[1])))
                            conn.commit()
                            st.success("✅")
                            st.rerun()

    # ════════════════════════════════════════════════════════════════
    # VUE 1 : LISTE DES FOURNISSEURS
    # ════════════════════════════════════════════════════════════════
    else:
        tab_liste, tab_ajouter = st.tabs(["Liste", "Ajouter / Modifier"])

        with tab_liste:
            col_s, col_t = st.columns([3, 1])
            with col_s:
                search_f = st.text_input("Rechercher", placeholder="Nom, pays, contact...", label_visibility="collapsed")
            with col_t:
                tri_f = st.selectbox("Tri", ["Nom A→Z", "Volume décroissant"], label_visibility="collapsed")

            where_f = "WHERE f.nom LIKE ? OR f.pays LIKE ? OR f.contact_nom LIKE ?" if search_f else ""
            params_f = [f"%{search_f}%"]*3 if search_f else []
            order_f = "f.nom ASC" if tri_f == "Nom A→Z" else "total_cmd DESC NULLS LAST"

            fours_df = pd.read_sql_query(f"""
                SELECT f.id, f.nom, f.pays, f.devise, f.contact_nom AS contact,
                       f.email, f.delai_semaines AS délai_sem, f.rabais_pct AS rabais,
                       COUNT(cf.id) AS nb_cmd,
                       ROUND(COALESCE(SUM(
                           CASE cf.devise
                               WHEN 'EUR' THEN cf.montant_eur * {TAUX_EUR_CHF}
                               ELSE cf.montant_chf
                           END
                       ),0),0) AS total_cmd
                FROM fournisseurs f
                LEFT JOIN commandes_fournisseurs cf ON cf.fournisseur_id=f.id
                {where_f}
                GROUP BY f.id ORDER BY {order_f}
            """, conn, params=params_f if params_f else None)

            if fours_df.empty:
                st.info("Aucun fournisseur." if not search_f else f"Aucun résultat pour '{search_f}'")
            else:
                st.caption(f"{len(fours_df)} fournisseur(s)")
                COLS_FO = "2fr 70px 140px 80px 60px 110px"
                render_table_open()
                render_header(COLS_FO, ["Nom","Pays","Contact","Devise","Cmd","Volume CHF"], has_action=True)
                for i, (_, row) in enumerate(fours_df.iterrows()):
                    ca_f = f'{row["total_cmd"]:,.0f}' if row["total_cmd"] else "—"
                    cells = [
                        f'<span style="font-weight:600;color:#111827">{row["nom"]}</span>',
                        f'<span style="color:#6B7280">{row.get("pays") or "—"}</span>',
                        f'<span style="color:#6B7280">{row.get("contact") or "—"}</span>',
                        str(row.get("devise") or "CHF"),
                        str(row["nb_cmd"]),
                        f'<span style="font-weight:600">{ca_f}</span>',
                    ]
                    opened, deleted = render_row(
                        COLS_FO, cells,
                        btn_key=f"fo_{row['id']}",
                        btn_key2=f"fodl_{row['id']}", btn_label2="🗑",
                        last=(i == len(fours_df)-1), clickable=True
                    )
                    if opened:
                        st.session_state["four_view_id"] = int(row["id"])
                        st.rerun()
                    if deleted:
                        st.session_state[f"confirm_del_fo_{row['id']}"] = True
                    if st.session_state.get(f"confirm_del_fo_{row['id']}"):
                        st.warning(f"Supprimer **{row['nom']}** ?")
                        c1, c2 = st.columns(2)
                        with c1:
                            if st.button("Confirmer", key=f"delok_fo_{row['id']}", type="primary"):
                                conn.execute("DELETE FROM fournisseurs WHERE id=?", (int(row["id"]),))
                                conn.commit()
                                st.session_state[f"confirm_del_fo_{row['id']}"] = False
                                st.rerun()
                        with c2:
                            if st.button("Annuler", key=f"delno_fo_{row['id']}"):
                                st.session_state[f"confirm_del_fo_{row['id']}"] = False
                                st.rerun()
                render_table_close()

        with tab_ajouter:
            fours_list = pd.read_sql_query("SELECT id, nom FROM fournisseurs ORDER BY nom", conn)
            choix = st.selectbox("Modifier un fournisseur existant",
                ["➕ Nouveau fournisseur"] + [f"{r['id']} — {r['nom']}" for _, r in fours_list.iterrows()])
            data = {}
            if choix != "➕ Nouveau fournisseur":
                fid2 = int(choix.split(" — ")[0])
                data = dict(conn.execute("SELECT * FROM fournisseurs WHERE id=?", (fid2,)).fetchone())
            with st.form("form_fournisseur"):
                col1, col2 = st.columns(2)
                with col1:
                    nom    = st.text_input("Nom *",    value=data.get("nom",""))
                    pays   = st.text_input("Pays",     value=data.get("pays","DE"))
                with col2:
                    telephone   = st.text_input("Téléphone",  value=data.get("telephone",""))
                    email       = st.text_input("Email",      value=data.get("email",""))
                    contact_nom = st.text_input("Contact",    value=data.get("contact_nom",""))
                    devise      = st.selectbox("Devise", ["CHF","EUR"], index=0 if data.get("devise","CHF")=="CHF" else 1)
                    delai       = st.number_input("Délai (semaines)", value=int(data.get("delai_semaines",8)), min_value=1, max_value=52)
                    rabais      = st.number_input("Rabais %", value=float(data.get("rabais_pct",0)), min_value=0.0, max_value=100.0, step=0.5)
                conditions = st.text_input("Conditions paiement", value=data.get("conditions","30 jours net"))
                notes      = st.text_area("Notes", value=data.get("notes",""))
                submitted  = st.form_submit_button("💾 Enregistrer", use_container_width=True)
                if submitted:
                    if not nom:
                        st.error("Le nom est obligatoire")
                    elif choix == "➕ Nouveau fournisseur":
                        conn.execute("""INSERT INTO fournisseurs
                            (nom,pays,telephone,email,contact_nom,devise,delai_semaines,rabais_pct,conditions,notes)
                            VALUES (?,?,?,?,?,?,?,?,?,?)""",
                            (nom,pays,telephone,email,contact_nom,devise,delai,rabais,conditions,notes))
                        conn.commit()
                        st.success(f"✅ '{nom}' ajouté !")
                        st.rerun()
                    else:
                        conn.execute("""UPDATE fournisseurs SET nom=?,pays=?,
                            telephone=?,email=?,contact_nom=?,devise=?,delai_semaines=?,rabais_pct=?,
                            conditions=?,notes=? WHERE id=?""",
                            (nom,pays,telephone,email,contact_nom,
                             devise,delai,rabais,conditions,notes,data["id"]))
                        conn.commit()
                        st.success(f"✅ '{nom}' mis à jour !")
                        st.rerun()

    conn.close()

# =============================================================================
# PAGE : LIVRAISONS
# =============================================================================
elif page == "Livraisons":
    st.markdown('<h1 class="lo-page-title">Livraisons</h1>', unsafe_allow_html=True)

    conn = get_conn()

    tab_tableau, tab_calendrier = st.tabs(["📋 Tableau des livraisons", "🗓️ Calendrier de la semaine"])

    # ══════════════════════════════════════════════════════════════
    # ONGLET 1 : TABLEAU STYLE CARNET
    # ══════════════════════════════════════════════════════════════
    with tab_tableau:
        col_f1, col_f2 = st.columns([2, 3])
        with col_f1:
            filtre_statut = st.selectbox("Statut", ["Tous", "à_envoyer", "envoyée", "accusé_reception", "en_production", "expédiée", "livrée", "annulée"], label_visibility="collapsed")
        with col_f2:
            filtre_search = st.text_input("Client / Fournisseur / N°", placeholder="Rechercher...", label_visibility="collapsed")

        where_parts = ["1=1"]
        params_liv = []
        if filtre_statut != "Tous":
            where_parts.append("cf.statut = ?")
            params_liv.append(filtre_statut)
        if filtre_search:
            where_parts.append("(c.nom LIKE ? OR f.nom LIKE ? OR CAST(cf.numero_cc AS TEXT) LIKE ?)")
            params_liv += [f"%{filtre_search}%"]*3

        where_sql = "WHERE " + " AND ".join(where_parts)

        commandes = conn.execute(f"""
            SELECT cf.id,
                   cf.numero_cc AS num,
                   c.nom AS client,
                   f.nom AS fournisseur,
                   dos.nom AS dossier,
                   cf.date_commande,
                   cf.date_livraison_min,
                   cf.date_livraison_max,
                   cf.adresse_livraison AS lieu,
                   cf.statut
            FROM commandes_fournisseurs cf
            JOIN fournisseurs f ON f.id = cf.fournisseur_id
            JOIN dossiers dos ON dos.id = cf.dossier_id
            JOIN clients c ON c.id = dos.client_id
            {where_sql}
            ORDER BY cf.date_livraison_min ASC NULLS LAST, cf.numero_cc ASC
        """, params_liv).fetchall()

        if not commandes:
            st.info("Aucune commande trouvée.")
        else:
            st.caption(f"{len(commandes)} commande(s)")

            def fmt_d(d):
                if not d: return "—"
                try: return date.fromisoformat(str(d)).strftime("%d.%m.%y")
                except: return str(d)

            if "edit_liv" not in st.session_state:
                st.session_state["edit_liv"] = None

            COLS = "60px 1fr 1fr 1.2fr 85px 85px 70px 100px"

            render_table_open()
            render_header(COLS, ["N°","Client","Fournisseur","Dossier","Livr. min","Livr. max","Lieu","Statut"], has_action=True)

            for i, cmd in enumerate(commandes):
                cmd = dict(cmd)
                cid = cmd["id"]
                statut = cmd["statut"] or "à_envoyer"
                b_class = STATUT_CMD_BADGE.get(statut, "badge badge-grey")
                lieu = (cmd["lieu"] or "")
                cells = [
                    f'<span style="font-weight:700;color:#2563EB">{cmd["num"] or "—"}</span>',
                    f'<span style="font-weight:500">{cmd["client"]}</span>',
                    f'<span style="color:#6B7280">{cmd["fournisseur"]}</span>',
                    f'<span style="color:#6B7280;font-size:0.78rem">{cmd.get("dossier") or "—"}</span>',
                    f'<span style="font-weight:500;color:#1D4ED8">{fmt_d(cmd["date_livraison_min"])}</span>',
                    fmt_d(cmd["date_livraison_max"]),
                    f'<span style="font-weight:600">{lieu.upper()}</span>',
                    badge(statut, b_class),
                ]
                clicked, deleted_liv = render_row(COLS, cells, btn_key=f"ledit_{cid}",
                                        btn_key2=f"ldel_{cid}", btn_label2="🗑",
                                        last=(i == len(commandes)-1), clickable=True)
                if clicked:
                    st.session_state["edit_liv"] = cid if st.session_state["edit_liv"] != cid else None
                    st.rerun()
                if deleted_liv:
                    st.session_state[f"confirm_del_liv_{cid}"] = True
                if st.session_state.get(f"confirm_del_liv_{cid}"):
                    st.warning(f"Supprimer la commande **{cmd.get('num', cid)}** ?")
                    c1d, c2d = st.columns(2)
                    with c1d:
                        if st.button("Confirmer", key=f"delok_liv_{cid}", type="primary"):
                            conn.execute("DELETE FROM commandes_fournisseurs WHERE id=?", (cid,))
                            conn.commit()
                            st.session_state[f"confirm_del_liv_{cid}"] = False
                            st.rerun()
                    with c2d:
                        if st.button("Annuler", key=f"delno_liv_{cid}"):
                            st.session_state[f"confirm_del_liv_{cid}"] = False
                            st.rerun()

                if st.session_state.get("edit_liv") == cid:
                    st.markdown('<div class="edit-panel">', unsafe_allow_html=True)
                    col_e1, col_e2, col_e3, col_e4, col_e5 = st.columns(5)
                    with col_e1:
                        try: v_min = date.fromisoformat(cmd["date_livraison_min"]) if cmd["date_livraison_min"] else None
                        except: v_min = None
                        new_min = st.date_input("Livr. min", value=v_min, key=f"lmin_{cid}")
                    with col_e2:
                        try: v_max = date.fromisoformat(cmd["date_livraison_max"]) if cmd["date_livraison_max"] else None
                        except: v_max = None
                        new_max = st.date_input("Livr. max", value=v_max, key=f"lmax_{cid}")
                    with col_e3:
                        lieu_opts = ["MAG","PART","ARC","DIR","STOCK","autre"]
                        lieu_i = next((i2 for i2,o in enumerate(lieu_opts) if o.lower()==lieu.lower()), 0)
                        new_lieu = st.selectbox("Lieu", lieu_opts, index=lieu_i, key=f"llieu_{cid}")
                    with col_e4:
                        st_list = ["à_envoyer","envoyée","accusé_reception","en_production","expédiée","livrée","annulée"]
                        st_i = st_list.index(statut) if statut in st_list else 0
                        new_st = st.selectbox("Statut", st_list, index=st_i, key=f"lst_{cid}")
                    with col_e5:
                        st.markdown("<div style='height:27px'></div>", unsafe_allow_html=True)
                        if st.button("Sauver", key=f"lsv_{cid}", use_container_width=True, type="primary"):
                            conn.execute("""UPDATE commandes_fournisseurs
                                SET date_livraison_min=?, date_livraison_max=?, adresse_livraison=?, statut=?
                                WHERE id=?""",
                                (str(new_min) if new_min else None,
                                 str(new_max) if new_max else None,
                                 new_lieu, new_st, cid))
                            conn.commit()
                            st.session_state["edit_liv"] = None
                            st.rerun()
                    st.markdown('</div>', unsafe_allow_html=True)

            render_table_close()

    # ══════════════════════════════════════════════════════════════
    # ONGLET 2 : CALENDRIER DE LA SEMAINE
    # ══════════════════════════════════════════════════════════════
    with tab_calendrier:
        from datetime import timedelta
        from collections import defaultdict

        semaine_ref = st.date_input("Semaine du", value=date.today())
        lundi = semaine_ref - timedelta(days=semaine_ref.weekday())
        dimanche = lundi + timedelta(days=6)
        st.markdown(f"**Semaine du {lundi.strftime('%d/%m/%Y')} au {dimanche.strftime('%d/%m/%Y')}**")

        livs_semaine = conn.execute("""
            SELECT cf.date_livraison_min AS date_liv,
                   c.nom AS client,
                   c.telephone AS tel,
                   c.adresse AS adresse_client,
                   c.npa, c.ville,
                   cf.adresse_livraison,
                   dos.nom AS dossier,
                   f.nom AS fournisseur,
                   cf.numero_cc||'.'||cf.position AS num_cmd,
                   cf.statut
            FROM commandes_fournisseurs cf
            JOIN fournisseurs f ON f.id = cf.fournisseur_id
            JOIN dossiers dos ON dos.id = cf.dossier_id
            JOIN clients c ON c.id = dos.client_id
            WHERE cf.date_livraison_min BETWEEN ? AND ?
              AND cf.statut NOT IN ('annulée')
            ORDER BY cf.date_livraison_min ASC, c.nom ASC
        """, (str(lundi), str(dimanche))).fetchall()

        if not livs_semaine:
            st.info("Aucune livraison prévue cette semaine.")
        else:
            jours_fr = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
            par_jour = defaultdict(list)
            for liv in livs_semaine:
                liv = dict(liv)
                par_jour[liv["date_liv"]].append(liv)

            for i in range(7):
                jour = lundi + timedelta(days=i)
                jour_str = str(jour)
                jour_label = f"{jours_fr[i]} {jour.strftime('%d/%m')}"

                if jour_str in par_jour:
                    livs = par_jour[jour_str]
                    nb_clients_jour = len(set(l["client"] for l in livs))
                    st.markdown(f"### 📅 {jour_label} — {len(livs)} livraison(s) · {nb_clients_jour} client(s)")

                    par_client = defaultdict(list)
                    for liv in livs:
                        par_client[liv["client"]].append(liv)

                    for client_nom, cmds_client in par_client.items():
                        c = cmds_client[0]
                        adr_client = " ".join(filter(None, [c.get("adresse_client",""), c.get("npa",""), c.get("ville","")]))
                        parts = []
                        parts.append('<div class="metric-card" style="margin-bottom:0.8rem;padding:1rem">')
                        parts.append('<div style="font-weight:600;font-size:1.05rem">👤 ' + client_nom + '</div>')
                        if adr_client:
                            parts.append('<div style="color:#616161;font-size:0.85rem">📍 ' + adr_client + '</div>')
                        if c.get("tel"):
                            parts.append('<div style="color:#616161;font-size:0.85rem">📞 ' + str(c["tel"]) + '</div>')
                        for liv in cmds_client:
                            if liv["adresse_livraison"] == "magasin":
                                lieu = "🏪 LINE OFFICE — 16 av. Pictet de Rochemont, 1207 Genève"
                            else:
                                lieu = "🏭 PARTNER TRANSPORT — 8 ch. de l'émeraude Quai 24, 1214 Vernier"
                            parts.append('<div style="display:flex;justify-content:space-between;align-items:center;padding:0.4rem 0;border-top:1px solid #eee;margin-top:0.4rem">')
                            parts.append('<div style="color:#1976D2;font-size:0.85rem">' + lieu + '</div>')
                            parts.append('<div style="color:#616161;font-size:0.85rem;white-space:nowrap;margin-left:1rem"><strong>' + str(liv["num_cmd"]) + '</strong> · ' + str(liv["fournisseur"]) + ' · <em>' + str(liv["statut"]) + '</em></div>')
                            parts.append('</div>')
                        parts.append('</div>')
                        st.markdown("".join(parts), unsafe_allow_html=True)
                    st.markdown("")
                else:
                    if i < 5:
                        st.markdown(f"<span style='color:#bbb'>*{jour_label} — aucune livraison*</span>", unsafe_allow_html=True)

    conn.close()

# =============================================================================
# PAGE : IMPORT PDF pCon (accessible via bouton Dashboard)
# =============================================================================
elif page == "Import PDF pCon" or st.session_state.get("show_import_pdf"):
    if st.button("← Retour au Dashboard"):
        st.session_state["show_import_pdf"] = False
        st.session_state.pop("pdf_from_dashboard_bytes", None)
        st.session_state.pop("pdf_from_dashboard_name", None)
        st.rerun()
    st.markdown('<h1 class="lo-page-title">Import PDF pCon</h1>', unsafe_allow_html=True)
    st.markdown("Importez une offre PDF pCon pour créer automatiquement le client, le dossier et tous les documents.")

    conn = get_conn()

    # ── ÉTAPE 1 : Upload PDF ─────────────────────────────────────────
    st.markdown("""
    <div class="section-header">
        <div class="section-header-icon">1️⃣</div>
        <h3 class="section-header-title">Charger l'offre PDF</h3>
    </div>
    """, unsafe_allow_html=True)

    # Récupérer les bytes depuis le dashboard ou via uploader direct
    pdf_bytes = None
    pdf_name = None

    if st.session_state.get("pdf_from_dashboard_bytes"):
        pdf_bytes = st.session_state["pdf_from_dashboard_bytes"]
        pdf_name  = st.session_state.get("pdf_from_dashboard_name", "fichier.pdf")
        st.success(f"✅ Fichier reçu depuis le Dashboard : **{pdf_name}**")
    else:
        pdf_uploaded = st.file_uploader(
            "Glissez votre offre PDF pCon Basket ici ou cliquez pour sélectionner",
            type=["pdf"],
            key="pdf_import_page"
        )
        if pdf_uploaded:
            pdf_bytes = pdf_uploaded.read()
            pdf_name  = pdf_uploaded.name

    if pdf_bytes:
        with st.spinner("Analyse du PDF en cours..."):
            try:
                data = extraire_donnees_pdf_pcon(pdf_bytes)
            except Exception as e:
                st.error(f"❌ Erreur lors de la lecture du PDF : {e}")
                st.stop()

        articles = data["articles"]
        client_pdf = data["client"]
        
        if not articles:
            st.error("❌ Aucun article trouvé dans ce PDF. Vérifiez qu'il s'agit bien d'une offre pCon Basket.")
            st.stop()

        st.success(f"✅ PDF analysé : {len(articles)} articles trouvés, {len(set(a['fournisseur_nom'] for a in articles if a['fournisseur_nom']))} fournisseur(s) détecté(s)")

        # ── ÉTAPE 2 : Données client ──────────────────────────────────
        st.markdown("""
        <div class="section-header">
            <div class="section-header-icon">2️⃣</div>
            <h3 class="section-header-title">Client & Dossier</h3>
        </div>
        """, unsafe_allow_html=True)

        col_cl, col_dos = st.columns(2)
        with col_cl:
            st.markdown("**Données client extraites du PDF**")
            nom_client = st.text_input("Nom du client *", value=client_pdf.get("nom", ""))
            contact_client = st.text_input("Contact", value=client_pdf.get("contact", ""))
            email_client = st.text_input("Email", value=client_pdf.get("email", ""))
            tel_client = st.text_input("Téléphone", value=client_pdf.get("telephone", ""))

        with col_dos:
            st.markdown("**Dossier**")
            nom_dossier = st.text_input("Nom du dossier *", 
                placeholder="ex: Table de conférence et chaises",
                value=(pdf_name or "").replace(".pdf", "").replace("_", " ").replace("OFFRE ", ""))
            numero_dossier = st.text_input("Référence / N° de dossier", 
                placeholder="ex: 2026-001 ou laissez vide",
                help="Numéro de référence interne que vous donnez à ce dossier")
            date_document = st.date_input("Date du document", 
                value=date.fromisoformat(data["date_doc"]) if data["date_doc"] else date.today())
            
            # Vérifier si client existe déjà
            clients_existants = pd.read_sql_query(
                "SELECT id, nom FROM clients WHERE nom LIKE ? ORDER BY nom", 
                conn, params=(f"%{nom_client[:10]}%",)
            ) if nom_client else pd.DataFrame()
            
            if not clients_existants.empty:
                st.info(f"⚠️ Client similaire trouvé en base : **{clients_existants.iloc[0]['nom']}**")
                utiliser_existant = st.checkbox("Utiliser ce client existant", value=True)
                if utiliser_existant:
                    client_id_existant = int(clients_existants.iloc[0]["id"])
                else:
                    client_id_existant = None
            else:
                client_id_existant = None
                st.info("🆕 Nouveau client — sera créé automatiquement")

        # ── ÉTAPE 3 : Récapitulatif articles ─────────────────────────
        st.markdown("""
        <div class="section-header">
            <div class="section-header-icon">3️⃣</div>
            <h3 class="section-header-title">Articles détectés</h3>
        </div>
        """, unsafe_allow_html=True)

        df_art = pd.DataFrame(articles)
        df_art["Type"] = df_art["optionnelle"].apply(lambda x: "⚪ Optionnel/Alt." if x else "✅ Principal")
        st.dataframe(
            df_art[["position", "fournisseur_nom", "ref", "nom", "qte", "prix_unit_chf", "total_chf", "Type"]].rename(columns={
                "position": "Pos.", "fournisseur_nom": "Fournisseur", "ref": "Réf.",
                "nom": "Désignation", "qte": "Qté", "prix_unit_chf": "PU CHF", "total_chf": "Total CHF"
            }),
            use_container_width=True, hide_index=True
        )
        
        col_tot1, col_tot2, col_tot3 = st.columns(3)
        with col_tot1:
            st.metric("Total HT", f"CHF {data['total_ht']:,.2f}")
        with col_tot2:
            st.metric(f"TVA {data['tva_pct']}%", f"CHF {data['total_ht'] * data['tva_pct'] / 100:,.2f}")
        with col_tot3:
            st.metric("Total TTC", f"CHF {data['total_ttc']:,.2f}")

        # ── ÉTAPE 4 : Commandes fournisseurs ─────────────────────────
        st.markdown("""
        <div class="section-header">
            <div class="section-header-icon">4️⃣</div>
            <h3 class="section-header-title">Commandes fournisseurs</h3>
        </div>
        """, unsafe_allow_html=True)

        # Détecter les fournisseurs dans le PDF et les matcher avec la base
        fournisseurs_pdf = {}
        for art in articles:
            fn = art["fournisseur_nom"].strip()
            if fn and fn not in fournisseurs_pdf:
                fournisseurs_pdf[fn] = []
            if fn:
                fournisseurs_pdf[fn].append(art)

        fours_db = {
            r["nom"].lower(): dict(r) 
            for r in conn.execute("SELECT id, nom, devise, rabais_pct, delai_semaines FROM fournisseurs").fetchall()
        }

        commandes_config = {}
        for four_nom, arts in fournisseurs_pdf.items():
            # Matching : chercher le fournisseur dans la base
            four_match = None
            for db_nom, db_data in fours_db.items():
                if four_nom.lower() in db_nom or db_nom in four_nom.lower():
                    four_match = db_data
                    break

            total_chf = sum(a["total_chf"] for a in arts)
            
            with st.expander(f"📦 **{four_nom}** — {len(arts)} article(s) — CHF {total_chf:,.2f}", expanded=True):
                if four_match:
                    st.success(f"✅ Fournisseur trouvé en base : **{four_match['nom']}** (devise: {four_match['devise']}, rabais: {four_match['rabais_pct']}%)")
                    
                    # Calcul montant dans la devise du fournisseur
                    devise = four_match["devise"]
                    if devise == "EUR":
                        taux = taux_conversion_eur_to_chf(four_nom)
                        montant_devise = total_chf / taux
                        st.info(f"💱 Conversion CHF → EUR : {total_chf:.2f} CHF ÷ {taux} = **{montant_devise:.2f} EUR**")
                    else:
                        montant_devise = total_chf
                    
                    col_d, col_l = st.columns(2)
                    with col_d:
                        delai_choix = st.radio(
                            "Délai de livraison",
                            ["a_confirmer", "manuel"],
                            format_func=lambda x: "A nous confirmer. Merci" if x == "a_confirmer" else "Autre (saisir manuellement)",
                            key=f"delai_{four_nom}",
                            horizontal=True
                        )
                        if delai_choix == "manuel":
                            delai_texte = st.text_input("Délai demandé", 
                                placeholder="ex: Livraison souhaitée semaine 15", 
                                key=f"delai_txt_{four_nom}")
                        else:
                            delai_texte = "A nous confirmer. Merci"

                    with col_l:
                        adresse_choix = st.radio(
                            "Adresse de livraison",
                            ["magasin", "depot"],
                            format_func=lambda x: "🏪 Magasin — Genève" if x == "magasin" else "🏭 Dépôt — Vernier",
                            key=f"adr_{four_nom}",
                            horizontal=True
                        )

                    commandes_config[four_nom] = {
                        "four_id": four_match["id"],
                        "four_nom": four_match["nom"],
                        "devise": devise,
                        "montant_chf": total_chf if devise == "CHF" else 0.0,
                        "montant_eur": montant_devise if devise == "EUR" else 0.0,
                        "articles": arts,
                        "delai_texte": delai_texte,
                        "adresse": adresse_choix,
                        "creer": True,
                    }
                else:
                    st.warning(f"⚠️ Fournisseur **{four_nom}** non trouvé en base — pas de commande automatique")
                    st.caption("Ajoutez ce fournisseur dans 🏭 Fournisseurs puis relancez l'import.")
                    commandes_config[four_nom] = {"creer": False}

        # ── ÉTAPE 5 : Options financières ────────────────────────────
        st.markdown("""
        <div class="section-header">
            <div class="section-header-icon">5️⃣</div>
            <h3 class="section-header-title">Options financières</h3>
        </div>
        """, unsafe_allow_html=True)

        col_f1, col_f2, col_f3 = st.columns(3)
        with col_f1:
            remise_pct = st.number_input("Remise globale %", 0.0, 100.0, 0.0, 0.5)
            remise_mnt = st.number_input("Arrondi CHF (- ou +)", -500.0, 500.0, 0.0, 5.0)
        with col_f2:
            acompte = st.number_input("Acompte versé CHF", 0.0, value=0.0)
        with col_f3:
            tva = st.number_input("TVA %", 0.0, 25.0, float(data["tva_pct"]), 0.1)
            date_facture = st.date_input("Date de la facture", value=date.today())

        # ── BOUTON CRÉATION ───────────────────────────────────────────
        st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

        if st.button("🚀 Créer tous les documents automatiquement", type="primary", use_container_width=True):
            if not nom_client:
                st.error("Le nom du client est obligatoire")
            elif not nom_dossier:
                st.error("Le nom du dossier est obligatoire")
            else:
                with st.spinner("Création en cours..."):
                    try:
                        # 1. Créer ou récupérer le client
                        if client_id_existant:
                            cid = client_id_existant
                        else:
                            conn.execute("""
                                INSERT INTO clients (nom, telephone, email, notes)
                                VALUES (?, ?, ?, ?)
                            """, (nom_client, tel_client, email_client, 
                                  f"Contact: {contact_client}" if contact_client else ""))
                            cid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]

                        # 2. Créer le dossier
                        notes_dos = f"Réf: {numero_dossier}" if numero_dossier else ""
                        conn.execute("""
                            INSERT INTO dossiers (client_id, nom, statut, notes)
                            VALUES (?, ?, 'en_cours', ?)
                        """, (cid, nom_dossier, notes_dos))
                        dos_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]

                        # 3. Obtenir numéro CC
                        numero = prochain_numero_cc(conn)
                        date_doc_str = str(date_document)

                        # 4. Créer les 4 documents (offre, CC, BL, facture)
                        docs_crees = {}
                        for type_doc in ["offre", "confirmation", "bl", "facture"]:
                            date_d = date_doc_str if type_doc != "facture" else str(date_facture)
                            conn.execute("""
                                INSERT INTO documents
                                (dossier_id, type, numero, date_doc, remise_pct,
                                 remise_montant, tva_pct, acompte_verse, statut)
                                VALUES (?,?,?,?,?,?,?,?,'brouillon')
                            """, (dos_id, type_doc, numero if type_doc != "offre" else None,
                                  date_d, remise_pct, remise_mnt, tva, 
                                  acompte if type_doc == "facture" else 0.0))
                            doc_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
                            docs_crees[type_doc] = doc_id

                            # Insérer les lignes dans chaque document
                            for pos, art in enumerate(articles):
                                four_id = None
                                fn = art["fournisseur_nom"].strip().lower()
                                for db_nom, db_data in fours_db.items():
                                    if fn in db_nom or db_nom in fn:
                                        four_id = db_data["id"]
                                        break
                                conn.execute("""
                                    INSERT INTO lignes
                                    (document_id, fournisseur_id, ref, nom, serie,
                                     description, qte, prix_unit_chf, position)
                                    VALUES (?,?,?,?,?,?,?,?,?)
                                """, (doc_id, four_id, art["ref"], art["nom"], art["serie"],
                                      art["description"], art["qte"], art["prix_unit_chf"], pos))

                        # 5. Créer les commandes fournisseurs
                        commandes_crees = []
                        pos_cmd = 1
                        for four_nom, cfg in commandes_config.items():
                            if not cfg["creer"]:
                                continue
                            conn.execute("""
                                INSERT INTO commandes_fournisseurs
                                (dossier_id, document_id, fournisseur_id, numero_cc, position,
                                 date_commande, devise, montant_chf, montant_eur,
                                 adresse_livraison, statut, notes)
                                VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
                            """, (dos_id, docs_crees["confirmation"], cfg["four_id"],
                                  numero, pos_cmd, date_doc_str,
                                  cfg["devise"], cfg["montant_chf"], cfg["montant_eur"],
                                  cfg["adresse"], "à_envoyer", cfg["delai_texte"]))
                            cmd_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
                            commandes_crees.append((f"{numero}.{pos_cmd}", cfg["four_nom"], cmd_id))
                            pos_cmd += 1

                        conn.commit()

                        # ── RÉSULTAT ──────────────────────────────────
                        st.success(f"🎉 Tout a été créé avec succès !")
                        
                        col_r1, col_r2 = st.columns(2)
                        with col_r1:
                            st.markdown(f"""
                            **✅ Créé :**
                            - 👤 Client : **{nom_client}**
                            - 📁 Dossier : **{nom_dossier}**
                            - 📄 Offre (sans numéro)
                            - 📄 Confirmation de commande **n°{numero}**
                            - 📄 Bulletin de livraison **n°{numero}**
                            - 📄 Facture **n°{numero}**
                            """)
                        with col_r2:
                            st.markdown("**🚚 Commandes fournisseurs :**")
                            for num_cmd, four_n, _ in commandes_crees:
                                st.markdown(f"- Commande **{num_cmd}** → {four_n}")
                            if not commandes_crees:
                                st.info("Aucune commande créée (fournisseurs non trouvés en base)")

                        # Proposer génération PDFs
                        st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
                        st.info("💡 Allez dans **📄 Documents** pour générer les PDFs, ou dans **🚚 Commandes fournisseurs** pour générer les bons de commande.")

                        # Stocker les IDs pour proposer génération directe
                        st.session_state["derniers_docs"] = docs_crees
                        st.session_state["dernier_client"] = nom_client
                        st.session_state["dernier_numero"] = numero
                        st.session_state["derniere_commandes"] = commandes_crees

                    except Exception as e:
                        conn.rollback()
                        st.error(f"❌ Erreur lors de la création : {e}")
                        import traceback
                        st.code(traceback.format_exc())

        # Proposer génération PDFs si documents récemment créés
        if "derniers_docs" in st.session_state and st.session_state.get("derniers_docs"):
            st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
            st.subheader(f"📄 Générer les PDFs — Dossier n°{st.session_state.get('dernier_numero', '')}")
            
            docs_ids = st.session_state["derniers_docs"]
            client_nom_sess = st.session_state.get("dernier_client", "")
            
            col_g1, col_g2, col_g3, col_g4 = st.columns(4)
            
            for col, (type_doc, label) in zip(
                [col_g1, col_g2, col_g3, col_g4],
                [("confirmation", "Conf. Commande"), ("offre", "Offre"), ("bl", "Bon Livraison"), ("facture", "Facture")]
            ):
                with col:
                    if type_doc in docs_ids and st.button(f"🖨️ {label}", use_container_width=True, key=f"gen_{type_doc}"):
                        doc_id = docs_ids[type_doc]
                        doc = dict(conn.execute("SELECT * FROM documents WHERE id=?", (doc_id,)).fetchone())
                        dossier = dict(conn.execute("SELECT * FROM dossiers WHERE id=?", (doc["dossier_id"],)).fetchone())
                        client = dict(conn.execute("SELECT * FROM clients WHERE id=?", (dossier["client_id"],)).fetchone())
                        lignes = [dict(r) for r in conn.execute("""
                            SELECT l.*, f.nom AS fournisseur_nom FROM lignes l
                            LEFT JOIN fournisseurs f ON f.id = l.fournisseur_id
                            WHERE l.document_id = ? ORDER BY l.position
                        """, (doc_id,)).fetchall()]
                        
                        pdf_bytes = generer_pdf(
                            type_doc=doc["type"], numero=doc["numero"],
                            date_doc=doc["date_doc"] or str(date.today()),
                            client={"nom": client["nom"], "contact": client.get("notes", "").replace("Contact: ", ""),
                                    "adresse": client.get("adresse", ""), "npa": client.get("npa", ""),
                                    "ville": client.get("ville", ""), "telephone": client.get("telephone", ""),
                                    "email": client.get("email", "")},
                            lignes=lignes,
                            remise_pct=doc.get("remise_pct", 0) or 0,
                            remise_montant=doc.get("remise_montant", 0) or 0,
                            tva_pct=doc.get("tva_pct", 8.1) or 8.1,
                            acompte_verse=doc.get("acompte_verse", 0) or 0,
                            logo_path="logo.png",
                        )
                        type_labels = {"offre": "OFFRE", "confirmation": f"CC_N_{doc['numero']}",
                                       "bl": f"BL_N_{doc['numero']}", "facture": f"FACTURE_N_{doc['numero']}"}
                        filename = f"{type_labels[doc['type']]}_{client_nom_sess.replace(' ', '_')}_{doc['date_doc']}.pdf"
                        st.download_button(f"📥 {filename}", data=pdf_bytes, file_name=filename,
                                          mime="application/pdf", use_container_width=True, key=f"dl_{type_doc}")

    conn.close()

# =============================================================================
# PAGE : COMMANDES FOURNISSEURS
# =============================================================================
elif page == "Commandes":
    st.markdown('<h1 class="lo-page-title">Commandes</h1>', unsafe_allow_html=True)

    conn = get_conn()

    tab_liste, tab_ajouter = st.tabs(["Liste", "Nouvelle commande"])

    with tab_liste:
        df_raw = conn.execute("""
            SELECT
                cf.id,
                cf.numero_cc AS num,
                cf.numero_cc || '.' || cf.position AS numero,
                f.nom AS fournisseur,
                c.nom AS client,
                dos.nom AS dossier,
                cf.date_commande,
                cf.date_livraison_min,
                cf.date_livraison_max,
                cf.statut,
                cf.adresse_livraison,
                cf.devise,
                cf.notes,
                ROUND(CASE cf.devise WHEN 'EUR' THEN cf.montant_eur ELSE cf.montant_chf END, 0) AS montant,
                cf.montant_chf, cf.montant_eur
            FROM commandes_fournisseurs cf
            JOIN fournisseurs f ON f.id = cf.fournisseur_id
            JOIN dossiers dos ON dos.id = cf.dossier_id
            JOIN clients c ON c.id = dos.client_id
            ORDER BY cf.date_livraison_min ASC NULLS LAST, cf.numero_cc DESC
        """).fetchall()

        if not df_raw:
            st.info("Aucune commande fournisseur.")
        else:
            if "edit_cmd" not in st.session_state:
                st.session_state["edit_cmd"] = None

            def fmt_d(d):
                if not d: return "—"
                try: return date.fromisoformat(d).strftime("%d.%m.%y")
                except: return str(d)

            COLS_CMD = "90px 2fr 1.2fr 75px 85px 65px 110px 100px"
            render_table_open()
            render_header(COLS_CMD, ["N°","Fournisseur · Client","Dossier","Cmd","Livr. min","Lieu","Montant","Statut"], has_action=True)

            for i, row in enumerate(df_raw):
                row = dict(row)
                cid = row["id"]
                statut = row["statut"] or "à_envoyer"
                b_class = STATUT_CMD_BADGE.get(statut, "badge badge-grey")
                adr = row["adresse_livraison"] or ""
                cells = [
                    f'<span style="font-weight:700;color:#2563EB">{row["numero"]}</span>',
                    f'<span style="font-weight:600">{row["fournisseur"]}</span> <span style="color:#6B7280;font-size:0.78rem">· {row["client"]}</span>',
                    f'<span style="color:#6B7280;font-size:0.78rem">{row["dossier"] or "—"}</span>',
                    f'<span style="color:#6B7280">{fmt_d(row["date_commande"])}</span>',
                    f'<span style="font-weight:500;color:#1D4ED8">{fmt_d(row["date_livraison_min"])}</span>',
                    f'<span style="font-weight:600">{adr.upper()}</span>',
                    f'<span style="font-weight:500">{row["devise"]} {row["montant"]:,.0f}</span>',
                    badge(statut, b_class),
                ]
                edit_clicked, deleted_cmd = render_row(
                    COLS_CMD, cells,
                    btn_key=f"cedit_{cid}",
                    btn_key2=f"cdel_{cid}", btn_label2="🗑",
                    last=(i == len(df_raw)-1), clickable=True
                )
                if edit_clicked:
                    st.session_state["edit_cmd"] = cid if st.session_state["edit_cmd"] != cid else None
                    st.rerun()
                if deleted_cmd:
                    st.session_state[f"confirm_del_cmd_{cid}"] = True
                if st.session_state.get(f"confirm_del_cmd_{cid}"):
                    st.warning(f"Supprimer la commande **{row.get('numero', cid)}** ?")
                    c1d, c2d = st.columns(2)
                    with c1d:
                        if st.button("Confirmer", key=f"delok_cmd_{cid}", type="primary"):
                            conn.execute("DELETE FROM commandes_fournisseurs WHERE id=?", (cid,))
                            conn.commit()
                            st.session_state[f"confirm_del_cmd_{cid}"] = False
                            st.rerun()
                    with c2d:
                        if st.button("Annuler", key=f"delno_cmd_{cid}"):
                            st.session_state[f"confirm_del_cmd_{cid}"] = False
                            st.rerun()

                if st.session_state.get("edit_cmd") == cid:
                    st.markdown('<div class="edit-panel">', unsafe_allow_html=True)
                    c1, c2, c3, c4 = st.columns(4)
                    with c1:
                        st_list = ["à_envoyer","envoyée","accusé_reception","en_production","expédiée","livrée","annulée"]
                        new_st = st.selectbox("Statut", st_list, index=st_list.index(statut) if statut in st_list else 0, key=f"cst_{cid}")
                    with c2:
                        adr_opts = ["MAG","PART","ARC","DIR","STOCK","autre"]
                        adr_i = next((j for j,o in enumerate(adr_opts) if o.lower()==adr.lower()), 0)
                        new_adr = st.selectbox("Adresse livraison", adr_opts, index=adr_i, key=f"cadr_{cid}")
                    with c3:
                        try: v_min2 = date.fromisoformat(row["date_livraison_min"]) if row["date_livraison_min"] else None
                        except: v_min2 = None
                        new_min = st.date_input("Livr. min", value=v_min2, key=f"cmin_{cid}")
                        try: v_max2 = date.fromisoformat(row["date_livraison_max"]) if row["date_livraison_max"] else None
                        except: v_max2 = None
                        new_max = st.date_input("Livr. max", value=v_max2, key=f"cmax_{cid}")
                    with c4:
                        new_notes = st.text_area("Notes", value=row.get("notes") or "", key=f"cnotes_{cid}", height=100)
                        if st.button("Enregistrer", key=f"csav_{cid}", use_container_width=True, type="primary"):
                            conn.execute("""UPDATE commandes_fournisseurs
                                SET statut=?, adresse_livraison=?, date_livraison_min=?, date_livraison_max=?, notes=?
                                WHERE id=?""",
                                (new_st, new_adr,
                                 str(new_min) if new_min else None,
                                 str(new_max) if new_max else None,
                                 new_notes, cid))
                            conn.commit()
                            st.session_state["edit_cmd"] = None
                            st.rerun()
                    st.markdown('</div>', unsafe_allow_html=True)

            render_table_close()

    with tab_ajouter:
        docs_cc = pd.read_sql_query("""
            SELECT d.id, d.numero, c.nom || ' — ' || dos.nom AS label
            FROM documents d
            JOIN dossiers dos ON dos.id = d.dossier_id
            JOIN clients c ON c.id = dos.client_id
            WHERE d.type = 'confirmation' AND d.numero IS NOT NULL
            ORDER BY d.numero DESC
        """, conn)

        fours = pd.read_sql_query("SELECT id, nom, devise, delai_semaines FROM fournisseurs ORDER BY nom", conn)

        if docs_cc.empty or fours.empty:
            st.warning("Il faut au moins une confirmation de commande et un fournisseur.")
        else:
            with st.form("form_commande"):
                col1, col2 = st.columns(2)
                with col1:
                    cc_choix = st.selectbox(
                        "Confirmation de commande *",
                        [f"{r['id']} — CC {r['numero']} | {r['label']}" for _, r in docs_cc.iterrows()]
                    )
                    four_choix = st.selectbox(
                        "Fournisseur *",
                        [f"{r['id']} — {r['nom']} ({r['devise']})" for _, r in fours.iterrows()]
                    )
                    devise = st.selectbox("Devise commande", ["CHF", "EUR"])
                    montant = st.number_input("Montant *", 0.0, step=100.0)
                with col2:
                    date_cmd = st.date_input("Date commande", value=date.today())
                    date_liv = st.date_input("Livraison prévue (min)")
                    date_liv_max = st.date_input("Livraison prévue (max)", value=None)
                    statut = st.selectbox("Statut", ["à_envoyer","envoyée","accusé_reception","en_production","expédiée","livrée"])
                    adresse_liv = st.selectbox("Adresse livraison", ["MAG", "PART", "ARC", "DIR", "STOCK"])
                notes = st.text_area("Notes")

                submitted = st.form_submit_button("Enregistrer", use_container_width=True)
                if submitted:
                    doc_id = int(cc_choix.split(" — ")[0])
                    four_id = int(four_choix.split(" — ")[0])
                    doc = conn.execute("SELECT numero, dossier_id FROM documents WHERE id=?", (doc_id,)).fetchone()
                    pos = conn.execute(
                        "SELECT COALESCE(MAX(position), 0) + 1 FROM commandes_fournisseurs WHERE numero_cc = ?",
                        (doc["numero"],)
                    ).fetchone()[0]
                    montant_chf = montant if devise == "CHF" else 0.0
                    montant_eur = montant if devise == "EUR" else 0.0
                    conn.execute("""
                        INSERT INTO commandes_fournisseurs
                        (dossier_id, document_id, fournisseur_id, numero_cc, position,
                         date_commande, date_livraison_prev, date_livraison_min, date_livraison_max,
                         date_installation, statut, devise, montant_chf, montant_eur, adresse_livraison, notes)
                        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """, (doc["dossier_id"], doc_id, four_id, doc["numero"], pos,
                          str(date_cmd), str(date_liv), str(date_liv), 
                          str(date_liv_max) if date_liv_max else None,
                          None, statut, devise, montant_chf, montant_eur, adresse_liv, notes))
                    conn.commit()
                    st.success(f"Commande {doc['numero']}.{pos} créée !")
                    st.rerun()

    conn.close()

# =============================================================================
# =============================================================================
# PAGE : COMPTA
# =============================================================================

elif page == "Documents":
    st.markdown('<h1 class="lo-page-title">Documents</h1>', unsafe_allow_html=True)
    conn = get_conn()

    tab_all, tab_offres, tab_cc, tab_bl, tab_factures, tab_cmd = st.tabs(["Tous", "Offres", "Confirmations de commande", "Bulletins de livraison", "Factures", "Commandes fournisseurs"])

    def _load_docs(type_filter=None):
        where = "WHERE d.type = ?" if type_filter else ""
        params = (type_filter,) if type_filter else ()
        return conn.execute(f"""
            SELECT d.id, d.type, d.numero, d.date_doc, d.statut,
                   c.nom AS client, dos.nom AS dossier, dos.id AS dossier_id, c.id AS client_id,
                   ROUND((SELECT COALESCE(SUM(l.qte*l.prix_unit_chf),0) FROM lignes l WHERE l.document_id=d.id)
                   *(1 - d.remise_pct/100.0) + d.remise_montant, 2) AS total_ht
            FROM documents d
            JOIN dossiers dos ON dos.id = d.dossier_id
            JOIN clients c ON c.id = dos.client_id
            {where}
            ORDER BY d.date_doc DESC NULLS LAST, d.id DESC
        """, params).fetchall()

    def _load_cmds():
        return conn.execute("""
            SELECT cf.id, cf.numero_cc || '.' || cf.position AS numero,
                   f.nom AS fournisseur, c.nom AS client, dos.nom AS dossier,
                   cf.date_commande, cf.statut, cf.devise,
                   ROUND(CASE cf.devise WHEN 'EUR' THEN cf.montant_eur ELSE cf.montant_chf END, 2) AS montant,
                   cf.adresse_livraison,
                   dos.id AS dossier_id, c.id AS client_id
            FROM commandes_fournisseurs cf
            JOIN fournisseurs f ON f.id = cf.fournisseur_id
            JOIN dossiers dos ON dos.id = cf.dossier_id
            JOIN clients c ON c.id = dos.client_id
            ORDER BY cf.date_commande DESC NULLS LAST, cf.id DESC
        """).fetchall()

    _TYPE_LABELS = {"offre":"Offre","confirmation":"CC","bl":"BL","facture":"Facture"}

    def _render_doc_table(docs, show_type=True, key_prefix="all"):
        if not docs:
            st.info("Aucun document.")
            return
        st.caption(f"{len(docs)} document(s)")
        type_col = "80px " if show_type else ""
        COLS_DOC = f"{type_col}2fr 1.5fr 90px 90px 100px 80px"
        hdrs = (["Type"] if show_type else []) + ["Client","Dossier","N°","Date","Montant CHF","Statut"]
        render_table_open()
        render_header(COLS_DOC, hdrs, has_action=True)
        for i, doc in enumerate(docs):
            doc = dict(doc)
            lbl = _TYPE_LABELS.get(doc["type"], doc["type"])
            num = doc["numero"] or "—"
            dt = doc["date_doc"] or "—"
            ttl = f'{doc["total_ht"]:,.2f}' if doc["total_ht"] else "—"
            type_cell = [f'<span style="font-weight:600;color:#6B7280">{lbl}</span>'] if show_type else []
            cells = type_cell + [
                f'<span style="font-weight:600">{doc["client"]}</span>',
                f'<span style="color:#6B7280;font-size:0.78rem">{doc["dossier"]}</span>',
                f'<span style="font-weight:700;color:#2563EB">{num}</span>',
                f'<span style="color:#6B7280">{dt}</span>',
                f'<span style="font-weight:500">{ttl}</span>',
                f'<span style="font-style:italic;color:#6B7280;font-size:0.78rem">{doc["statut"]}</span>',
            ]
            clicked, deleted = render_row(
                COLS_DOC, cells,
                btn_key=f"{key_prefix}_dv_{doc['id']}",
                btn_key2=f"{key_prefix}_dd_{doc['id']}", btn_label2="🗑",
                last=(i == len(docs)-1), clickable=True
            )
            if clicked:
                st.session_state["page"] = "Clients"
                st.session_state["client_view_id"] = doc["client_id"]
                st.session_state["dossier_view_id"] = doc["dossier_id"]
                st.session_state["doc_view_id"] = doc["id"]
                st.rerun()
            if deleted:
                st.session_state[f"confirm_del_{key_prefix}_{doc['id']}"] = True
            if st.session_state.get(f"confirm_del_{key_prefix}_{doc['id']}"):
                st.warning(f"Supprimer {lbl} n°{num} ?")
                c1, c2 = st.columns(2)
                with c1:
                    if st.button("Confirmer", key=f"delok_{key_prefix}_{doc['id']}", type="primary"):
                        conn.execute("DELETE FROM documents WHERE id=?", (doc["id"],))
                        conn.commit()
                        st.session_state[f"confirm_del_{key_prefix}_{doc['id']}"] = False
                        st.rerun()
                with c2:
                    if st.button("Annuler", key=f"delno_{key_prefix}_{doc['id']}"):
                        st.session_state[f"confirm_del_{key_prefix}_{doc['id']}"] = False
                        st.rerun()
        render_table_close()

    def _render_cmd_table(cmds):
        if not cmds:
            st.info("Aucune commande fournisseur.")
            return
        st.caption(f"{len(cmds)} commande(s)")
        COLS_CMDF = "90px 1.5fr 1.5fr 1fr 90px 80px 100px 80px"
        render_table_open()
        render_header(COLS_CMDF, ["N\u00b0","Fournisseur","Client","Dossier","Date","Devise","Montant","Statut"], has_action=True)
        for i, cmd in enumerate(cmds):
            cmd = dict(cmd)
            cells = [
                f'<span style="font-weight:700;color:#2563EB">{cmd["numero"]}</span>',
                f'<span style="font-weight:600">{cmd["fournisseur"]}</span>',
                f'<span style="color:#6B7280">{cmd["client"]}</span>',
                f'<span style="color:#6B7280;font-size:0.78rem">{cmd["dossier"]}</span>',
                f'<span style="color:#6B7280">{cmd["date_commande"] or "\u2014"}</span>',
                cmd["devise"],
                f'<span style="font-weight:500">{cmd["montant"]:,.2f}</span>',
                f'<span style="font-style:italic;color:#6B7280;font-size:0.78rem">{cmd["statut"]}</span>',
            ]
            clicked, deleted = render_row(
                COLS_CMDF, cells,
                btn_key=f"cmdview_{cmd['id']}",
                btn_key2=f"cmddel_{cmd['id']}", btn_label2="\U0001f5d1",
                last=(i == len(cmds)-1), clickable=True
            )
            if clicked:
                st.session_state["page"] = "Clients"
                st.session_state["client_view_id"] = cmd["client_id"]
                st.session_state["dossier_view_id"] = cmd["dossier_id"]
                st.rerun()
            if deleted:
                st.session_state[f"confirm_del_gcmd_{cmd['id']}"] = True
            if st.session_state.get(f"confirm_del_gcmd_{cmd['id']}"):
                st.warning(f"Supprimer commande {cmd['numero']} ?")
                c1, c2 = st.columns(2)
                with c1:
                    if st.button("Confirmer", key=f"delok_gcmd_{cmd['id']}", type="primary"):
                        conn.execute("DELETE FROM commandes_fournisseurs WHERE id=?", (cmd["id"],))
                        conn.commit()
                        st.session_state[f"confirm_del_gcmd_{cmd['id']}"] = False
                        st.rerun()
                with c2:
                    if st.button("Annuler", key=f"delno_gcmd_{cmd['id']}"):
                        st.session_state[f"confirm_del_gcmd_{cmd['id']}"] = False
                        st.rerun()
        render_table_close()

    with tab_all:
        _render_doc_table(_load_docs(), show_type=True, key_prefix="all")

    with tab_offres:
        _render_doc_table(_load_docs("offre"), show_type=False, key_prefix="off")

    with tab_cc:
        _render_doc_table(_load_docs("confirmation"), show_type=False, key_prefix="cc")

    with tab_bl:
        _render_doc_table(_load_docs("bl"), show_type=False, key_prefix="bl")

    with tab_factures:
        _render_doc_table(_load_docs("facture"), show_type=False, key_prefix="fac")

    with tab_cmd:
        _render_cmd_table(_load_cmds())

    conn.close()

elif page == "Compta":
    st.markdown('<h1 class="lo-page-title">Compta</h1>', unsafe_allow_html=True)

    conn = get_conn()

    # Récupérer tous les dossiers avec CC, commandes fournisseurs et résultat
    rows = conn.execute(f"""
        SELECT
            dos.id AS dossier_id,
            dos.nom AS dossier_nom,
            -- Numéro CC du dossier (depuis commandes_fournisseurs)
            (SELECT cf2.numero_cc FROM commandes_fournisseurs cf2
             WHERE cf2.dossier_id = dos.id ORDER BY cf2.id ASC LIMIT 1) AS numero_cc,
            c.nom AS client,
            ROUND(COALESCE((
                SELECT SUM(
                    ((SELECT COALESCE(SUM(l.qte*l.prix_unit_chf),0) FROM lignes l WHERE l.document_id=d.id)
                    * (1 - d.remise_pct/100.0) + d.remise_montant)
                    * (1 + d.tva_pct/100.0)
                )
                FROM documents d
                WHERE d.dossier_id = dos.id
                  AND d.type = 'confirmation'
                  AND d.statut != 'annulé'
            ), 0), 2) AS total_cc_ttc,
            ROUND(COALESCE((
                SELECT SUM(
                    CASE cf.devise
                        WHEN 'EUR' THEN cf.montant_eur * {TAUX_EUR_CHF}
                        ELSE cf.montant_chf
                    END
                )
                FROM commandes_fournisseurs cf
                WHERE cf.dossier_id = dos.id
                  AND cf.statut != 'annulée'
            ), 0), 2) AS total_cmd_chf
        FROM dossiers dos
        JOIN clients c ON c.id = dos.client_id
        WHERE dos.statut != 'archivé'
        ORDER BY dos.id DESC
    """).fetchall()

    if not rows:
        st.info("Aucun dossier actif.")
    else:
        total_cc = 0.0
        total_cmd = 0.0

        html = tbl_open(
            ["8%","30%","25%","12%","12%","13%"],
            ["N°","Dossier","Client","CC TTC (CHF)","Cmd (CHF)","Résultat (CHF)"]
        )
        for row in rows:
            row = dict(row)
            cc  = row["total_cc_ttc"]  or 0.0
            cmd = row["total_cmd_chf"] or 0.0
            res = cc - cmd
            total_cc  += cc
            total_cmd += cmd
            res_col  = "#16A34A" if res >= 0 else "#DC2626"
            html += tbl_row([
                f'<span style="font-weight:700;color:#2563EB">{row["numero_cc"] or "—"}</span>',
                str(row["dossier_nom"] or "—"),
                f'<span class="muted">{row["client"]}</span>',
                f'{cc:,.2f}' if cc else "—",
                f'{cmd:,.2f}' if cmd else "—",
                f'<span style="font-weight:700;color:{res_col}">{res:+,.2f}</span>' if (cc or cmd) else "—",
            ], ["","","muted","right","right","right"])
        # Ligne total
        total_res = total_cc - total_cmd
        res_col_tot = "#16A34A" if total_res >= 0 else "#DC2626"
        html += (
            '<tr style="background:#F8FAFC;font-weight:700;border-top:2px solid #E2E8F0">'
            '<td></td><td></td>'
            '<td style="font-size:0.72rem;text-transform:uppercase;letter-spacing:.05em;color:#64748B">TOTAL</td>'
            f'<td class="right">CHF {total_cc:,.2f}</td>'
            f'<td class="right">CHF {total_cmd:,.2f}</td>'
            f'<td class="right" style="color:{res_col_tot}">CHF {total_res:+,.2f}</td>'
            '</tr>'
        )
        html += tbl_close()
        st.markdown(html, unsafe_allow_html=True)

    conn.close()

