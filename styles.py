"""
styles.py — Line Office ERP
Design system inspiré d'Aureus ERP
Accent indigo, Inter, grilles propres, icônes Lucide
"""

MATERIAL_CSS = """
<style>
/* ═══════════════════════════════════════════════════════════════
   IMPORT & VARIABLES
═══════════════════════════════════════════════════════════════ */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

:root {
  --bg:          #F9FAFB;
  --surface:     #FFFFFF;
  --border:      #E5E7EB;
  --accent:      #4F46E5;
  --accent-dark: #4338CA;
  --accent-bg:   #EEF2FF;
  --text:        #111827;
  --text-muted:  #6B7280;
  --text-light:  #9CA3AF;
  --success:     #10B981;
  --success-bg:  #D1FAE5;
  --success-txt: #065F46;
  --warning:     #F59E0B;
  --warning-bg:  #FEF3C7;
  --warning-txt: #92400E;
  --danger:      #EF4444;
  --danger-bg:   #FEE2E2;
  --danger-txt:  #991B1B;
  --info:        #3B82F6;
  --info-bg:     #DBEAFE;
  --info-txt:    #1E40AF;
  --purple:      #8B5CF6;
  --purple-bg:   #EDE9FE;
  --orange:      #F97316;
  --orange-bg:   #FFEDD5;
  --radius:      8px;
  --radius-lg:   12px;
  --shadow:      0 1px 3px rgba(0,0,0,0.10), 0 1px 2px rgba(0,0,0,0.06);
  --shadow-md:   0 4px 6px rgba(0,0,0,0.07), 0 2px 4px rgba(0,0,0,0.05);
}

/* ═══════════════════════════════════════════════════════════════
   RESET GLOBAL
═══════════════════════════════════════════════════════════════ */
*, *::before, *::after { box-sizing: border-box; }

html, body,
[class*="st-"],
[data-testid="stAppViewContainer"] * {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
  font-size: 14px !important;
}

/* Fond de page */
.main, [data-testid="stAppViewContainer"] {
  background-color: var(--bg) !important;
}
.main .block-container {
  padding-top: 24px !important;
  padding-left: 20px !important;
  padding-right: 28px !important;
  max-width: 100% !important;
}

/* Supprimer les decorations Streamlit */
#MainMenu, footer, header,
[data-testid="stToolbar"],
[data-testid="stDecoration"] {
  display: none !important;
  visibility: hidden !important;
}

/* ═══════════════════════════════════════════════════════════════
   SIDEBAR — Géré par app.py (collapsible 80px → 240px)
   On ne définit que les couleurs de base ici
═══════════════════════════════════════════════════════════════ */
/* Séparateur sidebar */
[data-testid="stSidebar"] hr {
  border: none !important;
  border-top: 1px solid var(--border) !important;
  margin: 0.75rem 0 !important;
}

/* Caption sidebar */
[data-testid="stSidebar"] small,
[data-testid="stSidebar"] .stCaptionContainer * {
  color: var(--text-light) !important;
  font-size: 12px !important;
}

/* ═══════════════════════════════════════════════════════════════
   CONTENT AREA — Padding & Layout
═══════════════════════════════════════════════════════════════ */
[data-testid="stAppViewBlockContainer"] {
  padding: 24px 32px !important;
  max-width: 1440px !important;
}

/* ═══════════════════════════════════════════════════════════════
   TITRES DE PAGE
═══════════════════════════════════════════════════════════════ */
h1 {
  font-size: 22px !important;
  font-weight: 700 !important;
  color: var(--text) !important;
  letter-spacing: -0.01em !important;
  margin: 0 0 4px 0 !important;
  padding: 0 !important;
  border: none !important;
}
h2 {
  font-size: 18px !important;
  font-weight: 600 !important;
  color: var(--text) !important;
}
h3 {
  font-size: 15px !important;
  font-weight: 600 !important;
  color: var(--text) !important;
}

/* ═══════════════════════════════════════════════════════════════
   STAT CARDS (metric-card)
═══════════════════════════════════════════════════════════════ */
.stat-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 20px 20px;
  box-shadow: var(--shadow);
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.stat-card-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
}
.stat-icon {
  width: 40px; height: 40px;
  border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  flex-shrink: 0;
}
.stat-title {
  font-size: 13px; font-weight: 500; color: var(--text-muted);
  text-align: right; line-height: 1.3;
}
.stat-value {
  font-size: 26px; font-weight: 700; color: var(--text); line-height: 1;
}
.stat-delta {
  display: inline-flex; align-items: center; gap: 3px;
  font-size: 12px; font-weight: 600;
  padding: 3px 8px; border-radius: 20px;
}
.stat-delta.up   { background: var(--success-bg); color: var(--success-txt); }
.stat-delta.down { background: var(--danger-bg);  color: var(--danger-txt); }
.stat-delta.neutral { background: #F3F4F6; color: var(--text-muted); }

/* ═══════════════════════════════════════════════════════════════
   TABLE UNIVERSELLE — En-tête + lignes 60px
═══════════════════════════════════════════════════════════════ */

/* HTML table (.lo-table) — utilisé par tbl_open/tbl_row/tbl_close */
.lo-table {
  width: 100%;
  border-collapse: collapse;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  overflow: hidden;
  box-shadow: var(--shadow);
  table-layout: fixed;
}
.lo-table thead tr {
  background: #F8FAFC;
}
.lo-table th {
  font-size: 11px !important;
  font-weight: 700 !important;
  color: #64748B !important;
  text-transform: uppercase !important;
  letter-spacing: 0.07em !important;
  padding: 10px 12px !important;
  border-bottom: 1px solid var(--border) !important;
  border-right: none !important;
  text-align: left !important;
  white-space: nowrap !important;
}
.lo-table td {
  padding: 10px 12px !important;
  font-size: 13px !important;
  color: #374151 !important;
  border-bottom: 1px solid #F1F5F9 !important;
  border-right: none !important;
  white-space: nowrap !important;
  overflow: hidden !important;
  text-overflow: ellipsis !important;
}
.lo-table td.right, .lo-table th.right {
  text-align: right !important;
}
.lo-table td.muted {
  color: var(--text-muted) !important;
  font-size: 12px !important;
}
.lo-table tbody tr:last-child td {
  border-bottom: none !important;
}
.lo-table tbody tr:hover td {
  background: #F9FAFB !important;
}

/* Wrapper table (grilles CSS) */
.lo-wrap {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  overflow: hidden;
  box-shadow: var(--shadow);
}

/* En-tête */
.lo-thead {
  display: grid;
  background: #F8FAFC;
  border-bottom: 1px solid var(--border);
  padding: 0 16px;
  align-items: center;
  min-height: 44px;
}
.lo-thead span {
  font-size: 11px !important;
  font-weight: 700 !important;
  color: #64748B !important;
  text-transform: uppercase !important;
  letter-spacing: 0.07em !important;
  white-space: nowrap !important;
  overflow: hidden !important;
  text-overflow: ellipsis !important;
}

/* Ligne de données */
.lo-row {
  display: grid;
  padding: 0 16px;
  align-items: center;
  min-height: 60px;
  border-bottom: 1px solid #F1F5F9;
  background: var(--surface);
  transition: background 0.1s;
}
.lo-row:hover { background: #F9FAFB; }
.lo-row:last-child { border-bottom: none; }

/* Cellules */
.lo-row span, .lo-row div {
  white-space: nowrap !important;
  overflow: hidden !important;
  text-overflow: ellipsis !important;
  font-size: 14px !important;
  color: var(--text) !important;
}
.lo-cell-muted { color: var(--text-muted) !important; font-size: 13px !important; }
.lo-cell-mono  { font-family: monospace !important; font-weight: 600 !important; color: var(--accent) !important; }

/* Colonne client avec avatar */
.lo-avatar {
  width: 32px; height: 32px;
  border-radius: 50%;
  background: var(--accent-bg);
  color: var(--accent-dark);
  font-size: 12px !important;
  font-weight: 700 !important;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.lo-client-cell {
  display: flex !important;
  align-items: center !important;
  gap: 10px !important;
}
.lo-client-name  { font-weight: 600 !important; color: var(--text) !important; line-height: 1.2; }
.lo-client-email { font-size: 12px !important; color: var(--text-muted) !important; line-height: 1.2; }

/* ═══════════════════════════════════════════════════════════════
   BADGES — Pills
═══════════════════════════════════════════════════════════════ */
.pill {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 3px 10px;
  border-radius: 999px;
  font-size: 12px !important;
  font-weight: 600 !important;
  white-space: nowrap;
  line-height: 1.4;
}
.pill-green  { background: var(--success-bg); color: var(--success-txt); }
.pill-red    { background: var(--danger-bg);  color: var(--danger-txt); }
.pill-orange { background: var(--warning-bg); color: var(--warning-txt); }
.pill-blue   { background: var(--info-bg);    color: var(--info-txt); }
.pill-purple { background: var(--purple-bg);  color: #5B21B6; }
.pill-grey   { background: #F3F4F6;           color: var(--text-muted); }

/* ═══════════════════════════════════════════════════════════════
   ACTION ICONS (eye, edit, trash)
═══════════════════════════════════════════════════════════════ */
.action-icons {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.action-icon {
  width: 30px; height: 30px;
  border-radius: 6px;
  background: transparent;
  border: 1px solid transparent;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.12s;
  color: var(--text-light);
}
.action-icon:hover { background: var(--bg); border-color: var(--border); color: var(--accent); }
.action-icon.danger:hover { background: var(--danger-bg); border-color: var(--danger-bg); color: var(--danger); }

/* ═══════════════════════════════════════════════════════════════
   STATUS DOT (pulsing)
═══════════════════════════════════════════════════════════════ */
.status-dot {
  width: 8px; height: 8px;
  border-radius: 50%;
  display: inline-block;
  margin-right: 6px;
}
.status-dot.active  { background: var(--success); animation: pulse 2s infinite; }
.status-dot.warning { background: var(--warning); }
.status-dot.danger  { background: var(--danger); }
.status-dot.grey    { background: var(--text-light); }

@keyframes pulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50%       { opacity: 0.6; transform: scale(1.3); }
}

/* ═══════════════════════════════════════════════════════════════
   BOUTONS
═══════════════════════════════════════════════════════════════ */
.stButton > button {
  font-family: 'Inter', sans-serif !important;
  font-size: 14px !important;
  font-weight: 500 !important;
  padding: 9px 16px !important;
  border-radius: var(--radius) !important;
  border: 1px solid var(--border) !important;
  background: var(--surface) !important;
  color: var(--text) !important;
  transition: all 0.15s ease !important;
  box-shadow: 0 1px 2px rgba(0,0,0,0.05) !important;
  cursor: pointer !important;
}
.stButton > button:hover {
  border-color: var(--accent) !important;
  color: var(--accent) !important;
  background: var(--accent-bg) !important;
}
.stButton > button[kind="primary"] {
  background: var(--accent) !important;
  color: #FFFFFF !important;
  border-color: var(--accent) !important;
  box-shadow: 0 2px 4px rgba(79,70,229,0.3) !important;
}
.stButton > button[kind="primary"]:hover {
  background: var(--accent-dark) !important;
  border-color: var(--accent-dark) !important;
}

/* Download button */
.stDownloadButton > button {
  background: var(--success) !important;
  color: white !important;
  border-color: var(--success) !important;
}

/* ═══════════════════════════════════════════════════════════════
   INPUTS
═══════════════════════════════════════════════════════════════ */
.stTextInput input,
.stNumberInput input,
.stDateInput input,
.stTextArea textarea {
  font-family: 'Inter', sans-serif !important;
  font-size: 14px !important;
  border-radius: var(--radius) !important;
  border: 1px solid var(--border) !important;
  background: var(--surface) !important;
  color: var(--text) !important;
  padding: 9px 12px !important;
  transition: border-color 0.15s, box-shadow 0.15s !important;
}
.stTextInput input:focus,
.stNumberInput input:focus,
.stDateInput input:focus,
.stTextArea textarea:focus {
  border-color: var(--accent) !important;
  box-shadow: 0 0 0 3px rgba(79,70,229,0.12) !important;
  outline: none !important;
}
.stSelectbox [data-baseweb="select"] > div {
  font-size: 14px !important;
  border-radius: var(--radius) !important;
  border: 1px solid var(--border) !important;
  background: var(--surface) !important;
}
.stSelectbox [data-baseweb="select"] > div:hover { border-color: var(--accent) !important; }

/* Labels des inputs */
.stTextInput label, .stNumberInput label, .stSelectbox label,
.stTextArea label, .stDateInput label, .stRadio label {
  font-size: 12px !important;
  font-weight: 600 !important;
  color: var(--text-muted) !important;
  text-transform: uppercase !important;
  letter-spacing: 0.05em !important;
  margin-bottom: 4px !important;
}

/* Search bar style — fond gris, sans bordure apparente */
.search-input input {
  background: #F3F4F6 !important;
  border: 1px solid transparent !important;
  border-radius: 999px !important;
  padding: 9px 16px 9px 40px !important;
}
.search-input input:focus {
  background: var(--surface) !important;
  border-color: var(--accent) !important;
}

/* ═══════════════════════════════════════════════════════════════
   TABS
═══════════════════════════════════════════════════════════════ */
.stTabs [data-baseweb="tab-list"] {
  background: transparent !important;
  border-bottom: 1px solid var(--border) !important;
  gap: 0 !important;
  margin-bottom: 20px !important;
}
.stTabs [data-baseweb="tab"] {
  background: transparent !important;
  border: none !important;
  border-bottom: 2px solid transparent !important;
  margin-bottom: -1px !important;
  padding: 10px 16px !important;
  font-size: 14px !important;
  font-weight: 500 !important;
  color: var(--text-muted) !important;
  border-radius: 0 !important;
  font-family: 'Inter', sans-serif !important;
}
.stTabs [aria-selected="true"] {
  color: var(--accent) !important;
  border-bottom-color: var(--accent) !important;
  font-weight: 600 !important;
}

/* ═══════════════════════════════════════════════════════════════
   ALERTS
═══════════════════════════════════════════════════════════════ */
[data-testid="stSuccessMessage"] {
  background: var(--success-bg) !important;
  border-left: 3px solid var(--success) !important;
  border-radius: var(--radius) !important;
  color: var(--success-txt) !important;
}
[data-testid="stErrorMessage"] {
  background: var(--danger-bg) !important;
  border-left: 3px solid var(--danger) !important;
  border-radius: var(--radius) !important;
}
[data-testid="stWarningMessage"] {
  background: var(--warning-bg) !important;
  border-left: 3px solid var(--warning) !important;
  border-radius: var(--radius) !important;
}
[data-testid="stInfoMessage"] {
  background: var(--info-bg) !important;
  border-left: 3px solid var(--info) !important;
  border-radius: var(--radius) !important;
}

/* ═══════════════════════════════════════════════════════════════
   EXPANDERS
═══════════════════════════════════════════════════════════════ */
[data-testid="stExpander"] summary {
  background: #F8FAFC !important;
  border: 1px solid var(--border) !important;
  border-radius: var(--radius) !important;
  font-size: 14px !important;
  font-weight: 500 !important;
  color: var(--text) !important;
  padding: 10px 14px !important;
}
[data-testid="stExpander"] summary:hover {
  background: var(--accent-bg) !important;
  border-color: var(--accent) !important;
}

/* ═══════════════════════════════════════════════════════════════
   FILE UPLOADER — style de base, affiné par PATCH_CSS
═══════════════════════════════════════════════════════════════ */
[data-testid="stFileUploader"] {
  border: 1px solid var(--border) !important;
  border-radius: var(--radius-lg) !important;
  background: var(--surface) !important;
  transition: all 0.15s !important;
}
[data-testid="stFileUploader"]:hover {
  border-color: var(--accent) !important;
}

/* ═══════════════════════════════════════════════════════════════
   EDIT PANEL
═══════════════════════════════════════════════════════════════ */
.edit-panel {
  background: var(--accent-bg);
  border: 1px solid #C7D2FE;
  border-radius: var(--radius);
  padding: 16px;
  margin: 4px 0 12px 0;
}

/* ═══════════════════════════════════════════════════════════════
   BREADCRUMBS
═══════════════════════════════════════════════════════════════ */
.breadcrumb {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: var(--text-muted);
  margin-bottom: 4px;
}
.breadcrumb .current { color: var(--text); font-weight: 600; }
.breadcrumb .sep { color: var(--text-light); }

/* ═══════════════════════════════════════════════════════════════
   PAGE HEADER
═══════════════════════════════════════════════════════════════ */
.page-header {
  padding: 0 0 20px 0;
  border-bottom: 1px solid var(--border);
  margin-bottom: 24px;
}
.page-header-title { font-size: 22px; font-weight: 700; color: var(--text); }
.page-header-sub   { font-size: 14px; color: var(--text-muted); margin-top: 2px; }

/* ═══════════════════════════════════════════════════════════════
   DIVIDER
═══════════════════════════════════════════════════════════════ */
.divider { height: 1px; background: var(--border); margin: 20px 0; }

/* ═══════════════════════════════════════════════════════════════
   ROW ALIGNMENT — Streamlit columns sans gap pour tableaux
═══════════════════════════════════════════════════════════════ */
/* Supprime les espaces entre colonnes dans les lignes de tableau */
.lo-cols-row [data-testid="column"] {
  padding: 0 !important;
}
.lo-cols-row [data-testid="stHorizontalBlock"] {
  gap: 0 !important;
  border-bottom: 1px solid #F1F5F9;
  background: var(--surface);
  min-height: 60px;
  align-items: stretch !important;
}
.lo-cols-row [data-testid="stHorizontalBlock"]:hover {
  background: #F9FAFB;
}
/* Bouton action dans la colonne action */
.lo-cols-row .stButton > button {
  height: 100% !important;
  min-height: 60px !important;
  border: none !important;
  border-left: 1px solid #F1F5F9 !important;
  border-radius: 0 !important;
  box-shadow: none !important;
  background: transparent !important;
  color: var(--text-muted) !important;
  padding: 0 12px !important;
}
.lo-cols-row .stButton > button:hover {
  background: var(--accent-bg) !important;
  color: var(--accent) !important;
  border-color: #C7D2FE !important;
}
</style>
"""

# ═══════════════════════════════════════════════════════════════
# LUCIDE ICONS CDN + helpers
# ═══════════════════════════════════════════════════════════════

LUCIDE_CDN = """
<script src="https://unpkg.com/lucide@latest/dist/umd/lucide.min.js"></script>
<script>
(function initLucide() {
  function create() { if (window.lucide) { lucide.createIcons(); } }
  // Tentatives répétées pour Streamlit async
  create();
  [100, 300, 600, 1000, 2000, 3500].forEach(function(t) {
    setTimeout(create, t);
  });
  // Observer les mutations DOM pour re-créer après chaque re-render Streamlit
  var obs = new MutationObserver(function(mutations) {
    var needsUpdate = mutations.some(function(m) {
      return Array.from(m.addedNodes).some(function(n) {
        return n.nodeType === 1 && (n.querySelector && n.querySelector("[data-lucide]"));
      });
    });
    if (needsUpdate) create();
  });
  obs.observe(document.body, { childList: true, subtree: true });
})();
</script>
"""

def icon(name: str, size: int = 20, color: str = "currentColor", cls: str = "") -> str:
    """Génère une icône Lucide inline."""
    return (
        f'<i data-lucide="{name}" '
        f'style="width:{size}px;height:{size}px;stroke:{color};stroke-width:2;'
        f'display:inline-block;vertical-align:middle" class="{cls}"></i>'
    )

def icon_circle(name: str, bg_color: str, icon_color: str, size: int = 40) -> str:
    """Icône dans un cercle coloré translucide (pour stat cards)."""
    return (
        f'<div style="width:{size}px;height:{size}px;border-radius:50%;'
        f'background:{bg_color};display:flex;align-items:center;justify-content:center;flex-shrink:0">'
        f'{icon(name, size=20, color=icon_color)}'
        f'</div>'
    )

def pill(text: str, style: str = "grey") -> str:
    """Badge pill coloré."""
    classes = {
        "green": "pill pill-green", "red": "pill pill-red",
        "orange": "pill pill-orange", "blue": "pill pill-blue",
        "purple": "pill pill-purple", "grey": "pill pill-grey",
    }
    return f'<span class="{classes.get(style, 'pill pill-grey')}">{text}</span>'

# Mapping statuts → pill color
STATUT_CMD_PILL = {
    "à_envoyer":        ("à envoyer",        "grey"),
    "envoyée":          ("envoyée",           "blue"),
    "accusé_reception": ("accusé réception",  "orange"),
    "en_production":    ("en production",     "orange"),
    "expédiée":         ("expédiée",          "purple"),
    "livrée":           ("livrée",            "green"),
    "annulée":          ("annulée",           "red"),
}
STATUT_DOS_PILL = {
    "en_cours":  ("en cours",  "blue"),
    "commande":  ("commande",  "orange"),
    "livré":     ("livré",     "green"),
    "facturé":   ("facturé",   "purple"),
    "archivé":   ("archivé",   "grey"),
}

def action_icons(edit_key: str = None, delete_key: str = None) -> str:
    """Groupe d'icônes d'action (eye/edit/trash) HTML — les clics via st.button séparés."""
    return (
        '<div class="action-icons">'
        f'{icon("eye", 16, "#9CA3AF")}'
        f'&nbsp;{icon("edit-3", 16, "#9CA3AF")}'
        f'&nbsp;{icon("trash-2", 16, "#9CA3AF")}'
        '</div>'
    )

def avatar(name: str) -> str:
    """Avatar circulaire avec initiales."""
    initials = "".join(p[0].upper() for p in name.split()[:2]) if name else "?"
    return f'<div class="lo-avatar">{initials}</div>'

def breadcrumb(items: list[str]) -> str:
    """Fil d'ariane. Dernier élément = page courante."""
    parts = []
    for i, item in enumerate(items):
        if i == len(items) - 1:
            parts.append(f'<span class="current">{item}</span>')
        else:
            parts.append(f'<span>{item}</span>')
            parts.append('<span class="sep">›</span>')
    return f'<div class="breadcrumb">{"".join(parts)}</div>'

# ── PATCH CSS — ajouté pour corrections UI ──────────────────────────────────
PATCH_CSS = """
<style>
/* ═══════════════════════════════════════════════════
   GLOBAL — Inter, fond, reset
═══════════════════════════════════════════════════ */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
* { font-family: 'Inter', sans-serif !important; }
body, .main { background: #F9FAFB !important; }

/* ═══════════════════════════════════════════════════
   SIDEBAR nav — no underline
═══════════════════════════════════════════════════ */
#lo-sb a, #lo-sb a:visited, #lo-sb a:hover { text-decoration: none !important; }

/* ═══════════════════════════════════════════════════
   TITRES DE PAGES uniformes
═══════════════════════════════════════════════════ */
.lo-page-title {
  font-size: 22px !important;
  font-weight: 700 !important;
  color: #111827 !important;
  margin: 0 0 20px 0 !important;
  padding: 0 !important;
  line-height: 1.2 !important;
}

/* ═══════════════════════════════════════════════════
   KPI CARDS — rectangles à coins arrondis, même hauteur
═══════════════════════════════════════════════════ */
.lo-kpi {
  background: #ffffff;
  border: 1px solid #E5E7EB;
  border-radius: 12px;
  padding: 16px 18px;
  min-height: 80px;
  display: flex;
  flex-direction: column;
  justify-content: center;
}
.lo-kpi-lbl {
  font-size: 12px !important;
  font-weight: 500 !important;
  color: #6B7280 !important;
  margin: 0 0 4px 0 !important;
  text-transform: uppercase !important;
  letter-spacing: 0.05em !important;
}
.lo-kpi-val {
  font-size: 24px !important;
  font-weight: 700 !important;
  color: #111827 !important;
  margin: 0 !important;
  line-height: 1.2 !important;
}

/* ═══════════════════════════════════════════════════
   UPLOAD WIDGET dans colonne KPI — même style de carte
═══════════════════════════════════════════════════ */
[data-testid="stFileUploader"] {
  background: #ffffff !important;
  border: 1px solid #E5E7EB !important;
  border-radius: 12px !important;
  padding: 12px 14px !important;
}
[data-testid="stFileUploader"] label {
  font-size: 12px !important;
  font-weight: 500 !important;
  color: #6B7280 !important;
  text-transform: uppercase !important;
  letter-spacing: 0.05em !important;
}
[data-testid="stFileUploader"] section {
  border: 1px dashed #D1D5DB !important;
  border-radius: 8px !important;
  background: #F9FAFB !important;
  padding: 6px 10px !important;
}
[data-testid="stFileUploader"] section > button { display: none !important; }

/* ═══════════════════════════════════════════════════
   CARTES CONTENU — tableaux et listes
═══════════════════════════════════════════════════ */
.lo-card {
  background: #ffffff;
  border: 1px solid #E5E7EB;
  border-radius: 12px;
  padding: 16px 18px 12px 18px;
  margin-bottom: 4px;
}
.lo-card-title {
  font-size: 14px !important;
  font-weight: 600 !important;
  color: #111827 !important;
  margin: 0 0 10px 0 !important;
}

/* ═══════════════════════════════════════════════════
   TABLEAUX — SANS GRILLE, style épuré
═══════════════════════════════════════════════════ */
/* Container dataframe : pas de bordure externe */
[data-testid="stDataFrame"] > div,
[data-testid="stDataFrame"] > div > div {
  border: none !important;
  border-radius: 0 !important;
}
/* En-têtes */
[data-testid="stDataFrame"] th,
[data-testid="stDataFrame"] thead th {
  background: #F8FAFC !important;
  color: #6B7280 !important;
  font-size: 11px !important;
  font-weight: 700 !important;
  text-transform: uppercase !important;
  letter-spacing: 0.07em !important;
  border: none !important;
  border-bottom: 1px solid #E5E7EB !important;
  padding: 8px 10px !important;
}
/* Cellules */
[data-testid="stDataFrame"] td,
[data-testid="stDataFrame"] tbody td {
  border: none !important;
  border-bottom: 1px solid #F3F4F6 !important;
  padding: 9px 10px !important;
  font-size: 13px !important;
  color: #374151 !important;
  background: #ffffff !important;
}
[data-testid="stDataFrame"] tbody tr:last-child td {
  border-bottom: none !important;
}
[data-testid="stDataFrame"] tbody tr:hover td {
  background: #F9FAFB !important;
}
/* Supprimer toutes les lignes verticales */
[data-testid="stDataFrame"] td:not(:last-child),
[data-testid="stDataFrame"] th:not(:last-child) {
  border-right: none !important;
}
/* Glide data grid (Streamlit interne) */
.dvn-scroller { border: none !important; }
.gdg-cell-container { border-right: none !important; }
.glideDataEditor { border: none !important; }

/* ═══════════════════════════════════════════════════
   BARRE RECHERCHE — loupe SVG inline
═══════════════════════════════════════════════════ */
[data-testid="stTextInput"] input {
  border-radius: 8px !important;
  border: 1px solid #E5E7EB !important;
  background: #F9FAFB !important;
  padding-left: 36px !important;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%239CA3AF' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='11' cy='11' r='8'/%3E%3Cline x1='21' y1='21' x2='16.65' y2='16.65'/%3E%3C/svg%3E") !important;
  background-repeat: no-repeat !important;
  background-position: 10px center !important;
}

/* ═══════════════════════════════════════════════════
   LISTES CLIENTS / FOURNISSEURS — aligner colonnes
═══════════════════════════════════════════════════ */
/* Streamlit utilise des divs pour les lo-row — on s'assure
   que les span à l'intérieur sont alignés */
.lo-row { align-items: center !important; }
.lo-row > * { display: flex; align-items: center; }

/* ═══════════════════════════════════════════════════
   HEADER Streamlit + MainMenu : cachés
═══════════════════════════════════════════════════ */
[data-testid="stHeader"], #MainMenu, footer { display: none !important; }

/* ═══════════════════════════════════════════════════
   CONTENU PRINCIPAL — padding
═══════════════════════════════════════════════════ */
.main .block-container {
  padding-top: 24px !important;
  padding-left: 20px !important;
  padding-right: 28px !important;
  max-width: 100% !important;
}

/* ═══════════════════════════════════════════════════
   FIX: Streamlit dataframes dans les cartes dashboard
═══════════════════════════════════════════════════ */
[data-testid="stDataFrame"] {
  border-radius: 0 0 12px 12px !important;
  overflow: hidden !important;
}
</style>
"""
