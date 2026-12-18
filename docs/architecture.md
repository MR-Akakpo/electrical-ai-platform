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
- **`standards`** : chaque norme est un `StandardModule` enregistré dans le registre. Les modules nationaux déclarent le module qu'ils étendent. `data_status` indique honnêtement si les tables sont saisies.
- **`data`** : `load_table()` cherche une table dans le dossier donné, puis dans `ELEC_ENGINE_DATA_DIR`, puis dans les tables publiques livrées. Il refuse toute table sans source ou sans double vérification.
- **`calculations`** : fonctions pures qui renvoient des `Traced`.

## API

- `GET /health`
- `GET /standards`, `GET /standards/{id}`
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
