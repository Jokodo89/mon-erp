"""
pdf_generator.py — Génération PDF Line Office SA
Reproduit fidèlement la mise en page des documents pCon existants.

Documents gérés :
  - Offre
  - Confirmation de commande
  - Bulletin de livraison
  - Facture (avec déduction acompte)
  - Commande fournisseur
"""

import io
import os
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, KeepTogether
)
from reportlab.lib.enums import TA_LEFT, TA_RIGHT, TA_CENTER

# ─────────────────────────────────────────────
# CONSTANTES LINE OFFICE SA
# ─────────────────────────────────────────────
SOCIETE = {
    "nom":      "Line Office S.A.",
    "adresse":  "16, avenue Pictet de Rochemont",
    "npa_ville":"CH 1207 Genève",
    "tel":      "Tél:+41 (0) 22 707 40 20",
    "fax":      "Fax +41 (0) 22 707 40 21",
    "email":    "contact@line-office.ch",
    "web":      "www.line-office.ch",
    "tva":      "CHE-110.312.051 TVA",
    "iban":     "CH44 0078 8000 H326 9573 8",
    "banque":   "Banque Cantonale de Genève",
    "banque2":  "Case Postale 2251 — 1211 GENÈVE 2",
    "swift":    "BCGECHGGXXX",
    "resp":     "Jean-Charles Migotto",
}

ADRESSE_LIVRAISON = (
    "Dépôt PARTNER TRANSPORT – LINE OFFICE\n"
    "8, chemin de l'émeraude — Quai n°24\n"
    "1214 VERNIER\n"
    "Merci d'avertir Mr Bashkim JAHIU 1 jour avant\n"
    "la livraison au 022.341.33.73"
)

CGV_OFFRE = """CONDITIONS DE VENTE
La présente offre constitue une proposition de notre société.
Il est cependant nécessaire, de nous faire parvenir votre accord, par retour de courrier dûment signé, pour que nous puissions enregistrer votre commande.

Conditions de paiement :
Demande d'acompte 50% à la commande.
Paiement à 30 jours dès réception de la facture.

Délai de livraison :
5 semaines environ

Réserve de propriété :
Aussi longtemps qu'elle n'est pas intégralement payée, la marchandise reste la propriété de la société Line office SA.

Réclamations :
Les réclamations éventuelles sont à établir par écrit, sous 8 jours.
Aucun retour de marchandise, ne sera accepté sans l'accord de notre société.
En cas de dommage de la marchandise durant le transport ou la manutention, la société Line Office SA, s'engage à la remplacer sans frais.
En cas de litige important, seul le For de Genève est compétent.


Nous vous remercions vivement de votre aimable demande et demeurons naturellement à votre entière disposition pour tout renseignement complémentaire.

Dans l'attente de votre réponse que nous souhaitons positive, nous vous prions de recevoir, cher Monsieur, nos meilleures salutations.

Line Office S.A.
Jean-Charles Migotto"""

CGV_CC = """CONDITIONS DE VENTE
La présente confirmation de commande, constitue un engagement auprès de notre société. Il n'est donc pas nécessaire de nous faire parvenir votre accord, déjà enregistré.

Conditions de paiement :
Demande d'acompte 50% à la commande.
Paiement du solde à réception de la marchandise.

Banque: Banque Cantonale de Genève
Case Postale 2251
1211 GENEVE 2
IBAN: CH44 0078 8000 H326 9573 8
SWIFT: BCGECHGGXXX
CLEARING: 788

Délai de livraison :
5 semaines environ

Réserve de propriété :
Aussi longtemps qu'elle n'est pas intégralement payée, la marchandise reste la propriété de la société Line office SA.

Réclamations :
Les réclamations éventuelles sont à établir par écrit, sous 8 jours.
Aucun retour de marchandise, ne sera accepté sans l'accord de notre société.
En cas de dommage de la marchandise durant le transport ou la manutention, la société Line Office SA, s'engage à la remplacer sans frais.
En cas de litige important, seul le For de Genève est compétent.


Nous vous remercions vivement de votre aimable commande et demeurons naturellement à votre entière disposition pour tout renseignement complémentaire.

Nous vous prions de recevoir, cher Monsieur, nos meilleures salutations.

Line Office S.A.
Jean-Charles Migotto"""

CGV_FACTURE = """Conditions de paiement :
Paiement à réception de la facture.

Banque: Banque Cantonale de Genève
Case Postale 2251
1211 GENEVE 2
IBAN: CH44 0078 8000 H326 9573 8
SWIFT: BCGECHGGXXX
CLEARING: 788

Nous vous remercions vivement de votre aimable commande et demeurons naturellement à votre entière disposition pour tout renseignement complémentaire.

Nous vous prions de recevoir, cher Monsieur, nos meilleures salutations.

Line Office S.A.
Jean-Charles Migotto"""

# ─────────────────────────────────────────────
# COULEURS & STYLES
# ─────────────────────────────────────────────
NOIR      = colors.HexColor("#1a1a1a")
GRIS_CLAIR= colors.HexColor("#f5f5f5")
GRIS_LIGNE= colors.HexColor("#e0e0e0")
BLANC     = colors.white

def _styles():
    """Retourne un dict de styles réutilisables."""
    return {
        "normal": ParagraphStyle("normal", fontName="Helvetica",
                                  fontSize=8, leading=11, textColor=NOIR),
        "small":  ParagraphStyle("small",  fontName="Helvetica",
                                  fontSize=7, leading=9,  textColor=colors.HexColor("#555555")),
        "bold":   ParagraphStyle("bold",   fontName="Helvetica-Bold",
                                  fontSize=8, leading=11, textColor=NOIR),
        "titre":  ParagraphStyle("titre",  fontName="Helvetica-Bold",
                                  fontSize=20, leading=24, textColor=NOIR),
        "header": ParagraphStyle("header", fontName="Helvetica-Bold",
                                  fontSize=7,  leading=9,  textColor=NOIR),
        "footer": ParagraphStyle("footer", fontName="Helvetica",
                                  fontSize=7,  leading=9,  textColor=colors.HexColor("#555555"),
                                  alignment=TA_CENTER),
        "right":  ParagraphStyle("right",  fontName="Helvetica",
                                  fontSize=8,  leading=11, textColor=NOIR,
                                  alignment=TA_RIGHT),
        "bold_right": ParagraphStyle("bold_right", fontName="Helvetica-Bold",
                                      fontSize=8, leading=11, textColor=NOIR,
                                      alignment=TA_RIGHT),
        "desc":   ParagraphStyle("desc",   fontName="Helvetica-Bold",
                                  fontSize=8,  leading=11, textColor=NOIR),
        "feat":   ParagraphStyle("feat",   fontName="Helvetica",
                                  fontSize=7.5, leading=10, textColor=colors.HexColor("#444444")),
        "cgv":    ParagraphStyle("cgv",    fontName="Helvetica",
                                  fontSize=7.5, leading=10, textColor=NOIR),
    }

# ─────────────────────────────────────────────
# FONCTION PRINCIPALE
# ─────────────────────────────────────────────
def generer_pdf(
    type_doc: str,          # offre / confirmation / bl / facture / commande_fournisseur
    numero: int | None,
    date_doc: str,
    client: dict,           # {nom, adresse, npa, ville, telephone, email, contact}
    lignes: list[dict],     # [{ref, nom, serie, fournisseur_nom, description, qte, prix_unit_chf, remise_pct}]
    remise_pct: float = 0.0,
    remise_montant: float = 0.0,
    tva_pct: float = 8.1,
    acompte_verse: float = 0.0,
    responsable: str = "Jean-Charles Migotto",
    notes_bas: str = "",
    # Pour commande fournisseur
    fournisseur: dict = None,
    devise: str = "CHF",
    logo_path: str = "logo.png",
) -> bytes:
    """
    Génère un PDF et retourne ses bytes.
    Reproduit fidèlement la mise en page Line Office (logo, entête, tableau articles, CGV).
    """
    S = _styles()
    buffer = io.BytesIO()
    PAGE_W, PAGE_H = A4
    MARGE = 20 * mm

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=MARGE,
        rightMargin=MARGE,
        topMargin=15 * mm,
        bottomMargin=20 * mm,
    )

    story = []
    largeur = PAGE_W - 2 * MARGE  # ~170mm

    # ── HELPER : pied de page ─────────────────
    pied = (f"{SOCIETE['nom']} - {SOCIETE['adresse']} - {SOCIETE['npa_ville']} - "
            f"{SOCIETE['tel']} - {SOCIETE['fax']}\n"
            f"{SOCIETE['email']}    {SOCIETE['web']}    {SOCIETE['tva']}")

    def _footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 6.5)
        canvas.setFillColor(colors.HexColor("#555555"))
        text = (f"{SOCIETE['nom']} - {SOCIETE['adresse']} - {SOCIETE['npa_ville']} - "
                f"{SOCIETE['tel']} - {SOCIETE['fax']}    "
                f"{SOCIETE['email']}    {SOCIETE['web']}    {SOCIETE['tva']}")
        canvas.drawCentredString(PAGE_W / 2, 12 * mm, text)
        # Numéro de page
        canvas.drawCentredString(PAGE_W / 2, 8 * mm,
                                  f"{doc.page} / {doc.page}")
        canvas.restoreState()

    # ── EN-TÊTE : adresse expéditeur + logo ───
    logo_existe = os.path.exists(logo_path)
    addr_expediteur = Paragraph(
        f"{SOCIETE['nom']}, Avenue Pictet de Rochemont 16, 1207 Genève",
        S["small"]
    )

    if logo_existe:
        from reportlab.platypus import Image as RLImage
        logo = RLImage(logo_path, width=40 * mm, height=20 * mm)
        entete = Table(
            [[addr_expediteur, logo]],
            colWidths=[largeur * 0.65, largeur * 0.35]
        )
        entete.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
            ("ALIGN",  (1, 0), (1, 0),  "RIGHT"),
        ]))
    else:
        entete = Table(
            [[addr_expediteur,
              Paragraph("<b>Line office</b><br/><i>Home &amp; Office</i>", S["bold"])]],
            colWidths=[largeur * 0.65, largeur * 0.35]
        )
        entete.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
            ("ALIGN",  (1, 0), (1, 0),  "RIGHT"),
        ]))

    story.append(entete)
    story.append(Spacer(1, 6 * mm))

    # ── BLOC DESTINATAIRE + DATE ───────────────
    # Construire le bloc destinataire
    if fournisseur and type_doc == "commande_fournisseur":
        dest = fournisseur
        dest_lines = [
            Paragraph(f"<b>{dest.get('nom','')}</b>", S["bold"]),
        ]
        if dest.get("contact_nom"):
            dest_lines.append(Paragraph(f"A l'att. de {dest['contact_nom']}", S["normal"]))
        if dest.get("email"):
            dest_lines.append(Paragraph(f"Mail. {dest['email']}", S["normal"]))
        if dest.get("telephone"):
            dest_lines.append(Paragraph(f"T. {dest['telephone']}", S["normal"]))
    else:
        dest_lines = [
            Paragraph(f"<b>{client.get('nom','')}</b>", S["bold"]),
        ]
        if client.get("contact"):
            dest_lines.append(Paragraph(f"A l'att. de {client['contact']}", S["normal"]))
        if client.get("email"):
            dest_lines.append(Paragraph(f"Mail. {client['email']}", S["normal"]))
        if client.get("telephone"):
            dest_lines.append(Paragraph(f"T. {client['telephone']}", S["normal"]))

    bloc_date = [
        Paragraph("<b>Date</b>", S["bold"]),
        Paragraph(date_doc, S["normal"]),
    ]

    bloc_dest_table = Table(
        [[dest_lines, "", bloc_date]],
        colWidths=[largeur * 0.5, largeur * 0.2, largeur * 0.3]
    )
    bloc_dest_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ALIGN",  (2, 0), (2, 0),  "RIGHT"),
    ]))
    story.append(bloc_dest_table)
    story.append(Spacer(1, 14 * mm))

    # ── TITRE DOCUMENT ────────────────────────
    titres = {
        "offre":                "Offre",
        "confirmation":         f"CONFIRMATION DE COMMANDE N° {numero}",
        "bl":                   f"BULLETIN DE LIVRAISON N° {numero}",
        "facture":              f"FACTURE N° {numero}",
        "commande_fournisseur": f"COMMANDE N° {numero}",
    }
    story.append(Paragraph(titres.get(type_doc, type_doc.upper()), S["titre"]))
    story.append(Spacer(1, 6 * mm))

    # ── RESPONSABLE ───────────────────────────
    resp_table = Table(
        [[Paragraph("<b>Responsable</b>", S["bold"]),
          Paragraph(responsable, S["normal"])],
         [Paragraph("<b>Mail</b>", S["bold"]),
          Paragraph(SOCIETE["email"], S["normal"])]],
        colWidths=[30 * mm, largeur - 30 * mm]
    )
    resp_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    story.append(resp_table)
    story.append(Spacer(1, 8 * mm))

    # ── EN-TÊTE TABLEAU ARTICLES ──────────────
    col_w = [largeur * 0.55, largeur * 0.12, largeur * 0.165, largeur * 0.165]

    entete_cols = [
        Paragraph("<b>Description</b>", S["header"]),
        Paragraph("<b>Quantité</b>", S["header"]),
        Paragraph(f"<b>PV en {devise}</b><br/><b>(excl. TVA)</b>", S["header"]),
        Paragraph(f"<b>Total en {devise}</b><br/><b>(excl. TVA)</b>", S["header"]),
    ]
    story.append(Table(
        [entete_cols],
        colWidths=col_w,
        style=TableStyle([
            ("LINEBELOW",     (0, 0), (-1, 0),  0.5, NOIR),
            ("BOTTOMPADDING", (0, 0), (-1, 0),  4),
            ("ALIGN",         (1, 0), (-1, 0),  "RIGHT"),
        ])
    ))

    # ── LIGNES D'ARTICLES ─────────────────────
    for i, lig in enumerate(lignes):
        remise_l = float(lig.get("remise_ligne_pct", 0) or 0)
        prix_unit = float(lig.get("prix_unit_chf", 0) or 0)
        if devise == "EUR":
            prix_unit = float(lig.get("prix_unit_eur", 0) or prix_unit)
        qte = float(lig.get("qte", 1) or 1)

        tarif_base = prix_unit / (1 - remise_l / 100) if remise_l > 0 else prix_unit
        montant_ligne = prix_unit * qte

        # Colonne description
        desc_content = []
        desc_content.append(Paragraph(f"<b>{i + 1}</b>", S["bold"]))

        ref_nom = f"<b>{lig.get('ref', '')} | {lig.get('nom', '')}</b>"
        if lig.get("serie"):
            ref_nom += f"<br/><b>{lig.get('fournisseur_nom', '')} | {lig.get('serie', '')}</b>"
        desc_content.append(Paragraph(ref_nom, S["desc"]))

        # Nom long
        if lig.get("nom"):
            desc_content.append(Spacer(1, 2))
            desc_content.append(Paragraph(lig["nom"], S["normal"]))

        # Features
        if lig.get("description"):
            desc_content.append(Spacer(1, 2))
            for feat_line in lig["description"].split("\n"):
                if feat_line.strip():
                    desc_content.append(Paragraph(feat_line.strip(), S["feat"]))

        # Tarif de base + remise si applicable
        if remise_l > 0:
            desc_content.append(Spacer(1, 3))
            desc_content.append(Paragraph("Tarif de base", S["normal"]))
            desc_content.append(Paragraph(
                f"Remise en pourcentage 1 (-{remise_l:.0f} %)", S["normal"]))
            desc_content.append(Paragraph("Net à la ligne", S["bold"]))

        row_data = [
            desc_content,
            Paragraph(f"{int(qte)}", S["right"]),
            Paragraph(f"{prix_unit:,.2f}".replace(",", " "), S["right"]),
            Paragraph(f"{montant_ligne:,.2f}".replace(",", " "), S["right"]),
        ]

        # Style de la ligne
        row_style = TableStyle([
            ("VALIGN",        (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING",    (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LINEBELOW",     (0, 0), (-1, 0),  0.3, GRIS_LIGNE),
        ])
        if i % 2 == 0:
            row_style.add("BACKGROUND", (0, 0), (-1, 0), BLANC)

        ligne_table = Table([row_data], colWidths=col_w)
        ligne_table.setStyle(row_style)
        story.append(KeepTogether(ligne_table))

    story.append(Spacer(1, 4 * mm))
    story.append(HRFlowable(width="100%", thickness=0.5, color=NOIR))
    story.append(Spacer(1, 3 * mm))

    # ── TOTAUX ────────────────────────────────
    # Calcul
    total_ht = sum(
        float(l.get("qte", 1)) * float(l.get("prix_unit_chf" if devise == "CHF" else "prix_unit_eur", 0) or 0)
        for l in lignes
    )
    total_apres_remise = total_ht * (1 - remise_pct / 100) + remise_montant
    tva_montant = total_apres_remise * tva_pct / 100
    total_ttc = total_apres_remise + tva_montant

    totaux = []
    if remise_pct > 0:
        totaux.append(["Sous-total", f"{total_ht:,.2f} {devise}"])
        totaux.append([f"Remise ({remise_pct:.1f} %)", f"-{total_ht * remise_pct / 100:,.2f} {devise}"])
    if remise_montant != 0:
        totaux.append(["Arrondi", f"{remise_montant:+,.2f} {devise}"])
    totaux.append(["Total net", f"{total_apres_remise:,.2f} {devise}"])
    totaux.append([f"Montant TVA ({tva_pct:.1f} %)", f"{tva_montant:,.2f} {devise}"])
    totaux.append(["Montant résumé total", f"{total_ttc:,.2f} {devise}"])

    # Déduction acompte (facture uniquement)
    if type_doc == "facture" and acompte_verse > 0:
        totaux.append(["Acompte versé", f"-{acompte_verse:,.2f} {devise}"])
        totaux.append(["SOLDE À PAYER", f"{total_ttc - acompte_verse:,.2f} {devise}"])

    totaux_data = [
        ["", t[0], t[1]] for t in totaux
    ]

    totaux_styles = [
        ("ALIGN",         (1, 0), (2, -1), "RIGHT"),
        ("FONTNAME",      (1, -1), (2, -1), "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0),  (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0),  (-1, -1), 2),
        ("TOPPADDING",    (0, 0),  (-1, -1), 2),
        ("LINEABOVE",     (1, -1), (2, -1), 0.5, NOIR),
    ]
    # Gras sur lignes importantes
    for idx, t in enumerate(totaux):
        if t[0] in ("Total net", "Montant résumé total", "SOLDE À PAYER"):
            totaux_styles.append(("FONTNAME", (1, idx), (2, idx), "Helvetica-Bold"))

    totaux_table = Table(
        totaux_data,
        colWidths=[largeur * 0.5, largeur * 0.3, largeur * 0.2]
    )
    totaux_table.setStyle(TableStyle(totaux_styles))
    story.append(totaux_table)
    story.append(Spacer(1, 8 * mm))

    # ── ADRESSE DE LIVRAISON (commande fournisseur) ──
    if type_doc == "commande_fournisseur":
        story.append(HRFlowable(width="100%", thickness=0.3, color=GRIS_LIGNE))
        story.append(Spacer(1, 3 * mm))
        story.append(Paragraph("<b>Délai de livraison :</b> À nous confirmer. Merci", S["normal"]))
        story.append(Spacer(1, 3 * mm))
        story.append(Paragraph("<b>ADRESSE DE LIVRAISON :</b>", S["bold"]))
        for line in ADRESSE_LIVRAISON.split("\n"):
            story.append(Paragraph(line, S["normal"]))
        story.append(Spacer(1, 4 * mm))
        story.append(Paragraph("Meilleurs salutations.", S["normal"]))
        story.append(Spacer(1, 3 * mm))
        story.append(Paragraph("Jean-Charles Migotto", S["normal"]))
        story.append(Paragraph("Line Office S.A.", S["bold"]))

    # ── CGV (offre / confirmation / facture) ──
    elif type_doc in ("offre", "confirmation", "facture", "bl"):
        from reportlab.platypus import PageBreak

        # Nouvelle page pour les CGV
        story.append(PageBreak())

        # Choisir le bon texte selon le type de document
        if type_doc == "offre":
            cgv_text = CGV_OFFRE
        elif type_doc == "facture":
            cgv_text = CGV_FACTURE
        else:
            cgv_text = CGV_CC

        # Sections qui déclenchent un grand espace avant
        SECTIONS = (
            "Conditions de paiement",
            "Délai de livraison",
            "Réserve de propriété",
            "Réclamations",
            "Coordonnées bancaires",
            "Banque",
            "IBAN",
            "SWIFT",
        )

        for line in cgv_text.split("\n"):
            stripped = line.strip()
            if not stripped:
                story.append(Spacer(1, 2 * mm))
                continue

            # Titre de section → gras + grand espace avant
            if stripped.startswith("CONDITIONS") or stripped.isupper():
                story.append(Spacer(1, 4 * mm))
                story.append(Paragraph(stripped, S["bold"]))

            elif any(stripped.startswith(s) for s in SECTIONS):
                story.append(Spacer(1, 5 * mm))
                story.append(Paragraph(f"<b>{stripped}</b>", S["bold"]))

            else:
                # Chaque phrase sur sa propre ligne avec espace après
                story.append(Paragraph(stripped, S["cgv"]))
                story.append(Spacer(1, 1.5 * mm))

        # Zone signature pour offre
        if type_doc == "offre":
            story.append(Spacer(1, 12 * mm))
            story.append(Table(
                [["Bon pour accord,", ""],
                 ["", ""],
                 ["Signature client :", ""],
                 ["", ""],
                 ["", ""],
                 ["Genève, le _______________", ""]],
                colWidths=[largeur * 0.5, largeur * 0.5],
                style=TableStyle([
                    ("FONTNAME",      (0, 0), (-1, -1), "Helvetica"),
                    ("FONTSIZE",      (0, 0), (-1, -1), 9),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ])
            ))

    # ── NOTES LIBRES ──────────────────────────
    if notes_bas:
        story.append(Spacer(1, 4 * mm))
        story.append(Paragraph(notes_bas, S["normal"]))

    # ── BUILD ─────────────────────────────────
    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buffer.getvalue()


# ─────────────────────────────────────────────
# TEST RAPIDE
# ─────────────────────────────────────────────
if __name__ == "__main__":
    client_test = {
        "nom":       "Borel & Barbey",
        "contact":   "M. Christopher Reverchon",
        "email":     "christopher.reverchon@borel-barbey.ch",
        "telephone": "022 707 18 74",
    }
    lignes_test = [
        {
            "ref": "802TR4024A",
            "nom": "Table de reunion P. 120 L. 240 H. 74 P. 120",
            "serie": "Pag",
            "fournisseur_nom": "DVO",
            "description": "Finition Plateau: Noyer Maroncelli\nFinition Structure: Noir\nType de Jambe: A",
            "qte": 1,
            "prix_unit_chf": 1115.92,
            "remise_ligne_pct": 20,
        },
        {
            "ref": "41721100",
            "nom": "PHY Physix piètement 4 branches",
            "serie": "Meda Collection",
            "fournisseur_nom": "Vitra",
            "description": "Piètement: aluminium finition époxy noir foncé\nMatériau de revêtement: TrioKnit\nCouleur: black pearl",
            "qte": 6,
            "prix_unit_chf": 768.22,
            "remise_ligne_pct": 15,
        },
        {
            "ref": "",
            "nom": "Frais de livraison, montage et évacuation des déchets",
            "serie": "",
            "fournisseur_nom": "",
            "description": "",
            "qte": 1,
            "prix_unit_chf": 560.00,
            "remise_ligne_pct": 0,
        },
    ]

    for type_doc, numero in [
        ("offre", None),
        ("confirmation", 6314),
        ("facture", 6314),
        ("commande_fournisseur", "6314.1"),
    ]:
        pdf = generer_pdf(
            type_doc=type_doc,
            numero=numero,
            date_doc="10/02/2026",
            client=client_test,
            lignes=lignes_test,
            remise_pct=0,
            tva_pct=8.1,
            acompte_verse=3300.0 if type_doc == "facture" else 0,
            fournisseur={
                "nom": "DVO",
                "contact_nom": "Stefano et Angela",
                "telephone": "+39 0434 386 134",
            } if type_doc == "commande_fournisseur" else None,
            devise="EUR" if type_doc == "commande_fournisseur" else "CHF",
        )
        fname = f"/home/claude/test_{type_doc}.pdf"
        with open(fname, "wb") as f:
            f.write(pdf)
        print(f"✅ {fname} généré ({len(pdf)//1024} Ko)")
