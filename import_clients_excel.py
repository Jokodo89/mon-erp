"""
import_clients_excel.py — Import de clients depuis fichiers Excel/CSV
Détection automatique des colonnes et mapping intelligent.
"""
import pandas as pd
from database import get_conn

def detecter_colonnes(df: pd.DataFrame) -> dict:
    """
    Détecte automatiquement les colonnes du fichier Excel.
    Retourne un mapping {colonne_db: nom_colonne_excel}
    """
    colonnes_possibles = {
        "nom": ["nom", "raison sociale", "société", "entreprise", "societe", "company", "name"],
        "adresse": ["adresse", "rue", "address", "street"],
        "npa": ["npa", "code postal", "cp", "zip", "postal"],
        "ville": ["ville", "city"],
        "pays": ["pays", "country"],
        "telephone": ["téléphone", "telephone", "tel", "phone", "tél"],
        "email": ["email", "e-mail", "mail", "courriel"],
        "contact": ["contact", "personne", "interlocuteur"],
        "tva_num": ["tva", "n°tva", "numéro tva", "vat"],
    }
    
    mapping = {}
    colonnes_df = [c.lower().strip() for c in df.columns]
    
    for champ_db, variantes in colonnes_possibles.items():
        for col_excel in df.columns:
            col_lower = col_excel.lower().strip()
            if any(var in col_lower for var in variantes):
                mapping[champ_db] = col_excel
                break
    
    return mapping

def importer_clients_excel(filepath: str, skip_duplicates: bool = True) -> dict:
    """
    Importe des clients depuis un fichier Excel ou CSV.
    
    Args:
        filepath: Chemin vers le fichier
        skip_duplicates: Si True, ignore les clients déjà en base (par nom)
    
    Returns:
        dict avec "success", "errors", "imported", "skipped"
    """
    resultat = {
        "success": True,
        "imported": 0,
        "skipped": 0,
        "errors": [],
        "mapping": {},
    }
    
    try:
        # Lire le fichier (CSV ou Excel)
        if filepath.endswith('.csv'):
            df = pd.read_csv(filepath)
        else:
            # Essayer xlrd pour .xls, openpyxl pour .xlsx
            try:
                df = pd.read_excel(filepath, engine='xlrd')
            except:
                df = pd.read_excel(filepath, engine='openpyxl')
        
        if df.empty:
            resultat["success"] = False
            resultat["errors"].append("Le fichier est vide")
            return resultat
        
        # Détecter les colonnes
        mapping = detecter_colonnes(df)
        resultat["mapping"] = mapping
        
        if "nom" not in mapping:
            resultat["success"] = False
            resultat["errors"].append("Impossible de détecter la colonne 'nom' dans le fichier")
            return resultat
        
        # Récupérer les noms existants en base
        conn = get_conn()
        noms_existants = set()
        if skip_duplicates:
            rows = conn.execute("SELECT nom FROM clients").fetchall()
            noms_existants = {r[0].lower().strip() for r in rows}
        
        # Importer ligne par ligne
        for idx, row in df.iterrows():
            try:
                # Extraire le nom (obligatoire)
                nom = str(row[mapping["nom"]]).strip()
                if pd.isna(nom) or nom.lower() in ["nan", "", "none"]:
                    resultat["skipped"] += 1
                    continue
                
                # Vérifier les doublons
                if skip_duplicates and nom.lower() in noms_existants:
                    resultat["skipped"] += 1
                    continue
                
                # Extraire les autres champs
                adresse = str(row[mapping.get("adresse", "")]).strip() if "adresse" in mapping else ""
                npa = str(row[mapping.get("npa", "")]).strip() if "npa" in mapping else ""
                ville = str(row[mapping.get("ville", "")]).strip() if "ville" in mapping else ""
                pays = str(row[mapping.get("pays", "")]).strip() if "pays" in mapping else "CH"
                telephone = str(row[mapping.get("telephone", "")]).strip() if "telephone" in mapping else ""
                email = str(row[mapping.get("email", "")]).strip() if "email" in mapping else ""
                tva_num = str(row[mapping.get("tva_num", "")]).strip() if "tva_num" in mapping else ""
                
                # Nettoyer les NaN
                for var in [adresse, npa, ville, pays, telephone, email, tva_num]:
                    if pd.isna(var) or var.lower() in ["nan", "none"]:
                        var = ""
                
                # Insérer en base
                conn.execute("""
                    INSERT INTO clients (nom, adresse, npa, ville, pays, telephone, email, tva_num)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (nom, adresse or None, npa or None, ville or None, 
                      pays or "CH", telephone or None, email or None, tva_num or None))
                
                resultat["imported"] += 1
                
            except Exception as e:
                resultat["errors"].append(f"Ligne {idx+2}: {str(e)}")
        
        conn.commit()
        conn.close()
        
    except Exception as e:
        resultat["success"] = False
        resultat["errors"].append(f"Erreur globale: {str(e)}")
    
    return resultat


if __name__ == "__main__":
    # Test
    res = importer_clients_excel("/mnt/user-data/uploads/LISTE_CLIENTS__MAILS_11_12_25.xls")
    print(f"✅ Importés: {res['imported']}")
    print(f"⏭️  Ignorés: {res['skipped']}")
    if res['errors']:
        print(f"❌ Erreurs: {res['errors']}")
    print(f"📋 Mapping détecté: {res['mapping']}")
