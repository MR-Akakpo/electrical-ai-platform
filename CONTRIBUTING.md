# Contribuer / Contributing

Merci de votre aide. Ce projet calcule des installations électriques réelles : une erreur peut avoir des conséquences graves. Les règles ci-dessous ne sont donc pas négociables.

## Règles pour les données normatives

1. **Aucune valeur sans source.** Chaque table cite le document, l'édition et le tableau ou l'article exacts.
2. **Deux personnes.** La personne qui saisit une table n'est pas celle qui la contrôle. Les deux noms figurent dans le fichier (`verification.entered_by`, `verification.checked_by`), et le moteur refuse une table qui ne respecte pas cette règle.
3. **Pas de copie de documents sous droits.** Les tables des normes payantes ne vont pas dans le dépôt public : elles restent dans `local-data/`. Seules des données librement redistribuables peuvent aller dans `engine/src/elec_engine/data/tables/`.
4. **Pas de valeur reprise de l'ancien code.** Il a été retiré du dépôt parce qu'il n'était pas fiable ; il n'est pas une source.

## Règles pour les calculs

- Un calcul renvoie des valeurs `Traced` : valeur, unité, formule, entrées et sources.
- Un calcul est validé contre des exemples chiffrés publiés et indépendants, avec une tolérance explicite dans les tests.
- Si une donnée manque, le calcul lève une erreur (`MissingNormativeDataError`, `InvalidInputError`). Il ne devine jamais.

## Ajouter la norme de votre pays

1. Créez `engine/src/elec_engine/standards/<id>/__init__.py` et enregistrez un `StandardModule`. Indiquez `extends=IEC_CORE.id` si votre norme dérive de l'IEC 60364.
2. Décrivez dans `tables.py` les tables dont le module a besoin (`TableSpec` : axes, unité, document, référence présumée), et passez-les à `required_tables`. Les valeurs se saisissent ensuite selon [docs/saisie-des-tables.md](docs/saisie-des-tables.md).
3. Ajoutez des tests avec des cas de validation publiés pour votre norme.
4. Ouvrez une pull request. Elle doit être relue par un ingénieur qui pratique cette norme.

## Développement

```bash
pip install -e "engine[dev]" -e "api[dev]"
ruff check engine api && ruff format --check engine api
(cd engine && mypy && pytest) && (cd api && mypy && pytest)
cd web && npm ci && npx tsc --noEmit && npm run lint && npm run build
```

La CI exécute exactement ces commandes sur chaque pull request.

## Langues de l'interface

Les traductions sont dans `web/i18n/messages.ts`. Pour ajouter une langue, ajoutez son code à `locales` puis ses messages.

---

**English summary:** every normative value must cite its exact source and be checked by a second person. Copyrighted tables stay in `local-data/`, outside the repository. Nothing is taken from the removed previous code. Calculations return traced values, are validated against published worked examples, and fail closed when data is missing. To add your country's standard, register a `StandardModule` under `engine/src/elec_engine/standards/`, with tests.
