# Valeurs calculées et recoupées

Sans accès aux normes payantes, le moteur obtient ses valeurs par une seconde voie. Il les **calcule à partir de la physique publiée**, puis les **recoupe avec au moins deux sources gratuites et indépendantes**. Chaque valeur porte le statut « calculée et recoupée, en attente de comparaison avec la norme officielle ». Le moteur les utilise, mais elles restent marquées comme provisoires.

## Règle appliquée à chaque case, sans exception

- Une valeur calculée n'est gardée que si **au moins deux sources** donnent cette case et qu'**aucune source** n'est en désaccord. La comparaison se fait à la précision de chaque source, avec un arrondi au plus proche (0,935 donne 0,94).
- Pour une valeur qu'aucune formule ne permet de calculer (le facteur c de l'IEC 60909, par exemple), la valeur n'est gardée que si au moins deux sources la donnent à l'identique.
- Dans tous les autres cas, la case reste **vide et signalée**, avec toutes les observations. Le moteur refuse de calculer avec elle (`DisputedNormativeDataError`, code HTTP 409) tant qu'un ingénieur ne l'a pas tranchée avec la norme.

Le code est dans `engine/src/elec_engine/derivations/`. Les observations relevées dans chaque source, avec leur lien, sont dans `crosschecks/`. Elles servent uniquement à la vérification. Le rapport généré, [`REPORT.md`](../engine/src/elec_engine/derivations/REPORT.md), liste chaque case signalée. Pour reconstruire les tables, lancez `python -m elec_engine.derivations.build`. La CI échoue si une table n'est plus à jour.

## État au 18/12/2026

| Table | Méthode | Cases gardées | Cases signalées |
| --- | --- | --- | --- |
| Correction de température de l'air (réf. 30 °C) | Bilan thermique : k = √((θc − θa)/(θc − 30)) | 25 | 1 |
| Correction de température du sol (réf. 20 °C) | Même formule, référence 20 °C | 22 | 4 |
| Coefficients k de contrainte thermique | Échauffement adiabatique : k = √(Qc(β+20)/ρ20 · ln((β+θf)/(β+θi))) | 8 | 4 |
| Facteur de tension c (IEC 60909-0, éd. 2001/2016) | Consensus de sources (pas de formule possible) | 6 | 2 |

Pour toutes les cases gardées, le calcul retombe exactement sur les valeurs publiées par Schneider Electric (Electrical Installation Guide) et par Eupen.

### Cases à trancher avec la norme

1. **Température de l'air, PVC à 35 °C :** le calcul donne 0,935, arrondi à 0,94. Schneider et Eupen donnent 0,94, Nexans Benelux donne 0,93.
2. **Température du sol, 4 cases :** Nexans Benelux s'écarte de 0,01 de Schneider, d'Eupen et du calcul (PVC à 10 et 30 °C, XLPE à 30 et 45 °C). Le document Nexans ne cite aucune norme, et il s'agit peut-être d'une autre base de calcul.
3. **k pour l'aluminium sous PVC :** myElectrical imprime « 76/78 », alors que Schneider, Eupen et le calcul donnent 76 (jusqu'à 300 mm²) et 68 (au-delà). C'est probablement une coquille de myElectrical, mais la règle impose de signaler l'écart.
4. **k pour l'aluminium sous XLPE :** le calcul donne 94,55, arrondi à 95. Les trois sources donnent 94. Il faut vérifier dans la norme les constantes de l'aluminium ou la règle d'arrondi retenues.
5. **Facteur c en haute tension :** une seule source le donne. Il faut une deuxième source.

### Sources écartées, avec la raison

- Industrial Monitor Direct ne distingue pas les classes de tolérance +6 % et +10 % en basse tension.
- Le Cahier Technique Schneider n° 158 et la norme indienne IS 13234:1992 donnent les valeurs de l'IEC 909 de 1988, une édition remplacée. Ce n'est pas un désaccord, mais une autre édition.
- L'IEC 60909-0 a une 3ᵉ édition (2026), qui n'a pas pu être vérifiée.

## Étude de faisabilité : courants admissibles

Les tableaux de courants admissibles (B.52.2 à B.52.13) sont le cœur du dimensionnement. Ils viennent de l'IEC 60287 (méthode de Neher et McGrath) :

I = √((Δθ − Wd·T) / (R·T1 + n·R(1 + λ1)·T2 + n·R(1 + λ1 + λ2)·(T3 + T4)))

- **Faisable par le calcul et le recoupement :** les méthodes E et F (câbles à l'air libre) et D (enterrés). La résistance thermique extérieure T4 a des formules publiées, et la géométrie des câbles (épaisseurs d'isolant, diamètres) figure dans les catalogues gratuits des fabricants (Nexans, Prysmian, Eupen). Ces mêmes catalogues publient leurs courants admissibles, qui serviront de sources de recoupement.
- **Recoupement seulement :** les méthodes A1 à C (conduits, murs, goulottes). Leurs résistances thermiques sont empiriques, issues de rapports d'essais. Seul le consensus de plusieurs sources est possible.
- **Écarts attendus :** quelques pour cent, selon les hypothèses de géométrie. La règle reste la même : une case sur laquelle les sources ne concordent pas est signalée, jamais choisie.

Si un article payant devient nécessaire (Neher et McGrath 1957, rapports ERA), il pourra être consulté via les bases de données de votre université.
