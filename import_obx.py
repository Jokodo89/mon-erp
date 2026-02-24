"""
import_obx.py — Import des fichiers OBX pCon Basket Pro
Retourne une liste de lignes prêtes à insérer dans la table `lignes`.
"""
import xml.etree.ElementTree as ET
import zipfile
import io


def lire_obx(file_bytes: bytes) -> list[dict]:
    """
    Lit un fichier OBX (XML direct ou ZIP) et retourne une liste d'articles.

    Chaque article est un dict avec les clés :
        ref, nom, serie, fournisseur_nom, description, qte, prix_unit_chf

    Structure XML réelle pCon Basket Pro :
        <cutBuffer>
          <items>
            <bskArticle>
              <manufacturer id="VI"><name lang="fr">Vitra</name></manufacturer>
              <series id="M"><name lang="fr">Meda Collection</name></series>
              <artNr type="base" default="1">41721000</artNr>
              <description type="long"><text lang="fr">...</text></description>
              <description type="features"><text lang="fr">...</text></description>
              <itemPrice type="sale" currency="CHF" value="923.22" />
            </bskArticle>
          </items>
        </cutBuffer>

    Points critiques :
    - Prix dans l'ATTRIBUT 'value', pas dans le texte du tag
    - Devise déjà en CHF dans pCon CH
    - Référence dans artNr[@type='base']
    """
    # Détecter si c'est un ZIP ou un XML direct
    content = None
    if zipfile.is_zipfile(io.BytesIO(file_bytes)):
        with zipfile.ZipFile(io.BytesIO(file_bytes), 'r') as z:
            xml_files = [n for n in z.namelist() if n.lower().endswith('.xml')]
            if xml_files:
                xml_f = max(xml_files, key=lambda n: z.getinfo(n).file_size)
                content = z.read(xml_f)
    else:
        content = file_bytes

    if not content:
        return []

    try:
        root = ET.fromstring(content)
    except ET.ParseError:
        return []

    articles = []

    for bsk in root.findall(".//bskArticle"):

        # Référence
        ref_elem = bsk.find("artNr[@type='base']") or bsk.find("artNr[@type='final']")
        ref = ref_elem.text.strip() if (ref_elem is not None and ref_elem.text) else "REF-INCONNUE"

        # Fabricant
        mfr_name = bsk.find("manufacturer/name[@lang='fr']") or bsk.find("manufacturer/name")
        fournisseur_nom = mfr_name.text.strip() if (mfr_name is not None and mfr_name.text) else "Inconnu"

        # Série
        series_name = bsk.find("series/name[@lang='fr']")
        serie = series_name.text.strip() if (series_name is not None and series_name.text) else ""

        # Nom produit (description longue FR)
        desc_long = bsk.find("description[@type='long']/text[@lang='fr']") \
                 or bsk.find("description[@type='long']/text")
        nom = desc_long.text.strip() if (desc_long is not None and desc_long.text) else ref

        # Description technique (features FR — déjà formatée par pCon)
        desc_feat = bsk.find("description[@type='features']/text[@lang='fr']")
        description = ""
        if desc_feat is not None and desc_feat.text:
            description = desc_feat.text.strip()
        else:
            # Fallback : reconstruire depuis features individuelles
            lines = []
            for feature in bsk.findall("features/feature"):
                if feature.get("flags") == "0":
                    continue
                n = feature.find("nameText[@lang='fr']")
                v = feature.find("valueText[@lang='fr']")
                if n is not None and v is not None and n.text and v.text:
                    lines.append(f"{n.text.strip()}: {v.text.strip()}")
            description = "\n".join(lines)

        # Prix CHF (attribut 'value' — PAS le texte du tag)
        prix = 0.0
        prix_elem = bsk.find("itemPrice[@type='sale'][@currency='CHF']")
        if prix_elem is not None:
            try:
                prix = float(prix_elem.get("value", 0))
            except (ValueError, TypeError):
                prix = 0.0
        if prix == 0.0:
            for ip in bsk.findall("itemPrice"):
                try:
                    v = float(ip.get("value", 0))
                    if v > 0:
                        prix = v
                        break
                except (ValueError, TypeError):
                    continue

        articles.append({
            "ref":            ref,
            "nom":            nom,
            "serie":          serie,
            "fournisseur_nom": fournisseur_nom,
            "description":    description,
            "qte":            1,
            "prix_unit_chf":  prix,
            "prix_unit_eur":  0.0,
        })

    return articles
