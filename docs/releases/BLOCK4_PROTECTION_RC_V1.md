# Bloc 4 â€” Protection Engineering

## Release Candidate

**Identifiant :** `BLOCK4_PROTECTION_RC_V1`
**Date de validation :** 25 juin 2026
**Statut :** Release Candidate validÃ©

## API

- Route canonique : `POST /engineering/protection/analysis`
- Alias historique dÃ©prÃ©ciÃ© :
  `POST /engineering/cable-sizing/protection/analysis`
- Les deux routes exposent le mÃªme contrat de rÃ©ponse.
- Le frontend utilise uniquement la route canonique.

## CapacitÃ©s validÃ©es

Le Bloc 4 couvre les protections gÃ©nÃ©rales, la coordination et la
sÃ©lectivitÃ©, les dÃ©clencheurs LI/LSI/LSIG, les DDR/RCD, la coordination
moteur, la protection transformateur, lâ€™enveloppe de dÃ©faut des groupes
Ã©lectrogÃ¨nes et les sources Ã©lectroniques de puissance
UPS/onduleur/convertisseur.

## Principe de dÃ©cision

Le moteur fonctionne en mode fail-closed. Une validation finale nâ€™est
jamais revendiquÃ©e lorsque les donnÃ©es exactes ou les preuves
constructeur requises sont absentes, incomplÃ¨tes ou incohÃ©rentes.

## QualitÃ© validÃ©e

- Tests HTTP rÃ©els : PASS
- Contrat OpenAPI : PASS
- Erreurs de validation 422 : PASS
- Lint frontend : 0 erreur, 0 warning
- Build Next.js : PASS
- TypeScript : PASS
- RÃ©gressions Phases 1 Ã  11 : PASS
- RÃ©gressions Cable Sizing : PASS
- Contrat NF2024 M2 : inchangÃ©

## TraÃ§abilitÃ©

Le manifeste immuable associÃ© est :

`docs/releases/block4_protection_rc_v1_manifest.json`

La Phase 13 nâ€™altÃ¨re aucun fichier de production. Elle ajoute uniquement
le prÃ©sent dossier de release et le test anti-dÃ©rive correspondant.

## Git

Aucun commit et aucun push ne sont rÃ©alisÃ©s automatiquement.
