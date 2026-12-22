# Ensoleillement des villes

`cities.json` donne, pour environ 35 000 villes, l'irradiation moyenne de chaque mois sur un plan horizontal (globale et diffuse), en centièmes de kWh/m² par jour, dans une maille de 1° de côté.

- **Ensoleillement :** NASA POWER v10, climatologie SYN1deg 2001-2020, licence CC BY 4.0. Citation : « NASA Prediction Of Worldwide Energy Resources (POWER) Project ».
- **Villes :** GeoNames (www.geonames.org), villes de plus de 15 000 habitants, licence CC BY 4.0. Natural Earth, lieux habités 1:10m, domaine public, pour les noms en français, anglais et espagnol et pour les petites villes des régions peu peuplées.

Le fichier se reconstruit avec `python engine/scripts/build_sunshine.py`. Ne le modifiez pas à la main.

Une maille couvre environ 110 km : le relief, la brume côtière et les ombres du site n'y apparaissent pas.
