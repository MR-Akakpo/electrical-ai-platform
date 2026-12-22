import type { Locale } from "@/i18n/messages";
import { pick } from "@/i18n/tools";

export type Text = readonly [fr: string, en: string, es: string];

/** Picks the text and fills its {name} slots. */
export function say(text: Text | undefined, locale: Locale, params: Record<string, string> = {}): string {
  return (pick(text, locale) ?? "").replace(/\{(\w+)\}/g, (slot, name: string) => params[name] ?? slot);
}

// ---------------------------------------------------------------- navigation

export const VIEWS = ["home", "circuit", "solar", "project", "tools", "standards"] as const;
export type View = (typeof VIEWS)[number];

export const NAV: Record<View, Text> = {
  home: ["Accueil", "Home", "Inicio"],
  circuit: ["J'ai une charge", "I have a load", "Tengo una carga"],
  solar: ["Solaire autonome", "Off-grid solar", "Solar autónomo"],
  project: ["Projet complet", "Full project", "Proyecto completo"],
  tools: ["Calculateurs", "Calculators", "Calculadoras"],
  standards: ["Normes", "Standards", "Normas"],
};

export const HOME = {
  nav: ["Navigation principale", "Main navigation", "Navegación principal"],
  question: ["Quel câble, quelle protection ?", "Which cable, which breaker?", "¿Qué cable, qué protección?"],
  draws: ["Mon appareil consomme", "My appliance draws", "Mi aparato consume"],
  on: ["en", "on", "en"],
  at: ["à", "at", "a"],
  metres: ["m du tableau.", "m from the board.", "m del cuadro."],
  sample: [
    "Valeurs d'exemple : remplacez-les par les vôtres.",
    "Example values: replace them with yours.",
    "Valores de ejemplo: sustitúyalos por los suyos.",
  ],
  assumed: [
    "Ce que vous n'avez pas précisé est remplacé par une hypothèse prudente.",
    "Anything you have not specified is replaced by a safe assumption.",
    "Lo que no ha indicado se sustituye por una hipótesis prudente.",
  ],
  partial: [
    "Le pouvoir de coupure du disjoncteur dépend de l'origine de votre alimentation.",
    "The breaker's breaking capacity depends on where your supply comes from.",
    "El poder de corte del interruptor depende del origen de su suministro.",
  ],
  failed: ["Une vérification n'est pas satisfaite : ouvrez le détail.", "One check is not met: open the details.", "Una comprobación no se cumple: abra el detalle."],
  refine: ["Voir le détail et affiner", "See details and refine", "Ver el detalle y afinar"],
  waiting: ["Indiquez la puissance et la distance.", "Enter the power and the distance.", "Indique la potencia y la distancia."],
  choices: ["Que voulez-vous faire ?", "What do you want to do?", "¿Qué quiere hacer?"],
  lead: [
    "Du simple câble au projet complet : le même moteur de calcul, avec la formule et la source de chaque résultat.",
    "From a single cable to a full project: the same calculation engine, with the formula and source of every result.",
    "Del simple cable al proyecto completo: el mismo motor de cálculo, con la fórmula y la fuente de cada resultado.",
  ],
} satisfies Record<string, Text>;

export const CARDS: { view: View; title: Text; body: Text; level: Text }[] = [
  {
    view: "circuit",
    title: ["Choisir un câble et sa protection", "Choose a cable and its breaker", "Elegir un cable y su protección"],
    body: [
      "Vous connaissez une seule donnée de l'appareil : son courant ou sa puissance. Répondez à quatre questions.",
      "You know one figure of the appliance: its current or its power. Answer four questions.",
      "Conoce un solo dato del aparato: su corriente o su potencia. Responda a cuatro preguntas.",
    ],
    level: ["Sans connaissance préalable", "No prior knowledge", "Sin conocimientos previos"],
  },
  {
    view: "solar",
    title: ["Dimensionner une installation solaire", "Size a solar system", "Dimensionar una instalación solar"],
    body: [
      "Listez vos appareils : vous obtenez les panneaux, la batterie, l'onduleur, le régulateur et le câble.",
      "List your appliances: you get the panels, battery, inverter, charge controller and cable.",
      "Liste sus aparatos: obtiene los paneles, la batería, el inversor, el regulador y el cable.",
    ],
    level: ["Sans connaissance préalable", "No prior knowledge", "Sin conocimientos previos"],
  },
  {
    view: "project",
    title: ["Étudier une installation complète", "Design a full installation", "Estudiar una instalación completa"],
    body: [
      "Tableaux, départs, schéma unifilaire, courts-circuits, sélectivité, carnet de câbles et note de calcul.",
      "Boards, circuits, single-line diagram, short circuits, selectivity, cable schedule and calculation report.",
      "Cuadros, circuitos, esquema unifilar, cortocircuitos, selectividad, lista de cables y memoria de cálculo.",
    ],
    level: ["Bureau d'études", "Design office", "Oficina técnica"],
  },
  {
    view: "tools",
    title: ["Faire un calcul précis", "Run a specific calculation", "Hacer un cálculo concreto"],
    body: [
      "Chute de tension, prise de terre, compensation, arc électrique, éclairage de sécurité, NEC, BS 7671.",
      "Voltage drop, earth electrode, power factor correction, arc flash, emergency lighting, NEC, BS 7671.",
      "Caída de tensión, toma de tierra, compensación, arco eléctrico, alumbrado de emergencia, NEC, BS 7671.",
    ],
    level: ["Technicien et ingénieur", "Technician and engineer", "Técnico e ingeniero"],
  },
];

/** Titles of the API's standards in the interface language, by standard id. */
export const STANDARD_TEXT: Record<string, { regions: Text[]; documents: Text[] }> = {
  bs_7671: {
    regions: [["Royaume-Uni", "United Kingdom", "Reino Unido"], ["Commonwealth", "Commonwealth", "Commonwealth"]],
    documents: [["BS 7671 (règles de câblage de l'IET)", "BS 7671 (IET Wiring Regulations)", "BS 7671 (reglas de cableado del IET)"]],
  },
  iec: {
    regions: [["International", "International", "Internacional"]],
    documents: [
      ["IEC 60364 (installations à basse tension)", "IEC 60364 (low-voltage installations)", "IEC 60364 (instalaciones de baja tensión)"],
      ["IEC 60909 (courants de court-circuit)", "IEC 60909 (short-circuit currents)", "IEC 60909 (corrientes de cortocircuito)"],
      ["IEC 60947 (appareillage à basse tension)", "IEC 60947 (low-voltage switchgear)", "IEC 60947 (aparamenta de baja tensión)"],
    ],
  },
  nec: {
    regions: [["États-Unis", "United States", "Estados Unidos"], ["Amériques", "Americas", "América"]],
    documents: [["NFPA 70, National Electrical Code", "NFPA 70, National Electrical Code", "NFPA 70, National Electrical Code"]],
  },
  nf_c_15_100: {
    regions: [["France", "France", "Francia"], ["Afrique francophone", "French-speaking Africa", "África francófona"]],
    documents: [["NF C 15-100 (installations à basse tension)", "NF C 15-100 (low-voltage installations)", "NF C 15-100 (instalaciones de baja tensión)"]],
  },
};

// ------------------------------------------------------------- guided circuit

export const C = {
  title: ["J'ai une charge : quel câble, quelle protection ?", "I have a load: which cable, which breaker?", "Tengo una carga: ¿qué cable, qué protección?"],
  lead: [
    "Répondez à ce que vous savez. Ce que vous ignorez est remplacé par une hypothèse prudente, toujours affichée.",
    "Answer what you know. What you don't know is replaced by a safe assumption, always shown.",
    "Responda lo que sepa. Lo que no sepa se sustituye por una hipótesis prudente, siempre visible.",
  ],
  q1: ["Que voulez-vous alimenter ?", "What do you want to supply?", "¿Qué quiere alimentar?"],
  q2: ["Que savez-vous de l'appareil ?", "What do you know about the appliance?", "¿Qué sabe del aparato?"],
  q2help: [
    "Une seule valeur suffit. Elle est sur la plaque signalétique ou dans la notice.",
    "One figure is enough. It is on the nameplate or in the manual.",
    "Basta un solo valor. Está en la placa de características o en el manual.",
  ],
  q3: ["Quel trajet fait le câble ?", "Where does the cable run?", "¿Por dónde pasa el cable?"],
  q4: ["D'où vient l'électricité ?", "Where does the electricity come from?", "¿De dónde viene la electricidad?"],
  q4help: [
    "Cela donne la force d'un court-circuit à votre tableau, et donc le disjoncteur capable de le couper sans danger.",
    "This gives the strength of a short circuit at your board, and so the breaker able to cut it safely.",
    "Esto da la fuerza de un cortocircuito en su cuadro y, por tanto, el interruptor capaz de cortarlo sin peligro.",
  ],
  kva: ["Puissance du transformateur (kVA)", "Transformer rating (kVA)", "Potencia del transformador (kVA)"],
  isc: ["Courant de court-circuit au tableau (kA)", "Short-circuit current at the board (kA)", "Corriente de cortocircuito en el cuadro (kA)"],
  inLength: ["Longueur du câble d'arrivée (m)", "Incoming cable length (m)", "Longitud del cable de llegada (m)"],
  inSection: ["Section du câble d'arrivée (mm²)", "Incoming cable size (mm²)", "Sección del cable de llegada (mm²)"],
  inMaterial: ["Métal du câble d'arrivée", "Incoming cable metal", "Metal del cable de llegada"],
  inHelp: [
    "C'est le câble qui arrive au tableau. Comptez seulement la longueur dont vous êtes sûr, toute de cette section : plus court est plus prudent.",
    "This is the cable that reaches the board. Count only the length you are sure of, all of this size: shorter is safer.",
    "Es el cable que llega al cuadro. Cuente solo la longitud de la que esté seguro, toda de esta sección: más corto es más prudente.",
  ],
  optional: ["facultatif", "optional", "opcional"],
  marked: ["Disjoncteur déjà en place : valeur dans le rectangle (A)", "Breaker already there: figure in the rectangle (A)", "Interruptor ya instalado: valor en el rectángulo (A)"],
  markedHelp: ["Par exemple 6000. Laissez vide pour un disjoncteur à acheter.", "For example 6000. Leave empty for a breaker to buy.", "Por ejemplo 6000. Déjelo vacío para un interruptor por comprar."],
  breaking: ["Pouvoir de coupure", "Breaking capacity", "Poder de corte"],
  breakingNote: ["court-circuit au tableau : {x} kA au plus", "short circuit at the board: {x} kA at most", "cortocircuito en el cuadro: {x} kA como máximo"],
  breakingUnknown: ["À déterminer", "To be determined", "Por determinar"],
  breakingAsk: ["répondez à la question 4", "answer question 4", "responda a la pregunta 4"],
  partial: ["Reste à vérifier", "One check left", "Falta comprobar"],
  sample: [
    "Ces valeurs sont un exemple. Remplacez-les par les vôtres.",
    "These values are an example. Replace them with yours.",
    "Estos valores son un ejemplo. Sustitúyalos por los suyos.",
  ],
  clear: ["Vider", "Clear", "Vaciar"],
  more: ["Affiner le calcul (facultatif)", "Refine the calculation (optional)", "Afinar el cálculo (opcional)"],
  value: ["Valeur", "Value", "Valor"],
  unit: ["Unité", "Unit", "Unidad"],
  supply: ["Alimentation", "Supply", "Alimentación"],
  single: ["Monophasé", "Single-phase", "Monofásica"],
  three: ["Triphasé", "Three-phase", "Trifásica"],
  supplyHelp: [
    "Monophasé : 2 fils actifs, comme une prise de maison. Triphasé : 3 phases, courant dans les ateliers.",
    "Single-phase: 2 live wires, like a household socket. Three-phase: 3 phases, common in workshops.",
    "Monofásica: 2 conductores activos, como un enchufe doméstico. Trifásica: 3 fases, habitual en talleres.",
  ],
  voltage: ["Tension (V)", "Voltage (V)", "Tensión (V)"],
  length: ["Longueur du câble, aller simple (m)", "Cable length, one way (m)", "Longitud del cable, solo ida (m)"],
  place: ["Pose du câble", "Cable installation", "Instalación del cable"],
  pf: ["cos φ (facteur de puissance)", "cos φ (power factor)", "cos φ (factor de potencia)"],
  pfHelp: [
    "Part de la puissance vraiment utile, entre 0 et 1. Laissez vide si la plaque ne le donne pas.",
    "Share of the power that does real work, from 0 to 1. Leave empty if the nameplate does not give it.",
    "Parte de la potencia realmente útil, entre 0 y 1. Déjelo vacío si la placa no lo indica.",
  ],
  eta: ["Rendement η (%)", "Efficiency η (%)", "Rendimiento η (%)"],
  etaHelp: [
    "Puissance fournie divisée par puissance consommée. Sert seulement si vous partez de la puissance utile.",
    "Power delivered divided by power drawn. Used only when you start from the useful power.",
    "Potencia entregada dividida por potencia consumida. Solo se usa si parte de la potencia útil.",
  ],
  ambient: ["Température la plus chaude autour du câble", "Hottest temperature around the cable", "Temperatura más alta alrededor del cable"],
  together: ["Circuits posés ensemble (le vôtre compris)", "Circuits run together (yours included)", "Circuitos instalados juntos (incluido el suyo)"],
  material: ["Métal du câble", "Cable metal", "Metal del cable"],
  copper: ["Cuivre", "Copper", "Cobre"],
  aluminium: ["Aluminium", "Aluminium", "Aluminio"],
  insulation: ["Isolant", "Insulation", "Aislamiento"],
  pvc: ["PVC (courant, 70 °C)", "PVC (common, 70 °C)", "PVC (habitual, 70 °C)"],
  xlpe: ["PR / XLPE (90 °C, type U-1000 R2V)", "XLPE (90 °C)", "XLPE (90 °C)"],
  origin: ["Arrivée électrique", "Incoming supply", "Suministro"],
  public: ["Réseau public (compteur)", "Public network (meter)", "Red pública (contador)"],
  private: ["Transformateur privé", "Private transformer", "Transformador privado"],
  earthing: ["Liaison à la terre", "Earthing system", "Régimen de neutro"],
  unknown: ["Je ne sais pas", "I don't know", "No lo sé"],
  tt: ["TT (piquet de terre, cas des logements)", "TT (own earth rod, typical homes)", "TT (pica propia, viviendas)"],
  tn: ["TN (terre reliée au neutre)", "TN (earth connected to neutral)", "TN (tierra unida al neutro)"],
  upstream: ["Chute de tension déjà perdue avant ce câble (%)", "Voltage drop already used before this cable (%)", "Caída de tensión ya consumida antes de este cable (%)"],
  dwelling: ["Logement en France (règles NF C 15-100)", "Dwelling in France (NF C 15-100 rules)", "Vivienda en Francia (reglas NF C 15-100)"],
  waiting: [
    "Indiquez une valeur de l'appareil et la longueur du câble : le résultat s'affiche ici.",
    "Enter one figure of the appliance and the cable length: the result appears here.",
    "Indique un valor del aparato y la longitud del cable: el resultado aparece aquí.",
  ],
  computing: ["Calcul en cours…", "Calculating…", "Calculando…"],
  offline: ["Le serveur de calcul ne répond pas. Réessayez dans un instant.", "The calculation server is not responding. Try again shortly.", "El servidor de cálculo no responde. Inténtelo de nuevo en breve."],
  retry: ["Réessayer", "Try again", "Reintentar"],
  invalid: ["Une des valeurs saisies n'est pas possible. Vérifiez-les.", "One of the values is not possible. Check them.", "Uno de los valores no es posible. Revíselos."],
  refused: [
    "Nos sources ne confirment pas les données de cette combinaison. Changez le métal, l'isolant, la température ou la pose.",
    "Our sources do not confirm the data for this combination. Change the metal, insulation, temperature or installation.",
    "Nuestras fuentes no confirman los datos de esta combinación. Cambie el metal, el aislamiento, la temperatura o la instalación.",
  ],
  ok: ["Convient", "Suitable", "Adecuado"],
  ko: ["À revoir", "Needs review", "A revisar"],
  use: ["À installer", "What to install", "Qué instalar"],
  cable: ["Câble", "Cable", "Cable"],
  breaker: ["Disjoncteur", "Circuit breaker", "Interruptor automático"],
  adjustable: ["réglé à {a} A", "set at {a} A", "ajustado a {a} A"],
  curve: ["courbe {c}", "{c} curve", "curva {c}"],
  rcd: ["Différentiel", "RCD", "Diferencial"],
  noNeutral: ["{x} si l'appareil n'utilise pas le neutre", "{x} if the appliance has no neutral", "{x} si el aparato no usa neutro"],
  sentence: [
    "Votre appareil consomme {i} A. Le câble supporte {iz} A et le disjoncteur coupe au-delà de {in} A : le câble ne peut pas surchauffer.",
    "Your appliance draws {i} A. The cable carries {iz} A and the breaker trips above {in} A, so the cable cannot overheat.",
    "Su aparato consume {i} A. El cable soporta {iz} A y el interruptor corta por encima de {in} A: el cable no puede sobrecalentarse.",
  ],
  drop: ["Chute de tension", "Voltage drop", "Caída de tensión"],
  dropLimit: ["maximum {x} %", "maximum {x} %", "máximo {x} %"],
  maxLength: ["Longueur maximale", "Maximum length", "Longitud máxima"],
  yours: ["la vôtre : {x} m", "yours: {x} m", "la suya: {x} m"],
  why: ["Pourquoi cette section ?", "Why this size?", "¿Por qué esta sección?"],
  compare: ["Comparer avec les sections voisines", "Compare with the sizes next to it", "Comparar con las secciones vecinas"],
  chosen: ["Conseillée", "Recommended", "Recomendada"],
  smaller: ["Trop petite", "Too small", "Demasiado pequeña"],
  larger: ["Plus confortable", "More comfortable", "Más holgada"],
  carries: ["Supporte", "Carries", "Soporta"],
  losses: ["Chaleur perdue", "Heat lost", "Calor perdido"],
  advice: ["Conseils", "Advice", "Consejos"],
  assumptions: ["Hypothèses à vérifier", "Assumptions to check", "Hipótesis que comprobar"],
  unchecked: ["Ce que ce calcul ne vérifie pas", "What this calculation does not check", "Lo que este cálculo no comprueba"],
  details: ["Détail du calcul et sources", "Calculation details and sources", "Detalle del cálculo y fuentes"],
  given: ["Données saisies", "Data entered", "Datos introducidos"],
  print: ["Imprimer ou enregistrer en PDF", "Print or save as PDF", "Imprimir o guardar en PDF"],
  current: ["Courant de l'appareil", "Appliance current", "Corriente del aparato"],
  capacity: ["Courant admissible du câble", "Cable current-carrying capacity", "Corriente admisible del cable"],
  method: ["Méthode de référence", "Reference method", "Método de referencia"],
  notice: [
    "Tables recoupées entre sources libres, pas encore comparées à la norme officielle. Faites valider l'installation par un électricien qualifié avant la mise sous tension.",
    "Tables cross-checked between free sources, not yet compared with the official standard. Have a qualified electrician validate the installation before energising it.",
    "Tablas contrastadas entre fuentes libres, aún no comparadas con la norma oficial. Haga validar la instalación por un electricista cualificado antes de ponerla en tensión.",
  ],
} satisfies Record<string, Text>;

export const RECEIVERS: Record<string, Text> = {
  motor: ["Moteur, pompe", "Motor, pump", "Motor, bomba"],
  heating: ["Chauffage, résistance", "Heater, resistance", "Calefacción, resistencia"],
  cooking: ["Cuisson", "Cooking", "Cocina"],
  sockets: ["Prises", "Sockets", "Enchufes"],
  lighting: ["Éclairage", "Lighting", "Iluminación"],
  other: ["Autre appareil", "Other appliance", "Otro aparato"],
};

export const KNOWN: Record<string, { name: Text; help: Text; units: string[] }> = {
  current: {
    name: ["Courant", "Current", "Corriente"],
    help: ["Noté en ampères (A) sur la plaque.", "Given in amperes (A) on the nameplate.", "Indicada en amperios (A) en la placa."],
    units: ["A"],
  },
  active: {
    name: ["Puissance électrique", "Electrical power", "Potencia eléctrica"],
    help: [
      "Puissance active : ce que l'appareil consomme, en W ou kW.",
      "Active power: what the appliance draws, in W or kW.",
      "Potencia activa: lo que consume el aparato, en W o kW.",
    ],
    units: ["kW", "W"],
  },
  apparent: {
    name: ["Puissance en kVA", "Power in kVA", "Potencia en kVA"],
    help: [
      "Puissance apparente, notée en VA ou kVA (onduleur, climatiseur, transformateur).",
      "Apparent power, given in VA or kVA (UPS, air conditioner, transformer).",
      "Potencia aparente, indicada en VA o kVA (SAI, climatizador, transformador).",
    ],
    units: ["kVA", "VA"],
  },
  useful: {
    name: ["Puissance utile", "Useful power", "Potencia útil"],
    help: [
      "Ce que l'appareil fournit : pour un moteur, la puissance à l'arbre, en kW ou en chevaux (ch).",
      "What the appliance delivers: for a motor, the shaft power, in kW or metric horsepower (hp).",
      "Lo que entrega el aparato: en un motor, la potencia en el eje, en kW o caballos (CV).",
    ],
    units: ["kW", "ch"],
  },
};

export const UNITS: Record<string, { factor: number; label?: Text }> = {
  A: { factor: 1 },
  W: { factor: 1 },
  kW: { factor: 1000 },
  VA: { factor: 1 },
  kVA: { factor: 1000 },
  ch: { factor: 735.49875, label: ["ch", "hp (metric)", "CV"] },
};

export const PLACES: Record<string, { name: Text; help: Text }> = {
  unknown: {
    name: ["Je ne sais pas", "I don't know", "No lo sé"],
    help: ["On prend le cas le plus défavorable dans un bâtiment", "The worst case inside a building is used", "Se toma el caso más desfavorable en un edificio"],
  },
  conduit: {
    name: ["Sous tube ou goulotte", "In conduit or trunking", "En tubo o canaleta"],
    help: ["Au mur ou encastré dans la maçonnerie", "On a wall or set in masonry", "En pared o empotrado en obra"],
  },
  surface: {
    name: ["Fixé au mur", "Clipped to a wall", "Fijado a la pared"],
    help: ["Câble apparent, sans tube", "Visible cable, no conduit", "Cable visto, sin tubo"],
  },
  tray: {
    name: ["À l'air libre", "In free air", "Al aire libre"],
    help: ["Sur un chemin de câbles perforé", "On a perforated cable tray", "Sobre bandeja perforada"],
  },
  buried: {
    name: ["Enterré", "Buried", "Enterrado"],
    help: ["Dans un fourreau, sous terre", "In a duct, underground", "En tubo, bajo tierra"],
  },
  insulated_wall: {
    name: ["Dans un mur isolé", "In an insulated wall", "En pared aislada"],
    help: ["Sous tube, dans la laine isolante", "In conduit, inside thermal insulation", "En tubo, dentro del aislante"],
  },
};

export const ORIGINS: Record<string, { name: Text; help: Text }> = {
  unknown: { name: ["Je ne sais pas", "I don't know", "No lo sé"], help: ["Le résultat le signalera", "The result will say so", "El resultado lo indicará"] },
  grid: {
    name: ["Réseau public", "Public network", "Red pública"],
    help: ["Je connais le câble qui arrive au tableau", "I know the cable that reaches the board", "Conozco el cable que llega al cuadro"],
  },
  transformer: {
    name: ["Transformateur", "Transformer", "Transformador"],
    help: ["Je connais sa puissance en kVA", "I know its rating in kVA", "Conozco su potencia en kVA"],
  },
  known: {
    name: ["Je connais l'Icc", "I know the short-circuit current", "Conozco la Icc"],
    help: ["Donné par le distributeur ou une étude", "Given by the distributor or a study", "Dada por la distribuidora o un estudio"],
  },
};

export const NEEDS: Record<string, Text> = {
  efficiency: [
    "La puissance utile ne suffit pas sans le rendement. Saisissez le rendement ci-contre, ou choisissez « Puissance électrique » si la valeur est celle que l'appareil consomme.",
    "Useful power is not enough without the efficiency. Enter the efficiency, or choose “Electrical power” if the figure is what the appliance draws.",
    "La potencia útil no basta sin el rendimiento. Introduzca el rendimiento o elija «Potencia eléctrica» si el valor es lo que consume el aparato.",
  ],
  motor_single_phase: [
    "Pour un moteur monophasé, aucune table fiable ne donne le courant. Relevez les ampères (A) sur la plaque et choisissez « Courant », ou saisissez le rendement.",
    "For a single-phase motor, no reliable table gives the current. Read the amperes (A) on the nameplate and choose “Current”, or enter the efficiency.",
    "Para un motor monofásico, ninguna tabla fiable da la corriente. Lea los amperios (A) en la placa y elija «Corriente», o introduzca el rendimiento.",
  ],
  motor_voltage: [
    "Les courants types de moteurs sont connus de 380 à 415 V. Pour cette tension, relevez les ampères (A) sur la plaque et choisissez « Courant ».",
    "Typical motor currents are known from 380 to 415 V. For this voltage, read the amperes (A) on the nameplate and choose “Current”.",
    "Las corrientes típicas de motores se conocen de 380 a 415 V. Para esta tensión, lea los amperios (A) en la placa y elija «Corriente».",
  ],
  motor_large: [
    "Au-delà de {kw} kW, relevez le courant (A) sur la plaque du moteur et choisissez « Courant ».",
    "Above {kw} kW, read the current (A) on the motor nameplate and choose “Current”.",
    "Por encima de {kw} kW, lea la corriente (A) en la placa del motor y elija «Corriente».",
  ],
  too_large: [
    "Aucun câble unique jusqu'à 240 mm² ne convient pour {a} A dans ces conditions. Le « Projet complet » sait mettre plusieurs câbles en parallèle.",
    "No single cable up to 240 mm² suits {a} A in these conditions. The “Full project” can put several cables in parallel.",
    "Ningún cable único hasta 240 mm² sirve para {a} A en estas condiciones. El «Proyecto completo» puede poner varios cables en paralelo.",
  ],
};

export const ASSUMPTIONS: Record<string, Text> = {
  pf_resistive: ["Appareil chauffant : cos φ = 1.", "Heating appliance: cos φ = 1.", "Aparato calefactor: cos φ = 1."],
  pf_prudent: [
    "cos φ inconnu : {pf} retenu, une valeur prudente pour la plupart des appareils. Certains font moins (éclairage à décharge, soudage) : vérifiez la plaque.",
    "Unknown cos φ: {pf} used, a safe value for most appliances. Some are lower (discharge lighting, welding): check the nameplate.",
    "cos φ desconocido: se toma {pf}, un valor prudente para la mayoría de aparatos. Algunos tienen menos (lámparas de descarga, soldadura): compruebe la placa.",
  ],
  motor_table: [
    "Courant type d'un moteur triphasé de {kw} kW : {a} A. Le courant de la plaque, s'il est lisible, est plus sûr.",
    "Typical current of a {kw} kW three-phase motor: {a} A. The nameplate current, if readable, is more reliable.",
    "Corriente típica de un motor trifásico de {kw} kW: {a} A. La corriente de la placa, si se lee, es más fiable.",
  ],
  place_unknown: [
    "Pose inconnue : câble supposé sous tube dans un mur isolé, là où il refroidit le moins bien. S'il est enterré, choisissez « Enterré ».",
    "Unknown installation: cable assumed in conduit in an insulated wall, where it cools worst. If it is buried, choose “Buried”.",
    "Instalación desconocida: se supone en tubo dentro de pared aislada, donde peor se enfría. Si está enterrado, elija «Enterrado».",
  ],
  earthing_unknown: [
    "Liaison à la terre inconnue : la longueur est aussi vérifiée pour le cas TN, le plus exigeant.",
    "Unknown earthing: the length is also checked for TN, the most demanding case.",
    "Régimen de neutro desconocido: la longitud se comprueba también para TN, el caso más exigente.",
  ],
  drop_worst_case: [
    "Chute de tension calculée pour le cos φ le plus défavorable.",
    "Voltage drop calculated for the least favourable cos φ.",
    "Caída de tensión calculada para el cos φ más desfavorable.",
  ],
  sc_transformer: [
    "Court-circuit calculé avec un réseau amont sans limite et un transformateur à 4 % d'impédance, la plus faible des valeurs usuelles : le courant réel est plus bas.",
    "Short circuit calculated with an unlimited upstream network and a 4 % impedance transformer, the lowest usual value: the real current is lower.",
    "Cortocircuito calculado con una red aguas arriba sin límite y un transformador del 4 % de impedancia, el valor usual más bajo: la corriente real es menor.",
  ],
  sc_at_transformer: [
    "Câble d'arrivée non précisé : le tableau est supposé collé au transformateur. Indiquez ce câble pour un résultat moins sévère.",
    "Incoming cable not given: the board is assumed right next to the transformer. Give this cable for a less severe result.",
    "Cable de llegada no indicado: se supone el cuadro junto al transformador. Indique ese cable para un resultado menos severo.",
  ],
  sc_cable_only: [
    "Court-circuit limité par le seul câble d'arrivée, comme si le réseau était sans limite : le courant réel est plus bas.",
    "Short circuit limited by the incoming cable alone, as if the network had no limit: the real current is lower.",
    "Cortocircuito limitado solo por el cable de llegada, como si la red no tuviera límite: la corriente real es menor.",
  ],
  from_main_board: [
    "Le câble part du tableau principal. S'il part d'un tableau secondaire, indiquez la chute déjà perdue en amont.",
    "The cable starts at the main board. If it starts at a sub-board, enter the voltage drop already used upstream.",
    "El cable sale del cuadro principal. Si sale de un cuadro secundario, indique la caída ya consumida aguas arriba.",
  ],
};

export const REASONS: Record<string, Text> = {
  raised_capacity: [
    "La section inférieure chaufferait trop pour ce disjoncteur.",
    "The size below would overheat with this breaker.",
    "La sección inferior se calentaría demasiado con este interruptor.",
  ],
  raised_voltage_drop: [
    "Avec la section inférieure, l'appareil recevrait une tension trop basse.",
    "With the size below, the appliance would get too low a voltage.",
    "Con la sección inferior, el aparato recibiría una tensión demasiado baja.",
  ],
  raised_short_circuit: [
    "Le câble est long : avec la section inférieure, un court-circuit au bout ne ferait pas déclencher le disjoncteur tout de suite.",
    "The cable is long: with the size below, a short circuit at its end would not trip the breaker at once.",
    "El cable es largo: con la sección inferior, un cortocircuito al final no dispararía el interruptor de inmediato.",
  ],
  raised_persons: [
    "Avec la section inférieure, un défaut vers la carcasse ne serait pas coupé assez vite pour protéger les personnes (cas TN).",
    "With the size below, a fault to the metal casing would not be cut fast enough to protect people (TN case).",
    "Con la sección inferior, un defecto a la carcasa no se cortaría lo bastante rápido para proteger a las personas (caso TN).",
  ],
  raised_dwelling: [
    "La NF C 15-100 impose cette section minimale pour ce circuit de logement.",
    "NF C 15-100 requires this minimum size for this dwelling circuit.",
    "La NF C 15-100 impone esta sección mínima para este circuito de vivienda.",
  ],
  smallest: [
    "C'est la plus petite section de la table, et elle suffit.",
    "It is the smallest size in the table, and it is enough.",
    "Es la sección más pequeña de la tabla, y es suficiente.",
  ],
};

export const ADVICE: Record<string, Text> = {
  rcd_sockets: [
    "Différentiel 30 mA obligatoire : ces prises sont utilisées par tout le monde.",
    "A 30 mA RCD is mandatory: these sockets are used by everyone.",
    "Diferencial de 30 mA obligatorio: estos enchufes los usa todo el mundo.",
  ],
  rcd_dwelling: [
    "Dans un logement, chaque circuit passe par un différentiel 30 mA.",
    "In a dwelling, every circuit goes through a 30 mA RCD.",
    "En una vivienda, cada circuito pasa por un diferencial de 30 mA.",
  ],
  rcd_dwelling_type_a: [
    "Différentiel 30 mA de type A obligatoire pour la cuisson dans un logement.",
    "A type A 30 mA RCD is mandatory for cooking in a dwelling.",
    "Diferencial de 30 mA tipo A obligatorio para la cocina en una vivienda.",
  ],
  rcd_tt: [
    "En TT, un différentiel est indispensable : le disjoncteur seul ne protège pas les personnes. Choisissez 30 mA pour les prises et l'extérieur.",
    "In TT, an RCD is essential: the breaker alone does not protect people. Choose 30 mA for sockets and outdoors.",
    "En TT, el diferencial es indispensable: el interruptor solo no protege a las personas. Elija 30 mA para enchufes y exterior.",
  ],
  rcd_ask: [
    "Prévoyez un différentiel : il est indispensable si l'installation a son propre piquet de terre (TT), et en 30 mA pour les prises et l'extérieur.",
    "Plan an RCD: it is essential if the installation has its own earth rod (TT), and 30 mA for sockets and outdoors.",
    "Prevea un diferencial: es indispensable si la instalación tiene su propia pica de tierra (TT), y de 30 mA para enchufes y exterior.",
  ],
  motor_protection: [
    "Pour un moteur, préférez un disjoncteur moteur réglé à {a} A : il protège aussi le moteur contre la surcharge. Le calcul des longueurs reste valable avec lui.",
    "For a motor, prefer a motor protection breaker set at {a} A: it also protects the motor from overload. The length checks still hold with it.",
    "Para un motor, prefiera un guardamotor ajustado a {a} A: también protege el motor contra sobrecarga. Las longitudes calculadas siguen siendo válidas.",
  ],
  split_circuit: [
    "Répartissez cette charge sur plusieurs circuits plus petits.",
    "Split this load over several smaller circuits.",
    "Reparta esta carga en varios circuitos más pequeños.",
  ],
  curve_b: [
    "Avec un disjoncteur courbe B, {s} mm² suffiraient. À réserver aux appareils sans forte pointe au démarrage.",
    "With a B-curve breaker, {s} mm² would be enough. Only for appliances without a high inrush current.",
    "Con un interruptor de curva B bastarían {s} mm². Solo para aparatos sin gran punta de arranque.",
  ],
  xlpe: [
    "Avec un câble isolé PR (XLPE), {s} mm² suffiraient.",
    "With an XLPE-insulated cable, {s} mm² would be enough.",
    "Con un cable aislado en XLPE bastarían {s} mm².",
  ],
  place_better: [
    "Si le câble est simplement fixé au mur, {s} mm² suffisent : précisez la pose.",
    "If the cable is simply clipped to a wall, {s} mm² is enough: tell us how it is installed.",
    "Si el cable va simplemente fijado a la pared, bastan {s} mm²: precise la instalación.",
  ],
  three_phase: [
    "Si le triphasé est disponible et que l'appareil l'accepte, le courant tomberait à environ {a} A par phase.",
    "If three-phase is available and the appliance accepts it, the current would fall to about {a} A per phase.",
    "Si dispone de trifásica y el aparato la admite, la corriente bajaría a unos {a} A por fase.",
  ],
  next_section: [
    "En {s} mm², la chute de tension passe à {drop} % et vous économisez {kwh} kWh pour 1 000 heures à pleine charge.",
    "With {s} mm², the voltage drop becomes {drop} % and you save {kwh} kWh per 1,000 hours at full load.",
    "Con {s} mm², la caída de tensión pasa a {drop} % y ahorra {kwh} kWh por cada 1000 horas a plena carga.",
  ],
  reserve: [
    "Il reste {a} A de marge avant de devoir changer le disjoncteur.",
    "You have {a} A to spare before the breaker must change.",
    "Quedan {a} A de margen antes de tener que cambiar el interruptor.",
  ],
};

export const UNCHECKED: Record<string, Text> = {
  breaking_capacity: [
    "Le pouvoir de coupure du disjoncteur. Trop faible, il peut exploser lors d'un court-circuit. Complétez la question 4, ou demandez l'Icc au distributeur d'électricité.",
    "The breaker's breaking capacity. If too low, the breaker can explode in a short circuit. Complete question 4, or ask the electricity distributor for the short-circuit current.",
    "El poder de corte del interruptor. Si es demasiado bajo, puede explotar en un cortocircuito. Complete la pregunta 4 o pida la Icc a la distribuidora eléctrica.",
  ],
  thermal_stress: [
    "La tenue du câble pendant un court-circuit : elle demande une donnée du fabricant du disjoncteur.",
    "How the cable withstands a short circuit: it needs data from the breaker manufacturer.",
    "La resistencia del cable durante un cortocircuito: requiere un dato del fabricante del interruptor.",
  ],
  dwelling: [
    "Les règles NF C 15-100 propres à ce type de circuit : nos sources ne les confirment pas toutes.",
    "The NF C 15-100 rules for this type of circuit: our sources do not confirm them all.",
    "Las reglas NF C 15-100 de este tipo de circuito: nuestras fuentes no las confirman todas.",
  ],
};

export const FAILED_CHECKS: Record<string, Text> = {
  breaking_capacity: [
    "Ne gardez pas ce disjoncteur : il coupe au plus {limit} kA, alors qu'un court-circuit peut atteindre {value} kA ici. Remplacez-le, ou faites vérifier par un électricien si l'appareil en amont le protège (filiation).",
    "Do not keep this breaker: it cuts at most {limit} kA, while a short circuit can reach {value} kA here. Replace it, or have an electrician check whether the upstream device protects it (cascading).",
    "No conserve este interruptor: corta como máximo {limit} kA y aquí un cortocircuito puede alcanzar {value} kA. Sustitúyalo, o haga comprobar por un electricista si el aparato aguas arriba lo protege (filiación).",
  ],
  dwelling_breaker: [
    "Dans un logement, ce circuit est limité à un disjoncteur de {limit} A ; il en faudrait {value} A.",
    "In a dwelling, this circuit is limited to a {limit} A breaker; it would need {value} A.",
    "En una vivienda, este circuito se limita a un interruptor de {limit} A; harían falta {value} A.",
  ],
};

// ---------------------------------------------------------------------- solar

export const S = {
  example: ["Essayer avec un exemple", "Try an example", "Probar con un ejemplo"],
  title: ["Installation solaire autonome", "Off-grid solar system", "Instalación solar autónoma"],
  lead: [
    "Pour un site sans réseau, avec batterie. Listez vos appareils et leur durée d'utilisation par jour.",
    "For a site without mains, with a battery. List your appliances and their hours of use per day.",
    "Para un lugar sin red, con batería. Liste sus aparatos y sus horas de uso al día.",
  ],
  q1: ["Quels appareils ?", "Which appliances?", "¿Qué aparatos?"],
  q1help: [
    "Ajoutez un appareil courant, puis remplacez les valeurs indicatives par celles de la plaque.",
    "Add a common appliance, then replace the indicative values with those on the nameplate.",
    "Añada un aparato habitual y sustituya los valores orientativos por los de la placa.",
  ],
  name: ["Appareil", "Appliance", "Aparato"],
  power: ["Puissance (W)", "Power (W)", "Potencia (W)"],
  quantity: ["Nombre", "Quantity", "Cantidad"],
  hours: ["Heures par jour", "Hours per day", "Horas al día"],
  motor: ["Moteur", "Motor", "Motor"],
  motorHelp: [
    "Cochez « Moteur » pour les pompes et ce qui a un compresseur : ils demandent une forte pointe au démarrage.",
    "Tick “Motor” for pumps and anything with a compressor: they need a high starting peak.",
    "Marque «Motor» para bombas y todo lo que lleve compresor: exigen una gran punta al arrancar.",
  ],
  remove: ["Supprimer {x}", "Remove {x}", "Eliminar {x}"],
  custom: ["Autre", "Other", "Otro"],
  q2: ["Quel ensoleillement ?", "How much sun?", "¿Cuánto sol?"],
  psh: ["Heures de plein soleil par jour, le pire mois", "Peak sun hours per day, worst month", "Horas de sol pico al día, el peor mes"],
  pshHelp: [
    "Autre source : relevez l'ensoleillement en kWh/m² par jour du mois le moins favorable, dans le plan des panneaux, sur",
    "Another source: look up the sunshine in kWh/m² per day of the worst month, in the plane of the panels, on",
    "Otra fuente: consulte la irradiación en kWh/m² al día del peor mes, en el plano de los paneles, en",
  ],
  town: ["Votre ville", "Your town", "Su ciudad"],
  townExample: ["Ex. : Dakar", "e.g. Dakar", "Ej.: Dakar"],
  townHelp: [
    "Si elle n'est pas dans la liste, prenez la ville la plus proche au même climat.",
    "If it is not in the list, take the nearest town with the same climate.",
    "Si no está en la lista, tome la ciudad más cercana con el mismo clima.",
  ],
  townNone: ["Ville introuvable. Essayez une ville voisine, ou saisissez les heures ci-dessous.", "Town not found. Try a nearby town, or enter the hours below.", "Ciudad no encontrada. Pruebe una cercana o introduzca las horas abajo."],
  townOffline: ["La recherche de ville ne répond pas. Saisissez les heures ci-dessous.", "The town search is not answering. Enter the hours below.", "La búsqueda de ciudades no responde. Introduzca las horas abajo."],
  siteFound: ["{h} h de plein soleil par jour en {month}, le mois le plus faible.", "{h} peak sun hours per day in {month}, the weakest month.", "{h} horas de sol pico al día en {month}, el mes más débil."],
  siteDark: [
    "Il n'y a presque pas de soleil en {month} : le solaire seul ne suffit pas toute l'année. Prévoyez un groupe électrogène, ou saisissez les heures du mois le plus faible où vous utilisez l'installation.",
    "There is almost no sun in {month}: solar alone cannot last the year. Plan a generator, or enter the hours of the weakest month in which you use the installation.",
    "Casi no hay sol en {month}: la solar sola no basta todo el año. Prevea un grupo electrógeno, o introduzca las horas del mes más débil en que use la instalación.",
  ],
  siteSouth: [
    "Panneaux inclinés de {t}° vers le sud, sans ombre. Moyenne 2001-2020 de la NASA sur une zone de 110 km.",
    "Panels tilted {t}° facing south, unshaded. NASA mean for 2001-2020 over a 110 km area.",
    "Paneles inclinados {t}° hacia el sur, sin sombras. Media 2001-2020 de la NASA en una zona de 110 km.",
  ],
  siteNorth: [
    "Panneaux inclinés de {t}° vers le nord, sans ombre. Moyenne 2001-2020 de la NASA sur une zone de 110 km.",
    "Panels tilted {t}° facing north, unshaded. NASA mean for 2001-2020 over a 110 km area.",
    "Paneles inclinados {t}° hacia el norte, sin sombras. Media 2001-2020 de la NASA en una zona de 110 km.",
  ],
  siteChange: ["Changer", "Change", "Cambiar"],
  or: ["ou", "or", "o"],
  q3: ["Quelle batterie et quels panneaux ?", "Which battery and panels?", "¿Qué batería y qué paneles?"],
  battery: ["Batterie", "Battery", "Batería"],
  lithium: ["Lithium", "Lithium", "Litio"],
  lead_acid: ["Plomb (AGM, gel, ouverte)", "Lead-acid (AGM, gel, flooded)", "Plomo (AGM, gel, abierta)"],
  autonomy: ["Jours sans soleil à couvrir", "Days without sun to cover", "Días sin sol que cubrir"],
  autonomyHelp: ["Le guide de référence conseille au moins 3 jours.", "The reference guide advises at least 3 days.", "La guía de referencia aconseja al menos 3 días."],
  panel: ["Puissance d'un panneau (Wc)", "Power of one panel (Wp)", "Potencia de un panel (Wp)"],
  ambient: ["Température de jour (°C)", "Daytime temperature (°C)", "Temperatura de día (°C)"],
  more: ["Fiche technique du panneau : branchement et câble (facultatif)", "Panel data sheet: wiring and cable (optional)", "Ficha técnica del panel: conexión y cable (opcional)"],
  moreHelp: [
    "Avec ces valeurs, vous obtenez aussi le nombre de panneaux en série et en parallèle, et le câble jusqu'au régulateur. Remplissez toutes les cases.",
    "With these figures you also get the panels in series and in parallel, and the cable to the controller. Fill in every box.",
    "Con estos valores obtiene también los paneles en serie y en paralelo, y el cable hasta el regulador. Rellene todas las casillas.",
  ],
  voc: ["Voc : tension à vide (V)", "Voc: open-circuit voltage (V)", "Voc: tensión en vacío (V)"],
  vmp: ["Vmp : tension à puissance maximale (V)", "Vmp: voltage at maximum power (V)", "Vmp: tensión a potencia máxima (V)"],
  isc: ["Isc : courant de court-circuit (A)", "Isc: short-circuit current (A)", "Isc: corriente de cortocircuito (A)"],
  beta: ["Coefficient de Voc (%/°C), par exemple -0,27", "Voc coefficient (%/°C), for example -0.27", "Coeficiente de Voc (%/°C), por ejemplo -0,27"],
  tmin: ["Température la plus froide du site (°C)", "Coldest site temperature (°C)", "Temperatura más fría del lugar (°C)"],
  vmax: ["Tension maximale du régulateur (V)", "Controller maximum voltage (V)", "Tensión máxima del regulador (V)"],
  pvLength: ["Longueur panneaux-régulateur (m)", "Panels to controller length (m)", "Longitud paneles-regulador (m)"],
  waiting: [
    "Ajoutez au moins un appareil et l'ensoleillement : le résultat s'affiche ici.",
    "Add at least one appliance and the sunshine: the result appears here.",
    "Añada al menos un aparato y la irradiación: el resultado aparece aquí.",
  ],
  use: ["À prévoir", "What you need", "Qué prever"],
  need: ["Vos appareils consomment {x} kWh par jour.", "Your appliances use {x} kWh per day.", "Sus aparatos consumen {x} kWh al día."],
  panels: ["Panneaux", "Panels", "Paneles"],
  panelsValue: ["{n} × {w} Wc", "{n} × {w} Wp", "{n} × {w} Wp"],
  panelsNote: ["{x} kWc installés, {y} kWc nécessaires", "{x} kWp installed, {y} kWp needed", "{x} kWp instalados, {y} kWp necesarios"],
  batteryNote: ["{ah} Ah sous {v} V, {d} jours d'autonomie", "{ah} Ah at {v} V, {d} days of autonomy", "{ah} Ah a {v} V, {d} días de autonomía"],
  inverter: ["Onduleur", "Inverter", "Inversor"],
  inverterNote: ["{v} V, pointe de {s} VA au démarrage", "{v} V, {s} VA starting peak", "{v} V, punta de {s} VA al arrancar"],
  controller: ["Régulateur MPPT", "MPPT controller", "Regulador MPPT"],
  controllerNote: ["courant de charge, batterie {v} V", "charging current, {v} V battery", "corriente de carga, batería {v} V"],
  batteryCable: ["Câble batterie-onduleur", "Battery to inverter cable", "Cable batería-inversor"],
  batteryCableNote: ["par pôle, cuivre isolé PR, fusible {f} A, {l} m", "per pole, copper XLPE, {f} A fuse, {l} m", "por polo, cobre XLPE, fusible {f} A, {l} m"],
  batteryCableNone: [
    "Trop de courant pour un seul câble : faites étudier cette partie, ou répartissez sur plusieurs onduleurs.",
    "Too much current for one cable: have this part designed, or split over several inverters.",
    "Demasiada corriente para un solo cable: haga estudiar esta parte o repártala en varios inversores.",
  ],
  layout: ["Branchement", "Wiring", "Conexión"],
  layoutValue: ["{s} en série × {p} en parallèle", "{s} in series × {p} in parallel", "{s} en serie × {p} en paralelo"],
  layoutNote: ["{v} V au plus par temps froid", "{v} V at most in cold weather", "{v} V como máximo en frío"],
  layoutLow: [
    "La tension des panneaux est trop basse pour charger cette batterie : prenez un régulateur acceptant une tension plus élevée.",
    "The panel voltage is too low to charge this battery: choose a controller that accepts a higher voltage.",
    "La tensión de los paneles es demasiado baja para cargar esta batería: elija un regulador que admita más tensión.",
  ],
  pvCable: ["Câble panneaux-régulateur", "Panels to controller cable", "Cable paneles-regulador"],
  pvCableNote: ["par pôle, câble solaire, chute de {d} %", "per pole, solar cable, {d} % drop", "por polo, cable solar, caída de {d} %"],
  pvCableNone: ["Trop long ou trop de courant : faites étudier cette liaison.", "Too long or too much current: have this link designed.", "Demasiado largo o demasiada corriente: haga estudiar este enlace."],
  advice: ["Conseils", "Advice", "Consejos"],
  tips: ["Hypothèses à vérifier", "Assumptions to check", "Hipótesis que comprobar"],
  badPanel: [
    "Un seul panneau dépasse déjà la tension du régulateur par temps froid, ou une valeur de la fiche est impossible. Vérifiez la fiche technique.",
    "A single panel already exceeds the controller voltage in cold weather, or a data sheet value is impossible. Check the data sheet.",
    "Un solo panel ya supera la tensión del regulador en frío, o un valor de la ficha es imposible. Revise la ficha técnica.",
  ],
  notice: [
    "Dimensionnement d'avant-projet. Les courants continus d'une batterie peuvent provoquer un incendie : faites réaliser et valider l'installation par un professionnel.",
    "Preliminary sizing. The direct currents of a battery can start a fire: have the installation built and validated by a professional.",
    "Dimensionamiento preliminar. Las corrientes continuas de una batería pueden provocar un incendio: haga realizar y validar la instalación por un profesional.",
  ],
} satisfies Record<string, Text>;

export const SOLAR_ASSUMPTIONS: Text[] = [
  [
    "Tous les appareils peuvent marcher en même temps, avec un cos φ de 0,8 et 10 % de marge sur l'onduleur.",
    "All appliances may run at the same time, with a cos φ of 0.8 and a 10 % margin on the inverter.",
    "Todos los aparatos pueden funcionar a la vez, con un cos φ de 0,8 y un 10 % de margen en el inversor.",
  ],
  [
    "Un moteur demande 7 fois sa puissance au démarrage, un seul à la fois, et l'onduleur tient 2 fois sa puissance en pointe. Vérifiez les deux notices.",
    "A motor needs 7 times its power when starting, one at a time, and the inverter withstands twice its rating as a peak. Check both manuals.",
    "Un motor exige 7 veces su potencia al arrancar, uno a la vez, y el inversor soporta 2 veces su potencia en punta. Compruebe ambos manuales.",
  ],
  [
    "Pertes comprises : onduleur, batterie, câbles, chaleur, poussière et 20 % de réserve sur les panneaux.",
    "Losses included: inverter, battery, cables, heat, dust and a 20 % reserve on the panels.",
    "Pérdidas incluidas: inversor, batería, cables, calor, polvo y un 20 % de reserva en los paneles.",
  ],
];

export const SOLAR_ADVICE: { lead: Text; both: Text[] } = {
  lead: [
    "Ne déchargez pas la batterie au plomb au-delà de {d} % : sa durée de vie en dépend. C'est déjà compté.",
    "Do not discharge the lead-acid battery beyond {d} %: its life depends on it. This is already included.",
    "No descargue la batería de plomo más del {d} %: de ello depende su vida útil. Ya está incluido.",
  ],
  both: [
    [
      "Réduire la consommation du soir coûte souvent moins cher qu'agrandir la batterie.",
      "Cutting evening use often costs less than a larger battery.",
      "Reducir el consumo nocturno suele costar menos que ampliar la batería.",
    ],
    [
      "Nettoyez les panneaux régulièrement : en zone poussiéreuse, la saleté peut coûter jusqu'à 20 % de production.",
      "Clean the panels regularly: in dusty areas, dirt can cost up to 20 % of the output.",
      "Limpie los paneles con regularidad: en zonas polvorientas, la suciedad puede costar hasta un 20 % de la producción.",
    ],
  ],
};

export const APPLIANCES: { name: Text; w: number; h: number; motor?: boolean }[] = [
  { name: ["Lampe LED", "LED lamp", "Lámpara LED"], w: 10, h: 5 },
  { name: ["Télévision", "Television", "Televisor"], w: 100, h: 4 },
  { name: ["Réfrigérateur", "Refrigerator", "Frigorífico"], w: 120, h: 10, motor: true },
  { name: ["Ventilateur", "Fan", "Ventilador"], w: 60, h: 8 },
  { name: ["Ordinateur", "Computer", "Ordenador"], w: 65, h: 6 },
  { name: ["Téléphone", "Phone charger", "Teléfono"], w: 10, h: 3 },
  { name: ["Pompe", "Pump", "Bomba"], w: 750, h: 2, motor: true },
];
