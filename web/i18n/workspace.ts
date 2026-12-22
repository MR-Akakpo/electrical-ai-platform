import type { Locale } from "./messages";

/** Texts of the project library, the review and the checked fixes. */
export type WorkspaceText = {
  myProjects: string;
  unnamed: string;
  openNow: string;
  projectName: string;
  others: string;
  noOthers: string;
  circuits: string;
  open: string;
  copy: string;
  copyName: string;
  compareWith: string;
  remove: string;
  confirmRemove: string;
  cancel: string;
  close: string;
  storageHint: string;
  storageFull: string;
  keyResults: string;
  review: string;
  faults: string;
  noFault: string;
  recalculating: string;
  downstream: string;
  show: string;
  findFixes: string;
  searching: string;
  noFix: string;
  fixesIntro: string;
  apply: string;
  fix: Record<"automatic" | "curve" | "insulation" | "copper" | "parallel" | "upstream", string>;
  fixNote: Record<"automatic" | "curve" | "insulation" | "copper" | "parallel" | "upstream", string>;
  fixResult: string;
  toCheck: string;
  toCheckIntro: string;
  corrections: string;
};

const fr: WorkspaceText = {
  myProjects: "Mes projets",
  unnamed: "Projet sans nom",
  openNow: "Projet ouvert",
  projectName: "Nom du projet",
  others: "Autres projets",
  noOthers: "Aucun autre projet. En créant ou en ouvrant un projet, celui-ci est rangé ici.",
  circuits: "Départs : {n}",
  open: "Ouvrir",
  copy: "Garder une copie",
  copyName: "{name} (copie)",
  compareWith: "Comparer",
  remove: "Supprimer",
  confirmRemove: "Supprimer définitivement",
  cancel: "Annuler",
  close: "Fermer",
  storageHint:
    "Vos projets restent dans ce navigateur, sur cet appareil. Pour les transmettre ou les archiver, utilisez « Enregistrer (fichier) » dans le menu Projet.",
  storageFull: "Le navigateur n'a plus de place pour enregistrer. Enregistrez ce projet dans un fichier, puis supprimez d'anciens projets.",
  keyResults: "Résultats essentiels",
  review: "À traiter",
  faults: "Écarts",
  noFault: "Aucun écart : toutes les vérifications calculées passent.",
  recalculating: "La liste s'affichera dès que le projet pourra être calculé.",
  downstream: "Départs et tableaux en aval, bloqués par ce refus : {n}",
  show: "Voir",
  findFixes: "Chercher une solution",
  searching: "Essais en cours…",
  noFix: "Aucun des changements essayés ne suffit seul. Voyez la longueur, la puissance ou le tableau d'alimentation.",
  fixesIntro: "Chaque solution a été calculée sur tout le projet : elle résout l'écart sans en créer d'autre.",
  apply: "Appliquer",
  fix: {
    automatic: "Rendre automatiques les valeurs imposées",
    curve: "Passer en courbe {curve}",
    insulation: "Prendre un câble isolé PRC (XLPE)",
    copper: "Prendre un câble en cuivre",
    parallel: "Poser {n} câbles en parallèle par phase",
    upstream: "Porter le câble de {board} de {from} à {to} mm²",
  },
  fixNote: {
    automatic: "Le calibre et la section sont choisis par le calcul.",
    curve: "Vérifiez que le récepteur supporte ce seuil au démarrage.",
    insulation: "Vérifiez que les bornes acceptent la température de l'âme.",
    copper: "Le coût et le poids du câble changent.",
    parallel: "Pose retenue pour le calcul : {arrangement}. Corrigez-la si besoin dans les réglages avancés.",
    upstream: "Profite à tous les départs de ce tableau.",
  },
  fixResult: "Résultat : {device}, {section} mm², ΔU {drop} %",
  toCheck: "À vérifier par vous",
  toCheckIntro: "Le calcul ne peut pas conclure sur ces points sans une donnée ou un contrôle de votre part.",
  corrections: "Sections augmentées par le calcul",
};

const en: WorkspaceText = {
  myProjects: "My projects",
  unnamed: "Untitled project",
  openNow: "Open project",
  projectName: "Project name",
  others: "Other projects",
  noOthers: "No other project. When you create or open a project, this one is put away here.",
  circuits: "Circuits: {n}",
  open: "Open",
  copy: "Keep a copy",
  copyName: "{name} (copy)",
  compareWith: "Compare",
  remove: "Delete",
  confirmRemove: "Delete for good",
  cancel: "Cancel",
  close: "Close",
  storageHint: "Your projects stay in this browser, on this device. To send or archive them, save them to a file from the Project menu.",
  storageFull: "The browser has no room left to save. Save this project to a file, then delete old projects.",
  keyResults: "Key results",
  review: "To review",
  faults: "Faults",
  noFault: "No fault: every calculated check passes.",
  recalculating: "The list will appear as soon as the project can be calculated.",
  downstream: "Boards and circuits downstream, blocked by this refusal: {n}",
  show: "Show",
  findFixes: "Find a solution",
  searching: "Trying changes…",
  noFix: "None of the changes tried is enough on its own. Look at the length, the power or the supplying board.",
  fixesIntro: "Each solution was calculated on the whole project: it settles the fault and creates no other.",
  apply: "Apply",
  fix: {
    automatic: "Make the imposed values automatic",
    curve: "Change to curve {curve}",
    insulation: "Use an XLPE-insulated cable",
    copper: "Use a copper cable",
    parallel: "Run {n} cables in parallel per phase",
    upstream: "Raise the cable of {board} from {from} to {to} mm²",
  },
  fixNote: {
    automatic: "The calculation chooses the rating and the cross-section.",
    curve: "Check that the load can start with this threshold.",
    insulation: "Check that the terminals accept the conductor temperature.",
    copper: "The cost and weight of the cable change.",
    parallel: "Arrangement used for the calculation: {arrangement}. Correct it if needed in the advanced settings.",
    upstream: "Every circuit of this board benefits.",
  },
  fixResult: "Result: {device}, {section} mm², ΔU {drop} %",
  toCheck: "For you to check",
  toCheckIntro: "The calculation cannot conclude on these points without data or a check from you.",
  corrections: "Cross-sections raised by the calculation",
};

const es: WorkspaceText = {
  myProjects: "Mis proyectos",
  unnamed: "Proyecto sin nombre",
  openNow: "Proyecto abierto",
  projectName: "Nombre del proyecto",
  others: "Otros proyectos",
  noOthers: "Ningún otro proyecto. Al crear o abrir un proyecto, este se guarda aquí.",
  circuits: "Salidas: {n}",
  open: "Abrir",
  copy: "Guardar una copia",
  copyName: "{name} (copia)",
  compareWith: "Comparar",
  remove: "Eliminar",
  confirmRemove: "Eliminar definitivamente",
  cancel: "Cancelar",
  close: "Cerrar",
  storageHint: "Sus proyectos permanecen en este navegador, en este dispositivo. Para enviarlos o archivarlos, guárdelos en un archivo desde el menú Proyecto.",
  storageFull: "El navegador no tiene espacio para guardar. Guarde este proyecto en un archivo y elimine proyectos antiguos.",
  keyResults: "Resultados esenciales",
  review: "Por revisar",
  faults: "Desviaciones",
  noFault: "Ninguna desviación: se cumplen todas las verificaciones calculadas.",
  recalculating: "La lista aparecerá en cuanto se pueda calcular el proyecto.",
  downstream: "Cuadros y salidas aguas abajo, bloqueados por este rechazo: {n}",
  show: "Ver",
  findFixes: "Buscar una solución",
  searching: "Probando cambios…",
  noFix: "Ninguno de los cambios probados basta por sí solo. Revise la longitud, la potencia o el cuadro de alimentación.",
  fixesIntro: "Cada solución se ha calculado en todo el proyecto: resuelve la desviación sin crear otra.",
  apply: "Aplicar",
  fix: {
    automatic: "Volver automáticos los valores impuestos",
    curve: "Pasar a curva {curve}",
    insulation: "Usar un cable con aislamiento XLPE",
    copper: "Usar un cable de cobre",
    parallel: "Tender {n} cables en paralelo por fase",
    upstream: "Aumentar el cable de {board} de {from} a {to} mm²",
  },
  fixNote: {
    automatic: "El cálculo elige el calibre y la sección.",
    curve: "Compruebe que el receptor puede arrancar con este umbral.",
    insulation: "Compruebe que los bornes admiten la temperatura del conductor.",
    copper: "Cambian el coste y el peso del cable.",
    parallel: "Disposición usada en el cálculo: {arrangement}. Corríjala si hace falta en los ajustes avanzados.",
    upstream: "Beneficia a todas las salidas de este cuadro.",
  },
  fixResult: "Resultado: {device}, {section} mm², ΔU {drop} %",
  toCheck: "Por comprobar por usted",
  toCheckIntro: "El cálculo no puede concluir sobre estos puntos sin un dato o una comprobación suya.",
  corrections: "Secciones aumentadas por el cálculo",
};

export const workspaceText: Record<Locale, WorkspaceText> = { fr, en, es };
