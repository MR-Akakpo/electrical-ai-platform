# Assistant IA

L'assistant est replié sous la barre d'outils de « Projet complet ». Il fait deux choses :

- **Préparer la saisie** à partir d'une description ou d'un document (PDF avec texte, Word, Excel, texte) ;
- **Répondre à une question** sur le projet ouvert, à partir des résultats du moteur.

Il ne calcule rien. L'ingénieur valide chaque ligne, puis le moteur calcule comme pour une saisie à la main.

## Pourquoi on peut s'y fier

L'IA doit recopier chaque valeur telle qu'elle est écrite, avec le passage d'où elle vient. Le
programme (`web/components/assistant/check.ts`) contrôle ensuite, sans IA :

| Cas | Ce que voit l'ingénieur |
| --- | --- |
| Passage et valeur retrouvés mot pour mot dans le document | Ligne cochée, passage consultable |
| Valeur ou passage introuvable, ou deux valeurs contradictoires | Fond orangé, ligne décochée |
| Valeur absente ou ambiguë (« 2,500 », « 230/400 V », kVA sans cos φ) | Case vide, ligne bloquée |
| Puissance du document qu'aucune ligne ne reprend | Listée à part, pour repérer un oubli |

Les conversions (W, kVA, 24 × 36 W) sont faites par le programme. Dans une réponse à une question,
tout chiffre avec unité absent du projet et de la question est souligné et signalé.

**Limites.** Le contrôle prouve qu'une valeur est dans le document, pas qu'elle est affectée au bon
récepteur : la relecture reste nécessaire. Un PDF scanné (images) est refusé. Un document de plus de
200 000 caractères est refusé, jamais tronqué.

## Accès à l'IA

Le site est public : il ne contient aucune clé. Quatre modes :

1. **Sans IA.** Un lecteur de phrases simples, dans le navigateur. Rien n'est envoyé.
2. **Clé Google gratuite (proposée d'abord).** Chaque utilisateur saisit sa clé Gemini, créée sans carte
   bancaire sur <https://aistudio.google.com/apikey>. Elle reste dans son navigateur (jusqu'à la fermeture de
   l'onglet, sauf choix contraire) et n'est envoyée qu'à Google.
3. **Clé Claude payante.** Même principe, avec une clé Anthropic.
4. **Relais.** Un petit serveur (`relay/`) garde la clé et accepte les porteurs d'un code d'accès.

Anthropic conserve le texte envoyé jusqu'à 30 jours avec le modèle par défaut.

### L'offre gratuite de Google

- **Confidentialité.** Google peut utiliser les textes envoyés pour améliorer ses produits, et des personnes
  peuvent les lire ; ses [conditions](https://ai.google.dev/gemini-api/terms) demandent de ne rien y envoyer de
  confidentiel. L'assistant l'affiche avant chaque envoi.
- **Limites.** Google ne publie pas de tableau : chaque compte voit les siennes sur
  <https://aistudio.google.com/rate-limit>. Des utilisateurs relevaient fin 2026 environ 20 demandes par jour
  pour chacun des meilleurs modèles et 500 pour Flash-Lite. Quand un modèle atteint sa limite ou ne répond
  pas, l'assistant passe au suivant (`web/components/assistant/google.ts`) et nomme celui qui a répondu.
- **Pays.** Le Sénégal est dans la [liste](https://ai.google.dev/gemini-api/docs/available-regions). Pour des
  utilisateurs de l'Espace économique européen, de Suisse ou du Royaume-Uni, Google impose l'offre payante.

Comparaison du 22 décembre 2026 :

| Offre gratuite | Pourquoi elle n'est pas retenue |
| --- | --- |
| Mistral | Le mode gratuit [n'inclut plus l'API](https://docs.mistral.ai/deployment/ai-studio/tier) |
| Groq | [8 000 jetons par minute](https://console.groq.com/docs/rate-limits) : trop peu pour un cahier des charges |
| Cloudflare Workers AI | Pas d'entraînement sur les textes, mais [10 000 unités par jour](https://developers.cloudflare.com/workers-ai/platform/pricing/), soit environ 300 000 jetons lus au mieux, et un serveur à installer |
| GitHub Models | Service arrêté le 30 juillet 2026 |
| Crédit Azure étudiant | Microsoft ne confirme pas l'accès aux modèles GPT avec ce compte |

## Mettre le relais en service (Azure Functions)

> Le relais est testé (`cd relay && npm test`), mais il n'a pas encore été déployé sur Azure. Un compte
> étudiant peut refuser ce service selon les régions autorisées.

Le relais n'accepte que les deux tâches de l'assistant, depuis l'adresse du site, avec un code valable.
Il s'arrête au-delà d'un budget quotidien. Ce compteur est en mémoire et repart de zéro si Azure
redémarre le relais : **la vraie limite est celle du compte Anthropic** (crédit prépayé, sans
recharge automatique). Azure coupe toute réponse après 230 secondes : un très long document passe
mieux avec une clé personnelle.

1. Construire l'archive :

   ```bash
   (cd web && npm ci) && cd relay && npm ci && npm run build
   zip -r relais.zip host.json package.json dist
   ```

2. Dans Cloud Shell, après y avoir envoyé `relais.zip`. La clé et le code sont demandés sans être affichés :

   ```bash
   G=rg-plateforme-be; R=germanywestcentral; N=relais-be-$RANDOM; S=relaisbe$RANDOM
   SITE=https://plateformebe2552418168.z1.web.core.windows.net
   az storage account create -n $S -g $G -l $R --sku Standard_LRS --allow-blob-public-access false -o none
   az functionapp create -n $N -g $G --storage-account $S --flexconsumption-location $R --runtime node --runtime-version 22 -o none
   read -rsp "Clé API Anthropic : " CLE; echo; read -rsp "Code d'accès à donner au bureau : " CODE; echo
   az functionapp config appsettings set -n $N -g $G -o none --settings \
     ANTHROPIC_API_KEY="$CLE" ALLOWED_ORIGINS=$SITE DAILY_BUDGET_USD=2 \
     ACCESS_CODE_HASHES=$(printf %s "$CODE" | sha256sum | cut -d' ' -f1)
   az functionapp deployment source config-zip -n $N -g $G --src relais.zip
   echo "ADRESSE DU RELAIS : https://$N.azurewebsites.net/assistant"
   ```

   Choisir un code long (au moins 16 caractères au hasard). Pour plusieurs bureaux, séparer les
   empreintes par des virgules : retirer une empreinte coupe l'accès d'un seul bureau.

3. Dans l'assistant, ouvrir « Connexion à l'IA », choisir « Le relais de mon bureau », saisir l'adresse et le code.

## Développement

`web/components/assistant/protocol.ts` contient les consignes données à l'IA, la forme imposée à sa
réponse, les modèles et leurs prix. Il est partagé par le site et le relais. Les tests
(`cd web && npm test`) simulent les réponses de l'IA, y compris fausses. Avant de changer de modèle ou de
consignes, relire de vrais cahiers des charges avec une clé : les tests ne mesurent pas la qualité de lecture.
