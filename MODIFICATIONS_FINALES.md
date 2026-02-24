# Modifications à apporter manuellement à app.py

## 1. Formulaire fournisseur - Ajouter le champ rabais (ligne ~657)

APRÈS la ligne :
```python
delai = st.number_input("Délai habituel (semaines)",
    value=int(data.get("delai_semaines", 8)), min_value=1, max_value=52)
```

AJOUTER :
```python
rabais = st.number_input("Rabais obtenu (%)", 
    value=float(data.get("rabais_pct", 0)), min_value=0.0, max_value=100.0, step=0.5,
    help="Rabais que vous obtenez chez ce fournisseur (sera appliqué aux commandes)")
```

## 2. INSERT fournisseur (ligne ~668)

REMPLACER :
```python
INSERT INTO fournisseurs
(nom, adresse, npa, ville, pays, telephone, email, contact_nom, devise, delai_semaines, conditions, notes)
VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
""", (nom, adresse, npa, ville, pays, telephone, email, contact_nom, devise, delai, conditions, notes))
```

PAR :
```python
INSERT INTO fournisseurs
(nom, adresse, npa, ville, pays, telephone, email, contact_nom, devise, delai_semaines, rabais_pct, conditions, notes)
VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
""", (nom, adresse, npa, ville, pays, telephone, email, contact_nom, devise, delai, rabais, conditions, notes))
```

## 3. UPDATE fournisseur (ligne ~676)

REMPLACER :
```python
UPDATE fournisseurs SET nom=?, adresse=?, npa=?, ville=?, pays=?,
telephone=?, email=?, contact_nom=?, devise=?, delai_semaines=?,
conditions=?, notes=? WHERE id=?
""", (nom, adresse, npa, ville, pays, telephone, email, contact_nom,
      devise, delai, conditions, notes, data["id"]))
```

PAR :
```python
UPDATE fournisseurs SET nom=?, adresse=?, npa=?, ville=?, pays=?,
telephone=?, email=?, contact_nom=?, devise=?, delai_semaines=?, rabais_pct=?,
conditions=?, notes=? WHERE id=?
""", (nom, adresse, npa, ville, pays, telephone, email, contact_nom,
      devise, delai, rabais, conditions, notes, data["id"]))
```

## 4. Page Documents - Ajouter bouton "Créer commandes auto"

Dans l'onglet "Liste" des documents (après le dataframe, ligne ~554), AJOUTER :

```python
# Bouton création auto commandes
if not df.empty:
    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
    
    doc_select = st.selectbox(
        "Document source pour créer les commandes",
        df[df["document"].str.contains("Offre|CC")]["id"].tolist() if not df[df["document"].str.contains("Offre|CC")].empty else [],
        format_func=lambda x: df[df["id"]==x].iloc[0]["document"] + " — " + df[df["id"]==x].iloc[0]["client"]
    )
    
    if doc_select and st.button("🤖 Créer les commandes fournisseurs automatiquement", type="primary"):
        with st.spinner("Création des commandes..."):
            cmd_ids = creer_commandes_auto_depuis_document(doc_select)
            if cmd_ids:
                st.success(f"✅ {len(cmd_ids)} commande(s) créée(s) automatiquement !")
                st.info("Allez dans 🚚 Commandes fournisseurs pour choisir l'adresse de livraison et générer les PDFs")
            else:
                st.warning("Aucune commande créée (vérifiez que les fournisseurs sont bien associés aux lignes)")
```

## 5. Page Commandes - Ajouter choix livraison

Dans le tab "En cours" (ligne ~796), APRÈS l'affichage du dataframe, AJOUTER :

```python
# Choix adresse livraison
if not df.empty:
    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
    st.subheader("📍 Choisir l'adresse de livraison")
    
    cmd_id_liv = st.selectbox(
        "Commande",
        df["id"].tolist(),
        format_func=lambda x: df[df["id"]==x].iloc[0]["numéro"] + " — " + df[df["id"]==x].iloc[0]["fournisseur"]
    )
    
    adresse_actuelle = conn.execute("SELECT adresse_livraison FROM commandes_fournisseurs WHERE id=?", (cmd_id_liv,)).fetchone()[0]
    
    adresse_choix = st.radio(
        "Livrer à :",
        ["depot", "magasin"],
        format_func=lambda x: "🏭 Dépôt Partner Transport (Vernier)" if x == "depot" else "🏪 Magasin Line Office (Genève)",
        index=0 if adresse_actuelle == "depot" else 1,
        horizontal=True
    )
    
    if st.button("💾 Enregistrer l'adresse", use_container_width=True):
        conn.execute("UPDATE commandes_fournisseurs SET adresse_livraison=? WHERE id=?", (adresse_choix, cmd_id_liv))
        conn.commit()
        st.success("✅ Adresse de livraison enregistrée !")
        st.rerun()
```

