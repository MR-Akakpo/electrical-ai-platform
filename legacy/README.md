# legacy/ — ancien code archivé (non fiable)

Ce dossier contient le travail antérieur, tel qu'il était au commit `f6be23a`. Un audit du 18 décembre 2026 l'a jugé **non fiable** : tables recopiées sans traçabilité, résultats qui s'écartent des exemples de référence, tests en échec, moteur fait de correctifs empilés.

- Il n'est **jamais** importé ni exécuté par `engine/`, `api/` ou `web/`.
- Il ne sert **que** d'inventaire des fonctions voulues.
- **Aucune valeur ne doit en être reprise.** Toute donnée est ressaisie depuis la norme source (voir `CONTRIBUTING.md`).

Il contient aussi des extraits de documents constructeurs, comme `docs/references/CA908024E_tripping_curves.pdf` et des tables Schneider. Ces contenus ne sont probablement pas redistribuables : retirez-les (y compris de l'historique Git) avant de rendre le dépôt public.
