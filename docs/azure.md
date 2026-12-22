# Mettre la plateforme en ligne sur Azure (compte étudiant)

Offre vérifiée le 22 décembre 2026 sur les pages de Microsoft citées en bas.

## Choix : Azure Static Web Apps, plan gratuit

La version en ligne est faite de fichiers statiques : le moteur de calcul tourne dans
le navigateur du visiteur. Azure n'a donc aucun calcul à faire.

| Option | Coût | Verdict |
| --- | --- | --- |
| Static Web Apps, plan Free | 0 $, crédit intact | **Retenu.** 100 Go de trafic par mois, 250 Mo par site (le nôtre : environ 37 Mo) |
| Stockage, site statique | Payé sur le crédit, à l'usage | **Secours**, si la région est refusée |
| Serveur (App Service, conteneur) | Payé sur le crédit, en continu | Inutile tant que le moteur tourne dans le navigateur |

100 Go par mois couvrent environ 2 700 premières visites si rien n'est compressé.
Au-delà, le plan gratuit ne facture pas de dépassement : il n'en propose pas.

## Limites de l'offre étudiante

- Réservée aux étudiants à temps plein de 18 ans ou plus, vérifiés par leur adresse
  universitaire. Pas de carte bancaire.
- 100 $ de crédit, utilisables sur 12 mois. Crédit épuisé : l'abonnement est désactivé,
  donc le site s'arrête. Prévoir la suite avant l'échéance.
- Pas de garantie de disponibilité sur les services gratuits.
- Un compte par étudiant, non transférable.
- Les logiciels fournis avec l'offre servent à l'enseignement et à la recherche non
  commerciale, pas à fournir des services à des tiers. Avant une ouverture aux bureaux
  d'études en production, faire confirmer l'usage par l'université ou Microsoft.
- Microsoft limite chaque compte étudiant à quelques régions, variables d'un compte à
  l'autre. Static Web Apps n'existe que dans quelques régions : la création peut être refusée.

## Étapes

1. Créer le compte sur <https://azure.microsoft.com/free/students> avec l'adresse universitaire.
2. Ouvrir <https://portal.azure.com/#create/Microsoft.StaticApp> et choisir : un nouveau
   groupe de ressources, un nom, le plan **Free**, la source de déploiement **Other**. Créer.
3. Dans la ressource créée, cliquer sur **Manage deployment token** et copier le jeton.
4. Sur GitHub, *Settings > Secrets and variables > Actions > New repository secret* :
   nom `AZURE_STATIC_WEB_APPS_API_TOKEN`, valeur : le jeton. Ne le coller nulle part ailleurs.
5. Fusionner dans `main`, ou relancer le workflow « Azure » (*Actions > Azure > Run workflow*).
   L'adresse du site est affichée dans la ressource Azure (`...azurestaticapps.net`).

## Si la région est refusée (« policy », « RequestDisallowedByAzure »)

1. Dans le portail, *Policy > Assignments > Allowed resource deployment regions* donne les
   régions autorisées. Si l'une d'elles est proposée par Static Web Apps, la choisir.
2. Sinon, créer un **compte de stockage** (Standard, LRS) dans une région autorisée, copier sa
   chaîne de connexion (*Access keys*) dans le secret `AZURE_STORAGE_CONNECTION_STRING`, puis
   relancer le workflow. L'adresse est dans *Static website* (`...web.core.windows.net`).

## Sources

- [Offre Azure for Students](https://azure.microsoft.com/en-us/pricing/offers/ms-azr-0170p)
  et sa [FAQ](https://azure.microsoft.com/en-us/free/free-account-students-faq/)
- [Quotas de Static Web Apps](https://learn.microsoft.com/azure/static-web-apps/quotas)
- [Refus de région sur un compte étudiant](https://learn.microsoft.com/en-us/answers/questions/5657990/deployment-of-static-web-app-fails-with-policy-vio)
