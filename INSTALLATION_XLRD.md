# Installation de xlrd pour l'import Excel

Pour que l'import Excel fonctionne, tu dois installer xlrd sur ton serveur :

```bash
pip install xlrd openpyxl
```

Si tu as une erreur de permissions, utilise :

```bash
pip install xlrd openpyxl --user
```

## Formats supportés

- **.xls** (ancien Excel) → nécessite xlrd
- **.xlsx** (Excel moderne) → nécessite openpyxl
- **.csv** → fonctionne directement sans bibliothèque supplémentaire

## Comment utiliser l'import

1. Va dans **👥 Clients** → onglet **📥 Import Excel**
2. Choisis ton fichier Excel/CSV
3. Vérifie l'aperçu
4. Clique sur **🚀 Lancer l'import**

Le système détecte automatiquement les colonnes (nom, adresse, email, téléphone...)
Les doublons sont ignorés par défaut.
