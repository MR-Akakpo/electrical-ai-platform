# Plateforme ouverte de calcul électrique

*[English below](#english)*

Plateforme open source de calcul pour les bureaux d'études électriques, les concepteurs et les étudiants. Elle repose sur un cœur IEC commun, auquel se branchent des normes nationales. Chaque résultat affiche sa formule et sa référence normative.

> **État : Phase 1.** Quatre tables du cœur IEC sont calculées et recoupées. Elles restent provisoires tant qu'elles n'ont pas été comparées à la norme officielle. Aucune table officielle n'est encore saisie. Tant qu'une donnée n'est pas vérifiée, le moteur refuse de conclure. L'ancien code, jugé non fiable, est archivé dans [`legacy/`](legacy/README.md) et n'est jamais appelé.

## Principes

1. **Traçabilité :** chaque valeur normative cite son document, son édition et son tableau ou article.
2. **Double vérification :** une table est saisie par une personne et contrôlée par une autre. Sinon, elle est refusée.
3. **Fail-closed :** sans donnée vérifiée, le calcul s'arrête avec une erreur explicite. Il ne prend jamais de valeur par défaut.
4. **International :** le cœur IEC (60364, 60909, 60947) est commun. Les modules nationaux s'y ajoutent : NF C 15-100, BS 7671, NEC.
5. **Ouvert :** licence Apache-2.0. Le dépôt ne contient aucun texte ni aucune table sous droits d'auteur.

## Structure

| Dossier | Rôle |
| --- | --- |
| `engine/` | Moteur de calcul en Python pur : traçabilité, unités, paramètres régionaux, normes, calculs |
| `api/` | API HTTP (FastAPI) |
| `web/` | Interface web (Next.js), en français, anglais et espagnol |
| `docs/` | Architecture et documentation |
| `legacy/` | Ancien code archivé, non fiable et jamais exécuté |

## Démarrer

En une commande, avec Docker :

```bash
cp .env.example .env
docker compose up --build
```

Ouvrez ensuite http://localhost:3000. L'API est sur http://localhost:8000/docs.

Sans Docker :

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e "engine[dev]" -e "api[dev]"
uvicorn elec_api.main:app --reload          # API sur :8000
cd web && npm ci && npm run dev               # Interface sur :3000
```

Tests : `cd engine && pytest`, `cd api && pytest`, `cd web && npm run lint && npm run build`.

## Tables normatives sous droits

Les normes sont payantes, et leurs tables ne peuvent pas être publiées ici. Si vous détenez une norme, saisissez ses tables avec l'outil `elec-tables`, en suivant le guide [docs/saisie-des-tables.md](docs/saisie-des-tables.md) (double saisie par deux personnes, comparaison automatique). Les fichiers restent dans `local-data/`, ou dans le dossier indiqué par `ELEC_ENGINE_DATA_DIR`. Ce dossier est ignoré par Git.

## Valeurs calculées et recoupées

Sans accès aux normes payantes, certaines tables sont **calculées à partir de la physique publiée et recoupées avec au moins deux sources gratuites indépendantes** (guides Schneider Electric, catalogues de fabricants, littérature ouverte). Elles portent le statut « en attente de comparaison avec la norme officielle ». Toute case sur laquelle les sources divergent est laissée vide et signalée, jamais choisie. Voir [docs/valeurs-calculees-et-recoupees.md](docs/valeurs-calculees-et-recoupees.md).

## Contribuer

Voir [CONTRIBUTING.md](CONTRIBUTING.md), en particulier pour ajouter la norme de votre pays.

---

## English

Open-source calculation platform for electrical design offices, designers and students. It has a common IEC core with national standards plugged on top, and every result shows its formula and normative reference.

**Status: Phase 0, foundation.** No normative table has been entered yet. Without verified data the engine refuses to conclude. The previous code is archived in `legacy/` and never called.

Quick start: `cp .env.example .env && docker compose up --build`, then open http://localhost:3000. See [CONTRIBUTING.md](CONTRIBUTING.md) and [docs/architecture.md](docs/architecture.md).

Licensed under the [Apache License 2.0](LICENSE).
