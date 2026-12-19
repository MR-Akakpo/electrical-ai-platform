# Saisir une table normative

Ce guide s'adresse aux ingénieurs qui disposent d'une norme et veulent en saisir les tables dans le moteur. Une table n'est utilisée par les calculs qu'après **deux saisies indépendantes, faites par deux personnes différentes, puis comparées valeur par valeur**.

## Pourquoi deux saisies

Une faute de frappe dans un courant admissible peut conduire à choisir un câble trop petit. La double saisie à l'aveugle détecte ces erreurs sans demander à quelqu'un de relire des centaines de cases. Chaque écart est localisé, puis tranché en revenant à la norme.

## Prérequis

```bash
pip install -e "engine[dev]"
elec-tables list            # tables attendues par chaque module, avec leur référence présumée
elec-tables status          # tables déjà vérifiées
```

Les tables des normes payantes ne vont **jamais** dans le dépôt public. Travaillez dans `local-data/` (ignoré par Git) ou dans le dossier indiqué par `ELEC_ENGINE_DATA_DIR`.

## Étapes

1. **Chaque personne part d'un modèle vide**, sans voir la saisie de l'autre :

   ```bash
   elec-tables template iec_60364_4_43.k_values -o local-data/k_values.alice.json
   ```

2. **Remplir depuis la norme** :
   - `source.edition` : l'édition exacte de votre exemplaire, par exemple `2008+AMD1:2017`.
   - `source.locator` : la référence est **présumée**. Vérifiez-la dans votre exemplaire et corrigez-la si besoin. Les deux saisies doivent aboutir à la même référence.
   - `axes[].keys` : les en-têtes de lignes et de colonnes, dans l'ordre de la norme. Les nombres s'écrivent comme des nombres (`1.5`, pas `"1,5"`).
   - `values` : les valeurs, imbriquées dans l'ordre des axes. Écrivez `null` pour une case que la norme laisse vide. N'inventez ni n'interpolez aucune valeur.
   - `entry` : votre nom et la date du jour (`AAAA-MM-JJ`).
   - Supprimez les champs `_help`.

3. **Valider chaque saisie** (structure et conformité au module) :

   ```bash
   elec-tables validate local-data/k_values.alice.json local-data/k_values.bob.json
   ```

4. **Comparer les deux saisies** :

   ```bash
   elec-tables compare local-data/k_values.alice.json local-data/k_values.bob.json
   ```

   Chaque écart est indiqué avec ses coordonnées, par exemple `values[insulation=PVC, conductor_material=copper, section_band=all]: 115 ≠ 151`. Revenez à la norme, corrigez la saisie fautive, puis relancez la comparaison.

5. **Fusionner** quand il n'y a plus d'écart :

   ```bash
   elec-tables compare local-data/k_values.alice.json local-data/k_values.bob.json \
     --merge local-data/iec_60364_4_43.k_values.json
   ```

   Le fichier produit porte `verification.entered_by` et `verification.checked_by`. C'est le seul que le moteur accepte.

6. **Confirmer la référence** : si la référence présumée était fausse, ou si elle est désormais vérifiée, signalez-le par une pull request qui modifie `locator` et passe `locator_confirmed=True` dans `engine/src/elec_engine/standards/<module>/tables.py`. Ne joignez pas les valeurs.

## Ce que le moteur garantit

- Une table sans source, sans édition, saisie par une seule personne ou contrôlée par la même personne est refusée.
- Une recherche se fait sur des clés exactes : le moteur n'interpole jamais à la place de la règle de la norme.
- Une case `null` lève une erreur au lieu de renvoyer une valeur.
- `elec-tables status` et l'API (`GET /standards/{id}/tables`) indiquent ce qui est vérifié, manquant ou invalide.
