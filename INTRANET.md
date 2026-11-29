# Passerelle Intranet ClassInk -> PrimeInk

## Rôle unique

Ce service Python est un relais local. Il reçoit les moyennes, présences, conduites autorisées et signatures préparées par l'application enseignante ClassInk, les met brièvement en mémoire vive, puis les remet à PrimeInk quand celui-ci les demande.

Il n'héberge aucun compte, ne fait aucun calcul scolaire, ne gère aucune classe et ne remplace pas PrimeInk.

## Coexistence avec la synchronisation Internet

La passerelle Intranet est un canal supplémentaire : elle ne remplace pas la synchronisation Internet historique de ClassInk App.

- **Internet** : le bouton d'envoi Internet conserve l'API cloud `POST /api/sync/classnet-app`, avec le jeton de session Cloud et la sauvegarde complète validée côté serveur.
- **Intranet** : le bouton Intranet transmet le paquet métier limité à `POST /api/intranet/sync`, avec le jeton dédié au relais ; PrimeInk le récupère ensuite sur le réseau local.
- **Les deux** : le bouton de synchronisation combinée lance les deux canaux indépendamment et affiche séparément leur résultat. L'échec d'un canal ne bloque pas l'autre.

Un accusé de réception du relais Intranet signifie uniquement que le paquet est temporairement en mémoire vive. Il ne remplace pas la confirmation de sauvegarde Cloud et ne doit pas, à lui seul, être présenté comme une sauvegarde complète de ClassInk.

## Stockage

- Aucune base de données.
- Aucun fichier de notes ou de présences.
- Aucune écriture sur disque par le code du relais.
- Aucun journal contenant le corps des requêtes.
- Un seul paquet en attente par couple établissement/enseignant : un nouvel envoi remplace l'ancien.
- Le paquet reste uniquement en RAM jusqu'à l'accusé de réception de PrimeInk, ou pendant 24 heures au maximum.
- Un redémarrage du relais efface tous les paquets non encore récupérés. Les données originales restent dans le stockage local de ClassInk ; l'enseignant peut relancer l'envoi.

La mémoire vive est nécessaire pour faire le pont entre l'envoi de l'enseignant et le prochain passage de PrimeInk. Elle n'est pas un stockage permanent.

## Échanges

1. ClassInk envoie POST /api/intranet/sync avec le jeton signé de l'enseignant.
2. Le relais vérifie la signature, l'expiration, l'émetteur, l'audience, le rôle, l'adresse électronique et l'établissement du jeton. Le jeton est signé avec une clé dédiée au relais, différente de la clé principale des sessions cloud. Il met le paquet métier en attente dans la RAM.
3. PrimeInk interroge GET /api/primenet/sync toutes les 10 secondes avec le jeton de l'école.
4. PrimeInk applique les notes et présences à son état local, puis sauvegarde localement.
5. Seulement après une sauvegarde locale réussie, PrimeInk envoie POST /api/primenet/ack avec les identifiants reçus. Le relais supprime alors ces paquets de sa mémoire.

Le relais confirme seulement la réception temporaire. L'accusé final est envoyé par PrimeInk après sa sauvegarde locale.

## Installation sur l'ordinateur de l'école

Python 3.11 ou plus récent est recommandé.

Installation des dépendances :
    py -m pip install -r requirements-intranet.txt

Créer une clé dédiée aléatoire (ne jamais réutiliser AUTH_SECRET) :
    py -c "import secrets; print(secrets.token_urlsafe(48))"

Configurer cette valeur sous le nom INTRANET_AUTH_SECRET dans les variables d'environnement du service ClassInk sur Render, puis redéployer ce service. L'exécutable Windows demande la même clé au démarrage, avec une saisie masquée ; elle n'est pas enregistrée dans un fichier sur l'ordinateur.

Les applications devront ensuite se reconnecter une fois pour recevoir les jetons intranet dédiés. Le relais refuse les anciens jetons cloud et ne connaît pas la clé qui signe les sessions cloud.

### Installation Windows sans Python ni PowerShell

1. Télécharger l'archive ZIP de ClassInk Intranet pour Windows x64.
2. Extraire tout son contenu dans un dossier sur l'ordinateur de l'école.
3. Double-cliquer sur `start_intranet.bat`.
4. Saisir la clé dédiée `INTRANET_AUTH_SECRET` configurée sur Render. La saisie est masquée.
5. Laisser la fenêtre ouverte pendant l'utilisation. Pour arrêter le relais, fermer la fenêtre ou utiliser Ctrl+C.

L'archive comprend `ClassInkIntranet.exe`, `start_intranet.bat` et `LISEZ-MOI.txt`. Aucun environnement Python ni PowerShell n'est nécessaire sur l'ordinateur qui héberge le relais.

Pour un lancement manuel en mode développement avec Python installé, exécuter :
    py intranet_server.py

Si la variable `INTRANET_AUTH_SECRET` n'est pas déjà définie, le programme demande la clé de manière masquée au démarrage.

Le relais écoute par défaut sur 0.0.0.0:5001. Réservez une adresse IP locale fixe à cet ordinateur, par exemple 192.168.1.200, ou configurez le nom DNS local serveur-class-net-prime.local.

Autorisez le port TCP 5001 uniquement sur le profil réseau privé du pare-feu Windows. Ne publiez pas ce port sur Internet.

## HTTPS et sécurité du réseau

Le relais accepte HTTPS lorsque les variables INTRANET_SSL_CERTFILE et INTRANET_SSL_KEYFILE pointent vers un certificat et sa clé privée. Si l'application enseignante est ouverte depuis une origine HTTPS, le navigateur peut bloquer un appel vers une passerelle HTTP : il faut alors configurer HTTPS sur le relais et installer une autorité de certification approuvée sur les appareils de l'école.

En l'absence de TLS, réserver le relais à un réseau local privé et contrôlé, protégé par le Wi-Fi de l'établissement et le pare-feu. Ne pas le rendre accessible depuis Internet.

Le jeton est vérifié hors ligne avec la clé HMAC partagée ; le relais ne consulte donc pas la base cloud et ne peut pas connaître immédiatement une révocation récente. La date d'expiration du jeton reste appliquée.

## Variables facultatives

- INTRANET_HOST : adresse d'écoute, défaut 0.0.0.0.
- INTRANET_PORT : port, défaut 5001.
- INTRANET_AUTH_SECRET : clé aléatoire dédiée, identique sur Render et sur le serveur local, mais différente de AUTH_SECRET.
- INTRANET_ALLOWED_ORIGINS : origines web autorisées, séparées par des virgules ; défaut *.
- INTRANET_BUFFER_TTL_SECONDS : durée maximale en RAM, défaut 86400 secondes.
- INTRANET_MAX_PAYLOAD_BYTES : taille maximale d'un paquet, défaut 8 MiB.
- INTRANET_MAX_TOTAL_BUFFER_BYTES : plafond global de RAM des paquets, défaut 128 MiB.

## Compilation

Le service peut être lancé directement avec Python pour les essais. La version Windows distribuée est compilée avec Nuitka en exécutable autonome (mode onefile). Le paquet ZIP inclut un lanceur .bat qui ne nécessite pas PowerShell.
