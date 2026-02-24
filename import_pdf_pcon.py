"""
import_pdf_pcon.py — Import des offres PDF pCon Basket Pro
Extrait : client, articles, fournisseurs, prix, totaux
"""
import re
import pdfplumber


def parse_montant(s: str) -> float:
    """Convertit '1 115,92' ou '1115.92' en float."""
    if not s:
        return 0.0
    s = s.replace('\xa0', '').replace(' ', '').replace("'", '')
    s = s.replace(',', '.')
    try:
        return float(s)
    except (ValueError, TypeError):
        return 0.0


def extraire_donnees_pdf_pcon(file_bytes: bytes) -> dict:
    """
    Lit un PDF d'offre pCon Basket et retourne un dict structuré :
    {
        "client": {
            "nom": str,
            "contact": str,
            "email": str,
            "telephone": str,
        },
        "date_doc": str,   # format YYYY-MM-DD
        "articles": [
            {
                "position": int,
                "ref": str,
                "nom": str,
                "serie": str,
                "fournisseur_nom": str,
                "description": str,
                "qte": int,
                "prix_unit_chf": float,
                "total_chf": float,
                "optionnelle": bool,   # position optionnelle ou alternative
            }
        ],
        "total_ht": float,
        "tva_pct": float,
        "total_ttc": float,
    }
    """
    import io

    result = {
        "client": {"nom": "", "contact": "", "email": "", "telephone": ""},
        "date_doc": "",
        "articles": [],
        "total_ht": 0.0,
        "tva_pct": 8.1,
        "total_ttc": 0.0,
    }

    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        # ── PAGE 1 : extraction client et date ──────────────────────
        page1_text = pdf.pages[0].extract_text() or ""
        lines1 = [l.strip() for l in page1_text.split('\n') if l.strip()]

        # Date : chercher "Date DD/MM/YYYY" ou "Date YYYY-MM-DD"
        for line in lines1:
            m = re.search(r'Date\s+(\d{2}/\d{2}/\d{4})', line)
            if m:
                d, mo, y = m.group(1).split('/')
                result["date_doc"] = f"{y}-{mo}-{d}"
                break

        # Client : ligne 2 = nom société, lignes suivantes = contact, mail, tél
        # Structure pCon : ligne "Borel & Barbey   Date   04/02/2026"
        # On cherche le bloc avant "Offre"
        client_lines = []
        for i, line in enumerate(lines1):
            if line.startswith("Line Office,"):
                continue
            if re.match(r'^(Offre|Confirmation|Facture|Bon de livraison)', line, re.I):
                break
            # Nettoyer la ligne date pour n'avoir que le nom
            clean = re.sub(r'Date\s+\d{2}/\d{2}/\d{4}', '', line).strip()
            if clean:
                client_lines.append(clean)

        if client_lines:
            result["client"]["nom"] = client_lines[0]
        for cl in client_lines[1:]:
            cl_low = cl.lower()
            if "a l'att" in cl_low or "att." in cl_low:
                result["client"]["contact"] = re.sub(
                    r"a l'att\. de (m\.|mme\.?|mr\.?)?", "", cl, flags=re.I
                ).strip()
            elif "mail." in cl_low or "@" in cl_low:
                result["client"]["email"] = re.sub(r'^mail\.\s*', '', cl, flags=re.I).strip()
            elif cl_low.startswith("t.") or re.match(r'^[\+\d\s\.]+$', cl.replace(' ', '')):
                result["client"]["telephone"] = re.sub(r'^t\.\s*', '', cl, flags=re.I).strip()

        # ── TOUTES PAGES : extraction articles ──────────────────────
        full_text = ""
        for page in pdf.pages:
            full_text += (page.extract_text() or "") + "\n"

        # Totaux
        m_ht = re.search(r'Total net\s+([\d\s]+[,\.]\d{2})\s*CHF', full_text)
        if m_ht:
            result["total_ht"] = parse_montant(m_ht.group(1))

        m_tva = re.search(r'Montant TVA\s*\((\d+[,\.]\d+)\s*%\)', full_text)
        if m_tva:
            result["tva_pct"] = parse_montant(m_tva.group(1))

        m_ttc = re.search(r'Montant résumé total\s+([\d\s]+[,\.]\d{2})\s*CHF', full_text)
        if m_ttc:
            result["total_ttc"] = parse_montant(m_ttc.group(1))

        # ── Parsing des articles ─────────────────────────────────────
        # Pattern : ligne de position "N   QTE  PRIX  TOTAL"
        # puis lignes "REF | NOM\nFOURN | SERIE\n..."
        # On parcourt ligne par ligne
        lines_all = full_text.split('\n')
        articles = []
        i = 0
        flag_optionnelle = False  # position optionnelle ou alternative

        while i < len(lines_all):
            line = lines_all[i].strip()

            # Détecter "Position optionnelle" ou "Position alternative"
            if re.match(r'^Position (optionnelle|alternative)', line, re.I):
                flag_optionnelle = True
                i += 1
                continue

            # Détecter une ligne de position : commence par un chiffre seul
            # Format pCon : "N  QTE  PRIX_UNIT  TOTAL" sur une ligne
            m_pos = re.match(
                r'^(\d+)\s+(\d+)\s+([\d\s]+[,\.]\d{2})\s+([\d\s]+[,\.]\d{2})\s*$',
                line
            )
            if m_pos:
                pos_num = int(m_pos.group(1))
                qte = int(m_pos.group(2))
                prix_unit = parse_montant(m_pos.group(3))
                total = parse_montant(m_pos.group(4))

                # Lire les lignes suivantes pour ref, nom, fournisseur, description
                ref = ""
                nom = ""
                fournisseur_nom = ""
                serie = ""
                desc_lines = []
                j = i + 1

                while j < len(lines_all):
                    nxt = lines_all[j].strip()

                    # Arrêter si on tombe sur une nouvelle position ou un séparateur
                    if re.match(r'^(\d+)\s+\d+\s+[\d\s]+[,\.]\d{2}', nxt):
                        break
                    if re.match(r'^Position (optionnelle|alternative)', nxt, re.I):
                        break
                    if re.match(r'^(Total net|Montant TVA|Montant résumé|Line Office S\.A\.)', nxt, re.I):
                        break
                    if re.match(r'^(CONDITIONS DE VENTE|Conditions de paiement)', nxt, re.I):
                        break
                    if re.match(r'^\d+ / \d+$', nxt):  # numéro de page
                        j += 1
                        continue

                    # Ligne "REF | NOM\nFOURN | SERIE"
                    if not ref and '|' in nxt and not fournisseur_nom:
                        parts = nxt.split('|', 1)
                        ref_raw = parts[0].strip()
                        # Le ref est le code avant le |
                        ref = ref_raw.split()[0] if ref_raw.split() else ref_raw
                        nom = parts[1].strip() if len(parts) > 1 else ""
                        j += 1
                        continue

                    if not fournisseur_nom and '|' in nxt:
                        parts = nxt.split('|', 1)
                        fournisseur_nom = parts[0].strip()
                        serie = parts[1].strip() if len(parts) > 1 else ""
                        j += 1
                        continue

                    # Ligne de description (nom complet du produit, finitions...)
                    # Ignorer les lignes de tarif
                    if re.match(r'^(Tarif de base|Remise en|Net à la ligne)', nxt, re.I):
                        j += 1
                        continue
                    if re.match(r'^(Non inclus|Responsable|Mail\s)', nxt, re.I):
                        j += 1
                        continue

                    # Ignorer lignes vides ou pied de page
                    if not nxt or 'line-office.ch' in nxt.lower():
                        j += 1
                        continue

                    desc_lines.append(nxt)
                    j += 1

                # Nom produit = première ligne de desc si pas encore trouvé
                if desc_lines and not nom:
                    nom = desc_lines[0]
                    desc_lines = desc_lines[1:]
                elif desc_lines and nom:
                    # première desc_line peut être le nom long
                    pass

                description = "\n".join(desc_lines)

                articles.append({
                    "position": pos_num,
                    "ref": ref,
                    "nom": nom,
                    "serie": serie,
                    "fournisseur_nom": fournisseur_nom,
                    "description": description,
                    "qte": qte,
                    "prix_unit_chf": prix_unit,
                    "total_chf": total,
                    "optionnelle": flag_optionnelle,
                })

                flag_optionnelle = False
                i = j
                continue

            i += 1

        result["articles"] = articles

    return result


def taux_conversion_eur_to_chf(fournisseur_nom: str) -> float:
    """
    Retourne le taux EUR → CHF selon le fournisseur.
    DVO : 1€ = 1.3 CHF
    Autres : 1€ = 1.1 CHF
    """
    if fournisseur_nom and "dvo" in fournisseur_nom.lower():
        return 1.3
    return 1.1


if __name__ == "__main__":
    with open('/mnt/user-data/uploads/OFFRE_Table_de_conférence_DVO_et_chaises_le_04_02_26.pdf', 'rb') as f:
        data = extraire_donnees_pdf_pcon(f.read())

    print(f"CLIENT: {data['client']}")
    print(f"DATE: {data['date_doc']}")
    print(f"TOTAL HT: {data['total_ht']} CHF")
    print(f"TVA: {data['tva_pct']}%")
    print(f"TOTAL TTC: {data['total_ttc']} CHF")
    print(f"\nARTICLES ({len(data['articles'])}):")
    for a in data['articles']:
        opt = " [OPT]" if a['optionnelle'] else ""
        print(f"  {a['position']}. [{a['fournisseur_nom']}] {a['ref']} - {a['nom'][:40]} x{a['qte']} = {a['total_chf']} CHF{opt}")
