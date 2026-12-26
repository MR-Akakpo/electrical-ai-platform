import type { DossierText } from "@/components/dossier";
import type { Locale } from "@/i18n/messages";

export type ProjectText = {
  title: string;
  intro: string;
  example: string;
  blank: string;
  menuProject: string;
  menuExport: string;
  exportJson: string;
  importJson: string;
  importFailed: string;
  print: string;
  computing: string;
  stale: string;
  summary: string;
  allCompliant: string;
  showFaults: string;
  supply: string;
  transformer: string;
  transformerKva: string;
  ukr: string;
  losses: string;
  mvVoltage: string;
  mvScMax: string;
  mvScMin: string;
  lvVoltage: string;
  earthing: string;
  installationType: string;
  rcd: string;
  earthResistance: string;
  board: string;
  load: string;
  addLoad: string;
  addBoard: string;
  remove: string;
  removeBlocked: string;
  name: string;
  parent: string;
  fromTransformer: string;
  powerKw: string;
  powerFactor: string;
  phases: string;
  single: string;
  three: string;
  length: string;
  use: string;
  method: string;
  material: string;
  insulation: string;
  ambient: string;
  circuits: string;
  arrangement: string;
  arrangementParallel: string;
  arrangementNone: string;
  ku: string;
  ks: string;
  curve: string;
  imposedRating: string;
  imposedSection: string;
  imposedParallel: string;
  imposedMagnetic: string;
  automatic: string;
  advanced: string;
  duplicateName: string;
  selectHint: string;
  view: string;
  viewDiagram: string;
  viewTable: string;
  zoom: string;
  zoomIn: string;
  zoomOut: string;
  zoomFit: string;
  tableHint: string;
  tableSkipped: string;
  tableSearch: string;
  tableFaults: string;
  tableCount: string;
  tableIb: string;
  tableSection: string;
  results: string;
  ib: string;
  device: string;
  mcb: string;
  adjustable: string;
  breaking: string;
  section: string;
  pe: string;
  iz: string;
  drop: string;
  dropTotal: string;
  lmax: string;
  ik3max: string;
  ik3min: string;
  ik3motors: string;
  boardBalance: string;
  arcShort: string;
  arcTitle: string;
  arcEnable: string;
  arcPreset: string;
  arcPresetSwitchgear: string;
  arcPresetPanel: string;
  arcPresetJunction: string;
  arcPresetHint: string;
  arcElectrodes: string;
  arcGap: string;
  arcDistance: string;
  arcDuration: string;
  arcReducedDuration: string;
  arcAutoDuration: string;
  arcWidth: string;
  arcHeight: string;
  arcDepth: string;
  arcEnergy: string;
  arcBoundary: string;
  arcCurrents: string;
  arcDurations: string;
  arcDerived: string;
  arcIkCase: string;
  arcIkMax: string;
  arcIkMin: string;
  arcRefused: string;
  arcProvenance: string;
  checker: string;
  bulkTitle: string;
  bulkLaying: string;
  bulkCurve: string;
  approver: string;
  revisions: string;
  revisionIndex: string;
  revisionNote: string;
  addRevision: string;
  firstIssue: string;
  phase: string;
  phaseAuto: string;
  phaseChosen: string;
  phaseCurrents: string;
  imbalance: string;
  checks: string;
  corrections: string;
  unchecked: string;
  refused: string;
  ok: string;
  ko: string;
  genTitle: string;
  genEnable: string;
  exportDossier: string;
  dossier: DossierText;
  ifcSource: string;
  ifcEstimated: string;
  ifcNote: string;
  catTitle: string;
  catCount: string;
  catEmpty: string;
  catHint: string;
  catImport: string;
  catTemplate: string;
  catClear: string;
  catRead: string;
  catRejected: string;
  catNoHeader: string;
  catReference: string;
  catIssues: Record<string, string>;
  upsEnable: string;
  upsHint: string;
  upsBoard: string;
  upsKva: string;
  upsIkMultiple: string;
  upsHold: string;
  upsIk: string;
  toEnter: string;
  standard: string;
  transformers: string;
  transformersMin: string;
  transformersHint: string;
  standardIec: string;
  standardNf: string;
  dwellingCircuit: string;
  dwellingNone: string;
  points: string;
  dwellingHint: string;
  genBoard: string;
  genKva: string;
  genIkMultiple: string;
  genXd: string;
  genHint: string;
  backupIk: string;
  checkNames: Record<string, string>;
  alternatives: string;
  correctionText: Record<string, string>;
  uncheckedText: Record<string, string>;
  reportTitle: string;
  reportDiagram: string;
  reportSchedule: string;
  reportNotes: string;
  reportSources: string;
  reportDisclaimer: string;
  verdict: string;
  element: string;
  duplicate: string;
  paste: string;
  pasteHelp: string;
  pasteApply: string;
  pasteRejected: string;
  compare: string;
  compareTitle: string;
  compareNone: string;
  compareClear: string;
  compareFailed: string;
  compareAdded: string;
  compareRemoved: string;
  compareChanged: string;
  compareSupply: string;
  compareComputing: string;
  compareHeader: string[];
  compareFields: Record<string, string>;
  compareValues: Record<string, string>;
  importFile: string;
  importDetected: string;
  importNone: string;
  importUnit: string;
  importUnitPower: string;
  importAllReady: string;
  importReady: string;
  importApply: string;
  importXls: string;
  importError: string;
  importLine: string;
  importStatus: string;
  importOk: string;
  importFields: Record<string, string>;
  importIssues: Record<string, string>;
  cancel: string;
  exportCsv: string;
  exportQuantities: string;
  quantitiesHeader: string[];
  reportQuantities: string;
  quantitiesNote: string;
  typical: string;
  typicalHint: string;
  typicalNames: Record<string, string>;
  scheduleHeader: string[];
  lengthToFill: string;
  saved: string;
  cartouche: string;
  scLmax: string;
  harmonics: string;
  exportDxf: string;
  dxfLegend: string;
  undo: string;
  redo: string;
  targetPf: string;
  origin: string;
  originItems: Record<string, string>;
  transformerOverload: string;
  motorStart: string;
  startRatio: string;
  startPf: string;
  startLimit: string;
  startDrop: string;
  selectivity: string;
  selectivityText: Record<string, string>;
};

const fr: ProjectText = {
  title: "Projet : schéma unifilaire calculé en direct",
  intro:
    "Décrivez vos tableaux et vos départs dans le schéma ou dans le tableau. Protections, sections, chutes de tension et courts-circuits se recalculent à chaque modification.",
  example: "Exemple",
  blank: "Nouveau projet",
  menuProject: "Projet",
  menuExport: "Exporter",
  exportJson: "Enregistrer (fichier)",
  importJson: "Ouvrir un fichier",
  importFailed: "Ce fichier n'est pas un projet valide.",
  print: "Note de calcul du projet (PDF)",
  computing: "Calcul…",
  stale: "Résultats non à jour : corrigez l'erreur ci-dessous.",
  summary: "{total} départs · {ok} conformes · {ko} à revoir · {fixes} corrections appliquées",
  allCompliant: "Tout le schéma est conforme.",
  showFaults: "Voir le premier écart",
  supply: "Alimentation",
  transformer: "Transformateur",
  transformerKva: "Puissance (kVA)",
  ukr: "Tension de court-circuit ucc (%)",
  losses: "Pertes cuivre (W)",
  mvVoltage: "Tension HTA (kV)",
  mvScMax: "Icc HTA maximal (kA)",
  mvScMin: "Icc HTA minimal (kA)",
  lvVoltage: "Tension BT à vide (V)",
  earthing: "Schéma des liaisons à la terre",
  installationType: "Type d'alimentation (chute de tension)",
  rcd: "Sensibilité du DDR IΔn (mA)",
  earthResistance: "Résistance de la prise de terre RA (Ω)",
  board: "Tableau",
  load: "Départ",
  addLoad: "+ Départ",
  addBoard: "+ Sous-tableau",
  remove: "Supprimer",
  removeBlocked: "Supprimez d'abord ce que ce tableau alimente.",
  name: "Repère",
  parent: "Alimenté par",
  fromTransformer: "Transformateur",
  powerKw: "Puissance (kW)",
  powerFactor: "cos φ",
  phases: "Alimentation",
  single: "Monophasé",
  three: "Triphasé",
  length: "Longueur (m)",
  use: "Usage",
  method: "Mode de pose",
  material: "Âme",
  insulation: "Isolant",
  ambient: "Température ambiante (°C)",
  circuits: "Circuits groupés",
  arrangement: "Disposition du groupement",
  arrangementParallel: "Pose si câbles en parallèle",
  arrangementNone: "Non précisée (pas de câbles en parallèle)",
  ku: "Facteur d'utilisation ku",
  ks: "Facteur de simultanéité ks",
  curve: "Courbe",
  imposedRating: "Calibre imposé (A)",
  imposedSection: "Section imposée (mm²)",
  imposedParallel: "Câbles en parallèle imposés",
  imposedMagnetic: "Réglage magnétique Im imposé (A)",
  automatic: "automatique",
  advanced: "Réglages avancés",
  duplicateName: "Deux éléments portent le repère « {name} ».",
  selectHint: "Cliquez sur un tableau ou un départ du schéma.",
  view: "Affichage",
  viewDiagram: "Schéma",
  viewTable: "Tableau des circuits",
  zoom: "Zoom",
  zoomIn: "Agrandir",
  zoomOut: "Réduire",
  zoomFit: "Ajuster à la largeur",
  tableSkipped: "Cellules collées laissées de côté, car illisibles ou en trop : {n}. Vérifiez ces lignes.",
  tableHint: "Entrée passe à la ligne suivante. Un bloc copié depuis Excel se colle dans plusieurs cellules à la fois.",
  tableSearch: "Chercher un repère",
  tableFaults: "À revoir seulement",
  tableCount: "{n} sur {total}",
  tableIb: "IB (A)",
  tableSection: "Section (mm²)",
  results: "Résultats",
  ib: "Courant d'emploi IB",
  device: "Protection",
  mcb: "Disjoncteur",
  adjustable: "Disjoncteur réglable",
  breaking: "Pouvoir de coupure requis",
  section: "Section",
  pe: "PE",
  iz: "Courant admissible Iz",
  drop: "Chute de tension du câble",
  dropTotal: "Chute de tension depuis l'origine",
  lmax: "Longueur maximale protégée (TN)",
  ik3max: "Icc triphasé maximal",
  ik3min: "Icc triphasé minimal",
  ik3motors: "dont apport des moteurs (IEC 60909)",
  boardBalance: "Bilan du tableau (foisonné)",
  arcShort: "Arc",
  arcTitle: "Arc électrique (modèle IEEE 1584-2018)",
  arcEnable: "Calculer l'arc électrique de ce tableau",
  arcPreset: "Type d'équipement",
  arcPresetSwitchgear: "Tableau BT de puissance (TGBT)",
  arcPresetPanel: "Tableau divisionnaire, armoire de commande moteurs",
  arcPresetJunction: "Boîte de jonction de câbles",
  arcPresetHint: "Remplit l'écart entre conducteurs et la distance de travail typiques, recoupés entre deux sources libres",
  arcElectrodes: "Configuration des électrodes",
  arcGap: "Écart entre conducteurs (mm)",
  arcDistance: "Distance de travail (mm)",
  arcDuration: "Durée de coupure à Iarc (ms)",
  arcReducedDuration: "Durée de coupure à Iarc,min (ms)",
  arcAutoDuration: "auto (disjoncteur courbe B ou C)",
  arcWidth: "Largeur de l'armoire (mm)",
  arcHeight: "Hauteur de l'armoire (mm)",
  arcDepth: "Profondeur de l'armoire (mm)",
  arcEnergy: "Énergie incidente (arc)",
  arcBoundary: "Distance de sécurité à l'arc (1,2 cal/cm²)",
  arcCurrents: "Courant d'arc Iarc / Iarc,min",
  arcDurations: "Durées de coupure retenues",
  arcDerived: "déduites du disjoncteur (IEC 60898-1 : moins de 0,1 s)",
  arcIkCase: "Cas dimensionnant",
  arcIkMax: "Icc maximal",
  arcIkMin: "Icc minimal",
  arcRefused: "Arc électrique non calculé",
  arcProvenance: "Coefficients issus de bibliothèques libres recoupées, non de la norme elle-même",
  checker: "Vérifié par",
  bulkTitle: "Modifier ses {n} départs en une fois",
  bulkLaying: "Appliquer cette pose à tous",
  bulkCurve: "Appliquer cette courbe à tous",
  approver: "Approuvé par",
  revisions: "Indices de révision",
  revisionIndex: "Indice",
  revisionNote: "Objet de la révision",
  addRevision: "Nouvel indice",
  firstIssue: "Première diffusion",
  phase: "Phase",
  phaseAuto: "Automatique (équilibrage)",
  phaseChosen: "équilibrage automatique",
  phaseCurrents: "Courants par phase (foisonnés)",
  imbalance: "Déséquilibre (écart au courant moyen)",
  checks: "Vérifications",
  corrections: "Corrections appliquées",
  unchecked: "Non vérifié (données manquantes)",
  refused: "Calcul refusé",
  ok: "conforme",
  ko: "non conforme",
  genTitle: "Groupe électrogène de secours",
  transformers: "Transformateurs identiques en parallèle",
  transformersMin: "Transformateurs en service au minimum",
  transformersHint: "Icc maximal et pouvoirs de coupure : tous les transformateurs en parallèle. Icc minimal, protection des personnes et charge : le nombre minimal en service.",
  standard: "Norme du projet",
  standardIec: "IEC 60364",
  standardNf: "NF C 15-100",
  dwellingCircuit: "Circuit de logement (NF C 15-100, 7-771)",
  dwellingNone: "Aucun (hors logement)",
  points: "Nombre de points ou de prises",
  dwellingHint: "Le circuit choisi fixe la section minimale, le calibre maximal et le nombre de points : la plateforme les applique au dimensionnement.",
  upsEnable: "Prévoir une alimentation sans interruption (ASI, onduleur)",
  upsHint: "Sur batterie, l'onduleur limite le courant de court-circuit : le moteur vérifie la charge de l'ASI et que chaque protection en aval déclenche encore instantanément sur ce courant limité, défaut phase-neutre compris.",
  upsBoard: "Tableau ondulé",
  upsKva: "Puissance de l'ASI (kVA)",
  upsIkMultiple: "Courant de court-circuit de l'onduleur (× In, fiche constructeur)",
  upsHold: "Durée de maintien de ce courant (ms), facultatif",
  upsIk: "Icc min. sur onduleur",
  toEnter: "à renseigner",
  catTitle: "Catalogue de protections",
  catCount: "{n} références",
  catEmpty: "aucun (protections génériques)",
  catHint: "Importez les références de vos fournisseurs (Excel ou CSV, une ligne par appareil). Pour chaque protection, la plateforme choisit la référence au pouvoir de coupure suffisant le plus juste, et vérifie ce pouvoir de coupure. Aucune référence n'est fournie : les valeurs viennent de vos catalogues.",
  catImport: "Importer un catalogue (Excel, CSV)",
  catTemplate: "Télécharger le modèle",
  catClear: "Vider le catalogue",
  catRead: "{n} références lues.",
  catRejected: "Ligne {line} écartée : {issues}.",
  catNoHeader: "Fichier non reconnu : il faut une ligne de titres avec au moins Référence, Calibre et Pouvoir de coupure.",
  catReference: "Référence",
  catIssues: {reference: "référence manquante", kind: "type à préciser (modulaire ou réglable)", rating: "calibre", breaking: "pouvoir de coupure (kA)", curve: "courbe B, C ou D", poles: "pôles", ir: "plage de réglage Ir"},
  ifcSource: "Propriété IFC lue",
  ifcEstimated: "(estimée)",
  ifcNote: "Maquette IFC : récepteurs, tableaux et puissances lus dans le modèle, avec la propriété utilisée. Longueurs estimées en équerre entre l'appareil et son tableau, sans majoration pour le cheminement réel : à vérifier. cos φ et phases absents du modèle sont à compléter.",
  exportDossier: "Dossier complet (.zip)",
  dossier: {"files": {"note": "note-de-calcul.html", "diagram": "schema-unifilaire.dxf", "schedule": "carnet-de-cables.csv", "quantities": "metre-des-cables.csv", "devices": "nomenclature-protections.csv", "readme": "LISEZ-MOI.txt", "archive": "dossier-etude.zip"}, "devicesHeader": ["Repère", "Tableau amont", "Type", "Calibre ou réglages", "Pôles", "Pouvoir de coupure requis (kA)", "Fabricant", "Référence", "Pouvoir de coupure de la référence (kA)"], "devicesSummaryHeader": ["Type", "Calibre ou réglages", "Pôles", "Fabricant", "Référence", "Quantité"], "readme": {"title": "Dossier d'étude électrique", "contents": "Contenu :", "describe": {"note": "note de calcul complète, à ouvrir dans un navigateur et à imprimer en PDF", "diagram": "schéma unifilaire, pour AutoCAD, DraftSight ou LibreCAD", "schedule": "carnet de câbles et protections (tableur)", "quantities": "métré des câbles par section et mode de pose (tableur)", "devices": "nomenclature des protections, avec les références du catalogue et les quantités (tableur)", "project": "fichier projet, à rouvrir dans la plateforme ou à comparer à un indice suivant"}, "status": "État de l'étude :", "compliant": "toutes les vérifications sont satisfaites", "notCompliant": "éléments non conformes :", "unchecked": "points non vérifiés faute de données (détail dans la note) :", "revision": "Indice", "date": "Date", "sources": "sources citées dans la note :", "elements": "éléments (tableaux et départs)", "madeWith": "Produit avec"}, "mcb": "Disjoncteur modulaire", "adjustable": "Disjoncteur réglable"},
  genEnable: "Prévoir un groupe électrogène de secours",
  genBoard: "Tableau secouru",
  genKva: "Puissance du groupe (kVA)",
  genIkMultiple: "Icc permanent du groupe (× In, fiche constructeur)",
  genXd: "x\"d subtransitoire (%), facultatif",
  genHint: "Le moteur vérifie que le groupe tient la charge du tableau secouru et que chaque protection en aval déclenche encore instantanément sur son courant de court-circuit permanent.",
  backupIk: "Icc min. sur groupe",
  checkNames: {
    breaking_capacity: "Pouvoir de coupure (catalogue)",
    ups_loading: "Charge de l'ASI",
    ups_fault_trip: "Déclenchement sur onduleur (courant limité)",
    ups_hold_time: "Maintien du courant par l'onduleur",
    dwelling_section: "Section minimale du circuit (7-771)",
    dwelling_breaker: "Calibre maximal du circuit (7-771)",
    dwelling_points: "Nombre de points (7-771)",
    generator_loading: "Charge du groupe électrogène",
    backup_fault_trip: "Déclenchement sur groupe (Icc permanent)",
    ib_le_in: "IB ≤ In",
    neutral_current: "Courant de neutre (déséquilibre)",
    section: "Courant admissible",
    voltage_drop: "Chute de tension",
    tn_length: "Protection des personnes (TN)",
    tt_earth_resistance: "Prise de terre (TT)",
    sc_length: "Court-circuit en bout de ligne",
    starting_drop: "Chute de tension au démarrage",
  },
  alternatives: "Variantes possibles",
  correctionText: {
    section_raised_starting_drop: "Section portée de {from} à {to} mm² pour la chute de tension au démarrage.",
    starting_drop_unresolved:
      "Chute au démarrage trop forte : démarreur progressif, étoile-triangle, variateur, ou section supérieure imposée.",
    alternative_magnetic_setting:
      "Variante sans cuivre supplémentaire : garder {section} mm² avec un seuil magnétique Im ≤ {im} A (vérifier la plage de réglage du disjoncteur, la sélectivité et les pointes de courant).",
    alternative_curve:
      "Variante sans cuivre supplémentaire : garder {section} mm² avec la courbe {curve} (vérifier les pointes de courant du récepteur et la sélectivité).",
    alternative_rcd:
      "Variante sans cuivre supplémentaire : garder {section} mm² et protéger contre les contacts indirects par un dispositif différentiel IΔn ≤ {idn} mA (courant de défaut {fault} A, coupure en moins de 0,15 s). Le disjoncteur reste la protection contre les courts-circuits ; schéma TN-S obligatoire en aval (pas de différentiel sur un PEN).",
    section_raised_short_circuit:
      "Section portée de {from} à {to} mm² pour que le court-circuit minimal fasse déclencher la protection.",
    short_circuit_unresolved:
      "Longueur supérieure à la longueur protégée contre les courts-circuits : réduire le seuil magnétique, la longueur ou augmenter la section.",
    section_raised_voltage_drop: "Section portée de {from} à {to} mm² pour la chute de tension.",
    section_raised_fault_protection:
      "Section portée de {from} à {to} mm² pour la protection des personnes.",
    voltage_drop_unresolved:
      "Chute de tension trop forte même à la plus grande section : raccourcir, câbles en parallèle ou alimenter plus près.",
    fault_protection_unresolved:
      "Longueur supérieure à Lmax : ajouter un DDR, une liaison équipotentielle supplémentaire ou réduire la longueur.",
  },
  uncheckedText: {
    "catalogue: no reference picked without the fault level": "Catalogue : aucune référence choisie sans le courant de court-circuit",
    "catalogue: no reference matches this device (rating, curve, poles, breaking capacity)": "Catalogue : aucune référence ne convient (calibre, courbe, pôles, pouvoir de coupure)",
    "UPS: the inverter must hold its fault current until the device trips (hold time on the data sheet, clearing time on the device curve)": "ASI : l'onduleur doit maintenir son courant de défaut jusqu'au déclenchement (durée sur la fiche ASI, temps de coupure sur la courbe du dispositif)",
    "transformers in parallel: same ratio, vector group and short-circuit voltage (rating plates)": "Transformateurs en parallèle : même rapport, même couplage et même tension de court-circuit (plaques signalétiques)",
    "dwelling circuit: number of points to give": "Circuit de logement : nombre de points à renseigner",
    "dwelling circuit: minimum section not confirmed by two sources": "Circuit de logement : section minimale non confirmée par deux sources, non vérifiée",
    "dwelling circuit: maximum breaker rating not confirmed by two sources": "Circuit de logement : calibre maximal non confirmé par deux sources, non vérifié",
    "dwelling circuit: maximum number of points not confirmed by two sources": "Circuit de logement : nombre de points maximal non confirmé par deux sources, non vérifié",
    "backup supply: a phase-to-neutral fault on the generator needs its zero-sequence and negative-sequence reactances (data sheet)":
      "Secours : un défaut phase-neutre sur le groupe demande ses réactances homopolaire et inverse (fiche constructeur)",
    "thermal withstand: I²t of the device (manufacturer data)":
      "Contrainte thermique : I²t du dispositif (donnée constructeur)",
    "TT: RA and IΔn needed": "TT : RA et IΔn à renseigner",
    "motor starting: cos φ at start needed": "Démarrage : cos φ au démarrage à renseigner",
    "motor starting: acceptable drop to set": "Démarrage : chute admissible à fixer (exigence de la machine)",
    "IT: second-fault check needs the network data": "IT : contrôle au second défaut à faire",
    "conventional method not given above 240 mm²":
      "Longueurs maximales : méthode conventionnelle non applicable au-delà de 240 mm²",
    "parallel cables: same length, section and routing (equal current sharing)":
      "Câbles en parallèle : même longueur, même section, même cheminement (partage égal du courant)",
  },
  reportTitle: "Note de calcul de l'installation",
  reportDiagram: "Schéma unifilaire",
  reportSchedule: "Carnet de câbles et protections",
  reportNotes: "Corrections et points à vérifier",
  reportSources: "Sources",
  reportDisclaimer:
    "Valeurs calculées ou recoupées sur au moins deux sources libres, en attente de comparaison avec les normes officielles. Le concepteur reste responsable de la vérification du projet et du choix du matériel.",
  verdict: "Verdict",
  element: "Repère",
  duplicate: "Dupliquer",
  paste: "Importer un bilan (Excel, CSV)",
  pasteHelp:
    "Ouvrez un fichier ou collez le bilan copié depuis Excel, avec sa ligne d'en-têtes : les colonnes (repère, tableau, puissance en W, kW ou kVA, cos φ, phases ou tension, longueur, quantité, ku, mode de pose) sont reconnues par leurs titres. Sans en-têtes : repère, tableau, kW, cos φ, phases, longueur. Les tableaux inconnus sont créés.",
  pasteApply: "Ajouter les départs",
  pasteRejected: "Lignes non lues : {lines}.",
  compare: "Comparer à un indice précédent",
  compareTitle: "Modifications depuis l'indice {label}",
  compareNone: "Aucune modification depuis l'indice {label}.",
  compareClear: "Retirer la comparaison",
  compareFailed: "Fichier projet illisible pour la comparaison.",
  compareAdded: "ajouté",
  compareRemoved: "supprimé",
  compareChanged: "modifié",
  compareSupply: "Alimentation",
  compareComputing: "Recalcul de l'indice précédent…",
  compareHeader: ["Élément", "Modification", "Données modifiées", "Effet sur les résultats"],
  compareFields: { ups: "ASI", standard: "Norme", dwelling: "Circuit de logement", points: "Points", parent: "Alimenté par", length: "Longueur", method: "Mode de pose", material: "Âme", insulation: "Isolant", curve: "Courbe", imposedRating: "Calibre imposé", imposedSection: "Section imposée", diversity: "ks", power: "Puissance", powerFactor: "cos φ", phases: "Phases", utilisation: "ku", status: "Conformité", device: "Protection", section: "Section", drop: "Chute depuis l'origine", ik: "Icc max", arc: "Énergie d'arc", transformer: "Transformateur", ukr: "ucc", lvVoltage: "Tension BT à vide", earthing: "Schéma des liaisons à la terre", mvFault: "Icc HTA max / min" },
  compareValues: { compliant: "conforme", notCompliant: "non conforme", refused: "refusé", copper: "cuivre", aluminium: "aluminium" },
  importFile: "Ouvrir un fichier Excel (.xlsx), CSV ou une maquette IFC",
  importDetected: "Colonnes reconnues (modifiables)",
  importNone: "non utilisée",
  importUnit: "Unité de puissance",
  importUnitPower: "Puissance unitaire (× quantité)",
  importAllReady: "{n} départs prêts à importer",
  importReady: "{n} départs prêts, {m} lignes à corriger : complétez-les ci-dessous ou elles ne seront pas importées",
  importApply: "Ajouter les {n} départs",
  importXls: "Format .xls ancien : enregistrez le fichier en .xlsx ou en CSV.",
  importError: "Fichier illisible.",
  importLine: "Ligne",
  importStatus: "État",
  importOk: "prêt",
  importFields: { name: "Repère", label: "Désignation", board: "Tableau", power: "Puissance", pf: "cos φ", phases: "Phases", voltage: "Tension", length: "Longueur", use: "Type (éclairage)", method: "Mode de pose", ku: "ku", quantity: "Quantité" },
  importIssues: { noName: "repère absent", noBoard: "tableau absent", noPower: "puissance absente ou illisible", powerUnit: "unité de puissance à préciser", noPf: "cos φ absent", badPf: "cos φ hors de 0 à 1", kvaNeedsPf: "cos φ nécessaire pour convertir les kVA", noPhases: "nombre de phases absent", badPhases: "phases ou tension non reconnues", noLength: "longueur absente", badKu: "ku hors de 0 à 1", badQuantity: "quantité illisible" },
  cancel: "Annuler",
  exportCsv: "Carnet de câbles (Excel)",
  exportQuantities: "Métré des câbles (Excel)",
  quantitiesHeader: ["Âme", "Isolant", "Alimentation", "Section (mm²)", "PE (mm²)", "Départs", "Câbles", "Longueur totale (m)"],
  reportQuantities: "Métré des câbles",
  quantitiesNote: "Longueurs de tracé saisies, câbles en parallèle comptés, sans surlongueur de raccordement ni chute.",
  typical: "Récepteur type",
  typicalHint: "Valeurs de départ à adapter au matériel réel.",
  typicalNames: {
    lighting: "Éclairage",
    sockets: "Prises de courant",
    water_heater: "Chauffe-eau",
    cooking: "Cuisson",
    air_conditioning: "Climatisation",
    motor: "Moteur triphasé",
    ev_7kw: "Borne de recharge 7,4 kW",
    ev_22kw: "Borne de recharge 22 kW",
  },
  scheduleHeader: [
    "Repère", "Alimenté par", "IB (A)", "Protection", "PdC requis (kA)", "Pose", "Âme", "Isolant",
    "Section (mm²)", "PE (mm²)", "Iz (A)", "L (m)", "ΔU câble (%)", "ΔU origine (%)", "Lmax (m)", "Verdict", "Phase",
  ],
  lengthToFill: "longueur à renseigner",
  saved: "Enregistré",
  cartouche: "Cartouche de la note",
  scLmax: "Longueur maximale protégée contre les courts-circuits",
  harmonics: "Taux d'harmonique 3 (%)",
  exportDxf: "Schéma (DXF AutoCAD)",
  dxfLegend: "Vert : conforme - Rouge : à revoir - Orange : calcul refusé",
  undo: "↶ Annuler",
  redo: "↷ Rétablir",
  targetPf: "cos φ visé (compensation)",
  origin: "Bilan à l'origine",
  originItems: {
    p: "P",
    q: "Q",
    s: "S",
    pf: "cos φ",
    units: "Transformateurs",
    unitsValue: "{n} en parallèle, {m} au minimum",
    loading: "Charge du transformateur",
    needed: "Transformateur suffisant",
    neededPer: "Transformateur suffisant (chacun)",
    bank: "Batterie de condensateurs",
    h0: "Rang de résonance",
  },
  transformerOverload: "Le transformateur est surchargé : prendre au moins {kva} kVA.",
  motorStart: "Démarrage moteur (données constructeur)",
  startRatio: "Id / In",
  startPf: "cos φ au démarrage",
  startLimit: "ΔU admissible au démarrage (%)",
  startDrop: "Chute de tension au démarrage",
  selectivity: "Sélectivité avec l'amont",
  selectivityText: {
    total: "totale (réglages)",
    partial: "partielle jusqu'à {limit} (réglages seuls ; les tables constructeur peuvent l'étendre)",
    none: "non assurée par les réglages (rapport des Ir < 1,6)",
  },
};

const en: ProjectText = {
  ...fr,
  title: "Project: single-line diagram calculated live",
  intro:
    "Describe your boards and circuits in the diagram or in the table. Protective devices, cross-sections, voltage drops and short circuits are recalculated at every change.",
  example: "Example",
  blank: "New project",
  menuProject: "Project",
  menuExport: "Export",
  exportJson: "Save (file)",
  importJson: "Open a file",
  importFailed: "This file is not a valid project.",
  print: "Project calculation note (PDF)",
  computing: "Calculating…",
  stale: "Results out of date: fix the error below.",
  summary: "{total} circuits · {ok} compliant · {ko} to review · {fixes} corrections applied",
  allCompliant: "The whole diagram is compliant.",
  showFaults: "Show the first issue",
  supply: "Supply",
  transformer: "Transformer",
  transformerKva: "Rating (kVA)",
  ukr: "Short-circuit voltage ukr (%)",
  losses: "Load losses (W)",
  mvVoltage: "MV voltage (kV)",
  mvScMax: "MV fault level, max (kA)",
  mvScMin: "MV fault level, min (kA)",
  lvVoltage: "LV no-load voltage (V)",
  earthing: "Earthing system",
  installationType: "Supply type (voltage drop)",
  rcd: "RCD sensitivity IΔn (mA)",
  earthResistance: "Earth electrode resistance RA (Ω)",
  board: "Board",
  load: "Circuit",
  addLoad: "+ Circuit",
  addBoard: "+ Sub-board",
  remove: "Delete",
  removeBlocked: "First delete what this board feeds.",
  name: "Tag",
  parent: "Fed from",
  fromTransformer: "Transformer",
  powerKw: "Power (kW)",
  powerFactor: "Power factor",
  phases: "Supply",
  single: "Single-phase",
  three: "Three-phase",
  length: "Length (m)",
  use: "Use",
  method: "Installation method",
  material: "Conductor",
  insulation: "Insulation",
  ambient: "Ambient temperature (°C)",
  circuits: "Grouped circuits",
  arrangement: "Grouping arrangement",
  arrangementParallel: "Arrangement if cables run in parallel",
  arrangementNone: "Not given (no cables in parallel)",
  ku: "Utilisation factor ku",
  ks: "Diversity factor ks",
  curve: "Curve",
  imposedRating: "Imposed rating (A)",
  imposedSection: "Imposed cross-section (mm²)",
  imposedParallel: "Imposed cables in parallel",
  imposedMagnetic: "Imposed magnetic setting Im (A)",
  automatic: "automatic",
  advanced: "Advanced settings",
  duplicateName: "Two elements share the tag “{name}”.",
  selectHint: "Click a board or a circuit in the diagram.",
  view: "View",
  viewDiagram: "Diagram",
  viewTable: "Circuit table",
  zoom: "Zoom",
  zoomIn: "Zoom in",
  zoomOut: "Zoom out",
  zoomFit: "Fit to width",
  tableSkipped: "Pasted cells left out because they could not be read or did not fit: {n}. Check these rows.",
  tableHint: "Enter goes to the next row. A block copied from Excel pastes into several cells at once.",
  tableSearch: "Find a name",
  tableFaults: "To review only",
  tableCount: "{n} of {total}",
  tableIb: "IB (A)",
  tableSection: "Section (mm²)",
  results: "Results",
  ib: "Design current IB",
  device: "Protective device",
  mcb: "Circuit-breaker",
  adjustable: "Adjustable circuit-breaker",
  breaking: "Breaking capacity needed",
  section: "Cross-section",
  iz: "Current-carrying capacity Iz",
  drop: "Voltage drop of the cable",
  dropTotal: "Voltage drop from the origin",
  lmax: "Maximum protected length (TN)",
  ik3max: "Maximum three-phase fault current",
  ik3min: "Minimum three-phase fault current",
  ik3motors: "of which fed by the motors (IEC 60909)",
  boardBalance: "Board balance (after diversity)",
  arcShort: "Arc",
  arcTitle: "Arc flash (IEEE 1584-2018 model)",
  arcEnable: "Compute the arc flash at this board",
  arcPreset: "Equipment type",
  arcPresetSwitchgear: "LV power switchboard (main board)",
  arcPresetPanel: "Distribution board, motor control centre",
  arcPresetJunction: "Cable junction box",
  arcPresetHint: "Fills in the typical gap and working distance, cross-checked between two free sources",
  arcElectrodes: "Electrode configuration",
  arcGap: "Gap between conductors (mm)",
  arcDistance: "Working distance (mm)",
  arcDuration: "Clearing time at Iarc (ms)",
  arcReducedDuration: "Clearing time at Iarc,min (ms)",
  arcAutoDuration: "auto (B or C curve MCB)",
  arcWidth: "Enclosure width (mm)",
  arcHeight: "Enclosure height (mm)",
  arcDepth: "Enclosure depth (mm)",
  arcEnergy: "Incident energy (arc flash)",
  arcBoundary: "Arc flash boundary (1.2 cal/cm²)",
  arcCurrents: "Arcing current Iarc / Iarc,min",
  arcDurations: "Clearing times used",
  arcDerived: "derived from the MCB (IEC 60898-1: under 0.1 s)",
  arcIkCase: "Governing case",
  arcIkMax: "maximum fault current",
  arcIkMin: "minimum fault current",
  arcRefused: "Arc flash not computed",
  arcProvenance: "Coefficients from cross-checked free libraries, not from the standard itself",
  checker: "Checked by",
  bulkTitle: "Change its {n} circuits at once",
  bulkLaying: "Apply this installation to all",
  bulkCurve: "Apply this curve to all",
  approver: "Approved by",
  revisions: "Revisions",
  revisionIndex: "Rev.",
  revisionNote: "Description",
  addRevision: "New revision",
  firstIssue: "First issue",
  phase: "Phase",
  phaseAuto: "Automatic (balancing)",
  phaseChosen: "automatic balancing",
  phaseCurrents: "Phase currents (after diversity)",
  imbalance: "Imbalance (deviation from the mean current)",
  checks: "Checks",
  corrections: "Corrections applied",
  unchecked: "Not checked (missing data)",
  refused: "Calculation refused",
  ok: "compliant",
  ko: "not compliant",
  genTitle: "Backup generator set",
  transformers: "Identical transformers in parallel",
  transformersMin: "Fewest transformers in service",
  transformersHint: "Maximum fault current and breaking capacities: all transformers in parallel. Minimum fault current, protection of persons and loading: the fewest in service.",
  standard: "Project standard",
  standardIec: "IEC 60364",
  standardNf: "NF C 15-100",
  dwellingCircuit: "Dwelling circuit (NF C 15-100, 7-771)",
  dwellingNone: "None (not a dwelling)",
  points: "Number of points or sockets",
  dwellingHint: "The circuit type sets the minimum section, the maximum breaker rating and the number of points: the platform applies them when sizing.",
  upsEnable: "Provide an uninterruptible power supply (UPS)",
  upsHint: "On battery, the inverter limits the short-circuit current: the engine checks the UPS loading and that every device downstream still trips instantaneously on this limited current, phase-to-neutral faults included.",
  upsBoard: "Board on UPS",
  upsKva: "UPS power (kVA)",
  upsIkMultiple: "Inverter short-circuit current (× In, data sheet)",
  upsHold: "How long it holds this current (ms), optional",
  upsIk: "Min. fault current on UPS",
  toEnter: "to enter",
  catTitle: "Device catalogue",
  catCount: "{n} references",
  catEmpty: "none (generic devices)",
  catHint: "Import your suppliers' references (Excel or CSV, one row per device). For each device, the platform picks the reference with the leanest sufficient breaking capacity and checks that capacity. No reference is supplied: the values come from your catalogues.",
  catImport: "Import a catalogue (Excel, CSV)",
  catTemplate: "Download the template",
  catClear: "Clear the catalogue",
  catRead: "{n} references read.",
  catRejected: "Row {line} set aside: {issues}.",
  catNoHeader: "File not recognised: it needs a header row with at least Reference, Rating and Breaking capacity.",
  catReference: "Reference",
  catIssues: {reference: "missing reference", kind: "type to state (modular or adjustable)", rating: "rating", breaking: "breaking capacity (kA)", curve: "curve B, C or D", poles: "poles", ir: "Ir setting range"},
  ifcSource: "IFC property read",
  ifcEstimated: "(estimated)",
  ifcNote: "IFC model: loads, boards and powers read from the model, with the property used. Lengths estimated along right angles between the device and its board, with no allowance for the actual route: to check. cos φ and phases missing from the model are to complete.",
  exportDossier: "Full design file (.zip)",
  dossier: {"files": {"note": "calculation-note.html", "diagram": "single-line-diagram.dxf", "schedule": "cable-schedule.csv", "quantities": "cable-quantities.csv", "devices": "protective-devices.csv", "readme": "README.txt", "archive": "design-file.zip"}, "devicesHeader": ["Tag", "Upstream board", "Type", "Rating or settings", "Poles", "Breaking capacity needed (kA)", "Manufacturer", "Reference", "Breaking capacity of the reference (kA)"], "devicesSummaryHeader": ["Type", "Rating or settings", "Poles", "Manufacturer", "Reference", "Quantity"], "readme": {"title": "Electrical design file", "contents": "Contents:", "describe": {"note": "full calculation note, to open in a browser and print to PDF", "diagram": "single-line diagram, for AutoCAD, DraftSight or LibreCAD", "schedule": "cable and protection schedule (spreadsheet)", "quantities": "cable quantities by section and installation method (spreadsheet)", "devices": "list of protective devices, with catalogue references and quantities (spreadsheet)", "project": "project file, to reopen in the platform or compare with a later revision"}, "status": "Status of the study:", "compliant": "every check is met", "notCompliant": "non-compliant elements:", "unchecked": "points not checked for lack of data (details in the note):", "revision": "Revision", "date": "Date", "sources": "sources cited in the note:", "elements": "elements (boards and circuits)", "madeWith": "Made with"}, "mcb": "Miniature circuit-breaker", "adjustable": "Adjustable circuit-breaker"},
  genEnable: "Provide a backup generator set",
  genBoard: "Board supplied in backup",
  genKva: "Generator rating (kVA)",
  genIkMultiple: "Generator sustained short-circuit current (× In, data sheet)",
  genXd: "Subtransient x\"d (%), optional",
  genHint: "The engine checks that the generator carries the load of the backed-up board and that every device downstream still trips instantaneously on its sustained fault current.",
  backupIk: "Min. fault current on generator",
  checkNames: {
    breaking_capacity: "Breaking capacity (catalogue)",
    ups_loading: "UPS loading",
    ups_fault_trip: "Tripping on UPS (limited current)",
    ups_hold_time: "Current held by the inverter",
    dwelling_section: "Minimum circuit section (7-771)",
    dwelling_breaker: "Maximum circuit breaker rating (7-771)",
    dwelling_points: "Number of points (7-771)",
    generator_loading: "Generator loading",
    backup_fault_trip: "Tripping on the generator (sustained fault current)",
    ib_le_in: "IB ≤ In",
    neutral_current: "Neutral current (imbalance)",
    section: "Current-carrying capacity",
    voltage_drop: "Voltage drop",
    tn_length: "Fault protection (TN)",
    tt_earth_resistance: "Earth electrode (TT)",
    sc_length: "Short circuit at the far end",
    starting_drop: "Voltage drop at start",
  },
  alternatives: "Possible alternatives",
  correctionText: {
    section_raised_starting_drop: "Cross-section raised from {from} to {to} mm² for the voltage drop at start.",
    starting_drop_unresolved:
      "Drop at start too high: soft starter, star-delta, drive, or impose a larger section.",
    alternative_magnetic_setting:
      "Option without extra copper: keep {section} mm² with an instantaneous setting Im ≤ {im} A (check the breaker's setting range, selectivity and inrush currents).",
    alternative_curve:
      "Option without extra copper: keep {section} mm² with curve {curve} (check the load's inrush current and selectivity).",
    alternative_rcd:
      "Option without extra copper: keep {section} mm² and provide fault protection by a residual current device IΔn ≤ {idn} mA (fault current {fault} A, disconnection within 0.15 s). The breaker remains the short-circuit protection; TN-S required downstream (no RCD on a PEN conductor).",
    section_raised_short_circuit:
      "Cross-section raised from {from} to {to} mm² so that the minimum short-circuit current trips the device.",
    short_circuit_unresolved:
      "Length above the length protected against short circuits: lower the magnetic setting, shorten or raise the section.",
    section_raised_voltage_drop: "Cross-section raised from {from} to {to} mm² for the voltage drop.",
    section_raised_fault_protection: "Cross-section raised from {from} to {to} mm² for fault protection.",
    voltage_drop_unresolved:
      "Voltage drop too high even at the largest section: shorten, use parallel cables or supply from closer.",
    fault_protection_unresolved:
      "Length above Lmax: add an RCD, supplementary bonding or shorten the circuit.",
  },
  uncheckedText: {
    "catalogue: no reference picked without the fault level": "Catalogue: no reference picked without the fault level",
    "catalogue: no reference matches this device (rating, curve, poles, breaking capacity)": "Catalogue: no reference fits (rating, curve, poles, breaking capacity)",
    "UPS: the inverter must hold its fault current until the device trips (hold time on the data sheet, clearing time on the device curve)": "UPS: the inverter must hold its fault current until the device trips (hold time on the UPS data sheet, clearing time on the device curve)",
    "transformers in parallel: same ratio, vector group and short-circuit voltage (rating plates)": "Transformers in parallel: same ratio, vector group and short-circuit voltage (rating plates)",
    "dwelling circuit: number of points to give": "Dwelling circuit: number of points to enter",
    "dwelling circuit: minimum section not confirmed by two sources": "Dwelling circuit: minimum section not confirmed by two sources, not checked",
    "dwelling circuit: maximum breaker rating not confirmed by two sources": "Dwelling circuit: maximum breaker rating not confirmed by two sources, not checked",
    "dwelling circuit: maximum number of points not confirmed by two sources": "Dwelling circuit: maximum number of points not confirmed by two sources, not checked",
    "backup supply: a phase-to-neutral fault on the generator needs its zero-sequence and negative-sequence reactances (data sheet)":
      "Backup supply: a phase-to-neutral fault on the generator needs its zero-sequence and negative-sequence reactances (data sheet)",
    "thermal withstand: I²t of the device (manufacturer data)":
      "Thermal withstand: I²t of the device (manufacturer data)",
    "TT: RA and IΔn needed": "TT: enter RA and IΔn",
    "motor starting: cos φ at start needed": "Starting: enter the power factor at start",
    "motor starting: acceptable drop to set": "Starting: set the acceptable drop (machine requirement)",
    "IT: second-fault check needs the network data": "IT: second-fault check to be done",
    "conventional method not given above 240 mm²":
      "Maximum lengths: conventional method not given above 240 mm²",
    "parallel cables: same length, section and routing (equal current sharing)":
      "Cables in parallel: same length, cross-section and routing (equal current sharing)",
  },
  reportTitle: "Installation calculation note",
  reportDiagram: "Single-line diagram",
  reportSchedule: "Cable and protection schedule",
  reportNotes: "Corrections and items to check",
  reportSources: "Sources",
  reportDisclaimer:
    "Values computed or cross-checked against at least two free sources, pending comparison with the official standards. The designer remains responsible for checking the project and choosing the equipment.",
  verdict: "Verdict",
  element: "Tag",
  duplicate: "Duplicate",
  paste: "Import a load list (Excel, CSV)",
  pasteHelp:
    "Open a file or paste the load list copied from Excel, with its header row: columns (tag, board, power in W, kW or kVA, power factor, phases or voltage, length, quantity, ku, installation method) are recognised by their titles. Without headers: tag, board, kW, power factor, phases, length. Unknown boards are created.",
  pasteApply: "Add the circuits",
  pasteRejected: "Lines not read: {lines}.",
  compare: "Compare with a previous revision",
  compareTitle: "Changes since revision {label}",
  compareNone: "No change since revision {label}.",
  compareClear: "Remove the comparison",
  compareFailed: "Unreadable project file for the comparison.",
  compareAdded: "added",
  compareRemoved: "removed",
  compareChanged: "changed",
  compareSupply: "Supply",
  compareComputing: "Recomputing the previous revision…",
  compareHeader: ["Item", "Change", "Data changed", "Effect on the results"],
  compareFields: { ups: "UPS", standard: "Standard", dwelling: "Dwelling circuit", points: "Points", parent: "Fed from", length: "Length", method: "Installation method", material: "Conductor", insulation: "Insulation", curve: "Curve", imposedRating: "Imposed rating", imposedSection: "Imposed section", diversity: "ks", power: "Power", powerFactor: "Power factor", phases: "Phases", utilisation: "ku", status: "Compliance", device: "Protection", section: "Section", drop: "Drop from the origin", ik: "Max fault current", arc: "Arc energy", transformer: "Transformer", ukr: "ukr", lvVoltage: "LV no-load voltage", earthing: "Earthing system", mvFault: "MV fault level max / min" },
  compareValues: { compliant: "compliant", notCompliant: "not compliant", refused: "refused", copper: "copper", aluminium: "aluminium" },
  importFile: "Open an Excel (.xlsx) or CSV file, or an IFC model",
  importDetected: "Columns recognised (editable)",
  importNone: "not used",
  importUnit: "Power unit",
  importUnitPower: "Power per unit (× quantity)",
  importAllReady: "{n} circuits ready to import",
  importReady: "{n} circuits ready, {m} lines to correct: complete them below or they will not be imported",
  importApply: "Add the {n} circuits",
  importXls: "Old .xls format: save the file as .xlsx or CSV.",
  importError: "Unreadable file.",
  importLine: "Line",
  importStatus: "Status",
  importOk: "ready",
  importFields: { name: "Tag", label: "Description", board: "Board", power: "Power", pf: "Power factor", phases: "Phases", voltage: "Voltage", length: "Length", use: "Type (lighting)", method: "Installation method", ku: "ku", quantity: "Quantity" },
  importIssues: { noName: "no tag", noBoard: "no board", noPower: "power missing or unreadable", powerUnit: "power unit to state", noPf: "no power factor", badPf: "power factor outside 0 to 1", kvaNeedsPf: "power factor needed to convert kVA", noPhases: "number of phases missing", badPhases: "phases or voltage not recognised", noLength: "no length", badKu: "ku outside 0 to 1", badQuantity: "unreadable quantity" },
  cancel: "Cancel",
  exportCsv: "Cable schedule (Excel)",
  exportQuantities: "Cable quantities (Excel)",
  quantitiesHeader: ["Conductor", "Insulation", "Supply", "Cross-section (mm²)", "PE (mm²)", "Circuits", "Cables", "Total length (m)"],
  reportQuantities: "Cable quantities",
  quantitiesNote: "Route lengths as entered, parallel cables counted, with no allowance for terminations or waste.",
  typical: "Typical load",
  typicalHint: "Starting values, to adapt to the actual equipment.",
  typicalNames: {
    lighting: "Lighting",
    sockets: "Socket outlets",
    water_heater: "Water heater",
    cooking: "Cooking",
    air_conditioning: "Air conditioning",
    motor: "Three-phase motor",
    ev_7kw: "EV charger 7.4 kW",
    ev_22kw: "EV charger 22 kW",
  },
  scheduleHeader: [
    "Tag", "Fed from", "IB (A)", "Device", "Breaking capacity (kA)", "Method", "Conductor", "Insulation",
    "Section (mm²)", "PE (mm²)", "Iz (A)", "L (m)", "Cable drop (%)", "Drop from origin (%)", "Lmax (m)", "Verdict", "Phase",
  ],
  lengthToFill: "length to fill in",
  saved: "Saved",
  cartouche: "Title block",
  scLmax: "Maximum length protected against short circuits",
  harmonics: "Third-harmonic content (%)",
  exportDxf: "Diagram (AutoCAD DXF)",
  dxfLegend: "Green: compliant - Red: to review - Orange: calculation refused",
  undo: "↶ Undo",
  redo: "↷ Redo",
  targetPf: "Target power factor (correction)",
  origin: "Balance at the origin",
  originItems: {
    p: "P",
    q: "Q",
    s: "S",
    pf: "Power factor",
    units: "Transformers",
    unitsValue: "{n} in parallel, {m} at least",
    loading: "Transformer loading",
    needed: "Sufficient transformer",
    neededPer: "Sufficient transformer (each)",
    bank: "Capacitor bank",
    h0: "Resonance order",
  },
  transformerOverload: "The transformer is overloaded: use at least {kva} kVA.",
  motorStart: "Motor starting (manufacturer data)",
  startRatio: "Id / In",
  startPf: "Power factor at start",
  startLimit: "Acceptable drop at start (%)",
  startDrop: "Voltage drop at start",
  selectivity: "Selectivity with the upstream device",
  selectivityText: {
    total: "total (settings)",
    partial: "partial up to {limit} (settings only; manufacturer tables may extend it)",
    none: "not ensured by the settings (Ir ratio < 1.6)",
  },
};

const es: ProjectText = {
  ...en,
  title: "Proyecto: esquema unifilar calculado en directo",
  intro:
    "Describa sus cuadros y salidas en el esquema o en la tabla. Protecciones, secciones, caídas de tensión y cortocircuitos se recalculan en cada cambio.",
  example: "Ejemplo",
  blank: "Proyecto nuevo",
  menuProject: "Proyecto",
  menuExport: "Exportar",
  exportJson: "Guardar (archivo)",
  importJson: "Abrir un archivo",
  importFailed: "Este archivo no es un proyecto válido.",
  print: "Nota de cálculo del proyecto (PDF)",
  computing: "Calculando…",
  stale: "Resultados no actualizados: corrija el error de abajo.",
  summary: "{total} salidas · {ok} conformes · {ko} por revisar · {fixes} correcciones aplicadas",
  allCompliant: "Todo el esquema es conforme.",
  showFaults: "Ver el primer incumplimiento",
  supply: "Alimentación",
  transformer: "Transformador",
  transformerKva: "Potencia (kVA)",
  ukr: "Tensión de cortocircuito ucc (%)",
  losses: "Pérdidas en carga (W)",
  mvVoltage: "Tensión MT (kV)",
  mvScMax: "Icc MT máxima (kA)",
  mvScMin: "Icc MT mínima (kA)",
  lvVoltage: "Tensión BT en vacío (V)",
  earthing: "Esquema de conexión a tierra",
  installationType: "Tipo de alimentación (caída de tensión)",
  rcd: "Sensibilidad del diferencial IΔn (mA)",
  earthResistance: "Resistencia de la toma de tierra RA (Ω)",
  board: "Cuadro",
  load: "Salida",
  addLoad: "+ Salida",
  addBoard: "+ Subcuadro",
  remove: "Eliminar",
  removeBlocked: "Elimine primero lo que alimenta este cuadro.",
  name: "Referencia",
  parent: "Alimentado desde",
  fromTransformer: "Transformador",
  powerKw: "Potencia (kW)",
  powerFactor: "cos φ",
  phases: "Alimentación",
  single: "Monofásico",
  three: "Trifásico",
  length: "Longitud (m)",
  use: "Uso",
  method: "Método de instalación",
  material: "Conductor",
  insulation: "Aislamiento",
  ambient: "Temperatura ambiente (°C)",
  circuits: "Circuitos agrupados",
  arrangement: "Disposición del agrupamiento",
  arrangementParallel: "Disposición si hay cables en paralelo",
  arrangementNone: "No indicada (sin cables en paralelo)",
  ku: "Factor de utilización ku",
  ks: "Factor de simultaneidad ks",
  curve: "Curva",
  imposedRating: "Calibre impuesto (A)",
  imposedSection: "Sección impuesta (mm²)",
  imposedParallel: "Cables en paralelo impuestos",
  imposedMagnetic: "Ajuste magnético Im impuesto (A)",
  automatic: "automático",
  advanced: "Ajustes avanzados",
  duplicateName: "Dos elementos tienen la referencia «{name}».",
  selectHint: "Haga clic en un cuadro o una salida del esquema.",
  view: "Vista",
  viewDiagram: "Esquema",
  viewTable: "Tabla de circuitos",
  zoom: "Zoom",
  zoomIn: "Ampliar",
  zoomOut: "Reducir",
  zoomFit: "Ajustar al ancho",
  tableSkipped: "Celdas pegadas omitidas por ilegibles o sobrantes: {n}. Revise esas filas.",
  tableHint: "Intro pasa a la fila siguiente. Un bloque copiado de Excel se pega en varias celdas a la vez.",
  tableSearch: "Buscar un nombre",
  tableFaults: "Solo por revisar",
  tableCount: "{n} de {total}",
  tableIb: "IB (A)",
  tableSection: "Sección (mm²)",
  results: "Resultados",
  ib: "Corriente de empleo IB",
  device: "Protección",
  mcb: "Interruptor automático",
  adjustable: "Interruptor automático regulable",
  breaking: "Poder de corte requerido",
  section: "Sección",
  iz: "Intensidad admisible Iz",
  drop: "Caída de tensión del cable",
  dropTotal: "Caída de tensión desde el origen",
  lmax: "Longitud máxima protegida (TN)",
  ik3max: "Icc trifásica máxima",
  ik3min: "Icc trifásica mínima",
  ik3motors: "de la cual aportan los motores (IEC 60909)",
  boardBalance: "Balance del cuadro (con simultaneidad)",
  arcShort: "Arco",
  arcTitle: "Arco eléctrico (modelo IEEE 1584-2018)",
  arcEnable: "Calcular el arco eléctrico de este cuadro",
  arcPreset: "Tipo de equipo",
  arcPresetSwitchgear: "Cuadro general BT de potencia",
  arcPresetPanel: "Cuadro secundario, centro de control de motores",
  arcPresetJunction: "Caja de empalme de cables",
  arcPresetHint: "Rellena la separación y la distancia de trabajo típicas, contrastadas entre dos fuentes libres",
  arcElectrodes: "Configuración de electrodos",
  arcGap: "Separación entre conductores (mm)",
  arcDistance: "Distancia de trabajo (mm)",
  arcDuration: "Tiempo de corte a Iarc (ms)",
  arcReducedDuration: "Tiempo de corte a Iarc,min (ms)",
  arcAutoDuration: "auto (interruptor curva B o C)",
  arcWidth: "Anchura del armario (mm)",
  arcHeight: "Altura del armario (mm)",
  arcDepth: "Profundidad del armario (mm)",
  arcEnergy: "Energía incidente (arco)",
  arcBoundary: "Frontera de arco (1,2 cal/cm²)",
  arcCurrents: "Corriente de arco Iarc / Iarc,min",
  arcDurations: "Tiempos de corte usados",
  arcDerived: "deducidos del interruptor (IEC 60898-1: menos de 0,1 s)",
  arcIkCase: "Caso determinante",
  arcIkMax: "Icc máxima",
  arcIkMin: "Icc mínima",
  arcRefused: "Arco eléctrico no calculado",
  arcProvenance: "Coeficientes de bibliotecas libres contrastadas, no de la norma misma",
  checker: "Verificado por",
  bulkTitle: "Modificar sus {n} circuitos a la vez",
  bulkLaying: "Aplicar esta instalación a todos",
  bulkCurve: "Aplicar esta curva a todos",
  approver: "Aprobado por",
  revisions: "Revisiones",
  revisionIndex: "Revisión",
  revisionNote: "Objeto de la revisión",
  addRevision: "Nueva revisión",
  firstIssue: "Primera emisión",
  phase: "Fase",
  phaseAuto: "Automática (equilibrado)",
  phaseChosen: "equilibrado automático",
  phaseCurrents: "Corrientes por fase (con simultaneidad)",
  imbalance: "Desequilibrio (desviación respecto a la corriente media)",
  checks: "Verificaciones",
  corrections: "Correcciones aplicadas",
  unchecked: "No verificado (faltan datos)",
  refused: "Cálculo rechazado",
  ok: "conforme",
  ko: "no conforme",
  genTitle: "Grupo electrógeno de emergencia",
  transformers: "Transformadores idénticos en paralelo",
  transformersMin: "Transformadores en servicio como mínimo",
  transformersHint: "Icc máxima y poderes de corte: todos los transformadores en paralelo. Icc mínima, protección de personas y carga: el número mínimo en servicio.",
  standard: "Norma del proyecto",
  standardIec: "IEC 60364",
  standardNf: "NF C 15-100",
  dwellingCircuit: "Circuito de vivienda (NF C 15-100, 7-771)",
  dwellingNone: "Ninguno (fuera de vivienda)",
  points: "Número de puntos o tomas",
  dwellingHint: "El tipo de circuito fija la sección mínima, el calibre máximo y el número de puntos: la plataforma los aplica al dimensionar.",
  upsEnable: "Prever un sistema de alimentación ininterrumpida (SAI)",
  upsHint: "Con batería, el ondulador limita la corriente de cortocircuito: el motor verifica la carga del SAI y que cada protección aguas abajo siga disparando instantáneamente con esta corriente limitada, incluido el defecto fase-neutro.",
  upsBoard: "Cuadro alimentado por el SAI",
  upsKva: "Potencia del SAI (kVA)",
  upsIkMultiple: "Corriente de cortocircuito del ondulador (× In, ficha del fabricante)",
  upsHold: "Duración de esta corriente (ms), opcional",
  upsIk: "Icc mín. con SAI",
  toEnter: "por indicar",
  catTitle: "Catálogo de protecciones",
  catCount: "{n} referencias",
  catEmpty: "ninguno (protecciones genéricas)",
  catHint: "Importe las referencias de sus proveedores (Excel o CSV, una fila por aparato). Para cada protección, la plataforma elige la referencia con el poder de corte suficiente más ajustado y verifica ese poder de corte. No se suministra ninguna referencia: los valores vienen de sus catálogos.",
  catImport: "Importar un catálogo (Excel, CSV)",
  catTemplate: "Descargar la plantilla",
  catClear: "Vaciar el catálogo",
  catRead: "{n} referencias leídas.",
  catRejected: "Fila {line} descartada: {issues}.",
  catNoHeader: "Archivo no reconocido: necesita una fila de títulos con al menos Referencia, Calibre y Poder de corte.",
  catReference: "Referencia",
  catIssues: {reference: "falta la referencia", kind: "tipo por precisar (modular o regulable)", rating: "calibre", breaking: "poder de corte (kA)", curve: "curva B, C o D", poles: "polos", ir: "rango de ajuste Ir"},
  ifcSource: "Propiedad IFC leída",
  ifcEstimated: "(estimada)",
  ifcNote: "Modelo IFC: receptores, cuadros y potencias leídos del modelo, con la propiedad utilizada. Longitudes estimadas en ángulo recto entre el aparato y su cuadro, sin margen para el recorrido real: por verificar. El cos φ y las fases que faltan en el modelo deben completarse.",
  exportDossier: "Expediente completo (.zip)",
  dossier: {"files": {"note": "nota-de-calculo.html", "diagram": "esquema-unifilar.dxf", "schedule": "cuadro-de-cables.csv", "quantities": "medicion-de-cables.csv", "devices": "lista-de-protecciones.csv", "readme": "LEAME.txt", "archive": "expediente-estudio.zip"}, "devicesHeader": ["Referencia", "Cuadro aguas arriba", "Tipo", "Calibre o ajustes", "Polos", "Poder de corte requerido (kA)", "Fabricante", "Referencia del catálogo", "Poder de corte de la referencia (kA)"], "devicesSummaryHeader": ["Tipo", "Calibre o ajustes", "Polos", "Fabricante", "Referencia del catálogo", "Cantidad"], "readme": {"title": "Expediente de estudio eléctrico", "contents": "Contenido:", "describe": {"note": "nota de cálculo completa, para abrir en un navegador e imprimir en PDF", "diagram": "esquema unifilar, para AutoCAD, DraftSight o LibreCAD", "schedule": "cuadro de cables y protecciones (hoja de cálculo)", "quantities": "medición de cables por sección y modo de instalación (hoja de cálculo)", "devices": "lista de protecciones, con las referencias del catálogo y las cantidades (hoja de cálculo)", "project": "archivo de proyecto, para reabrir en la plataforma o comparar con una revisión posterior"}, "status": "Estado del estudio:", "compliant": "se cumplen todas las verificaciones", "notCompliant": "elementos no conformes:", "unchecked": "puntos no verificados por falta de datos (detalle en la nota):", "revision": "Revisión", "date": "Fecha", "sources": "fuentes citadas en la nota:", "elements": "elementos (cuadros y salidas)", "madeWith": "Generado con"}, "mcb": "Interruptor modular", "adjustable": "Interruptor regulable"},
  genEnable: "Prever un grupo electrógeno de emergencia",
  genBoard: "Cuadro socorrido",
  genKva: "Potencia del grupo (kVA)",
  genIkMultiple: "Icc permanente del grupo (× In, ficha del fabricante)",
  genXd: "x\"d subtransitoria (%), opcional",
  genHint: "El motor comprueba que el grupo soporta la carga del cuadro socorrido y que cada protección aguas abajo sigue disparando instantáneamente con su corriente de cortocircuito permanente.",
  backupIk: "Icc mín. con grupo",
  checkNames: {
    breaking_capacity: "Poder de corte (catálogo)",
    ups_loading: "Carga del SAI",
    ups_fault_trip: "Disparo con SAI (corriente limitada)",
    ups_hold_time: "Mantenimiento de la corriente por el ondulador",
    dwelling_section: "Sección mínima del circuito (7-771)",
    dwelling_breaker: "Calibre máximo del circuito (7-771)",
    dwelling_points: "Número de puntos (7-771)",
    generator_loading: "Carga del grupo electrógeno",
    backup_fault_trip: "Disparo con el grupo (Icc permanente)",
    ib_le_in: "IB ≤ In",
    neutral_current: "Corriente de neutro (desequilibrio)",
    section: "Intensidad admisible",
    voltage_drop: "Caída de tensión",
    tn_length: "Protección de las personas (TN)",
    tt_earth_resistance: "Toma de tierra (TT)",
    sc_length: "Cortocircuito al final de la línea",
    starting_drop: "Caída de tensión en el arranque",
  },
  alternatives: "Variantes posibles",
  correctionText: {
    section_raised_starting_drop: "Sección aumentada de {from} a {to} mm² por la caída de tensión en el arranque.",
    starting_drop_unresolved:
      "Caída en el arranque excesiva: arrancador suave, estrella-triángulo, variador o sección mayor impuesta.",
    alternative_magnetic_setting:
      "Variante sin cobre adicional: mantener {section} mm² con un umbral magnético Im ≤ {im} A (verificar el rango de ajuste del interruptor, la selectividad y las puntas de corriente).",
    alternative_curve:
      "Variante sin cobre adicional: mantener {section} mm² con la curva {curve} (verificar las puntas de corriente del receptor y la selectividad).",
    alternative_rcd:
      "Variante sin cobre adicional: mantener {section} mm² y proteger contra los contactos indirectos con un diferencial IΔn ≤ {idn} mA (corriente de defecto {fault} A, corte en menos de 0,15 s). El interruptor sigue siendo la protección contra cortocircuitos; esquema TN-S obligatorio aguas abajo (ningún diferencial sobre un PEN).",
    section_raised_short_circuit:
      "Sección aumentada de {from} a {to} mm² para que el cortocircuito mínimo haga disparar la protección.",
    short_circuit_unresolved:
      "Longitud superior a la protegida contra cortocircuitos: bajar el ajuste magnético, acortar o aumentar la sección.",
    section_raised_voltage_drop: "Sección aumentada de {from} a {to} mm² por la caída de tensión.",
    section_raised_fault_protection:
      "Sección aumentada de {from} a {to} mm² por la protección de las personas.",
    voltage_drop_unresolved:
      "Caída de tensión excesiva incluso con la mayor sección: acortar, cables en paralelo o alimentar desde más cerca.",
    fault_protection_unresolved:
      "Longitud superior a Lmax: añadir un diferencial, una conexión equipotencial suplementaria o acortar.",
  },
  uncheckedText: {
    "catalogue: no reference picked without the fault level": "Catálogo: ninguna referencia elegida sin la corriente de cortocircuito",
    "catalogue: no reference matches this device (rating, curve, poles, breaking capacity)": "Catálogo: ninguna referencia conviene (calibre, curva, polos, poder de corte)",
    "UPS: the inverter must hold its fault current until the device trips (hold time on the data sheet, clearing time on the device curve)": "SAI: el ondulador debe mantener su corriente de defecto hasta el disparo (duración en la ficha del SAI, tiempo de corte en la curva del dispositivo)",
    "transformers in parallel: same ratio, vector group and short-circuit voltage (rating plates)": "Transformadores en paralelo: misma relación, mismo grupo de conexión y misma tensión de cortocircuito (placas de características)",
    "dwelling circuit: number of points to give": "Circuito de vivienda: número de puntos por indicar",
    "dwelling circuit: minimum section not confirmed by two sources": "Circuito de vivienda: sección mínima no confirmada por dos fuentes, no verificada",
    "dwelling circuit: maximum breaker rating not confirmed by two sources": "Circuito de vivienda: calibre máximo no confirmado por dos fuentes, no verificado",
    "dwelling circuit: maximum number of points not confirmed by two sources": "Circuito de vivienda: número máximo de puntos no confirmado por dos fuentes, no verificado",
    "backup supply: a phase-to-neutral fault on the generator needs its zero-sequence and negative-sequence reactances (data sheet)":
      "Socorro: un defecto fase-neutro en el grupo requiere sus reactancias homopolar e inversa (ficha del fabricante)",
    "thermal withstand: I²t of the device (manufacturer data)":
      "Esfuerzo térmico: I²t del dispositivo (dato del fabricante)",
    "TT: RA and IΔn needed": "TT: indicar RA e IΔn",
    "motor starting: cos φ at start needed": "Arranque: indicar el cos φ en el arranque",
    "motor starting: acceptable drop to set": "Arranque: fijar la caída admisible (exigencia de la máquina)",
    "IT: second-fault check needs the network data": "IT: verificación del segundo defecto pendiente",
    "conventional method not given above 240 mm²":
      "Longitudes máximas: método convencional no aplicable por encima de 240 mm²",
    "parallel cables: same length, section and routing (equal current sharing)":
      "Cables en paralelo: misma longitud, sección y recorrido (reparto igual de la corriente)",
  },
  reportTitle: "Nota de cálculo de la instalación",
  reportDiagram: "Esquema unifilar",
  reportSchedule: "Lista de cables y protecciones",
  reportNotes: "Correcciones y puntos por verificar",
  reportSources: "Fuentes",
  reportDisclaimer:
    "Valores calculados o contrastados con al menos dos fuentes libres, pendientes de comparación con las normas oficiales. El proyectista sigue siendo responsable de verificar el proyecto y elegir el material.",
  verdict: "Veredicto",
  element: "Referencia",
  duplicate: "Duplicar",
  paste: "Importar un balance (Excel, CSV)",
  pasteHelp:
    "Abra un archivo o pegue el balance copiado desde Excel, con su fila de encabezados: las columnas (referencia, cuadro, potencia en W, kW o kVA, cos φ, fases o tensión, longitud, cantidad, ku, método de instalación) se reconocen por sus títulos. Sin encabezados: referencia, cuadro, kW, cos φ, fases, longitud. Los cuadros desconocidos se crean.",
  pasteApply: "Añadir las salidas",
  pasteRejected: "Líneas no leídas: {lines}.",
  compare: "Comparar con un índice anterior",
  compareTitle: "Cambios desde el índice {label}",
  compareNone: "Ningún cambio desde el índice {label}.",
  compareClear: "Quitar la comparación",
  compareFailed: "Archivo de proyecto ilegible para la comparación.",
  compareAdded: "añadido",
  compareRemoved: "eliminado",
  compareChanged: "modificado",
  compareSupply: "Alimentación",
  compareComputing: "Recalculando el índice anterior…",
  compareHeader: ["Elemento", "Cambio", "Datos modificados", "Efecto en los resultados"],
  compareFields: { ups: "SAI", standard: "Norma", dwelling: "Circuito de vivienda", points: "Puntos", parent: "Alimentado por", length: "Longitud", method: "Método de instalación", material: "Conductor", insulation: "Aislamiento", curve: "Curva", imposedRating: "Calibre impuesto", imposedSection: "Sección impuesta", diversity: "ks", power: "Potencia", powerFactor: "cos φ", phases: "Fases", utilisation: "ku", status: "Conformidad", device: "Protección", section: "Sección", drop: "Caída desde el origen", ik: "Icc máx.", arc: "Energía de arco", transformer: "Transformador", ukr: "ucc", lvVoltage: "Tensión BT en vacío", earthing: "Esquema de conexión a tierra", mvFault: "Icc MT máx. / mín." },
  compareValues: { compliant: "conforme", notCompliant: "no conforme", refused: "rechazado", copper: "cobre", aluminium: "aluminio" },
  importFile: "Abrir un archivo Excel (.xlsx), CSV o un modelo IFC",
  importDetected: "Columnas reconocidas (modificables)",
  importNone: "no usada",
  importUnit: "Unidad de potencia",
  importUnitPower: "Potencia unitaria (× cantidad)",
  importAllReady: "{n} circuitos listos para importar",
  importReady: "{n} circuitos listos, {m} líneas por corregir: complételas abajo o no se importarán",
  importApply: "Añadir los {n} circuitos",
  importXls: "Formato .xls antiguo: guarde el archivo en .xlsx o CSV.",
  importError: "Archivo ilegible.",
  importLine: "Línea",
  importStatus: "Estado",
  importOk: "listo",
  importFields: { name: "Referencia", label: "Designación", board: "Cuadro", power: "Potencia", pf: "cos φ", phases: "Fases", voltage: "Tensión", length: "Longitud", use: "Tipo (alumbrado)", method: "Método de instalación", ku: "ku", quantity: "Cantidad" },
  importIssues: { noName: "sin referencia", noBoard: "sin cuadro", noPower: "potencia ausente o ilegible", powerUnit: "unidad de potencia por indicar", noPf: "sin cos φ", badPf: "cos φ fuera de 0 a 1", kvaNeedsPf: "cos φ necesario para convertir los kVA", noPhases: "número de fases ausente", badPhases: "fases o tensión no reconocidas", noLength: "sin longitud", badKu: "ku fuera de 0 a 1", badQuantity: "cantidad ilegible" },
  cancel: "Cancelar",
  exportCsv: "Lista de cables (Excel)",
  exportQuantities: "Medición de cables (Excel)",
  quantitiesHeader: ["Conductor", "Aislamiento", "Alimentación", "Sección (mm²)", "PE (mm²)", "Circuitos", "Cables", "Longitud total (m)"],
  reportQuantities: "Medición de cables",
  quantitiesNote: "Longitudes de recorrido introducidas, cables en paralelo contados, sin margen para conexiones ni recortes.",
  typical: "Receptor tipo",
  typicalHint: "Valores de partida, a adaptar al material real.",
  typicalNames: {
    lighting: "Alumbrado",
    sockets: "Tomas de corriente",
    water_heater: "Calentador de agua",
    cooking: "Cocina",
    air_conditioning: "Climatización",
    motor: "Motor trifásico",
    ev_7kw: "Punto de recarga 7,4 kW",
    ev_22kw: "Punto de recarga 22 kW",
  },
  scheduleHeader: [
    "Referencia", "Alimentado desde", "IB (A)", "Protección", "Poder de corte (kA)", "Instalación", "Conductor", "Aislamiento",
    "Sección (mm²)", "PE (mm²)", "Iz (A)", "L (m)", "ΔU cable (%)", "ΔU origen (%)", "Lmax (m)", "Veredicto", "Fase",
  ],
  lengthToFill: "longitud por indicar",
  saved: "Guardado",
  cartouche: "Cajetín de la nota",
  scLmax: "Longitud máxima protegida contra cortocircuitos",
  harmonics: "Tasa de tercer armónico (%)",
  exportDxf: "Esquema (DXF AutoCAD)",
  dxfLegend: "Verde: conforme - Rojo: por revisar - Naranja: cálculo rechazado",
  undo: "↶ Deshacer",
  redo: "↷ Rehacer",
  targetPf: "cos φ objetivo (compensación)",
  origin: "Balance en el origen",
  originItems: {
    p: "P",
    q: "Q",
    s: "S",
    pf: "cos φ",
    units: "Transformadores",
    unitsValue: "{n} en paralelo, {m} como mínimo",
    loading: "Carga del transformador",
    needed: "Transformador suficiente",
    neededPer: "Transformador suficiente (cada uno)",
    bank: "Batería de condensadores",
    h0: "Orden de resonancia",
  },
  transformerOverload: "El transformador está sobrecargado: usar al menos {kva} kVA.",
  motorStart: "Arranque del motor (datos del fabricante)",
  startRatio: "Id / In",
  startPf: "cos φ en el arranque",
  startLimit: "ΔU admisible en el arranque (%)",
  startDrop: "Caída de tensión en el arranque",
  selectivity: "Selectividad con aguas arriba",
  selectivityText: {
    total: "total (ajustes)",
    partial: "parcial hasta {limit} (solo ajustes; las tablas del fabricante pueden ampliarla)",
    none: "no asegurada por los ajustes (relación de Ir < 1,6)",
  },
};

export const projectText: Record<Locale, ProjectText> = { fr, en, es };

export function fill(template: string, values: Record<string, string | number>, locale?: Locale): string {
  return template.replace(/\{(\w+)\}/g, (_, key: string) => {
    const value = values[key];
    if (value === undefined) return `{${key}}`;
    const n = typeof value === "number" ? value : Number(value);
    return locale && value !== "" && Number.isFinite(n) ? new Intl.NumberFormat(locale).format(n) : String(value);
  });
}
