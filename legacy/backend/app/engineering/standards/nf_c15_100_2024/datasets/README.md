
# NF C 15-100-1:2024 — Zone de quarantaine des datasets

Ce dossier est réservé aux jeux de données candidats ayant passé le
contrat de validation M3B1.

Le pipeline M3B2 :

- lit un fichier JSON candidat ;
- exécute la validation fail-closed ;
- calcule son empreinte canonique SHA-256 ;
- écrit une copie canonique immuable dans `quarantine/` ;
- écrit un manifeste de traçabilité ;
- n’effectue jamais de raccordement au moteur.

Statuts possibles :

- `VALID_NON_BINDABLE`
- `VALID_BINDABLE_BUT_NOT_BOUND`

Même un dataset déclaré bindable reste non raccordé. Une phase
d’intégration distincte, contrôlée et testée, est obligatoire.

Les fichiers de quarantaine ne doivent pas être édités manuellement.
Toute nouvelle version doit être réingérée et recevoir une nouvelle
empreinte.
