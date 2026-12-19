# ENGINEERING CABLE MODULE AUDIT - SCHNEIDER / NF C 15-100

## Objectif
Vérifier que le module de dimensionnement des câbles exploite correctement toutes les données du document Schneider :
- sections de câbles
- facteurs K1 à K7
- Kn / Ks
- chute de tension
- Icc aval
- choix protection
- règles TT / TN / IT
- sélectivité / filiation

## Statut actuel

| Bloc | Statut |
|---|---|
| Tables ampacité non enterrées | PARTIEL |
| Tables ampacité enterrées | PARTIEL |
| Cuivre | PARTIEL |
| Aluminium | PARTIEL |
| K1 | PARTIEL |
| K2 | PARTIEL |
| K3 | PARTIEL |
| K4 | MANQUANT |
| K5 | MANQUANT |
| K6 | PARTIEL |
| K7 | PARTIEL |
| Kn neutre chargé | PARTIEL |
| Ks symétrie câbles parallèles | PARTIEL |
| Chute de tension admissible 3/5/6/8 % | MANQUANT |
| Formules chute de tension Schneider | MANQUANT |
| Chute de tension démarrage moteur | MANQUANT |
| Calcul Icc aval | MANQUANT |
| Choix protection Icu / Ics / I²t | MANQUANT |
| Régimes TT / TN / IT | MANQUANT |
| Sélectivité / filiation | MANQUANT |
| Affichage frontend des justifications | MANQUANT |

## Décision
Ne pas considérer l'intégration Schneider comme complète tant que tous les blocs ci-dessus ne sont pas modélisés, testés et exposés.

## Source
Schneider Electric - Guide de la distribution électrique basse tension et HTA - Détermination des sections de câbles / protection des circuits.
