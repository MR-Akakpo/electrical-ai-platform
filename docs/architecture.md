# Architecture

```
web (Next.js, FR/EN/ES)  ──HTTP──▶  api (FastAPI)  ──▶  engine (Python pur)
                                                     ├─ core        traçabilité, erreurs, unités
                                                     ├─ regional    50/60 Hz, tensions, unités, langue
                                                     ├─ standards   iec ◀─ nf_c_15_100, bs_7671 ; nec
                                                     ├─ data        tables normatives sourcées et vérifiées
                                                     └─ calculations
```

## Moteur

- **`core`** : `Source` (document, édition, localisation) et `Traced` (valeur, unité, formule, entrées, sources). Erreurs : `InvalidInputError`, `MissingNormativeDataError`, `UnverifiedDataError`.
- **`regional`** : `RegionalSettings` (fréquence, tensions nominales, système d'unités, langue). Ces réglages ne remplacent jamais une règle normative.
- **`standards`** : chaque norme est un `StandardModule` enregistré dans le registre. Les modules nationaux déclarent le module qu'ils étendent. Chaque module liste ses tables requises (`required_tables`). Son état (`not_loaded`, `partial`, `verified`) est calculé à partir des tables réellement disponibles, jamais déclaré à la main.
- **`data`** : format des tables (axes nommés avec unités, valeurs imbriquées, `null` pour une case vide), recherche exacte sans interpolation, `load_table()` (dossier donné, puis `ELEC_ENGINE_DATA_DIR`, puis tables publiques livrées). Un `TableSpec` décrit ce qu'un module attend d'une table. L'outil `elec-tables` gère la double saisie : modèle vide, validation, comparaison cellule par cellule, fusion. Voir [saisie-des-tables.md](saisie-des-tables.md).
- **`derivations`** : tables calculées par la physique (ou par consensus de sources) et recoupées avec au moins deux sources gratuites indépendantes, avec un rapport des cases signalées. Voir [valeurs-calculees-et-recoupees.md](valeurs-calculees-et-recoupees.md).
- **`calculations`** : fonctions pures qui renvoient des `Traced`.

## API

- `GET /health`
- `GET /standards`, `GET /standards/{id}` (avec la couverture des tables)
- `GET /standards/{id}/tables` (état de chaque table : vérifiée, manquante, invalide)
- `POST /calculations/design-current`

Les erreurs du moteur deviennent des réponses HTTP explicites : 422 pour une entrée invalide, 409 pour une donnée non vérifiée, 503 pour une donnée manquante. Les routeurs sont importés directement, donc un module cassé empêche le démarrage au lieu de disparaître en silence.

## Feuille de route

| Phase | Contenu |
| --- | --- |
| 0 | Socle : structure, licence, CI, Docker, interface trilingue *(ce dépôt)* |
| 1 | Référentiel normatif vérifié : cœur IEC, puis NF C 15-100, BS 7671 et NEC |
| 2 | Moteur BT : section, chute de tension, Icc max/min, contrainte thermique, protections, schémas de liaison à la terre |
| 3 | Modèle de réseau et unifilaire, projets persistés, calcul en cascade |
| 4 | IEC 60909 réseau, IEEE 1584 arc flash, load flow, harmoniques, terre, PV |
| 5 | Assistant IA (explication et vérification, jamais le calcul), notes de calcul, exports, version hors connexion |
