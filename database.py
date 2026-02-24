"""
database.py — Structure complète de la base de données Line Office SA
Toutes les tables sont créées ici, une seule fois au démarrage.
"""
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "line_office.db")


def get_conn():
    """Retourne une connexion à la base de données."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row  # accès par nom de colonne
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Crée toutes les tables si elles n'existent pas encore."""
    conn = get_conn()
    c = conn.cursor()

    # -------------------------------------------------------------------------
    # CLIENTS
    # -------------------------------------------------------------------------
    c.execute("""
        CREATE TABLE IF NOT EXISTS clients (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            nom         TEXT NOT NULL,
            adresse     TEXT,
            npa         TEXT,
            ville       TEXT,
            pays        TEXT DEFAULT 'CH',
            telephone   TEXT,
            email       TEXT,
            tva_num     TEXT,       -- numéro TVA si assujetti
            conditions  TEXT,       -- ex: "30 jours net"
            notes       TEXT,
            created_at  TEXT DEFAULT (datetime('now'))
        )
    """)

    # -------------------------------------------------------------------------
    # FOURNISSEURS
    # -------------------------------------------------------------------------
    c.execute("""
        CREATE TABLE IF NOT EXISTS fournisseurs (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            nom             TEXT NOT NULL,
            adresse         TEXT,
            npa             TEXT,
            ville           TEXT,
            pays            TEXT DEFAULT 'DE',
            telephone       TEXT,
            email           TEXT,
            contact_nom     TEXT,   -- nom du représentant
            devise          TEXT DEFAULT 'CHF',  -- CHF ou EUR
            delai_semaines  INTEGER DEFAULT 8,   -- délai habituel en semaines
            rabais_pct      REAL DEFAULT 0.0,    -- rabais obtenu chez ce fournisseur
            conditions      TEXT,   -- ex: "30 jours net"
            notes           TEXT,
            created_at      TEXT DEFAULT (datetime('now'))
        )
    """)

    # -------------------------------------------------------------------------
    # DOSSIERS (projet = 1 client + N offres/documents)
    # -------------------------------------------------------------------------
    c.execute("""
        CREATE TABLE IF NOT EXISTS dossiers (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id   INTEGER NOT NULL REFERENCES clients(id),
            nom         TEXT NOT NULL,   -- ex: "Réaménagement bureau 3ème étage"
            statut      TEXT DEFAULT 'en_cours',
                        -- en_cours / commande / livré / facturé / archivé
            notes       TEXT,
            created_at  TEXT DEFAULT (datetime('now')),
            updated_at  TEXT DEFAULT (datetime('now'))
        )
    """)

    # -------------------------------------------------------------------------
    # DOCUMENTS (offre / confirmation / BL / facture)
    # Numérotation :
    #   - Offre        → pas de numéro (NULL)
    #   - Confirmation → numéro séquentiel (ex: 6401)
    #   - BL / Facture → même numéro que la confirmation liée
    # -------------------------------------------------------------------------
    c.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            dossier_id      INTEGER NOT NULL REFERENCES dossiers(id),
            type            TEXT NOT NULL,
                            -- offre / confirmation / bl / facture
            numero          INTEGER,        -- NULL pour les offres
            date_doc        TEXT,           -- date du document
            date_envoi      TEXT,           -- date d'envoi au client
            statut          TEXT DEFAULT 'brouillon',
                            -- brouillon / envoyé / accepté / payé / annulé
            -- Financier
            remise_pct      REAL DEFAULT 0.0,   -- remise globale en %
            remise_montant  REAL DEFAULT 0.0,   -- arrondi final en CHF
            tva_pct         REAL DEFAULT 8.1,   -- TVA Suisse
            acompte_verse   REAL DEFAULT 0.0,   -- acompte déjà encaissé
            -- Dates logistiques (surtout pour CC et facture)
            date_livraison  TEXT,           -- livraison prévue
            date_installation TEXT,         -- installation (= date facture)
            -- Lien vers le document d'origine (offre → CC → facture)
            parent_id       INTEGER REFERENCES documents(id),
            notes           TEXT,
            created_at      TEXT DEFAULT (datetime('now')),
            updated_at      TEXT DEFAULT (datetime('now'))
        )
    """)

    # -------------------------------------------------------------------------
    # LIGNES DE DOCUMENT (les articles)
    # -------------------------------------------------------------------------
    c.execute("""
        CREATE TABLE IF NOT EXISTS lignes (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            document_id     INTEGER NOT NULL REFERENCES documents(id),
            fournisseur_id  INTEGER REFERENCES fournisseurs(id),
            -- Données produit (importées depuis OBX)
            ref             TEXT,
            nom             TEXT,
            serie           TEXT,
            description     TEXT,   -- caractéristiques techniques (features)
            -- Quantité et prix
            qte             REAL DEFAULT 1,
            prix_unit_chf   REAL DEFAULT 0.0,
            prix_unit_eur   REAL DEFAULT 0.0,   -- si commande fournisseur en EUR
            remise_ligne_pct REAL DEFAULT 0.0,  -- remise spécifique à cette ligne
            -- Ordre d'affichage
            position        INTEGER DEFAULT 0,
            created_at      TEXT DEFAULT (datetime('now'))
        )
    """)

    # -------------------------------------------------------------------------
    # COMMANDES FOURNISSEURS
    # Numérotation : {numero_confirmation}.{position}
    # Ex: 6401.1 pour Vitra, 6401.2 pour Sedus
    # -------------------------------------------------------------------------
    c.execute("""
        CREATE TABLE IF NOT EXISTS commandes_fournisseurs (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            dossier_id          INTEGER NOT NULL REFERENCES dossiers(id),
            document_id         INTEGER REFERENCES documents(id),  -- CC liée
            fournisseur_id      INTEGER NOT NULL REFERENCES fournisseurs(id),
            numero_cc           INTEGER,    -- numéro de la CC (ex: 6401)
            position            INTEGER,    -- .1, .2, .3...
            -- Dates
            date_commande       TEXT,
            date_livraison_prev TEXT,       -- date livraison prévue fournisseur (gardé pour compat)
            date_livraison_min  TEXT,       -- date livraison minimum
            date_livraison_max  TEXT,       -- date livraison maximum
            date_livraison_reel TEXT,       -- date livraison réelle
            date_installation   TEXT,
            -- Financier
            montant_chf         REAL DEFAULT 0.0,
            montant_eur         REAL DEFAULT 0.0,
            devise              TEXT DEFAULT 'CHF',
            -- Livraison
            adresse_livraison   TEXT DEFAULT 'depot',  -- 'depot' ou 'magasin'
            statut              TEXT DEFAULT 'à_envoyer',
                                -- à_envoyer / envoyée / accusé_reception /
                                -- en_production / expédiée / livrée / annulée
            notes               TEXT,
            created_at          TEXT DEFAULT (datetime('now')),
            updated_at          TEXT DEFAULT (datetime('now'))
        )
    """)

    # -------------------------------------------------------------------------
    # PAIEMENTS (acomptes et soldes reçus des clients)
    # -------------------------------------------------------------------------
    c.execute("""
        CREATE TABLE IF NOT EXISTS paiements (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            document_id INTEGER NOT NULL REFERENCES documents(id),
            date_pmt    TEXT NOT NULL,
            montant     REAL NOT NULL,
            type        TEXT DEFAULT 'acompte',  -- acompte / solde
            mode        TEXT,                    -- virement / chèque / cash
            reference   TEXT,                    -- référence bancaire
            notes       TEXT,
            created_at  TEXT DEFAULT (datetime('now'))
        )
    """)

    # -------------------------------------------------------------------------
    # COMPTEUR DE NUMÉROTATION
    # Permet de savoir où on en est dans la numérotation des CC
    # -------------------------------------------------------------------------
    c.execute("""
        CREATE TABLE IF NOT EXISTS compteurs (
            cle     TEXT PRIMARY KEY,
            valeur  INTEGER NOT NULL
        )
    """)
    # Initialiser le compteur CC à 6400 si pas encore défini
    c.execute("""
        INSERT OR IGNORE INTO compteurs (cle, valeur) VALUES ('dernier_numero_cc', 6400)
    """)
    
    # -------------------------------------------------------------------------
    # CONFIGURATION (adresses de livraison, templates email, etc.)
    # -------------------------------------------------------------------------
    c.execute("""
        CREATE TABLE IF NOT EXISTS configuration (
            cle     TEXT PRIMARY KEY,
            valeur  TEXT NOT NULL
        )
    """)
    # Adresses de livraison par défaut
    c.execute("""
        INSERT OR IGNORE INTO configuration (cle, valeur) VALUES 
        ('adresse_magasin', '16, avenue Pictet de Rochemont|1207 Genève|Suisse'),
        ('adresse_depot', '8, chemin de l''émeraude - Quai 24|1214 Vernier|Suisse|Contact: Bashkim JAHIU - 022.341.33.73')
    """)

    # ── MIGRATIONS : ajout de colonnes si elles n'existent pas ──────
    existing_cols = [r[1] for r in conn.execute("PRAGMA table_info(commandes_fournisseurs)").fetchall()]
    if "date_livraison_min" not in existing_cols:
        conn.execute("ALTER TABLE commandes_fournisseurs ADD COLUMN date_livraison_min TEXT")
    if "date_livraison_max" not in existing_cols:
        conn.execute("ALTER TABLE commandes_fournisseurs ADD COLUMN date_livraison_max TEXT")

    conn.commit()
    conn.close()


def prochain_numero_cc(conn=None):
    """Retourne le prochain numéro de CC et l'incrémente."""
    own_conn = conn is None
    if own_conn:
        conn = get_conn()
    c = conn.cursor()
    c.execute("UPDATE compteurs SET valeur = valeur + 1 WHERE cle = 'dernier_numero_cc'")
    c.execute("SELECT valeur FROM compteurs WHERE cle = 'dernier_numero_cc'")
    numero = c.fetchone()[0]
    conn.commit()
    if own_conn:
        conn.close()
    return numero


if __name__ == "__main__":
    init_db()


def creer_commandes_auto_depuis_document(document_id: int, conn=None) -> list[int]:
    """
    Crée automatiquement les commandes fournisseurs depuis un document (offre ou CC).
    Regroupe les lignes par fournisseur et crée une commande par fournisseur.
    
    Returns:
        Liste des IDs des commandes créées
    """
    own_conn = conn is None
    if own_conn:
        conn = get_conn()
    
    # Récupérer le document
    doc = conn.execute("SELECT * FROM documents WHERE id=?", (document_id,)).fetchone()
    if not doc:
        if own_conn:
            conn.close()
        return []
    
    doc = dict(doc)
    
    # Récupérer toutes les lignes groupées par fournisseur
    lignes_par_four = {}
    lignes = conn.execute("""
        SELECT l.*, f.id as four_id, f.nom as four_nom, f.rabais_pct, f.devise, f.delai_semaines
        FROM lignes l
        LEFT JOIN fournisseurs f ON f.id = l.fournisseur_id
        WHERE l.document_id = ?
        ORDER BY l.fournisseur_id
    """, (document_id,)).fetchall()
    
    for ligne in lignes:
        ligne = dict(ligne)
        four_id = ligne['four_id']
        if not four_id:
            continue  # Ignorer les lignes sans fournisseur
        
        if four_id not in lignes_par_four:
            lignes_par_four[four_id] = {
                'fournisseur': {
                    'id': four_id,
                    'nom': ligne['four_nom'],
                    'rabais_pct': ligne['rabais_pct'] or 0,
                    'devise': ligne['devise'] or 'CHF',
                    'delai_semaines': ligne['delai_semaines'] or 8,
                },
                'lignes': []
            }
        lignes_par_four[four_id]['lignes'].append(ligne)
    
    # Créer une commande par fournisseur
    commandes_creees = []
    
    for four_id, data in lignes_par_four.items():
        four = data['fournisseur']
        lignes_four = data['lignes']
        
        # Calculer le montant total avec rabais
        total = sum(l['qte'] * l['prix_unit_chf'] for l in lignes_four)
        rabais = four['rabais_pct'] / 100
        montant_final = total * (1 - rabais)
        
        # Déterminer la position
        if doc['numero']:
            pos = conn.execute("""
                SELECT COALESCE(MAX(position), 0) + 1
                FROM commandes_fournisseurs
                WHERE numero_cc = ?
            """, (doc['numero'],)).fetchone()[0]
        else:
            pos = 1
        
        # Date de livraison prévue (date commande + délai fournisseur)
        from datetime import datetime, timedelta
        date_cmd = doc['date_doc'] or str(datetime.now().date())
        date_liv_prev = (datetime.strptime(date_cmd, '%Y-%m-%d') + 
                         timedelta(weeks=four['delai_semaines'])).strftime('%Y-%m-%d')
        
        # Créer la commande
        montant_chf = montant_final if four['devise'] == 'CHF' else 0
        montant_eur = montant_final if four['devise'] == 'EUR' else 0
        
        conn.execute("""
            INSERT INTO commandes_fournisseurs
            (dossier_id, document_id, fournisseur_id, numero_cc, position,
             date_commande, date_livraison_prev, devise, montant_chf, montant_eur,
             adresse_livraison, statut)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
        """, (doc['dossier_id'], document_id, four_id, doc['numero'], pos,
              date_cmd, date_liv_prev, four['devise'], montant_chf, montant_eur,
              'depot', 'à_envoyer'))
        
        cmd_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        commandes_creees.append(cmd_id)
    
    conn.commit()
    if own_conn:
        conn.close()
    
    return commandes_creees
