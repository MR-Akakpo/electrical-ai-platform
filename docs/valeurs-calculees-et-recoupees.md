# Valeurs calculées et recoupées

Sans accès aux normes payantes, le moteur obtient ses valeurs par une seconde voie. Il les **calcule à partir de la physique publiée**, puis les **recoupe avec au moins deux sources gratuites et indépendantes**. Chaque valeur porte le statut « calculée et recoupée, en attente de comparaison avec la norme officielle ». Le moteur les utilise, mais elles restent marquées comme provisoires.

## Règle appliquée à chaque case, sans exception

- Une valeur calculée n'est gardée que si **au moins deux sources** donnent cette case et qu'**aucune source** n'est en désaccord. La comparaison se fait à la précision de chaque source, avec un arrondi au plus proche (0,935 donne 0,94).
- Pour une valeur qu'aucune formule ne permet de calculer (le facteur c de l'IEC 60909, par exemple), la valeur n'est gardée que si au moins deux sources la donnent à l'identique.
- Dans tous les autres cas, la case reste **vide et signalée**, avec toutes les observations. Le moteur refuse de calculer avec elle (`DisputedNormativeDataError`, code HTTP 409) tant qu'un ingénieur ne l'a pas tranchée avec la norme.

Le code est dans `engine/src/elec_engine/derivations/`. Les observations relevées dans chaque source, avec leur lien, sont dans `crosschecks/`. Elles servent uniquement à la vérification. Le rapport généré, [`REPORT.md`](../engine/src/elec_engine/derivations/REPORT.md), liste chaque case signalée. Pour reconstruire les tables, lancez `python -m elec_engine.derivations.build`. La CI échoue si une table n'est plus à jour.

## État au 18/12/2026

| Table | Méthode | Cases gardées | Cases arbitrées |
| --- | --- | --- | --- |
| Correction de température de l'air (réf. 30 °C) | Bilan thermique : k = √((θc − θa)/(θc − 30)) | 25 | 1 |
| Correction de température du sol (réf. 20 °C) | Même formule, référence 20 °C | 22 | 4 |
| Coefficients k de contrainte thermique | Échauffement adiabatique : k = √(Qc(β+20)/ρ20 · ln((β+θf)/(β+θi))) | 8 | 4 |
| Facteur de tension c (IEC 60909-0, éd. 2001/2016) | Consensus de sources (pas de formule possible) | 6 | 2 |

Pour toutes les cases gardées, le calcul retombe exactement sur les valeurs publiées par Schneider Electric (Electrical Installation Guide) et par Eupen.

### Arbitrages (MOUHAMED, 18/12/2026, règle : en cas de doute, la valeur la plus sûre)

Chaque arbitrage est enregistré dans la table, avec son auteur, sa date, sa règle, sa raison et les observations qu'il tranche. Un arbitrage sur une case non signalée est refusé : il ne peut jamais écraser en silence des sources concordantes.

| Case | Observations | Valeur retenue | Raison |
| --- | --- | --- | --- |
| Air, PVC à 35 °C | Calcul 0,935 ; Schneider et Eupen 0,94 ; Nexans 0,93 | 0,94 | Écart de 0,01 de Nexans (aucune norme citée) traité comme un arrondi |
| Sol, PVC à 10 °C | Calcul, Schneider et Eupen 1,10 ; Nexans 1,09 | 1,10 | Idem |
| Sol, PVC à 30 °C | Calcul, Schneider et Eupen 0,89 ; Nexans 0,90 | 0,89 | Idem |
| Sol, XLPE à 30 °C | Calcul, Schneider et Eupen 0,93 ; Nexans 0,92 | 0,93 | Idem |
| Sol, XLPE à 45 °C | Calcul, Schneider et Eupen 0,80 ; Nexans 0,79 | 0,80 | Idem |
| k aluminium PVC ≤ 300 mm² | Calcul, Schneider et Eupen 76 ; myElectrical 78 | 76 | Valeur la plus basse, donc la plus sûre ; « 76/78 » pris pour une coquille |
| k aluminium PVC > 300 mm² | Calcul, Schneider et Eupen 68 ; myElectrical 76 | 68 | Idem |
| k aluminium XLPE (toutes sections) | Calcul 94,55 ; trois sources 94 | 94 | Valeur publiée, plus basse que le calcul, donc plus sûre |
| c haute tension, cmax et cmin | Une seule source : 1,10 et 1,00 | 1,10 et 1,00 | Mêmes valeurs que la moyenne tension (c identique au-dessus de 1 kV) |

À noter : pour les cinq facteurs de température, la valeur retenue n'est pas la plus basse observée. C'est celle sur laquelle le calcul, Schneider et Eupen concordent, conformément à votre décision de traiter l'écart Nexans comme un arrondi.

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

### Premier modèle validé : câbles unipolaires enterrés en trèfle

Le module `elec_engine.derivations.iec60287` calcule le courant admissible d'un circuit de trois câbles unipolaires cuivre/XLPE/PVC basse tension, posés en trèfle jointif et enterrés directement : résistance en courant alternatif (effets de peau et de proximité), résistances thermiques T1 (isolant), T3 (gaine, facteur 1,6 du trèfle) et T4 (sol, formule du trèfle avec δ = 0,630). Les constantes viennent de sources publiques nommées dans le code (Lindström, KTH 2011 ; Karlstrand et al., Jicable'23 ; buyawg pour les résistivités thermiques).

Le modèle est comparé au catalogue XLPE de Universal Cable (Malaisie), tableau 7a, aux conditions du fabricant (sol à 15 °C, 1,2 K·m/W, 0,5 m, 90 °C), avec la géométrie de ce même catalogue. Sur les 21 sections de 1,5 à 1 000 mm², l'écart va de −3,3 % à +1,3 %. La tolérance de l'essai automatique est ±5 %. Le détail section par section figure dans `engine/src/elec_engine/derivations/REPORT.md`.

Seconde source : le catalogue BICC 2025 (page 67), aux conditions de BICC (sol à 20 °C, 1,0 K·m/W, 0,5 m, 90 °C). De 16 à 630 mm², l'écart va de −3,8 % à +0,3 %, et il est inférieur à 1 % à partir de 70 mm². Ce catalogue ne relie pas dans son texte les étiquettes « Trefoil » et « Flat » à ses deux tableaux. Le tableau qui a une colonne « en conduit » est retenu comme trèfle, sur deux indices concordants. D'abord, il est le plus élevé en pleine terre et le plus bas à l'air libre, comme doit l'être le trèfle face à la nappe jointive. Ensuite, le modèle (trèfle d'un côté, nappe jointive de l'autre) colle à cette attribution et non à l'inverse. Le catalogue n'imprime pas les épaisseurs d'isolant et de gaine. Ce sont donc les valeurs nominales de l'IEC 60502-1 qui sont utilisées. Les sections de 4 à 10 mm² sont exclues de l'essai, avec la raison affichée dans le rapport : la géométrie reconstituée y est la moins fiable.

Extension à l'aluminium et troisième source (catalogue alfanar, pages 38 et 40, sol à 35 °C, 1,5 K·m/W, 0,5 m). L'aluminium est désormais validé par deux sources indépendantes : Universal Cable (écart de −1,5 % à +1,2 %, de 10 à 1 000 mm²) et alfanar (de −4,6 % à +4,5 %). Pour le cuivre, alfanar confirme le modèle à ±4,1 % jusqu'à 630 mm². Au-delà, le modèle dépasse ce catalogue de 4,9 % et 5,8 %, du côté non sûr. Le modèle n'est donc **pas validé au-delà de 630 mm²** tant que cet écart n'est pas expliqué (âme segmentée possible, non précisée par le catalogue). La page aluminium de BICC n'est pas utilisée : ses deux tableaux ne sont pas cohérents avec la page cuivre (rapport aluminium/cuivre de 0,91 au lieu d'environ 0,8).

Hypothèses à confirmer : le catalogue Universal Cable ne précise pas la disposition du tableau 7a (le trèfle est supposé), ni si 0,5 m est la profondeur de l'axe. Ce modèle ne produit encore aucun tableau normatif. Il faudra d'abord une seconde source indépendante de courants admissibles pour des câbles non armés enterrés en trèfle, puis l'extension aux conditions de référence de l'IEC 60364-5-52 (méthode D, 20 °C, 2,5 K·m/W, 0,7 m).

## Tableaux de courants admissibles, deux et trois conducteurs chargés (méthodes A1 à D2)

Les tableaux `ampacity_pvc_3_loaded` et `ampacity_xlpe_3_loaded` sont remplis par **consensus de sources gratuites** qui reproduisent l'IEC 60364-5-52 (édition 2009 et suivantes, avec D1 sous conduit et D2 en pleine terre). Une case n'est gardée que si au moins deux sources la donnent, et que toutes concordent.

| Tableau | Sources | Cases gardées | Signalées |
| --- | --- | --- | --- |
| PVC, 3 chargés | Prysmian ASEAN (tableaux 3.1 à 3.7), Eupen (§ 4.2.3), Schneider EIG (figure G20), ABB, Siemens | 213 | aucune ; 11 non tabulées |
| PVC, 2 chargés | Prysmian ASEAN (colonnes monophasées), Eupen (§ 4.2.2), ABB, Siemens | 187 | 10 non confirmées (aluminium 2,5 à 16 mm², A1 et A2 : ABB seul), 27 non tabulées |
| XLPE, 2 chargés | Prysmian ASEAN, Eupen, ABB, Siemens | 187 | Idem |
| XLPE, 3 chargés | Prysmian ASEAN, Eupen, ABB, Siemens | 187 | Idem |

Sur toutes les cases où plusieurs sources se recouvrent, aucune valeur ne diffère. Les cases signalées sont refusées par le moteur (erreur 409) tant qu'elles ne sont pas confirmées ou arbitrées. La figure G23 de Schneider (méthode D unique, ancienne édition) n'est pas utilisée. Les copies de la norme qui circulent sans autorisation ne sont pas utilisées non plus.

**Contrôle physique de la colonne D2 :** le modèle IEC 60287 (trois unipolaires en trèfle, géométrie Universal Cable, sol à 20 °C, 2,5 K·m/W, 0,7 m) retombe sur la colonne D2 XLPE à moins de 1,3 % de 16 à 300 mm² en cuivre, et à +2,5 % au plus en aluminium. Les petites sections en cuivre s'écartent jusqu'à +4,8 % à 1,5 mm². C'est attendu : la colonne D2 de la norme vise aussi les câbles multipolaires.

## Facteurs de résistivité du sol et de groupement

| Tableau | Sources | Cases gardées | Signalées |
| --- | --- | --- | --- |
| Résistivité thermique du sol (B.52.16) | Eupen, Prysmian ASEAN, Schneider EIG (figure G14) | 14 | aucune |
| Groupement enterré direct (B.52.18) | Eupen, Prysmian ASEAN, Schneider EIG (figure G18) | 54 | 1 arbitrée : 16 circuits à 0,5 m, Schneider imprime 0,38 contre 0,68 chez les trois autres (Siemens compris) |
| Groupement sous conduits enterrés (B.52.19) | Eupen, Prysmian ASEAN, Siemens | 142 | 9 non confirmées et 1 contestée (voir « Recoupement complété le 22/12/2026 ») |
| Groupement à l'air (B.52.17) | Prysmian ASEAN, Schneider EIG (figure G16), Eupen (lignes 1 et 2) | 60 | Toutes confirmées : au-delà de 9 circuits, lignes 2 à 5, la note de Schneider et d'Eupen donne la valeur à 9 circuits, que Prysmian imprime |

La figure G22 de Schneider n'est pas utilisée : elle reproduit le tableau simplifié C.52.3, et non le B.52.17. La figure G16 du même guide, qui reproduit le B.52.17, est utilisée. Aucune valeur ne diffère entre les sources, là où elles se recouvrent.

## Chute de tension (IEC 60364-5-52, annexe G)

- **Calcul générique** (`elec_engine.calculations.voltage_drop`) : ΔU = b · I · L · (R cos φ + X sin φ). Il retrouve les valeurs en V/A/km et les exemples chiffrés du guide Schneider (figures G29 à G32).
- **Vérification IEC** (`elec_engine.standards.iec.voltage_drop`) : R = ρ1 / S, X = λ = 0,08 mΩ/m, résultat comparé au tableau G.52.1.
- **ρ1** : 0,0225 Ω·mm²/m (cuivre) et 0,036 Ω·mm²/m (aluminium), donnés par Prysmian et cabledatasheet.com. Le guide Schneider utilise une autre convention (23,7 Ω·mm²/km, issue de l'IEC 60909-0) ; il n'est donc pas comparé sur ce point.
- **Limites** : 3 % (éclairage) et 5 % (autres usages) sur réseau public, 6 % et 8 % sur poste privé. Deux sources concordent (Schneider, figure G27, et cabledatasheet.com).
- **Non appliqué** : la tolérance de +0,005 % par mètre au-delà de 100 m (au plus +0,5 %). Une seule source gratuite la donne.

## Courts-circuits (IEC 60909-0) : courant triphasé maximal

- **Calcul** (`elec_engine.calculations.short_circuit`) : réseau amont, transformateur avec facteur KT, câbles ; I"k3, κ et ip.
- **Exemple officiel retrouvé :** l'exemple basse tension de l'IEC TR 60909-4 (clause 3), tel que reproduit par [ieccalc.com](https://ieccalc.com/content/articles/guide-short-circuit-iec-60909).
  - Impédances intermédiaires et KT = 0,975 retrouvés au millième.
  - Au jeu de barres A : 22,18 kA, κ = 1,471, ip = 46,15 kA.
  - Au point F1 : 21,24 kA, κ = 1,438, ip = 43,19 kA.
- **Second exemple indépendant :** [ECalPro](https://ecalpro.com/blog/short-circuit-calculation-iec-60909-walkthrough), transformateur de 1000 kVA. Le calcul retrouve 18,21 kA, κ = 1,325 et ip = 34,1 kA.
- **Version IEC** (`elec_engine.standards.iec.short_circuit`) : les facteurs c viennent du tableau recoupé.
- **Courants minimaux :**
  - facteur cmin du tableau recoupé et niveau minimal du réseau amont ;
  - câbles à la température de fin de défaut, R = [1 + 0,004 (θe − 20)] · R20 ;
  - le coefficient 0,004 vient de Phase to Phase, et il est cohérent avec les coefficients physiques donnés par Eupen (0,00393 pour le cuivre, 0,00403 pour l'aluminium) ;
  - KT garde cmax.
- **Défaut phase-terre :** I"k1 = √3 · c · Un / |Z1 + Z2 + Z0|. Le calcul retrouve 24,08 kA sur le cas TS-1 d'ieccalc.com. Les impédances homopolaires restent des données d'entrée, car elles dépendent du schéma de terre et du chemin de retour.
- **Pas encore couvert :** les défauts biphasés, l'apport des moteurs et les réseaux maillés.

## Pose à l'air libre : méthodes E, F et G

Deux tableaux nouveaux (PVC et PR/EPR), sept dispositions chacun : E multiconducteur 2 ou 3
conducteurs chargés, F unipolaire jointif (2 chargés), en trèfle ou en nappe jointive
(3 chargés), G unipolaire espacé en nappe horizontale ou verticale. Sections 1,5 à 630 mm².

- Sources : Eupen (§4.2.4 PVC et §4.2.5 PR) et Prysmian ASEAN (tableaux 3.9 à 3.11).
  Les deux concordent sur **toutes** les valeurs : 182 cases retenues par tableau.
- Aluminium 16 mm² en méthode E : Prysmian commence à 25 mm², mais Eupen et ABB (tableau 8,
  p. 40) donnent la même valeur. Les 184 cases retenues par tableau comprennent cette section.
- Dimensionnement : `select_section` accepte E, F et G. Un groupement en E ou F prend les
  lignes 1, 4 ou 5 du tableau B.52.17 (chemin de câbles perforé, échelle, corbeau). Ce
  tableau simplifié est retenu volontairement : pour des circuits unipolaires il est plus
  prudent que les tableaux détaillés B.52.20 et B.52.21, pas encore recoupés. Un groupement
  de câbles espacés (G) est refusé pour la même raison.

## Arbitrages délégués, révisés le 20/12/2026

MOUHAMED avait délégué ces choix (« utilise ton expertise la plus avancée pour faire des choix fiables »), puis demandé de tout trancher par tous les moyens justifiables avant validation. La révision a réduit les 22 arbitrages délégués à 5 :

- **17 cases ne demandent plus d'arbitrage**, parce que les sources concordent une fois correctement lues :
  - Groupement à l'air, lignes 2 à 5, à 12, 16 et 20 circuits (12 cases) : Schneider et Eupen ne laissent pas ces cases vides par manque de donnée. Leur propre note donne la valeur, celle de 9 circuits (« pas de réduction supplémentaire au-delà de neuf circuits »). Prysmian l'imprime, et le support Schneider la confirme jusqu'à 20 circuits pour les échelles à câbles. Les cases sont donc relevées avec la valeur dictée par la note, et le consensus suffit.
  - Courant admissible PVC 3 chargés, aluminium 16 mm², méthodes B1 à D2 (5 cases) : Prysmian n'a aucun câble aluminium de 16 mm². Ce catalogue ne couvre donc pas cette ligne, et elle n'est plus relevée comme une case vide. Eupen et Schneider concordent.
- **5 arbitrages restent**, chacun avec 3 ou 4 sources concordantes contre une source dont l'erreur est démontrée :

| Cases | Valeur retenue | Raison |
| --- | --- | --- |
| Groupement enterré, 16 circuits à 0,5 m | 0,68 | Eupen, Prysmian et Siemens (document SIMARIS, tableau A.6) donnent 0,68. Le 0,38 de Schneider casse sa propre colonne (0,71 à 12 circuits, 0,66 à 20) et reprend la valeur de la colonne voisine « un diamètre » : c'est une erreur de recopie. |
| NEC, cuivre 90 °C en 2/0, 3/0 et 4/0 | 195, 225, 260 A | Omni Cable, le commentaire de Mike Holt sur le NEC 2026, MDP Electrical et l'édition 1996 concordent. Schneider imprime exactement sa propre colonne 60 °C (145, 165, 195 A), une colonne décalée à la recopie, physiquement impossible puisque inférieure à la colonne 75 °C. |
| NEC, cuivre 75 °C en 2000 kcmil | 665 A (au lieu de 655 A) | Omni Cable et Inch Calculator, indépendants, donnent 665 A et concordent sur la ligne voisine (1750 kcmil). Le seul écart vient du bulletin Schneider, dont trois erreurs de recopie sont démontrées dans le même tableau. Le doute qui justifiait la valeur basse est levé. |

**Validation humaine.** Les 5 arbitrages délégués ont été validés le 20/12/2026 par M R AKAKPO, Ingénieur en Génie Electrique. Chaque arbitrage délégué peut recevoir un champ `validation` (nom, qualité, date), que seule la personne qui valide remplit. Le rapport de recoupement indique « validation humaine en attente » tant qu'il est vide. Les 11 arbitrages décidés directement par MOUHAMED (valeur la plus sûre) sont signalés comme tels.

**Méthodes A1 et A2 confirmées le 21/12/2026.** Le manuel ABB *Electrical installation handbook, Electrical devices* (1SDC010001D0202, tableau 8, p. 38 du manuel) donne les méthodes A1 et A2 pour le PVC et le PR (XLPE), cuivre et aluminium, 2 et 3 conducteurs chargés. Il concorde avec Prysmian sur les 200 cases communes, avec Schneider sur les 52 cases PVC communes, sans aucun écart. Ainsi :
- les méthodes A1 et A2 en PR (XLPE), jusque-là à source unique, sont confirmées (52 cases par tableau) ;
- l'aluminium 16 mm² en A1 et A2 PVC est confirmé par Schneider et ABB.

**Recoupement complété le 22/12/2026.** 106 cases de plus sont confirmées par au moins deux sources libres indépendantes, et 47 restent refusées au lieu de 137 :
- **Aluminium 16 mm²**, méthodes B1, B2, C et E : Eupen et ABB ; méthodes D1 et D2 : Eupen et Siemens (document SIMARIS, tableaux A.1 et A.2).
- **Aluminium 2,5 à 10 mm², PVC 3 chargés** : ABB et Schneider (A1 à C), Siemens et Schneider (D1). Ces valeurs sont conservées pour référence. La plateforme ne propose jamais d'aluminium sous 10 mm² : c'est un choix de prudence, pas un minimum normatif, car aucune source libre ne donne la résistance de ces âmes.
- **Conduits enterrés**, 10 à 19 circuits : Eupen et Siemens (tableau A.5).
- **Logements** : VMC, chauffe-eau, cuisson triphasée, borne 32 A et 8 points lumineux (voir le module NF C 15-100).

Prysmian n'a pas d'aluminium sous 25 mm² : ses lignes absentes ne sont pas comptées comme des cases vides. Les documents Siemens, Hager, ABB France et FFIE ont été lus à travers leur texte extrait ; les cellules dont l'alignement était douteux n'ont pas été utilisées.

**Cases laissées refusées, que seules une autre source libre ou la norme officielle peuvent trancher (47) :**
- **Aluminium 2,5 à 16 mm² en A1 et A2** (PVC 2 chargés, XLPE 2 et 3 chargés) : 30 cases, ABB seul.
- **Conduits enterrés** : 10 cases. Conduits jointifs pour câbles unipolaires (10, 11, 13 à 15 et 17 à 19 circuits) et 14 circuits à 1,0 m en multiconducteur : Eupen seul. 14 circuits à 1,0 m en unipolaire : 0,83 chez Eupen, 0,84 chez Siemens.
- **Résistance de l'aluminium de 1,5 à 6 mm²** : 4 cases, aucune source.
- **NEC, température ambiante élevée** : 3 cases, une seule source.

## Protection des personnes en schéma TN : longueur maximale protégée

- **Méthode conventionnelle** (`elec_engine.calculations.fault_protection`) : Lmax = 0,8 · U0 · Sph / (ρ · (1 + m) · Ia). ρ vaut 0,023 Ω·mm²/m en cuivre et 0,037 en aluminium. La résistance est majorée de 15, 20 et 25 % pour 150, 185 et 240 mm².
- **Deux sources concordantes :**
  - le guide Schneider (figures F23 à F28 et exemple du chapitre G) ;
  - le guide technique Hager, chapitre K (tableaux I3, I5 à I7).
- **Résultats :** le moteur retrouve les longueurs des tableaux pour les courbes B et C (12 cas testés).
- **Courbe D :**
  - Hager tabule à 20 In, et le moteur retrouve ses longueurs.
  - Les tableaux Schneider supposent environ 14 In, ce qui donne des longueurs plus grandes.
  - 20 In est retenu : c'est la limite haute de la plage de déclenchement de l'IEC 60898-1, donc la valeur la plus sûre.
- **Une seule source (Schneider) :** la majoration au-delà de 120 mm². Elle est appliquée parce qu'elle raccourcit la longueur, du côté sûr.
- **Pas encore couvert :** les fusibles, qui demandent leurs courbes temps-courant.

## Sélectivité entre disjoncteurs (à partir des réglages)

Module `calculations/selectivity.py`, point d'API `/calculations/selectivity`. Chaque règle a
au moins deux sources gratuites et indépendantes :

| Règle | Valeur retenue | Sources |
| --- | --- | --- |
| Zone de surcharge | Ir amont / Ir aval ≥ 1,6 | Schneider Cahier Technique 201 p. 4 ; Legrand, guide « Coordination » p. 7 |
| Sélectivité ampèremétrique | seuil maxi aval (tolérance comprise) < seuil mini amont ; limite = seuil mini amont | CT 201 p. 6 et 12 ; ABB QT1 p. 8 ; Legrand p. 7 |
| Sélectivité chronométrique | écart de temporisation ≥ 100 ms ; limite = seuil instantané amont, ou Icw s'il est désactivé | CT 201 p. 10, 13, 19-21 ; ABB QT1 p. 28 ; guide Schneider « Coordination between circuit-breakers » |
| Tolérance du déclencheur instantané | ± 20 % (IEC 60947-2, 7.2.1.2.4 a) | rapports d'essais publiés ; reproduction de la norme |
| Disjoncteurs IEC 60898-1 | bande entière : B 3-5, C 5-10, D 10-20 × In | déjà recoupé (longueur max TN) |

Choix les plus sûrs, faits sur délégation :

- **Pas de 100 ms au lieu de 50 ms.** ABB admet 50 ms plus les tolérances pour les disjoncteurs
  en boîtier moulé. Le pas de 100 ms est commun aux deux sources.
- **± 20 % par défaut sur le court-retard.** La norme laisse cette tolérance au constructeur
  (souvent ± 10 %). La valeur réelle du constructeur peut être saisie.
- **Seuil court-retard amont trop bas.** S'il n'est pas au-dessus de la bande aval, la limite est
  ramenée à ce seuil, car l'aval peut encore être dans sa zone thermique lente.
- **Au-delà du seuil amont, le moteur ne devine rien.** La sélectivité énergétique et la
  filiation reposent sur les tableaux d'essais des constructeurs. Une limite issue d'un tel
  tableau peut être saisie (`tested_limit_a`). Elle n'est retenue que si elle est plus haute.

## Fusibles gG (IEC 60269)

- **Surcharge** : un fusible gG de 16 A ou plus a un courant conventionnel de fusion
  If = 1,6 In. La condition I2 ≤ 1,45 Iz donne Iz ≥ 1,6 In / 1,45 (k3 = 1,10).
  - Sources : guide Schneider, « Practical values for a protective scheme » (k3 = 1,10), et
    catalogue Schneider CA908036E, p. 2 ; guide VIOX sur l'IEC 60269 (If = 1,6 In).
  - Le choix de section accepte désormais les fusibles gG à partir de 16 A.
- **Fusibles de moins de 16 A** : refusés. If = 1,9 In entre 4 et 16 A n'a qu'une source
  gratuite.
- **Sélectivité entre fusibles gG** : rapport des calibres ≥ 1,6. Sources : Siemens,
  « Fuse information » p. 4 ; Legrand, fiche F00189EN p. 1.
- **Pas encore couvert** : les zones temps-courant (« gates ») et la protection des personnes
  par fusible. Aucune source gratuite lisible ne donne les valeurs de façon fiable pour
  l'instant.

## Bilan de puissance et compensation de l'énergie réactive

Ces calculs n'utilisent aucun tableau : ils découlent de la théorie des circuits.

- **Compensation** :
  - puissance réactive à installer : Qc = P (tan φ1 − tan φ2) ;
  - le courant varie comme cos φ1/cos φ2, et les pertes Joule comme son carré ;
  - rang de résonance parallèle batterie/réseau : h0 = √(Scc/Qc).
  - Ces formules sont vérifiées par rapport au guide Schneider (chapitre L).
- **Bilan de puissance** :
  - somme vectorielle de P et Q, niveau par niveau (groupes imbriqués) ;
  - facteurs ku et ks saisis par le concepteur. Aucun tableau de ks n'est imposé tant que deux
    sources gratuites n'en concordent pas ;
  - transformateur choisi dans la série R10 (ISO 3, utilisée par l'IEC 60076-1) de 25 à
    3150 kVA, avec une réserve au choix.

## Moteurs : courant nominal et creux de tension au démarrage

- **Courant nominal** : In = Pn / (√3 U η cos φ).
- **Creux au démarrage direct** : ΔU/U = √3 Id (R cos φd + X sin φd) / U. C'est la même
  projection que pour la chute de tension en régime (annexe G), appliquée au courant de
  démarrage. On peut ajouter le courant des autres charges pour obtenir le creux vu au
  tableau.
- **Données du moteur** (Id/In, cos φd, η) : prises sur la fiche du constructeur. Le moteur
  n'en suppose aucune.
- **Limite de creux** : laissée au concepteur. Les guides gratuits ne s'accordent pas sur une
  valeur unique.

## Schémas IT et TT

- **IT, second défaut** (méthode conventionnelle) :
  - neutre non distribué : Lmax = 0,8 √3 U0 Sph / (2 ρ k_R (1+m) Ia) ;
  - neutre distribué : Lmax = 0,8 U0 S1 / (2 ρ k_R (1+m) Ia) ;
  - dans les deux cas, m = Sph/SPE.
  - Sources : guide Schneider « IT system - Implementation of protections » (fig. F39 et
    F40 ; facteurs 0,86 et 0,50 sur les tableaux TN pour m = 1, retrouvés par le test) et
    Cahier Technique 178, § 3.2.
  - Les deux sources viennent du même éditeur. Les formules découlent aussi de la boucle de
    défaut à travers deux circuits.
  - Avec un neutre réduit, m = Sph/SPE (convention du guide) est plus prudent que la boucle
    réelle. C'est la valeur retenue.
- **TT** : RA ≤ 50 V / IΔn, ou 25 V pour les installations temporaires, agricoles et
  horticoles. Sources : guide Schneider « TT system - Principle » ; ABB, guide technique des
  dispositifs différentiels (2015).

## Harmoniques de rang 3 (annexe E, tableau E.52.1)

- Tableau recoupé : guide Schneider, fig. G67, et A. Baggini (Université de Bergame,
  Leonardo Energy). Les mêmes quatre bandes et facteurs : 1 et 0,86 sur le courant de phase,
  0,86 et 1 sur le courant de neutre. Les 17 tableaux IEC requis sont désormais tous présents.
- **Choix de section** : jusqu'à 33 %, sur le courant de phase ; au-delà, sur le courant de
  neutre IN = 3 h I.
  - IN est calculé avec In, plutôt qu'avec IB : un peu plus grand, donc plus sûr.
  - Sur une limite de bande (15, 33, 45 %), les deux bandes sont vérifiées et la plus grande
    section est retenue.
- **Écart avec l'exemple du guide Schneider** (37 A, méthode C, PVC, cuivre) : les étapes sont
  identiques (43 A, 51,6 A, 55,5 A). À 50 %, le guide lit 16 mm² sur sa propre figure de
  capacités. Avec la valeur recoupée de 57 A pour 10 mm², 55,5 A tient en 10 mm². Le test le
  documente.

## Photovoltaïque : tension maximale de chaîne et protection des chaînes

- **Tension maximale** : Uoc,max = Ns · Uoc,STC · (1 + βUoc (Tmin − 25)). Les données viennent
  de la fiche du module (physique, sans tableau).
- **Calibre de la protection de chaîne** : 1,5 Isc,MOD < In < 2,4 Isc,MOD, et
  In ≤ IMOD_MAX_OCPR.
  - Sources : guide Schneider (citant l'IEC 60364-7-712:2017, 712.433.1.101.2) et GSES
    (AS/NZS 5033:2014). Les deux concordent.
- **Quand protéger** : les sources divergent.
  - Le guide Schneider demande une protection si 1,35 IRM < (Np − 1) Isc.
  - L'AS/NZS 5033:2014 la demande si (Np − 1) Isc > IMOD_MAX_OCPR.
  - Le second critère, plus strict, est retenu : il exige une protection dans tous les cas où
    le premier l'exige.
- **Pas encore couvert** : le choix de section des câbles de chaîne, car les éditions diffèrent
  sur le facteur appliqué à Isc.

## Note de calcul d'un circuit (livrable)

`reports/circuit_note.py`, point d'API `/calculations/circuit-note`. La note enchaîne les
vérifications du moteur sur un circuit :

1. IB ≤ In ;
2. section par courant admissible, avec tous les facteurs ;
3. chute de tension depuis l'origine (amont + circuit), par rapport au tableau G.52.1 ;
4. contrainte thermique en court-circuit, k²S² ≥ I²t (tableau 43A recoupé) ;
5. longueur maximale protégée en TN.

Elle produit un tableau en Markdown (français ou anglais) : valeur, exigence et verdict pour
chaque ligne, puis la liste des sources. La note ne calcule rien de plus que les
vérifications elles-mêmes.

## Réseau radial : courts-circuits et chute de tension à chaque tableau

`reports/network.py`, point d'API `/calculations/network`. À partir d'un transformateur et de
liaisons tableau par tableau, le moteur donne pour chaque tableau :

- I"k3 max et ip, câbles à 20 °C ;
- I"k3 min (cmin, niveau minimal du réseau amont, câbles à la température de fin de défaut) ;
- la chute de tension de chaque liaison, avec R à la température de service (70 °C PVC,
  90 °C PR), et la chute cumulée depuis l'origine.

Le réseau ne fait qu'enchaîner les calculs IEC 60909 et de chute de tension déjà validés. Le
tableau principal du test retrouve l'exemple de l'IEC TR 60909-4 (21,24 kA). Un réseau maillé,
un tableau alimenté deux fois ou une boucle sont refusés.

## Section des conducteurs de protection (IEC 60364-5-54)

- **Méthode simplifiée** (tableau 54.2, PE de même métal) : S ≤ 16 → SPE = S ; 16 < S ≤ 35 → 16 ;
  S > 35 → S/2. Le résultat est arrondi à la section normalisée supérieure (95 → 50 mm²).
  Sources : guide Schneider, fig. G58 ; TLC Direct, § 5.4.4 (BS 7671).
- **Méthode adiabatique** : SPE ≥ √(I²t)/k.
  - Couverte pour un PE incorporé à un câble multiconducteur. Son k est celui des conducteurs
    actifs (tableau 43A recoupé, identique à la colonne « multiconducteur » de la fig. G60).
  - Pas couverte pour un PE séparé : ses valeurs de k n'ont qu'une source gratuite.

## Carnet de câbles

`reports/cable_schedule.py`, point d'API `/calculations/cable-schedule`.

- Une ligne par circuit, issue de sa note de calcul : mode de pose, âme, isolant, section, PE,
  longueur, IB, In, Iz, chute cumulée, verdict et vérifications en défaut.
- Le PE est celui saisi, ou à défaut la section donnée par la méthode simplifiée.
- Un circuit refusé (donnée non recoupée, hors domaine) reste dans le carnet avec la raison :
  il n'est jamais retiré en silence.
- Export CSV, lisible par un tableur.

## Prise de terre : piquet vertical

- **Formule de Dwight (1936)** : R = ρ/(2πL) · (ln(4L/a) − 1), avec L la longueur et a le rayon
  du piquet. Sources : FHWA, *Traffic Detector Handbook*, annexe N § 3.1 ; EEPower.
- Le résultat se compare à la limite TT RA ≤ 50 V/IΔn (point d'API `/calculations/earth-rod`).
- **Résistivité du sol** : celle mesurée par le concepteur (méthode de Wenner). Aucune valeur
  type n'est supposée.
- **Pas encore couverts** : plusieurs piquets, les conducteurs horizontaux et les mailles. Leurs
  formules n'ont qu'une source gratuite pour l'instant.

## Écoulement de charge (Newton-Raphson)

`calculations/load_flow.py`, point d'API `/calculations/load-flow`.

- **Méthode** : forme polaire, jacobien complet.
- **Modèle** : modèle en π des lignes ; transformateurs à rapport et déphasage côté « from »
  (convention IEEE CDF et MATPOWER) ; nœuds bilan, PV et PQ ; shunts.
- **Validation** : cas IEEE 14 nœuds (archive de l'Université de Washington). Le moteur converge
  en 4 itérations.
  - Écart avec la solution publiée : au plus 0,0015 p.u. et 0,02°. C'est l'écart connu de la
    solution d'origine de 1962 ; recalculé sur les mêmes données, le nœud 4 bouge de
    0,0013 p.u.
  - Pertes : 13,39 MW.
- **Limites de puissance réactive des générateurs** : pas encore appliquées. Le Q de chaque
  nœud PV est donné pour que le concepteur le vérifie.

## Arc électrique : méthode de Lee (arcs à l'air libre seulement)

- **Formule** : E = 5,12·10⁵ · V · Ibf · t / D², en cal/cm² (V en kV, Ibf en kA, t en s, D en
  mm).
- **Écart d'unité entre sources** : ABB donne cette constante en cal/cm², la source DEV
  Community en J/cm², soit un facteur 4,184. La lecture en cal/cm², qui donne l'énergie la plus
  élevée, est retenue.
- **Domaine** : d'après l'OSHA (29 CFR 1926, sous-partie V, annexe E, tableau 3), la méthode
  de Lee est acceptable pour un arc à l'air libre jusqu'à 15 kV, et non pour un arc triphasé en
  enveloppe.
  - Les arcs en enveloppe (tableaux, armoires) relèvent de l'IEEE 1584-2018 : voir la section
    suivante. La méthode de Lee continue de les refuser.
- **Limite de la zone d'arc** : l'énergie seuil est saisie par le concepteur. Le moteur
  n'impose aucune valeur par défaut.

## Arc électrique en armoire : modèle IEEE 1584-2018 (ajouté le 21/12/2026)

- **Origine des coefficients, affichée dans chaque résultat** : ils ne viennent pas de la norme
  elle-même (payante, non utilisée). Ce sont les transcriptions publiées par deux bibliothèques
  libres indépendantes sous licence MIT :
  - jgrimard/arc-flash-calculator, version 1.0.2 ;
  - sramharack/OpenArcs (paquet arc_flash_studio).
- **Recoupement des coefficients (tableaux 1, 3, 4, 5 et 7)** : 360 coefficients sur 363 sont
  identiques dans les deux bibliothèques.
- **Les 3 écarts** ont été tranchés par une troisième source indépendante : les 144 000
  résultats de référence du tableur de calcul IEEE 1584-2018, publiés avec
  arc-flash-calculator. Une seule lecture de chaque coefficient les reproduit, et c'est elle qui
  est retenue :
  - tableau 1, VCBB 600 V, k6 = −5,767·10⁻⁹ (OpenArcs : −5,567·10⁻⁹) ;
  - tableau 1, VCBB 2 700 V, k3 = −0,0125 (OpenArcs : −0,01215) ;
  - tableau 7, VCB peu profonde, b2 = −0,02556 (OpenArcs : −0,025556).
- **Tableau 2 (variation du courant d'arc)** : seule OpenArcs le donne.
  - Pour VCB, VCBB, HCB et VOA, il reproduit les courants d'arc réduits des 144 000 résultats de
    référence à 10⁻¹⁵ près : deux sources concordent.
  - Pour HOA, il ne les reproduit pas : les résultats de référence impliquent k6 = −0,1599 là où
    OpenArcs donne −0,15999. Ce coefficient est contesté, donc **la configuration HOA est
    refusée** (erreur 409) au lieu d'être estimée.
- **Validation du calcul** : sur les 115 200 cas de référence hors HOA (576 000 valeurs :
  Iarc, Iarc,min, énergie aux deux courants, distance de sécurité), l'écart relatif maximal est
  de 7·10⁻¹⁵. Un échantillon de 1 000 cas est rejoué à chaque test. L'exemple de l'annexe D.1
  (4,16 kV, 15 kA, VCB) est aussi retrouvé : Iarc = 12,979 kA, CF = 1,284, E = 12,152 J/cm².
- **Domaine refusé hors limites du modèle** : 208 V à 15 kV ; Ibf de 0,5 à 106 kA jusqu'à
  600 V, de 0,2 à 65 kA au-delà ; écart entre conducteurs de 6,35 à 76,2 mm jusqu'à 600 V, de
  19,05 à 254 mm au-delà ; distance de travail d'au moins 305 mm.
- **Données du concepteur, sans valeur par défaut** :
  - la configuration des électrodes, l'écart et les dimensions de l'enveloppe ;
  - les deux durées d'arc, lues sur la courbe de la protection, à Iarc et à Iarc,min.
- **Cas dimensionnant** : le moteur retient l'énergie la plus élevée des deux cas. Sans la
  durée à Iarc,min, le cas du courant réduit est signalé comme non vérifié, car une protection
  plus lente à ce courant peut donner l'énergie la plus forte. Une durée de plus de 2 s est
  signalée.
- **Distance de sécurité** : calculée à 1,2 cal/cm² (5,0 J/cm²), seuil de la brûlure au second
  degré, comme dans le modèle.

## Arc électrique sur chaque tableau du projet (ajouté le 22/12/2026)

- **Principe** : pour chaque tableau où le concepteur l'active, le moteur applique le modèle
  IEEE 1584-2018 de la section précédente. Il reprend :
  - l'Icc maximal et l'Icc minimal déjà calculés pour ce tableau ;
  - la tension à vide du transformateur, qui est la tension Voc du modèle.
- **Les deux Icc** : le moteur calcule l'arc à l'Icc maximal et à l'Icc minimal, et retient
  l'énergie la plus forte. À l'Icc minimal, l'arc est plus faible, mais la protection peut être
  plus lente.
- **Durées de coupure déduites, seulement quand c'est fiable** : une durée laissée vide est
  bornée à 0,1 s si deux conditions sont réunies :
  - le tableau est protégé par un disjoncteur modulaire de courbe B ou C ;
  - le courant d'arc dépasse le seuil de déclenchement instantané (5 In en courbe B, 10 In en
    courbe C).
- **Sources de la borne de 0,1 s** (IEC 60898-1, 9.10.2 : déclenchement en moins de 0,1 s) :
  un rapport d'essai de type publié par un laboratoire, et le catalogue Eaton.
  - La borne est un maximum, donc l'énergie obtenue est majorée.
  - En courbe D (20 In), une seule source gratuite a été trouvée : aucune durée n'est déduite.
- **Disjoncteurs réglables** (IEC 60947-2) et courants d'arc sous le seuil instantané : la durée
  doit être lue sur la courbe de la protection.
  - Sans elle, l'arc de ce tableau n'est pas calculé, et le moteur indique le courant d'arc
    auquel lire la durée.
  - Le reste du schéma reste calculé.
- **Valeurs typiques par type d'équipement** : écart entre conducteurs et distance de travail,
  repris là où les deux bibliothèques libres concordent.
  - Tableau BT de puissance : 32 mm et 609,6 mm.
  - Tableau divisionnaire ou armoire de commande moteurs : 25 mm et 455 mm.
  - Boîte de jonction : 13 mm et 455 mm.
  - Entre 455 et 457,2 mm, la distance la plus courte (donc la plus sûre) est retenue.
  - Les dimensions d'armoire typiques diffèrent entre les deux bibliothèques : elles restent à
    saisir.
- **Livrables** : l'énergie figure sur le schéma unifilaire, dans le panneau du tableau et dans
  un tableau dédié de la note de calcul. L'origine des coefficients y est rappelée.

## Groupe électrogène de secours (ajouté le 22/12/2026)

- **Données du constructeur, sans valeur par défaut** :
  - le tableau secouru ;
  - la puissance du groupe ;
  - son courant de court-circuit permanent, en multiple de In (il dépend du système
    d'excitation) ;
  - en option, la réactance subtransitoire x"d.
- **Charge du groupe** : le courant d'emploi foisonné du tableau secouru doit rester inférieur
  ou égal au courant assigné du groupe, In = S / (√3 · Un).
- **Icc minimal sur groupe**, en chaque point en aval du tableau secouru :
  Ik3 = cmin · Un / (√3 · (|Zs| + |Σ Zcâbles|)).
  - Zs = Un / (√3 · Ik permanent) est l'impédance de source du groupe.
  - Les câbles sont pris chauds.
  - Les modules sont additionnés : cela ne peut que diminuer le courant, quel que soit le
    rapport R/X du groupe. C'est donc une borne sûre.
- **Déclenchement sur groupe** : pour chaque circuit triphasé en aval, le moteur vérifie que
  Ik2 = √3/2 · Ik3 atteint le seuil de déclenchement instantané Ia de sa protection.
  - Sur un alternateur synchrone, le courant biphasé permanent n'est pas inférieur à cette
    valeur.
  - C'est souvent le point faible des installations secourues : un départ conforme sur le
    réseau peut ne plus déclencher instantanément sur le groupe.
- **Non vérifié, et signalé comme tel** :
  - le défaut phase-neutre sur le groupe, qui demande les réactances homopolaire et inverse de
    la fiche constructeur ;
  - les pouvoirs de coupure en secours, si l'Icc subtransitoire du groupe (In/x"d) dépasse celui
    du réseau.

## Projet complet en NF C 15-100 (ajouté le 22/12/2026)

- **Choix de la norme du projet** : IEC 60364 ou NF C 15-100, dans l'alimentation. La norme
  figure dans le cartouche de la note de calcul et dans la comparaison d'indices.
- **Ce qui ne change pas** : la NF C 15-100 reprend les intensités admissibles, les facteurs de
  correction, les temps de coupure et la section du PE de la CEI 60364. Le moteur garde donc le
  cœur IEC recoupé pour ces calculs, sans nouvelle valeur.
- **Chute de tension** : les limites viennent du tableau 52W de la NF C 15-100, avec ses deux
  sources libres. Elles sont identiques à celles du tableau G.52.1 de la CEI :
  - réseau public : 3 % pour l'éclairage, 5 % pour les autres usages ;
  - poste privé : 6 % et 8 %.
- **Circuits de logement (partie 7-771)** : pour chaque départ, l'ingénieur peut choisir le type
  de circuit et donner son nombre de points. Les trois tables recoupées ci-dessous s'appliquent
  alors au projet :
  - la section minimale est un plancher du dimensionnement : la plateforme ne propose jamais
    moins ;
  - le calibre maximal est vérifié ; un départ dont le courant d'emploi dépasse ce calibre est
    déclaré non conforme, il faut le scinder ;
  - le nombre de points est vérifié ; s'il manque, il est signalé à renseigner.
- **Refus** : une limite que les deux sources ne confirment pas n'est pas vérifiée et apparaît
  comme telle. Un circuit de logement n'est accepté que dans un projet en NF C 15-100.

## Transformateurs identiques en parallèle (ajouté le 22/12/2026)

- **Données** : l'ingénieur indique le nombre de transformateurs identiques en parallèle (1 à 4)
  et le nombre minimal qui reste en service dans le mode de marche le plus défavorable, par
  exemple un transformateur en maintenance.
- **Méthode (physique, sans nouvelle valeur)** : n transformateurs identiques en parallèle
  équivalent à un seul de puissance n·Sr et de pertes n·PkrT.
  - Leurs tensions uk et uR sont inchangées, donc ZT et RT sont divisés par n.
  - Un test vérifie que 2 × 630 kVA donne exactement les mêmes courants qu'un 1 260 kVA.
- **Cas retenus, du côté de la sécurité** :
  - **Icc maximal et pouvoirs de coupure** : tous les transformateurs sont en parallèle.
  - **Icc minimal, longueurs protégées et protection des personnes** : seul le nombre minimal
    est en service.
  - **Charge** : le bilan doit tenir sur le nombre minimal en service. La puissance suffisante
    est donnée par transformateur.
- **Non vérifié, et signalé comme tel** : les conditions de couplage en parallèle, c'est-à-dire
  même rapport, même couplage et même tension de court-circuit. Elles se lisent sur les plaques
  signalétiques.

## Alimentation sans interruption (ASI) sur batterie (ajouté le 22/12/2026)

- **Données de la fiche ASI, sans valeur par défaut** : le tableau ondulé, la puissance, le
  courant de court-circuit de l'onduleur (en multiple de In) et, en option, la durée pendant
  laquelle il le maintient. Tant que la puissance et le courant ne sont pas renseignés, l'ASI
  n'est pas prise en compte.
- **Charge de l'ASI** : le courant d'emploi foisonné du tableau ondulé doit rester inférieur ou
  égal au courant assigné de l'ASI.
- **Courant de défaut minimal sur batterie** : l'onduleur est modélisé comme une source
  d'impédance U / Ilim, ce qui garantit que le courant ne dépasse jamais la limite. Les modules
  des impédances sont additionnés, ce qui donne une borne sûre.
  - Circuits triphasés : Ik2 = √3/2 · cmin · Un / (√3 · (Un / (√3 · Ilim) + |Σ Zcâbles|)).
  - Circuits monophasés : I1 = cmin · U0 / (U0 / Ilim + 2 · |Σ Zcâbles|). La boucle
    phase-neutre compte le neutre de même section que la phase, comme le moteur le dimensionne.
  - Contrairement au groupe, le défaut phase-neutre est vérifié : le courant de l'onduleur est
    limité de la même façon quel que soit le type de défaut.
- **Déclenchement sur onduleur** : ce courant doit atteindre le seuil instantané Ia de chaque
  protection en aval.
- **Maintien du courant** : la durée de maintien de l'onduleur est comparée à la borne de
  100 ms des courbes B et C (IEC 60898-1, déjà recoupée). Pour les autres dispositifs, ou sans
  durée renseignée, ce point est signalé comme non vérifié.

## Catalogue de protections de l'ingénieur (ajouté le 22/12/2026)

- **Aucune référence n'est livrée.** L'ingénieur importe les références de ses fournisseurs,
  depuis un fichier Excel ou CSV, à partir d'un modèle qui ne contient que les titres de
  colonnes. Le catalogue est enregistré avec le projet, pour qu'un indice soit recalculé avec les
  mêmes références.
- **Lecture stricte** : une ligne dont une cellule est douteuse (calibre, pouvoir de coupure,
  courbe, pôles, plage Ir, type) est écartée et signalée. Elle n'est jamais devinée.
- **Choix de la référence** : pour chaque protection que le moteur dimensionne, il retient une
  référence qui remplit toutes ces conditions :
  - même type d'appareil ;
  - même courbe et même calibre pour un disjoncteur modulaire, ou Ir dans la plage de réglage
    pour un disjoncteur réglable ;
  - le bon nombre de pôles : 1 ou 2 pour un départ monophasé, 3 ou 4 pour un départ triphasé ;
  - un pouvoir de coupure au moins égal à I"k3 max à l'endroit de l'installation.

  Parmi les références qui conviennent, le moteur prend celle dont le pouvoir de coupure est le
  plus juste, puis la première dans l'ordre du catalogue.
- **Vérification** : le pouvoir de coupure de la référence est comparé à I"k3 max. Le courant
  triphasé est le plus élevé, donc c'est une borne sûre, y compris pour un départ monophasé.
- **Valeur à saisir** : le pouvoir de coupure assigné à la tension d'emploi, Icn ou Icu, tel que
  le fabricant le donne.
- **Cas signalé comme non vérifié** : quand aucune référence ne convient, le départ est signalé.
  La plateforme ne propose rien à la place.

## Import de la maquette du bâtiment (IFC) (ajouté le 22/12/2026)

- **Lecture dans le navigateur** : la maquette est lue sur le poste de l'ingénieur, sans envoi
  à un serveur. Les récepteurs lus passent par le même aperçu que l'import de bilan : rien n'est
  ajouté au projet avant que l'ingénieur ait vérifié et validé les lignes.
- **Récepteurs** :
  - les appareils électriques, luminaires, prises et moteurs ;
  - tout autre équipement technique (pompe, ventilateur, groupe, etc.) qui porte une puissance.
- **Tableaux** : IfcElectricDistributionBoard (IFC4) et IfcElectricDistributionPoint (IFC2x3).
- **Tableau d'un récepteur**, déterminé de deux façons :
  - le circuit ou le système auquel le tableau et le récepteur sont tous deux rattachés
    (IfcRelAssignsToGroup, comme le prévoit IfcDistributionCircuit) ;
  - à défaut, une connexion directe entre un port du récepteur et un port du tableau.
- **Puissance**, cherchée dans cet ordre (la propriété retenue est affichée dans l'aperçu) :
  1. NominalPowerConsumption de Pset_ElectricalDeviceCommon ;
  2. Power de ce même jeu de propriétés (borne haute) ;
  3. une propriété nommée d'après la puissance, avec une mesure de puissance ou une unité W ou kW
     dans son nom.
- **Unités** : celles de la maquette (IfcSIUnit, avec leur préfixe).
- **cos φ et phases** : lus dans PowerFactor, NumberOfPoles ou RatedVoltage. Quand la maquette ne
  les donne pas, ils restent vides et la ligne est signalée à compléter. Aucune valeur n'est
  supposée.
- **Longueur estimée** : trajet en équerre (|Δx| + |Δy| + |Δz|) entre l'appareil et son tableau.
  - Elle est calculée à partir des placements cumulés, rotations comprises.
  - C'est un minimum, sans majoration pour le cheminement réel, et l'aperçu l'indique comme
    estimation à vérifier.
- **Tests** : web/tests/ifc-import.test.mjs, sur une maquette d'essai écrite pour l'occasion
  (web/tests/fixtures/sample-electrical.ifc).

## Variante « dispositif différentiel » en schéma TN (ajouté le 26/12/2026)

Quand la section d'un circuit terminal a été augmentée pour respecter la
longueur maximale du schéma TN (contacts indirects), le projet propose de
garder une section plus petite et de confier la protection contre les
contacts indirects à un dispositif différentiel. C'est permis par
l'IEC 60364-4-41, 411.4.5 : Ia est alors le courant différentiel qui assure
la coupure dans le temps requis.

- **Section proposée :** la plus petite, entre la première section et la
  section retenue, telle que :
  - le court-circuit minimal fait toujours déclencher le disjoncteur, car le
    différentiel ne protège pas contre les courts-circuits ;
  - les chutes de tension en aval restent conformes.
- **Condition de coupure :** le courant de défaut à cette section,
  If = Ia · LTN / L, doit atteindre 7 · IΔn. Ce seuil se justifie ainsi :
  - à 5 · IΔn, un différentiel de type général coupe en 0,04 s et un sélectif
    (S) en 0,15 s ;
  - le type A atteint ces temps à 1,4 fois le courant, d'où le facteur 7 ;
  - deux sources libres le confirment :
    [ABB, guide technique des DDR](https://library.e.abb.com/public/9f0e99de3bc740288bc41ab95667f72f/RCD%20Technical%20Guide%20EN.pdf)
    et
    [Siemens, manuel technique des DDR](https://assets.new.siemens.com/siemens/assets/api/uuid:565b1cfb-520e-44d1-91f3-65e3d16c5e39/manual-tecnico-dr-2016-en.pdf) ;
  - 0,15 s est inférieur aux 0,2 s et 0,4 s du tableau 41.1.
- **Limites :**
  - la variante est proposée jusqu'à IΔn = 300 mA, sur les circuits terminaux
    seulement ;
  - le schéma doit être TN-S en aval : pas de différentiel sur un conducteur
    PEN (TN-C), ce que la source Siemens rappelle aussi ;
  - le texte de la variante le signale à l'ingénieur.

## Apport des moteurs asynchrones au courant de court-circuit (ajouté le 22/12/2026)

Dans le projet complet, chaque moteur triphasé dont l'ingénieur donne Id / In
(rapport ILR / IrM de la plaque ou du catalogue) alimente le défaut, comme le
demande l'IEC 60909-0 pour le courant maximal :

- **Impédance du moteur :** ZM = UrM / (√3 · ILR), soit
  ZM = (1 / (ILR / IrM)) · UrM² / SrM. IrM est le courant d'emploi du départ
  (puissance absorbée, cos φ).
- **RM/XM = 0,42**, d'où XM = 0,922 · ZM, pour les moteurs BT avec leurs câbles de
  raccordement. Ces valeurs sont recoupées par deux sources libres indépendantes :
  [Phase to Phase, Vision : moteur asynchrone](https://www.phasetophase.nl/help/vision/9.8.1/en/asynchrone_motor.htm)
  et [Industrial Monitor Direct : calcul de l'apport des moteurs selon l'IEC 60909](https://industrialmonitordirect.com/blogs/knowledgebase/short-circuit-motor-contribution-calculation-using-iec-60909)
  (équation 26).
- **Réseau :** le moteur est une source derrière son impédance et son câble.
  Le réseau est radial : l'impédance vue d'un tableau est la mise en parallèle,
  en complexes, de ce qui est en amont (réseau, transformateurs, autres
  branches) et de ce qui est en aval (moteurs). On a alors
  I"k3 = c · Un / (√3 · |Zth|).
- **Côté sûr :**
  - tous les moteurs renseignés sont comptés, même s'ils ne tournent pas tous
    ensemble ;
  - la règle de l'IEC qui permet de négliger les petits moteurs n'est pas
    appliquée ;
  - le courant minimal (I"k3 min) reste sans moteurs, comme le veut la norme.
- **Effets :** le pouvoir de coupure requis, la sélectivité et l'arc électrique
  utilisent ce maximum. L'apport des moteurs est affiché pour chaque tableau
  (« dont apport des moteurs »).
- **Tests :**
  - un moteur de 110 kW avec Id/In = 7 ajoute entre 85 % et 100 % de c · ILR à
    son tableau, la différence venant du câble et de l'addition en phaseurs ;
  - l'apport reste sous cette borne en amont ;
  - un récepteur monophasé ou sans Id/In n'apporte rien.
- **Hors périmètre :** un moteur alimenté par un variateur non réversible
  n'apporte rien au défaut. Ne lui donnez pas d'Id/In, ou acceptez la marge.

## Dossier d'étude complet en un clic (ajouté le 22/12/2026)

Le bouton « Dossier complet (.zip) » produit, dans le navigateur et sans
serveur, une archive ZIP de tout ce que l'étude livre, tiré des résultats
affichés (rien n'est recalculé) :

- la note de calcul en page HTML autonome (styles intégrés), à ouvrir dans
  n'importe quel navigateur et à imprimer en PDF ;
- le schéma unifilaire DXF, le carnet de câbles et le métré (les mêmes fichiers
  que les exports séparés) ;
- la nomenclature des protections : une ligne par appareil (repère, tableau
  amont, type, calibre ou réglages, pôles, pouvoir de coupure requis, référence
  du catalogue et son pouvoir de coupure), puis les quantités par appareil
  identique ;
- le fichier projet JSON, à rouvrir ou à comparer à un indice suivant ;
- un LISEZ-MOI : contenu, date, indice, état de conformité et nombre de points
  non vérifiés faute de données.

L'archive est écrite sans compression (méthode « stored ») avec un CRC-32
contrôlé par test (valeur de référence CRC-32 de « 123456789 » = CBF43926) et
relue par `unzip -t`.

## Module NF C 15-100 : circuits des logements (partie 7-771)

Trois tableaux recoupés : Nexans, « Tableau section et calibres », et Legrand, infographie
NF C 15-100, complétés par les guides Hager (2024), ABB France (2025) et FFIE. Ils donnent, par type de circuit, la section minimale de
cuivre, le calibre maximal du disjoncteur et le nombre maximal de points.

- **Confirmés par Nexans et Legrand (9 circuits)** :
  - éclairage : 1,5 mm², 16 A ;
  - prises sur 1,5 mm² : 16 A, 8 prises au plus ;
  - prises sur 2,5 mm² : 20 A, 12 prises au plus ;
  - prises du plan de travail de la cuisine : 2,5 mm², 20 A, 6 prises au plus ;
  - circuits spécialisés (électroménager) : 2,5 mm², 20 A ;
  - volets roulants : 1,5 mm², 16 A ;
  - chauffage jusqu'à 4 500 W : 2,5 mm², 20 A ;
  - cuisson monophasée : 6 mm², 32 A ;
  - prise ou borne de recharge 16 A pour véhicule électrique : 2,5 mm², 20 A.
- **Confirmés par Nexans et au moins un des guides Hager, ABB France et FFIE** :
  - VMC : 1,5 mm², 2 A (Hager admet jusqu'à 16 A dans des cas particuliers ; 2 A est gardé) ;
  - chauffe-eau à accumulation : 2,5 mm², 20 A ;
  - cuisson triphasée : 2,5 mm², 20 A ;
  - borne de recharge 32 A : 10 mm², 40 A.
- **Éclairage** : 8 points au plus par circuit (Legrand, Hager, ABB France et FFIE).
- **Disjoncteurs seulement** : Legrand indique que les fusibles ne sont plus admis dans les
  logements neufs.
- **Point d'API** : `/calculations/nf-c-15-100/dwelling-circuit`. Le module NF C 15-100 passe en
  « données partielles ».

## Module NF C 15-100 : chute de tension (tableau 52W)

- **Limites** : réseau public BT 3 % (éclairage) et 5 % (autres usages) ; poste privé HTA/BT
  6 % et 8 %. Sources : macalculatriceenligne.com (partie 5-52, tableau 52W) et le dossier
  ressources du BTS Électrotechnique 2025 publié par Eduscol (figure G25 de Schneider, citée
  pour la NF C 15-100). Un test vérifie qu'elles sont égales au tableau G.52.1 de la CEI.
- **Calcul** : celui du noyau CEI (ρ1 recoupé, λ = 0,08 mΩ/m par défaut).
- **Point d'API** : `/calculations/nf-c-15-100/voltage-drop`.

## Module BS 7671 : impédance de boucle maximale

- **Formule** : Zs ≤ U0 · Cmin / Ia, avec Cmin = 0,95 (BS 7671:2018, annexe 3). Sources : IET,
  *Wiring Matters* (mars 2023) ; NICEIC.
- **Valeur de Ia** : pour le déclenchement instantané (0,4 s) des disjoncteurs BS EN 60898, Ia
  est la borne haute de la bande (B 5 In, C 10 In, D 20 In). Pour un autre temps, Ia se lit sur
  la courbe de l'appareil.
- **Vérification** : on retrouve les exemples des deux sources (D50 : 0,22 Ω ; C45 : environ
  0,48 Ω) et la valeur usuelle du B32 (1,37 Ω).
- **Point d'API** : `/calculations/bs-7671/max-zs`.

## Module BS 7671 : chute de tension (Appendix 4)

- **Méthode** : Vd = (mV/A/m) · Ib · L / 1000, plus la chute des circuits en amont. La valeur
  mV/A/m est une donnée d'entrée (tableaux BS 7671 4D1B, 4D5... ou fabricant), car les tableaux
  BS ne sont pas reproduits.
- **Limites depuis l'origine** : alimentation publique BT 3 % (éclairage) et 5 % (autres
  usages) ; alimentation privée 6 % et 8 %. Sources : myCableEngineering (BS 7671:2018+A4:2026)
  et Open Exam Prep (City & Guilds 2365). Ce sont les valeurs du tableau G.52.1 de la CEI, déjà
  recoupé : un test vérifie que les deux concordent.
- **Correction Ct non appliquée** : elle réduit la chute d'un câble peu chargé, mais une seule
  source libre la donne. Sans elle, la chute calculée est plus forte, donc du côté sûr.
- **Vérification physique** : les valeurs mV/A/m du câble plat « twin and earth » citées
  (1,5 mm² : 29 ; 2,5 : 18 ; 4 : 11 ; 6 : 7,3 ; 10 : 4,4 ; 16 : 2,8) se retrouvent à partir de la
  résistance IEC 60228 portée à 70 °C (2 × R70).
- **Point d'API** : `/calculations/bs-7671/voltage-drop`.

## Module NEC : intensités admissibles (tableau 310.16) et choix du conducteur

- **Tableau 310.16 (NEC 2017 et suivants, ex-310.15(B)(16))** : cuivre et aluminium, colonnes
  60, 75 et 90 °C, de 14 AWG à 2000 kcmil, 30 °C ambiants, trois conducteurs chargés au plus.
  Recoupé entre Omni Cable et le bulletin Schneider « Conductor Ampacity Based on the 2017
  NEC ». 161 cellules sont confirmées par les deux sources ; l'aluminium 14 AWG n'est pas
  tabulé.
- **Quatre arbitrages documentés** (révisés le 20/12/2026, voir « Arbitrages délégués ») :
  - cuivre 90 °C en 2/0, 3/0 et 4/0 : 195, 225 et 260 A, donnés par quatre sources. Le
    bulletin Schneider imprime sa propre colonne 60 °C, ce qui est physiquement impossible ;
  - cuivre 75 °C en 2000 kcmil : 665 A, donnés par deux sources indépendantes. Le 655 A de
    Schneider vient d'un bulletin dont les erreurs de recopie sont démontrées.
- **Édition écartée** : la reproduction de l'édition 1996 (Border States) diffère sur plusieurs
  lignes. Elle n'est pas comparée, elle sert seulement à confirmer les trois valeurs ci-dessus.
- **Choix du conducteur** (`standards/nec/conductor_sizing.py`) :
  - intensité requise : charge non continue + 125 % de la charge continue (210.19(A)(1)), ou
    100 % si l'ensemble est listé pour 100 % ;
  - colonne : la plus basse des températures de l'isolant et des bornes (110.14(C)(1)). Sans
    bornes connues, on prend 60 °C jusqu'à 100 A ou de 14 à 1 AWG, et 75 °C au-delà ;
  - plafonds 240.4(D) : 14 AWG Cu 15 A, 12 AWG Cu 20 A, 10 AWG Cu 30 A, 12 AWG Al 15 A,
    10 AWG Al 25 A ;
  - l'intensité admissible doit être au moins égale au calibre de la protection. C'est plus
    strict que 240.4(B), qui autorise le calibre normalisé immédiatement supérieur jusqu'à
    800 A : la lecture la plus sûre est retenue ;
  - correction d'ambiance et regroupement (310.15(B)(1) et (C)(1)) appliqués à la colonne de
    l'isolant : le résultat doit porter 100 % de la charge (seconde condition de
    210.19(A)(1)) ;
  - refusés : les 18 et 16 AWG.
- **Facteurs de température ambiante (tableau 310.15(B)(1), base 30 °C)** : calculés par la
  physique, k = √((Tc − Ta)/(Tc − 30)) à la température la plus chaude de chaque plage, puis
  recoupés avec Elliott Electric (NEC 2020), Open Exam Prep (NEC 2020), Eaton (NEC 2005, plages
  identiques de 21 à 60 °C) et Schneider. 36 cellules sont confirmées. Trois cellules ne sont
  données que par une source (75 °C à 61-65 °C ; 90 °C à 61-65 et 71-75 °C) : elles sont
  refusées. Une ambiance entre deux plages (40,5 °C) prend la plage la plus chaude.
- **Facteurs de regroupement (tableau 310.15(C)(1))** : 4-6 : 0,80 ; 7-9 : 0,70 ; 10-20 : 0,50 ;
  21-30 : 0,45 ; 31-40 : 0,40 ; 41 et plus : 0,35. Omni Cable et Schneider concordent.
  - Sources des règles : EEPower ; Schneider (bulletin 210.19) ; EC&M, *Conductor Sizing,
    Part 1* ; IAEI Magazine, *The Fourth Conductor* (NFPA 70 éditions 2023 et 2026).
- **Point d'API** : `/calculations/nec/conductor-size`. Le module NEC passe en « données
  partielles ».

## Éclairage de sécurité (`calculations/emergency_lighting.py`)

- **Calcul point par point** : E = Σ I(θ) · cos³θ / h², lumière directe seulement (sans
  réflexions, comme l'exigent les règles de conception). Sources : notes de cours de
  l'université Cornell (DEA 3500) et cours d'éclairage d'Iwasaki Electric. L'intensité est
  donnée par une table (angle, cd) ; un point hors de la table est refusé, jamais extrapolé.
- **EN 1838** (Europe ; même pratique pour ISO 30061 et BS 5266-1). Sources : Tridonic, Thorn,
  Eaton (EN 1838:2013).
  - Chemin d'évacuation : au moins 1 lx sur l'axe, 0,5 lx sur la bande centrale, max/min ≤ 40.
  - Zone ouverte (anti-panique) : au moins 0,5 lx, bordure de 0,5 m exclue, max/min ≤ 40.
  - Poste à haut risque : au moins 10 % de l'éclairement de la tâche et jamais moins de
    15 lx, max/min ≤ 10.
  - Durée minimale : une seule source la donne (1 h), donc c'est une donnée d'entrée.
- **NFPA 101 §7.9.2** (États-Unis ; mêmes valeurs dans l'IBC 1008.3). Sources :
  Consulting-Specifying Engineer (NFPA 101-2015) et Signify (Bodine).
  - Valeurs initiales : moyenne ≥ 1 fc (10,76 lx), minimum ≥ 0,1 fc, max/min ≤ 40.
  - Fin des 1 h 30 : moyenne ≥ 0,6 fc, minimum ≥ 0,06 fc.
  - Une troisième page (université du Colorado, édition 2009) donne 0,6 fc pour le minimum en
    fin de durée, soit la même valeur que la moyenne. Elle est lue comme une erreur de
    rédaction : les deux autres sources concordent sur 0,06 fc.
- **France, ERP** (arrêté du 19 novembre 2001 ; NF C 71-800 et 71-801). Sources :
  electrotoile.eu et Anitec.
  - Évacuation : blocs d'au moins 45 lm, espacés de 15 m au plus. Il faut aussi un bloc à
    chaque sortie, obstacle et changement de direction : le concepteur les compte.
  - Ambiance : au moins 5 lm par m² de sol, au moins deux foyers par local, espacement au
    plus égal à 4 fois la hauteur.
  - Durée assignée : 1 h au moins.
- **Points d'API** : `/calculations/emergency-lighting/route` (EN 1838 ou NFPA 101, calcul le
  long de l'axe) et `/calculations/emergency-lighting/fr-erp-ambiance`.

## Projet complet : schéma unifilaire (`reports/project.py`)

Le calcul de projet enchaîne les vérifications déjà décrites. Il n'ajoute que
les données suivantes, chacune sourcée :

| Donnée | Valeur retenue | Sources | Statut |
|---|---|---|---|
| Résistance des âmes à 20 °C (IEC 60228, classe 2) | tableau par section, cuivre 1,5 à 630 mm², aluminium 10 à 630 mm² | myCableEngineering ; Bayka (VDE 0295 / IEC 60228) | 34 cases recoupées ; aluminium 1,5 à 6 mm² non confirmé, donc refusé |
| Calibres préférentiels des disjoncteurs IEC 60898-1 | 6, 10, 13, 16, 20, 25, 32, 40, 50, 63, 80, 100, 125 A | Wikipedia (citant IEC 60898-1) ; gammes Siemens 5SL (6 à 63 A) et 5SP (80 à 125 A) | l'ingénieur peut imposer tout autre calibre |
| Longueur maximale protégée contre les courts-circuits | Lmax = 0,8 · U0 · Sph / (1,5 · ρ20 · k_R · (1 + m) · Ia), neutre supposé distribué | ABB, Electrical installation handbook, chap. 2.4 ; Schneider, « Calculation of minimum levels of short-circuit current » | voir ci-dessous |

**Arbitrage sur la résistivité du court-circuit minimal.** Les deux sources
appliquent la même méthode (80 % de la tension à l'origine, boucle aller-retour,
seuil magnétique tolérance comprise). Elles diffèrent sur l'échauffement du
conducteur : ABB prend 1,5 · ρ20 (0,027 Ω·mm²/m pour le cuivre), Schneider
0,023. Conformément à la règle « en cas de doute, retenir la valeur la plus
sûre », la valeur d'ABB est retenue : elle donne des longueurs plus courtes.
Pour l'aluminium, ρ20 = 0,0288 (ρ1 / 1,25 du tableau recoupé de l'annexe G),
la plus élevée des valeurs trouvées.

**Choix des sections.** La section part du courant admissible. Elle monte
ensuite si la longueur dépasse la longueur protégée contre les courts-circuits
ou, en TN, la longueur protégée pour les personnes. Elle monte aussi si la chute
de tension depuis l'origine dépasse la limite. Pour la chute de tension, le
moteur relève d'abord le câble du chemin qui économise le plus de chute par
volume de cuivre ajouté : un câble d'alimentation partagé passe avant un long
départ quand il coûte moins cher. Chaque relèvement est noté comme correction.

**Démarrage des moteurs.** La chute de tension au démarrage est calculée
depuis l'origine. Le câble du moteur porte Id au cos φ de démarrage. Chaque
câble amont porte son courant normal plus Id : le courant de marche du moteur
n'est pas déduit, ce qui est plus sûr. Les chutes s'additionnent par
superposition, car la formule est linéaire en courant. Id / In, cos φ au
démarrage et la chute admissible sont des données de l'ingénieur (catalogue
du moteur, exigence de la machine entraînée). Aucune valeur par défaut n'est
supposée, car aucune limite normative n'a été trouvée recoupée sur deux
sources : le guide Schneider cite cos φ = 0,35 et Id = 5 In dans un exemple,
sans fixer de limite. Sans ces données, le contrôle est signalé « non
vérifié ».

**Bilan à l'origine.** P et Q sont additionnées séparément, avec ku pour
chaque récepteur et ks pour chaque tableau ; S = √(P² + Q²). La plateforme
donne la charge du transformateur (non conforme au-delà de 100 %) et le plus
petit transformateur de la série R10 qui porte S. Si un cos φ visé est donné,
elle calcule la batterie Qc = P · (tan φ1 − tan φ2) et son rang de résonance
avec le réseau, h0 = √(Scc / Qc), Scc pris au TGBT. Ces formules viennent de
la théorie des circuits et du chapitre L du guide Schneider.

**Sélectivité.** Elle est indiquée pour chaque protection par rapport à celle
qui alimente son tableau, à partir des seuls réglages. C'est une information,
pas un critère de conformité : les tables des constructeurs peuvent l'étendre.

**Non vérifié.** La contrainte thermique en court-circuit demande l'I²t du
dispositif, donnée constructeur. Elle est signalée « non vérifiée » et n'est
jamais estimée.

### Câbles en parallèle

Le dimensionnement automatique s'arrête à 240 mm² par câble, la plus grosse
section pour laquelle les longueurs maximales (court-circuit et TN, méthode
conventionnelle) sont données. Au-delà, le départ passe à n câbles
identiques en parallèle (n ≤ 8) :

- chaque câble est dimensionné pour In / n, et les n − 1 autres câbles
  comptent comme circuits du même groupe (IEC 60364-5-52, 523.7). La
  disposition du groupement est une donnée de l'ingénieur : sans elle, aucun
  câble en parallèle n'est proposé, et le départ garde un seul câble de plus de
  240 mm² dont les longueurs maximales sont signalées non vérifiées, ou il est
  refusé avec la donnée à fournir ;
- chute de tension calculée avec IB / n dans un câble ;
- Icc : impédance du départ divisée par n (`Cable(..., parallel=n)`) ;
- longueur maximale en court-circuit : n fois celle d'un câble (phase et
  neutre sont tous deux n fois plus gros) ;
- TN : `tn_max_length` avec Sph = n × S et un PE dans chaque câble
  (SPE total = n × PE simplifié de S) ;
- relèvement (chute de tension, protection) : section suivante du même
  nombre de câbles jusqu'à 240 mm², puis un câble de plus avec la plus petite
  section qui ajoute du cuivre ;
- point toujours listé « non vérifié » : même longueur, même section et même
  cheminement des câbles, condition du partage égal du courant.

### Variante sans cuivre : réglage de la protection

Quand une section est relevée pour la protection (court-circuit minimal ou
protection des personnes en TN), la plateforme indique aussi le réglage qui
aurait permis de garder la section dimensionnée sur Iz. Les deux longueurs
maximales sont inversement proportionnelles au courant de déclenchement Ia
(méthode conventionnelle), d'où Ia ≤ Ia · Lmax(S0) / L :

- disjoncteur réglable : Im ≤ Ia / 1,2 (seuil arrondi à l'ampère inférieur),
  proposé seulement s'il reste au-dessus de Ir et, pour un départ de tableau,
  au-dessus du déclenchement de chaque appareil alimenté ;
- disjoncteur modulaire : courbe plus basse (D → C → B), seulement sur un
  circuit terminal qui n'est pas un moteur dont le courant de démarrage est
  donné ;
- jamais si la chute de tension d'un récepteur alimenté par ce câble
  dépasserait sa limite avec S0, si un récepteur en aval a une chute au
  démarrage à tenir, ou si le seuil magnétique est imposé.

La variante est listée à part (« Variantes possibles »), n'est pas appliquée,
et rappelle de vérifier la plage de réglage, la sélectivité et les pointes de
courant.

### Équilibrage des phases

Chaque récepteur monophasé est placé sur L1, L2 ou L3 : sur la phase imposée
par l'ingénieur, sinon par équilibrage (le plus gros récepteur d'abord, sur la
phase la moins chargée du tableau à ce moment, départs vers les sous-tableaux
compris). Au tableau :

- courant de chaque phase = ks × somme des modules des courants qu'elle porte
  (somme arithmétique : côté sûr) ; IB du départ = phase la plus chargée ;
- courant de neutre = ks × |somme des phaseurs| des récepteurs monophasés
  (tension de phase à 0°, −120°, +120°, courant en retard de φ ; un récepteur
  triphasé équilibré n'en ajoute pas) ; harmoniques non comprises ;
- chute de tension du départ = chute équilibrée avec IB + |Z| · IN · L / U0
  pour la phase la plus défavorisée (|Z| majore R cos φ + X sin φ quel que
  soit φ).

Avant ce changement, les courants monophasés étaient additionnés comme s'ils
étaient tous sur la même phase, et la chute du neutre n'était pas comptée.

Le neutre peut porter plus que chaque phase quand les cos φ diffèrent (deux
phases chargées du même courant, déphasées de 60° : IN = √3 · I). L'IB d'un
départ de tableau est donc le plus grand du courant de la phase la plus
chargée et du courant de neutre, et la vérification « IN ≤ Iz » est affichée.
