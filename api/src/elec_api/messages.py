"""French and Spanish versions of the engine's refusals.

The engine raises in English. `{}` stands for a value; the values keep their
order in the three languages. tests/test_messages.py reads the engine's source
and fails when a message has no entry here.
"""

# ruff: noqa: E501 - one message a line reads better than a wrapped table

import re

# English, French, Spanish.
CATALOGUE: tuple[tuple[str, str, str], ...] = (
    # Shared by several calculations
    ("Active power must be positive", "La puissance active doit être positive", "La potencia activa debe ser positiva"),
    ("Voltage must be positive", "La tension doit être positive", "La tensión debe ser positiva"),
    ("Current cannot be negative", "Le courant ne peut pas être négatif", "La corriente no puede ser negativa"),
    ("Length cannot be negative", "La longueur ne peut pas être négative", "La longitud no puede ser negativa"),
    ("Length must be a positive number", "La longueur doit être un nombre positif", "La longitud debe ser un número positivo"),
    ("Rated current must be positive", "Le courant assigné doit être positif", "La corriente asignada debe ser positiva"),
    ("Cross-section must be positive", "La section doit être positive", "La sección debe ser positiva"),
    ("Currents must be positive", "Les courants doivent être positifs", "Las corrientes deben ser positivas"),
    ("At least one luminaire", "Il faut au moins un luminaire", "Se necesita al menos una luminaria"),
    ("A power factor does not apply to a DC circuit", "Un circuit en courant continu n'a pas de facteur de puissance", "Un circuito de corriente continua no tiene factor de potencia"),
    ("An AC circuit needs a power factor in ]0, 1]", "Un circuit en courant alternatif demande un facteur de puissance supérieur à 0 et au plus égal à 1", "Un circuito de corriente alterna necesita un factor de potencia mayor que 0 y como máximo 1"),
    ("I²t must be positive", "L'énergie I²t doit être positive", "La energía I²t debe ser positiva"),
    ("Unknown conductor material {}", "Matériau d'âme inconnu : {}", "Material del conductor desconocido: {}"),
    ("Unknown insulation {}", "Isolant inconnu : {}", "Aislamiento desconocido: {}"),
    ("1 or 3 phases", "Le nombre de phases est 1 ou 3", "El número de fases es 1 o 3"),
    # Arc flash
    ("Voltage, fault current and arcing time must be positive", "La tension, le courant de défaut et la durée de l'arc doivent être positifs", "La tensión, la corriente de falta y la duración del arco deben ser positivas"),
    ("Arcs in an enclosure need the IEEE 1584-2018 model: the Lee method is not acceptable there (OSHA 1926 Subpart V, App. E, Table 3)", "Un arc en armoire demande le modèle IEEE 1584-2018 : la méthode de Lee n'y est pas admise (OSHA 1926 Subpart V, App. E, Table 3)", "Un arco en envolvente requiere el modelo IEEE 1584-2018: el método de Lee no se admite allí (OSHA 1926 Subpart V, App. E, Table 3)"),
    ("Above 15 kV the Lee method is unrealistically conservative", "Au-dessus de 15 kV, la méthode de Lee surestime l'arc de façon irréaliste", "Por encima de 15 kV, el método de Lee sobrestima el arco de forma poco realista"),
    ("Working distance must be positive", "La distance de travail doit être positive", "La distancia de trabajo debe ser positiva"),
    ("The boundary energy must be positive", "L'énergie limite doit être positive", "La energía límite debe ser positiva"),
    ("IEEE 1584-2018 covers 208 V to 15 kV, three-phase", "L'IEEE 1584-2018 couvre le triphasé de 208 V à 15 kV", "La IEEE 1584-2018 cubre trifásica de 208 V a 15 kV"),
    ("Bolted fault current outside the model's range at this voltage: {} to {} kA", "Courant de court-circuit franc hors du domaine du modèle à cette tension : de {} à {} kA", "Corriente de cortocircuito franco fuera del rango del modelo a esta tensión: de {} a {} kA"),
    ("Gap between conductors outside the model's range at this voltage: {} to {} mm", "Écart entre conducteurs hors du domaine du modèle à cette tension : de {} à {} mm", "Separación entre conductores fuera del rango del modelo a esta tensión: de {} a {} mm"),
    ("The model needs a working distance of at least 305 mm", "Le modèle demande une distance de travail d'au moins 305 mm", "El modelo requiere una distancia de trabajo de al menos 305 mm"),
    ("Arc durations must be positive", "Les durées d'arc doivent être positives", "Las duraciones del arco deben ser positivas"),
    ("HOA refused: the free sources disagree on its arcing current variation coefficient (Table 2, k6), so the reduced arcing current is not reliable", "Configuration HOA refusée : les sources libres se contredisent sur son coefficient de variation du courant d'arc (Table 2, k6), donc le courant d'arc réduit n'est pas fiable", "Configuración HOA rechazada: las fuentes libres se contradicen sobre su coeficiente de variación de la corriente de arco (Table 2, k6), así que la corriente de arco reducida no es fiable"),
    ("{} variation coefficients are disputed", "Les sources se contredisent sur les coefficients de variation de {}", "Las fuentes se contradicen sobre los coeficientes de variación de {}"),
    ("An arc in an enclosure needs the enclosure's dimensions", "Un arc en armoire demande les dimensions de l'armoire", "Un arco en envolvente requiere las dimensiones de la envolvente"),
    ("Enclosure dimensions must be positive", "Les dimensions de l'armoire doivent être positives", "Las dimensiones de la envolvente deben ser positivas"),
    # Power factor correction
    ("The target power factor must not be below the initial one", "Le facteur de puissance visé ne doit pas être inférieur au facteur initial", "El factor de potencia objetivo no debe ser inferior al inicial"),
    ("Short-circuit power and bank rating must be positive", "La puissance de court-circuit et celle de la batterie de condensateurs doivent être positives", "La potencia de cortocircuito y la de la batería de condensadores deben ser positivas"),
    ("Give a positive rating and usc between 0 and 100 %", "Donnez une puissance positive et une tension de court-circuit entre 0 et 100 %", "Indique una potencia positiva y una tensión de cortocircuito entre 0 y 100 %"),
    # Earthing
    ("Resistivity, length and diameter must be positive", "La résistivité, la longueur et le diamètre doivent être positifs", "La resistividad, la longitud y el diámetro deben ser positivos"),
    ("The formula holds for slender rods (length ≫ radius)", "La formule vaut pour un piquet élancé (longueur bien plus grande que le rayon)", "La fórmula vale para picas esbeltas (longitud mucho mayor que el radio)"),
    # Emergency lighting
    ("The intensity table starts at 0° (nadir)", "La table des intensités commence à 0° (verticale vers le bas)", "La tabla de intensidades empieza en 0° (nadir)"),
    ("Intensity angles must be strictly ascending", "Les angles de la table des intensités doivent être strictement croissants", "Los ángulos de la tabla de intensidades deben ser estrictamente crecientes"),
    ("Point at {}° from nadir, beyond the intensity table ({}°)", "Point à {}° de la verticale, au-delà de la table des intensités ({}°)", "Punto a {}° del nadir, fuera de la tabla de intensidades ({}°)"),
    ("Give at least one illuminance value", "Donnez au moins une valeur d'éclairement", "Indique al menos un valor de iluminancia"),
    ("Illuminance cannot be negative", "Un éclairement ne peut pas être négatif", "La iluminancia no puede ser negativa"),
    ("Maintained task illuminance must be positive", "L'éclairement à maintenir sur la tâche doit être positif", "La iluminancia mantenida de la tarea debe ser positiva"),
    ("Area, flux and height must be positive", "La surface, le flux et la hauteur doivent être positifs", "La superficie, el flujo y la altura deben ser positivos"),
    ("Length and extra points cannot be negative", "La longueur et les points supplémentaires ne peuvent pas être négatifs", "La longitud y los puntos adicionales no pueden ser negativos"),
    ("Mounting height must be positive", "La hauteur de pose doit être positive", "La altura de montaje debe ser positiva"),
    # Fault protection
    ("Magnetic setting must be positive", "Le réglage magnétique doit être positif", "El ajuste magnético debe ser positivo"),
    ("At least one phase conductor", "Il faut au moins un conducteur de phase", "Se necesita al menos un conductor de fase"),
    ("Sections, trip current and U0 must be positive", "Les sections, le courant de déclenchement et U0 doivent être positifs", "Las secciones, la corriente de disparo y U0 deben ser positivas"),
    ("Section, trip current and U0 must be positive", "La section, le courant de déclenchement et U0 doivent être positifs", "La sección, la corriente de disparo y U0 deben ser positivas"),
    ("Trip current and U0 must be positive", "Le courant de déclenchement et U0 doivent être positifs", "La corriente de disparo y U0 deben ser positivas"),
    ("The conventional method is not given above 240 mm²", "La méthode conventionnelle n'est pas donnée au-dessus de 240 mm²", "El método convencional no se da por encima de 240 mm²"),
    ("A neutral section applies only when the neutral is distributed", "La section du neutre ne sert que si le neutre est distribué", "La sección del neutro solo se aplica si el neutro está distribuido"),
    ("The neutral cannot be larger than the phase here", "Ici, le neutre ne peut pas être plus gros que la phase", "Aquí el neutro no puede ser mayor que la fase"),
    ("The neutral section must be positive and not above the phase", "La section du neutre doit être positive et ne pas dépasser celle de la phase", "La sección del neutro debe ser positiva y no superar la de la fase"),
    ("IΔn must be positive", "Le courant différentiel IΔn doit être positif", "La corriente diferencial IΔn debe ser positiva"),
    # Load flow
    ("Base power must be positive", "La puissance de base doit être positive", "La potencia base debe ser positiva"),
    ("Bus ids must be unique", "Chaque jeu de barres doit avoir un identifiant unique", "Cada barra debe tener un identificador único"),
    ("Exactly one slack bus is needed", "Il faut exactement un nœud bilan", "Se necesita exactamente un nudo de balance"),
    ("Branch {}-{} names an unknown bus", "La branche {}-{} cite un jeu de barres inconnu", "La rama {}-{} cita una barra desconocida"),
    ("Branch {}-{} has zero impedance", "La branche {}-{} a une impédance nulle", "La rama {}-{} tiene impedancia nula"),
    ("Singular Jacobian: check the network data", "Le calcul du réseau n'a pas de solution (jacobien singulier) : vérifiez les données", "El cálculo de la red no tiene solución (jacobiano singular): revise los datos"),
    ("No convergence after {} iterations (mismatch {} p.u.)", "Pas de convergence après {} itérations (écart {} p.u.)", "Sin convergencia tras {} iteraciones (desajuste {} p.u.)"),
    # Motors
    ("Power and voltage must be positive", "La puissance et la tension doivent être positives", "La potencia y la tensión deben ser positivas"),
    ("Efficiency and power factor must be in (0, 1]", "Le rendement et le facteur de puissance sont supérieurs à 0 et au plus égaux à 1", "El rendimiento y el factor de potencia son mayores que 0 y como máximo 1"),
    ("Current and voltage must be positive", "Le courant et la tension doivent être positifs", "La corriente y la tensión deben ser positivas"),
    ("Id/In is at least 1", "Le rapport Id/In est au moins égal à 1", "La relación Id/In es al menos 1"),
    ("Impedances and base current must not be negative", "Les impédances et le courant de base ne doivent pas être négatifs", "Las impedancias y la corriente base no deben ser negativas"),
    ("Power factors must be in (0, 1]", "Les facteurs de puissance sont supérieurs à 0 et au plus égaux à 1", "Los factores de potencia son mayores que 0 y como máximo 1"),
    # Photovoltaics
    ("The panel data are positive", "Les données du panneau doivent être positives", "Los datos del panel deben ser positivos"),
    ("Vmp is below Voc, and the cable has a length", "Vmp doit être inférieure à Voc, et le câble doit avoir une longueur", "Vmp debe ser inferior a Voc, y el cable debe tener una longitud"),
    ("One panel reaches {} V in cold weather, too much for this controller", "Un seul panneau atteint {} V par temps froid : c'est trop pour ce régulateur", "Un solo panel alcanza {} V con frío: es demasiado para este regulador"),
    ("Give at least one appliance", "Ajoutez au moins un appareil", "Añada al menos un aparato"),
    ("Peak sun hours are between 0.5 and 9 a day", "Les heures de plein soleil sont comprises entre 0,5 et 9 par jour", "Las horas de sol pico están entre 0,5 y 9 al día"),
    ("Autonomy 0.5 to 20 days, panel power and cable length positive", "L'autonomie va de 0,5 à 20 jours, la puissance du panneau et la longueur du câble sont positives", "La autonomía va de 0,5 a 20 días, la potencia del panel y la longitud del cable son positivas"),
    ("Battery: lead_acid or lithium", "La batterie est au plomb (lead_acid) ou au lithium (lithium)", "La batería es de plomo (lead_acid) o de litio (lithium)"),
    ("γ is a small negative fraction per kelvin (e.g. -0.0039)", "γ est une petite fraction négative par kelvin (par exemple -0,0039)", "γ es una pequeña fracción negativa por kelvin (por ejemplo -0,0039)"),
    ("System voltage: 12, 24 or 48 V", "La tension du système est 12, 24 ou 48 V", "La tensión del sistema es 12, 24 o 48 V"),
    ("{}: power > 0, quantity ≥ 1, 0 to 24 hours a day", "{} : puissance supérieure à 0, au moins 1 appareil, de 0 à 24 heures par jour", "{}: potencia mayor que 0, al menos 1 aparato, de 0 a 24 horas al día"),
    ("Give at least one module and a positive Uoc", "Donnez au moins un module et une tension Uoc positive", "Indique al menos un módulo y una tensión Uoc positiva"),
    ("βUoc is a small negative fraction per kelvin (e.g. -0.0029)", "βUoc est une petite fraction négative par kelvin (par exemple -0,0029)", "βUoc es una pequeña fracción negativa por kelvin (por ejemplo -0,0029)"),
    ("The minimum cell temperature is normally below 25 °C", "La température minimale des cellules est normalement inférieure à 25 °C", "La temperatura mínima de las células es normalmente inferior a 25 °C"),
    ("At least one string", "Il faut au moins une chaîne", "Se necesita al menos una cadena"),
    ("The diffuse irradiation is between 0 and the total", "Le rayonnement diffus est compris entre 0 et le rayonnement total", "La radiación difusa está entre 0 y la total"),
    # Power balance
    ("{} kVA exceeds {} kVA: split the supply", "{} kVA dépasse {} kVA : répartissez l'alimentation sur plusieurs transformateurs", "{} kVA supera {} kVA: reparta la alimentación entre varios transformadores"),
    ("Give a positive power and a reserve factor ≥ 1", "Donnez une puissance positive et un coefficient de réserve d'au moins 1", "Indique una potencia positiva y un factor de reserva de al menos 1"),
    ("{}: power must be ≥ 0 and quantity ≥ 1", "{} : la puissance ne peut pas être négative et la quantité est au moins 1", "{}: la potencia no puede ser negativa y la cantidad es al menos 1"),
    ("{}: simultaneity factor must be in (0, 1]", "{} : le facteur de simultanéité est supérieur à 0 et au plus égal à 1", "{}: el factor de simultaneidad es mayor que 0 y como máximo 1"),
    ("{}: a group needs at least one item", "{} : un groupe contient au moins un élément", "{}: un grupo contiene al menos un elemento"),
    ("{}: {} must be in (0, 1]", "{} : {} doit être supérieur à 0 et au plus égal à 1", "{}: {} debe ser mayor que 0 y como máximo 1"),
    ("{} must be in (0, 1]", "{} doit être supérieur à 0 et au plus égal à 1", "{} debe ser mayor que 0 y como máximo 1"),
    # Selectivity
    ("The fault current must be positive", "Le courant de défaut doit être positif", "La corriente de falta debe ser positiva"),
    ("A tested limit must be positive", "Une limite d'essai doit être positive", "Un límite de ensayo debe ser positivo"),
    ("The 1.6 ratio is stated for gG fuses from 16 A only", "Le rapport de 1,6 n'est donné que pour les fusibles gG à partir de 16 A", "La relación de 1,6 solo se da para fusibles gG a partir de 16 A"),
    ("Ir must be positive", "Le réglage Ir doit être positif", "El ajuste Ir debe ser positivo"),
    ("Curves B, C, D belong to IEC 60898-1 breakers", "Les courbes B, C et D concernent les disjoncteurs CEI 60898-1", "Las curvas B, C y D corresponden a los interruptores IEC 60898-1"),
    ("A short-time release needs both its threshold and delay", "Un déclencheur court retard demande son seuil et sa temporisation", "Un disparador de corto retardo necesita su umbral y su temporización"),
    ("The short-time delay must be positive", "La temporisation du court retard doit être positive", "La temporización de corto retardo debe ser positiva"),
    ("With the instantaneous release off, give Icw", "Sans déclencheur instantané, donnez Icw", "Sin disparador instantáneo, indique Icw"),
    ("The short-time threshold must be below the instantaneous one", "Le seuil court retard doit être inférieur au seuil instantané", "El umbral de corto retardo debe ser inferior al instantáneo"),
    ("A tolerance is a fraction between 0 and 1", "Une tolérance est une fraction entre 0 et 1", "Una tolerancia es una fracción entre 0 y 1"),
    ("An IEC 60898-1 breaker needs curve B, C or D", "Un disjoncteur CEI 60898-1 demande une courbe B, C ou D", "Un interruptor IEC 60898-1 necesita una curva B, C o D"),
    ("An IEC 60898-1 breaker has fixed thresholds only", "Les seuils d'un disjoncteur CEI 60898-1 ne se règlent pas", "Los umbrales de un interruptor IEC 60898-1 no se ajustan"),
    ("Fault thresholds and Icw must exceed Ir", "Les seuils de court-circuit et Icw doivent dépasser Ir", "Los umbrales de cortocircuito e Icw deben superar Ir"),
    # Short circuits
    ("Feeder data must be positive", "Les données du réseau amont doivent être positives", "Los datos de la red aguas arriba deben ser positivos"),
    ("R/X cannot be negative", "Le rapport R/X ne peut pas être négatif", "La relación R/X no puede ser negativa"),
    ("Transformer data must be positive", "Les données du transformateur doivent être positives", "Los datos del transformador deben ser positivos"),
    ("Load losses imply a resistance above the short-circuit impedance", "Les pertes en charge donnent une résistance supérieure à l'impédance de court-circuit : vérifiez les deux valeurs", "Las pérdidas en carga dan una resistencia superior a la impedancia de cortocircuito: revise ambos valores"),
    ("Cable data must be positive", "Les données du câble doivent être positives", "Los datos del cable deben ser positivos"),
    ("End-of-fault temperature must be between 20 and 400 °C", "La température en fin de défaut est comprise entre 20 et 400 °C", "La temperatura al final de la falta está entre 20 y 400 °C"),
    ("c and Un must be positive", "Le facteur c et la tension Un doivent être positifs", "El factor c y la tensión Un deben ser positivos"),
    ("The zero-sequence impedance needs R0 ≥ 0 and X0 > 0", "L'impédance homopolaire demande R0 ≥ 0 et X0 > 0", "La impedancia homopolar requiere R0 ≥ 0 y X0 > 0"),
    ("The fault loop needs a non-zero impedance", "La boucle de défaut doit avoir une impédance non nulle", "El bucle de falta debe tener una impedancia no nula"),
    ("The feeder voltage must be above 1 kV and up to 230 kV", "La tension du réseau amont est supérieure à 1 kV et au plus égale à 230 kV", "La tensión de la red aguas arriba es mayor que 1 kV y como máximo 230 kV"),
    ("LV tolerance class must be 6 or 10 (%)", "La tolérance de la tension BT est 6 ou 10 %", "La tolerancia de la tensión BT es 6 o 10 %"),
    # Voltage drop
    ("Conductor resistance must be positive", "La résistance du conducteur doit être positive", "La resistencia del conductor debe ser positiva"),
    ("Reactance cannot be negative", "La réactance ne peut pas être négative", "La reactancia no puede ser negativa"),
    ("mV/A/m, current, length and voltage must be positive", "La chute en mV/A/m, le courant, la longueur et la tension doivent être positifs", "La caída en mV/A/m, la corriente, la longitud y la tensión deben ser positivas"),
    ("Upstream drop cannot be negative", "La chute de tension amont ne peut pas être négative", "La caída de tensión aguas arriba no puede ser negativa"),
    ("Supply is public or private; use is lighting or other", "L'alimentation est publique ou privée ; l'usage est l'éclairage ou un autre", "El suministro es público o privado; el uso es alumbrado u otro"),
    ("IEC 60364-5-52 Annex G covers AC circuits", "L'annexe G de la CEI 60364-5-52 concerne les circuits en courant alternatif", "El anexo G de la IEC 60364-5-52 se refiere a los circuitos de corriente alterna"),
    # Normative tables
    ("Normative table {} is not loaded. Enter it from the source standard (see docs/saisie-des-tables.md) or point {} to a folder that holds it.", "La table normative {} n'est pas chargée. Saisissez-la depuis la norme (voir docs/saisie-des-tables.md) ou indiquez dans {} le dossier qui la contient.", "La tabla normativa {} no está cargada. Introdúzcala desde la norma (véase docs/saisie-des-tables.md) o indique en {} la carpeta que la contiene."),
    ("Invalid table id {}", "Identifiant de table invalide : {}", "Identificador de tabla no válido: {}"),
    ("{} is not a value of {} in this table; the table gives {}", "{} n'est pas une valeur de {} dans cette table. Valeurs possibles : {}", "{} no es un valor de {} en esta tabla. Valores posibles: {}"),
    ("{}: expected coordinates {}", "{} : coordonnées attendues {}", "{}: coordenadas esperadas {}"),
    ("{}: the standard gives no value for {}", "{} : la norme ne donne pas de valeur pour {}", "{}: la norma no da ningún valor para {}"),
    ("{} {}: {}. {}", "{} {} : {}. {}", "{} {}: {}. {}"),
    # Physical derivations
    ("Dimensions leave no room for the conductor", "Ces dimensions ne laissent pas de place au conducteur", "Estas dimensiones no dejan espacio para el conductor"),
    ("Soil resistivity, depth and frequency must be positive", "La résistivité du sol, la profondeur et la fréquence doivent être positives", "La resistividad del terreno, la profundidad y la frecuencia deben ser positivas"),
    ("Ground temperature must be below the conductor maximum", "La température du sol doit être inférieure au maximum du conducteur", "La temperatura del terreno debe ser inferior al máximo del conductor"),
    ("Ambient temperature must be below the conductor maximum", "La température ambiante doit être inférieure au maximum du conducteur", "La temperatura ambiente debe ser inferior al máximo del conductor"),
    ("Reference ambient must be below the conductor maximum", "La température ambiante de référence doit être inférieure au maximum du conducteur", "La temperatura ambiente de referencia debe ser inferior al máximo del conductor"),
    ("Final temperature must exceed initial temperature", "La température finale doit dépasser la température initiale", "La temperatura final debe superar la inicial"),
    # Regional settings and languages
    ("Nominal voltages must be positive", "Les tensions nominales doivent être positives", "Las tensiones nominales deben ser positivas"),
    ("Line-to-neutral voltage must be below line-to-line voltage", "La tension phase-neutre doit être inférieure à la tension entre phases", "La tensión fase-neutro debe ser inferior a la tensión entre fases"),
    ("Unsupported locale {}; expected one of {}", "Langue non prise en charge : {}. Langues possibles : {}", "Idioma no admitido: {}. Idiomas posibles: {}"),
    ("Language {} not available (fr, en, es)", "Langue {} indisponible (fr, en, es)", "Idioma {} no disponible (fr, en, es)"),
    # Circuit note and guided circuit
    ("IB must be positive and the upstream drop not negative", "IB doit être positif et la chute de tension amont ne peut pas être négative", "IB debe ser positiva y la caída de tensión aguas arriba no puede ser negativa"),
    ("The TN check needs the PE section", "La vérification en TN demande la section du conducteur de protection (PE)", "La comprobación en TN requiere la sección del conductor de protección (PE)"),
    ("The figure of the load, the voltage and the length are positive", "La valeur de la charge, la tension et la longueur doivent être positives", "El valor de la carga, la tensión y la longitud deben ser positivos"),
    ("Unknown supply or earthing system", "Alimentation ou schéma de liaison à la terre inconnu", "Alimentación o esquema de puesta a tierra desconocido"),
    ("The upstream voltage drop is a percentage", "La chute de tension amont est un pourcentage", "La caída de tensión aguas arriba es un porcentaje"),
    ("Power factor and efficiency are in ]0, 1]", "Le facteur de puissance et le rendement sont supérieurs à 0 et au plus égaux à 1", "El factor de potencia y el rendimiento son mayores que 0 y como máximo 1"),
    ("The figures of the supply are positive", "Les données de l'alimentation doivent être positives", "Los datos de la alimentación deben ser positivos"),
    # Network and project
    ("Board {} is fed twice: the network is radial", "Le tableau {} est alimenté deux fois : le réseau doit être radial", "El cuadro {} está alimentado dos veces: la red debe ser radial"),
    ("Loop through board {}", "Le tableau {} s'alimente lui-même : supprimez la boucle", "El cuadro {} se alimenta a sí mismo: elimine el bucle"),
    ("Board {} has no feeding link", "Le tableau {} n'a pas d'alimentation", "El cuadro {} no tiene alimentación"),
    ("Unknown dwelling circuit {}", "Circuit de logement inconnu : {}", "Circuito de vivienda desconocido: {}"),
    ("An imposed rating must be positive", "Un calibre imposé doit être positif", "Un calibre impuesto debe ser positivo"),
    ("Two boards have the same name", "Deux tableaux portent le même nom", "Dos cuadros tienen el mismo nombre"),
    ("The project needs at least one board", "Le projet demande au moins un tableau", "El proyecto necesita al menos un cuadro"),
    ("Transformers in parallel: 1 to {}", "Le nombre de transformateurs en parallèle va de 1 à {}", "El número de transformadores en paralelo va de 1 a {}"),
    ("Transformers left in service: 1 to the number installed", "Le nombre de transformateurs en service va de 1 au nombre installé", "El número de transformadores en servicio va de 1 al número instalado"),
    ("Standard: one of {}", "Norme à choisir parmi : {}", "Norma, a elegir entre: {}"),
    ("The target power factor is in ]0, 1]", "Le facteur de puissance visé est supérieur à 0 et au plus égal à 1", "El factor de potencia objetivo es mayor que 0 y como máximo 1"),
    ("Cables in parallel: 1 to {}", "Le nombre de câbles en parallèle va de 1 à {}", "El número de cables en paralelo va de 1 a {}"),
    ("Load {} has no length", "Le récepteur {} n'a pas de longueur de câble", "El receptor {} no tiene longitud de cable"),
    ("The generator supplies an unknown board {}", "Le groupe électrogène alimente un tableau inconnu : {}", "El grupo electrógeno alimenta un cuadro desconocido: {}"),
    ("Generator power and sustained fault current must be positive", "La puissance du groupe et son courant de court-circuit permanent doivent être positifs", "La potencia del grupo y su corriente de cortocircuito permanente deben ser positivas"),
    ("The UPS supplies an unknown board {}", "L'onduleur alimente un tableau inconnu : {}", "El SAI alimenta un cuadro desconocido: {}"),
    ("UPS power and fault current must be positive", "La puissance de l'onduleur et son courant de court-circuit doivent être positifs", "La potencia del SAI y su corriente de cortocircuito deben ser positivas"),
    ("UPS fault current duration must be positive", "La durée du courant de court-circuit de l'onduleur doit être positive", "La duración de la corriente de cortocircuito del SAI debe ser positiva"),
    ("Catalogue {}: kind mcb or adjustable", "Catalogue, {} : type « mcb » (disjoncteur modulaire) ou « adjustable » (disjoncteur réglable)", "Catálogo, {}: tipo «mcb» (interruptor modular) o «adjustable» (interruptor regulable)"),
    ("Catalogue {}: rating and breaking capacity positive", "Catalogue, {} : le calibre et le pouvoir de coupure doivent être positifs", "Catálogo, {}: el calibre y el poder de corte deben ser positivos"),
    ("Catalogue {}: curve B, C or D", "Catalogue, {} : courbe B, C ou D", "Catálogo, {}: curva B, C o D"),
    ("Catalogue {}: 1 to 4 poles", "Catalogue, {} : de 1 à 4 pôles", "Catálogo, {}: de 1 a 4 polos"),
    ("Name {} is used twice", "Le nom {} est utilisé deux fois", "El nombre {} se usa dos veces"),
    ("Board {}: unknown parent {}", "Tableau {} : tableau amont inconnu ({})", "Cuadro {}: cuadro aguas arriba desconocido ({})"),
    ("Board {}: length ≥ 0, 0 < ks ≤ 1", "Tableau {} : la longueur ne peut pas être négative, et ks est supérieur à 0 et au plus égal à 1", "Cuadro {}: la longitud no puede ser negativa, y ks es mayor que 0 y como máximo 1"),
    ("Load {}: unknown board {}", "Récepteur {} : tableau inconnu ({})", "Receptor {}: cuadro desconocido ({})"),
    ("Load {}: 1 or 3 phases", "Récepteur {} : le nombre de phases est 1 ou 3", "Receptor {}: el número de fases es 1 o 3"),
    ("Load {}: length > 0, 0 < ku ≤ 1", "Récepteur {} : la longueur doit être positive, et ku supérieur à 0 et au plus égal à 1", "Receptor {}: la longitud debe ser positiva, y ku mayor que 0 y como máximo 1"),
    ("Load {}: Id / In is at least 1", "Récepteur {} : le rapport Id/In est au moins égal à 1", "Receptor {}: la relación Id/In es al menos 1"),
    ("Load {}: a circuit has at least one point", "Récepteur {} : un circuit a au moins un point d'utilisation", "Receptor {}: un circuito tiene al menos un punto de utilización"),
    ("Load {}: cos φ at start in ]0, 1]", "Récepteur {} : le cos φ au démarrage est supérieur à 0 et au plus égal à 1", "Receptor {}: el cos φ en el arranque es mayor que 0 y como máximo 1"),
    ("Board {} feeds nothing", "Le tableau {} n'alimente rien", "El cuadro {} no alimenta nada"),
    ("{} cables in parallel for {} form a group: give the grouping arrangement", "{} câbles en parallèle pour {} forment un groupement : indiquez leur disposition", "{} cables en paralelo para {} forman un agrupamiento: indique su disposición"),
    ("Load {}: dwelling circuits are NF C 15-100 part 7-771, choose that standard for the project", "Récepteur {} : les circuits de logement relèvent de la NF C 15-100, partie 7-771. Choisissez cette norme pour le projet", "Receptor {}: los circuitos de vivienda corresponden a la NF C 15-100, parte 7-771. Elija esa norma para el proyecto"),
    ("Load {}: {} is a single-phase circuit", "Récepteur {} : {} est un circuit monophasé", "Receptor {}: {} es un circuito monofásico"),
    ("Phase of {}: L1, L2 or L3", "Phase de {} : L1, L2 ou L3", "Fase de {}: L1, L2 o L3"),
    ("{} is three-phase: no phase to give", "{} est triphasé : il n'y a pas de phase à choisir", "{} es trifásico: no hay fase que elegir"),
    ("Unknown installation type {}", "Type d'installation inconnu : {}", "Tipo de instalación desconocido: {}"),
    # Cable sizing
    ("No tabulated section up to {} mm² carries {} A here; use parallel conductors", "Aucune section jusqu'à {} mm² ne supporte {} A dans ces conditions. Mettez des conducteurs en parallèle", "Ninguna sección hasta {} mm² soporta {} A en estas condiciones. Use conductores en paralelo"),
    ("Method {} is not covered (A1 to G)", "La méthode de pose {} n'est pas couverte (A1 à G)", "El método de instalación {} no está cubierto (A1 a G)"),
    ("Loaded conductors must be 2 or 3", "Le nombre de conducteurs chargés est 2 ou 3", "El número de conductores cargados es 2 o 3"),
    ("A group has at least one circuit", "Un groupement contient au moins un circuit", "Un agrupamiento contiene al menos un circuito"),
    ("A group of circuits needs its arrangement or spacing", "Un groupement de circuits demande leur disposition ou leur espacement", "Un agrupamiento de circuitos requiere su disposición o su separación"),
    ("Method {} with {} loaded conductors and arrangement {} is not tabulated; choose one of: {}", "La méthode {} avec {} conducteurs chargés et la disposition {} n'est pas dans la table. Choisissez parmi : {}", "El método {} con {} conductores cargados y la disposición {} no está en la tabla. Elija entre: {}"),
    ("Temperatures are looked up exactly, in steps of 5 °C; round up to the next step", "Les températures vont de 5 en 5 °C : prenez la valeur supérieure la plus proche", "Las temperaturas van de 5 en 5 °C: tome el valor superior más cercano"),
    ("A single-core arrangement applies to methods F and G only", "La disposition des câbles unipolaires ne concerne que les méthodes F et G", "La disposición de cables unipolares solo se aplica a los métodos F y G"),
    ("Harmonic factors apply to four-core and five-core cables with three loaded conductors", "Les facteurs d'harmoniques concernent les câbles à quatre ou cinq conducteurs dont trois sont chargés", "Los factores de armónicos se aplican a cables de cuatro o cinco conductores con tres cargados"),
    ("The third-harmonic share is between 0 and 100 %", "Le taux d'harmonique 3 est compris entre 0 et 100 %", "La tasa de tercer armónico está entre 0 y 100 %"),
    ("gG fuses below 16 A are not covered: their fusing current is not cross-checked", "Les fusibles gG de moins de 16 A ne sont pas couverts : leur courant de fusion n'est pas recoupé entre sources", "Los fusibles gG de menos de 16 A no están cubiertos: su corriente de fusión no está contrastada entre fuentes"),
    ("Groups of spaced single-core cables (method G) are not covered yet", "Les groupements de câbles unipolaires espacés (méthode G) ne sont pas encore couverts", "Los agrupamientos de cables unipolares separados (método G) aún no están cubiertos"),
    ("Methods E and F take grouping rows 1, 4 or 5 (bunched, perforated tray, ladder or cleats)", "Les méthodes E et F utilisent les lignes de groupement 1, 4 ou 5 (câbles jointifs, chemin de câbles perforé, échelle ou corbeaux)", "Los métodos E y F usan las filas de agrupamiento 1, 4 o 5 (en haz, bandeja perforada, escalera o abrazaderas)"),
    # Protective conductor and thermal withstand
    ("{} mm² exceeds the largest standard section", "{} mm² dépasse la plus grande section normalisée", "{} mm² supera la mayor sección normalizada"),
    ("Phase section must be positive", "La section de phase doit être positive", "La sección de fase debe ser positiva"),
    ("Above 300 mm² the adiabatic PE check is not covered here", "Au-dessus de 300 mm², la vérification adiabatique du PE n'est pas couverte ici", "Por encima de 300 mm², la comprobación adiabática del PE no está cubierta aquí"),
    ("Give I²t, or the fault current and the clearing time", "Donnez I²t, ou bien le courant de défaut et le temps de coupure", "Indique I²t, o bien la corriente de falta y el tiempo de corte"),
    ("Fault current > 0 and clearing time in (0, 5] s", "Le courant de défaut doit être positif et le temps de coupure au plus égal à 5 s", "La corriente de falta debe ser positiva y el tiempo de corte como máximo 5 s"),
    # NEC
    ("No single conductor up to 2000 kcmil carries {} A", "Aucun conducteur seul jusqu'à 2000 kcmil ne supporte {} A", "Ningún conductor único hasta 2000 kcmil soporta {} A"),
    ("Loads must be non-negative and not both zero", "Les charges ne peuvent pas être négatives, ni toutes deux nulles", "Las cargas no pueden ser negativas ni ambas nulas"),
    ("Ambient above 85 °C is outside Table 310.15(B)(1)", "Une température ambiante de plus de 85 °C sort de la Table 310.15(B)(1)", "Una temperatura ambiente de más de 85 °C queda fuera de la Table 310.15(B)(1)"),
    ("A {} °C conductor cannot be used at {} °C ambient", "Un conducteur prévu pour {} °C ne peut pas servir à {} °C ambiants", "Un conductor de {} °C no puede usarse a {} °C de ambiente"),
    ("At least one current-carrying conductor", "Il faut au moins un conducteur chargé", "Se necesita al menos un conductor cargado"),
    ("Material must be copper or aluminum", "Le matériau est le cuivre ou l'aluminium", "El material es cobre o aluminio"),
    ("Insulation rating must be 60, 75 or 90 °C", "La température de l'isolant est 60, 75 ou 90 °C", "La temperatura del aislamiento es 60, 75 o 90 °C"),
    ("Termination rating must be 60, 75 or 90 °C", "La température des bornes est 60, 75 ou 90 °C", "La temperatura de los bornes es 60, 75 o 90 °C"),
    ("Overcurrent device rating must be positive", "Le calibre de la protection doit être positif", "El calibre de la protección debe ser positivo"),
    # NF C 15-100
    ("Section and breaker rating must be positive", "La section et le calibre du disjoncteur doivent être positifs", "La sección y el calibre del interruptor deben ser positivos"),
    ("A circuit has at least one point", "Un circuit a au moins un point d'utilisation", "Un circuito tiene al menos un punto de utilización"),
    ("Give the number of points: this circuit allows {}", "Donnez le nombre de points d'utilisation : ce circuit en admet {}", "Indique el número de puntos: este circuito admite {}"),
    # Registry
    ("No module requires a table {}", "Aucune norme n'utilise la table {}", "Ninguna norma usa la tabla {}"),
    ("Unknown standard module {}", "Norme inconnue : {}", "Norma desconocida: {}"),
    # Reasons a project gives on one board or circuit, without raising
    ("upstream cable {} refused", "Le câble amont {} est refusé", "El cable aguas arriba {} está rechazado"),
    ("no short-circuit current at this board", "Pas de courant de court-circuit connu à ce tableau", "Sin corriente de cortocircuito conocida en este cuadro"),
    ("imposed section {} mm² is below the {} mm² needed for Iz ≥ {} A", "La section imposée de {} mm² est inférieure aux {} mm² nécessaires pour Iz ≥ {} A", "La sección impuesta de {} mm² es inferior a los {} mm² necesarios para Iz ≥ {} A"),
    ("give the clearing time of the incoming device at the arcing current Iarc = {} kA (read on its curve)", "Donnez le temps de coupure du dispositif d'arrivée au courant d'arc Iarc = {} kA (à lire sur sa courbe)", "Indique el tiempo de corte del dispositivo de entrada con la corriente de arco Iarc = {} kA (leído en su curva)"),
)  # fmt: skip

# Values that are words, not figures or names given by the user.
WORDS = {
    "power factor": ("le facteur de puissance", "el factor de potencia"),
    "efficiency": ("le rendement", "el rendimiento"),
    "utilisation factor": ("le facteur d'utilisation", "el factor de utilización"),
    "Initial power factor": ("le facteur de puissance initial", "el factor de potencia inicial"),
    "Target power factor": ("le facteur de puissance visé", "el factor de potencia objetivo"),
    "copper": ("cuivre", "cobre"),
    "aluminium": ("aluminium", "aluminio"),
}


def _pattern(template: str) -> re.Pattern[str]:
    return re.compile("(.+?)".join(re.escape(part) for part in template.split("{}")), re.DOTALL)


# The most literal text first: "{}: {}" would match nearly anything.
_COMPILED = sorted(
    ((_pattern(english), french, spanish) for english, french, spanish in CATALOGUE),
    key=lambda entry: -len(entry[0].pattern),
)


def translate(message: str) -> dict[str, str]:
    """The message in French and Spanish; empty when it is not in the catalogue."""
    for pattern, french, spanish in _COMPILED:
        if match := pattern.fullmatch(message):
            return {
                language: _fill(text, match.groups(), index)
                for index, (language, text) in enumerate((("fr", french), ("es", spanish)))
            }
    return {}


def _fill(template: str, values: tuple[str, ...], language: int) -> str:
    text = template.format(*(WORDS[v][language] if v in WORDS else v for v in values))
    return text[0].upper() + text[1:]
