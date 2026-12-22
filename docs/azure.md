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
2. Ouvrir <https://shell.azure.com>, choisir **Bash**, et coller :

   ```bash
   az provider register -n Microsoft.Web --wait
   az group create -n rg-plateforme-be -l westeurope -o none
   for R in westeurope eastus2 centralus westus2 eastasia; do
     echo "Essai : $R"
     az staticwebapp create -n plateforme-be -g rg-plateforme-be -l $R --sku Free -o none && break
   done
   az staticwebapp show -n plateforme-be -g rg-plateforme-be --query defaultHostname -o tsv
   az staticwebapp secrets list -n plateforme-be -g rg-plateforme-be --query properties.apiKey -o tsv
   ```

   L'avant-dernière ligne affichée est l'adresse du site, la dernière est le jeton.
3. Sur GitHub, *Settings > Secrets and variables > Actions > New repository secret* :
   nom `AZURE_STATIC_WEB_APPS_API_TOKEN`, valeur : le jeton. Ne le coller nulle part ailleurs.
4. Fusionner dans `main`, ou relancer le workflow « Azure » (*Actions > Azure > Run workflow*).

## Si toutes les régions sont refusées (« policy », « RequestDisallowedByAzure »)

Le site passe alors par un compte de stockage, disponible dans toutes les régions et payé
sur le crédit. Dans Cloud Shell :

```bash
G=rg-plateforme-be
S=plateformebe$RANDOM$RANDOM
az provider register -n Microsoft.Storage --wait
REGIONS=$(az policy assignment list -o tsv \
  --query "[].[parameters.allowedLocations.value, parameters.listOfAllowedLocations.value][][]")
for R in ${REGIONS:-francecentral westeurope swedencentral italynorth spaincentral germanywestcentral}; do
  echo "Essai : $R"
  [ "$(az group exists -n $G)" = true ] || az group create -n $G -l $R -o none || continue
  az storage account create -n $S -g $G -l $R --sku Standard_LRS --kind StorageV2 \
    --min-tls-version TLS1_2 --allow-blob-public-access false -o none && break
done
az storage blob service-properties update --account-name $S --static-website \
  --index-document index.html --404-document 404.html -o none
az storage account show -n $S -g $G --query primaryEndpoints.web -o tsv
az storage account show-connection-string -n $S -g $G --query connectionString -o tsv
```

L'avant-dernière ligne affichée est l'adresse du site. La dernière est la chaîne de connexion :
la coller dans le secret GitHub `AZURE_STORAGE_CONNECTION_STRING`, et nulle part ailleurs (elle
donne accès au compte de stockage). Relancer ensuite le workflow « Azure ».

## Sources

- [Offre Azure for Students](https://azure.microsoft.com/en-us/pricing/offers/ms-azr-0170p)
  et sa [FAQ](https://azure.microsoft.com/en-us/free/free-account-students-faq/)
- [Quotas de Static Web Apps](https://learn.microsoft.com/azure/static-web-apps/quotas)
- [Refus de région sur un compte étudiant](https://learn.microsoft.com/en-us/answers/questions/5657990/deployment-of-static-web-app-fails-with-policy-vio)
