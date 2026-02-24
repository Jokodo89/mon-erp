import sqlite3
conn = sqlite3.connect('line_office.db')

# Vérifier les colonnes existantes
cols = [r[1] for r in conn.execute('PRAGMA table_info(commandes_fournisseurs)').fetchall()]
print('Colonnes actuelles:', cols)

# Ajouter la colonne si manquante
if 'adresse_livraison' not in cols:
    conn.execute("ALTER TABLE commandes_fournisseurs ADD COLUMN adresse_livraison TEXT DEFAULT 'depot'")
    conn.commit()
    print('OK - colonne ajoutee')
else:
    print('Colonne deja presente')

conn.close()