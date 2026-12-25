# VOLTANOUR

*[English below](#english)*

Plateforme open source de calcul pour les bureaux d'études électriques, les concepteurs et les étudiants. Elle repose sur un cœur IEC commun, auquel se branchent des normes nationales. Chaque résultat affiche sa formule et sa référence normative.

> **État.** Le cœur IEC a ses 17 tables, calculées ou recoupées entre au moins deux sources gratuites indépendantes. Les modules NF C 15-100 (3 tables) et NEC (3 tables) sont partiels, et le module BS 7671 réutilise le cœur IEC. Ces tables restent provisoires tant qu'elles n'ont pas été comparées à la norme officielle. Tant qu'une donnée n'est pas confirmée, le moteur refuse de conclure.
>
> **Calculs disponibles** : section des câbles (méthodes A1 à G, harmoniques), chute de tension, courts-circuits (IEC 60909), tenue thermique, conducteur de protection, longueurs maximales TN et IT, résistance de terre en TT, sélectivité, compensation, bilan de puissance, moteurs, photovoltaïque, piquet de terre, répartition de charge (Newton-Raphson), arc électrique (méthode de Lee à l'air libre, modèle IEEE 1584-2018 en armoire), réseau radial, note de calcul et carnet de câbles. Côté normes nationales : circuits de logement et chute de tension (NF C 15-100), Zs et chute de tension (BS 7671), intensités admissibles et choix du conducteur (NEC), éclairage de sécurité (EN 1838, NFPA 101, ERP français).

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
| `preview/` | Version en ligne sans serveur (moteur dans le navigateur) |
| `relay/` | Relais facultatif : garde la clé de l'assistant IA hors du site |
| `docs/` | Architecture et documentation |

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

## Version en ligne, sans serveur

Le dossier `preview/` produit une version faite uniquement de fichiers statiques :
le moteur Python et l'API tournent dans le navigateur du visiteur (Pyodide). Rien
n'est envoyé à un serveur, et n'importe quel hébergement de fichiers convient.
Le premier chargement reçoit environ 12 Mo : le moteur, compressé et déjà compilé par
`preview/bundle.mjs`. Pendant ce temps, les exemples de la page s'affichent avec des
réponses calculées à la construction (`preview/first-answers.mjs`).
Le site s'ouvre ensuite sans connexion (`preview/src/sw.js`) ; une nouvelle version attend
l'accord du visiteur.

Il faut Node.js, pip et Chrome (ou `CHROME_PATH`).

```bash
(cd web && npm ci) && (cd preview && npm ci --ignore-scripts)
python preview/build.py && node preview/check.mjs   # résultat dans preview/dist
node preview/check-site.mjs                          # contrôle dans Chrome : calcul, projet, PDF
```

Le workflow `azure.yml` la met en ligne sur Azure à chaque fusion dans `main` : voir
[docs/azure.md](docs/azure.md).
Pour changer de version de Pyodide ou de FastAPI, mettez à jour ensemble
`preview/package.json` et `preview/requirements.txt` (versions et empreintes figées).

## Écrans guidés : ouverts à tous

L'accueil demande « Que voulez-vous faire ? » et propose un parcours selon le
niveau. Deux écrans ne demandent aucune connaissance préalable :

- **J'ai une charge** : une seule donnée de l'appareil suffit (courant, puissance
  active, puissance apparente ou puissance utile), puis l'alimentation, la
  longueur, la pose du câble et l'origine de l'électricité en langage courant. Résultat : câble, disjoncteur et son
  pouvoir de coupure (ou celui d'un disjoncteur déjà en place, contrôlé),
  chute de tension, longueur maximale, raison de la section, comparaison avec les
  sections voisines et conseils. API : `POST /guided/circuit`.
- **Solaire autonome** : la liste des appareils et l'ensoleillement du pire mois
  donnent les panneaux, la batterie, l'onduleur, le régulateur et les câbles.
  API : `POST /guided/off-grid`.

Ce que l'utilisateur ignore est remplacé par une hypothèse prudente, toujours
affichée ; quand aucune n'est défendable (moteur monophasé, ensoleillement),
l'écran demande la donnée et dit où la lire. Les sources et les choix de la
plateforme sont listés en tête de `engine/src/elec_engine/reports/guided.py` et
de `engine/src/elec_engine/calculations/off_grid.py`.

## Projet : schéma unifilaire calculé en direct

L'écran des bureaux d'études. L'ingénieur saisit ses tableaux et ses récepteurs, ou importe
son bilan de puissance tel quel (fichier .xlsx ou CSV, ou copier-coller) : les
colonnes sont reconnues par leurs en-têtes, les unités converties (W, kW, VA,
kVA, puissance unitaire × quantité, tension 230/400 V vers phases), et les lignes
incomplètes sont signalées et corrigées dans l'aperçu, jamais devinées. La
plateforme propose le schéma
unifilaire dimensionné et le recalcule à chaque modification :

- protection de chaque départ (calibres préférentiels IEC 60898-1, disjoncteur
  réglable IEC 60947-2 au-delà de 125 A) et pouvoir de coupure requis ;
- section par courant admissible, puis relevée si la chute de tension depuis
  l'origine ou la longueur maximale protégée (TN) l'exige, en choisissant le
  câble qui économise le plus de chute par cuivre ajouté ;
- au-delà de 240 mm² par câble, câbles en parallèle (jusqu'à 8), comptés
  comme circuits groupés, avec chute de tension, Icc et longueurs maximales
  recalculés ; le nombre de câbles peut aussi être imposé ;
- PE, Icc maximal et minimal à chaque tableau (IEC 60909-0, résistances
  IEC 60228 recoupées) ;
- badge vert ou rouge par départ, corrections appliquées et points non
  vérifiés listés, jamais devinés ;
- calibre ou section imposés par l'ingénieur, duplication de départs,
  récepteurs types, sauvegarde automatique, fichier projet, carnet de câbles
  et métré des câbles (longueurs totales par type) pour Excel et note de calcul PDF du projet complet.

API : `POST /projects/design`.

## Assistant IA

Sous la barre d'outils du projet, l'assistant lit une description ou un cahier des charges (PDF, Word,
Excel) et prépare les tableaux et les départs. Chaque valeur est recherchée mot pour mot dans le document :
introuvable, elle est signalée et la ligne attend l'ingénieur. Il répond aussi aux questions sur les
résultats. Il ne calcule jamais. Une lecture simplifiée fonctionne sans IA ; la lecture complète demande une
clé personnelle (gratuite chez Google, avec des limites) ou le relais du bureau (`relay/`). Voir [docs/assistant-ia.md](docs/assistant-ia.md).

## Tables normatives sous droits

Les normes sont payantes, et leurs tables ne peuvent pas être publiées ici. Si vous détenez une norme, saisissez ses tables avec l'outil `elec-tables`, en suivant le guide [docs/saisie-des-tables.md](docs/saisie-des-tables.md) (double saisie par deux personnes, comparaison automatique). Les fichiers restent dans `local-data/`, ou dans le dossier indiqué par `ELEC_ENGINE_DATA_DIR`. Ce dossier est ignoré par Git.

## Valeurs calculées et recoupées

Sans accès aux normes payantes, certaines tables sont **calculées à partir de la physique publiée et recoupées avec au moins deux sources gratuites indépendantes** (guides Schneider Electric, catalogues de fabricants, littérature ouverte). Elles portent le statut « en attente de comparaison avec la norme officielle ». Toute case sur laquelle les sources divergent est signalée et refusée par le moteur, sauf arbitrage documenté (valeur physiquement impossible écartée, ou valeur la plus sûre retenue), avec son auteur, sa date et sa raison. Voir [docs/valeurs-calculees-et-recoupees.md](docs/valeurs-calculees-et-recoupees.md).

## Contribuer

Voir [CONTRIBUTING.md](CONTRIBUTING.md), en particulier pour ajouter la norme de votre pays.

---

## English

Open-source calculation platform for electrical design offices, designers and students. It has a common IEC core with national standards plugged on top, and every result shows its formula and normative reference.

**Status.** The IEC core has its 17 tables, computed from physics or cross-checked between at least two independent free sources; the NF C 15-100 and NEC modules are partial, and BS 7671 builds on the IEC core. All tables stay provisional until compared with the official standards, and the engine refuses to conclude on any value that is not confirmed. Calculations cover cable sizing, voltage drop, IEC 60909 short circuits, fault protection, selectivity, power factor correction, load flow, arc flash (Lee in open air, IEEE 1584-2018 model in enclosures), PV strings, emergency lighting and calculation reports. The previous code was removed: it was not reliable.

Quick start: `cp .env.example .env && docker compose up --build`, then open http://localhost:3000. See [CONTRIBUTING.md](CONTRIBUTING.md) and [docs/architecture.md](docs/architecture.md).

Licensed under the [Apache License 2.0](LICENSE).
