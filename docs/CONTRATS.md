# Contrat commun v2 — fournisseurs indépendants

Le moteur d’affichage utilise uniquement ce contrat. Les connecteurs natifs Tailscale/Plex/Home Assistant sont des lecteurs particuliers aux frontières ; ni leur nom ni leur ID ne pilote le placement, les couleurs ou les chemins.

## Profil privé et public

La configuration d’exécution est `version:2`. Authentification, sources, URL de sondes et références de secrets restent privées. Le profil public est servi seulement au propriétaire authentifié.

`profile` contient :

- `timezone`, `houseName`, `pages` optionnel (overview,map,automation,infrastructure,devices,connections,users,services,layout), `localSiteIds` optionnel ; IDs des sites locaux, par défaut `['home']`.
- `people:[{id,name,aliases,color}]` : même personne = même couleur ; noms ambigus à confirmer.
- `entities:[...]` : équipements/configuration décrits ci-dessous. IDs libres ASCII stables (`a-z A-Z 0-9 _ : -`), sans ID réservé à une marque ou un rôle particulier.
- `services:[{id,name,hostId,url?,sessions?,healthUrl?,healthApproved?}]` : services indépendants, sondes GET explicitement autorisées. Chaque service devient une entité `service` ; son nom est libre, son hébergeur est donné par `hostId`. Aucun ID « plex », « primary » ou autre n’est nécessaire.
- `inventory.hardware` : confirmations optionnelles nom/type/propriétaire par identité matérielle. Une IP ne crée pas une identité.
- `automationInventory` et `systems:[{id,name,color,order}]` : inventaire par pièces et systèmes extensibles, sans imposer une marque. Les systèmes initiaux restent disponibles si le champ est vide. La dernière place d’IKEA est une règle de présentation initiale, pas une règle de réseau.
- `nodeLinks:{<entityId>:[{url,label}]}` : raccourcis HTTP(S)/VNC sans secret ; aucun URL personnel livré.

Types d’entités : `device`, `host`, `service`, `access`, `network`, `site`, `router`, `reference`. Champs communs : `id,type,name,kind,ips,hardwareId?,personId?,owner?,siteId?,networkId?,parentId?,hostId?,connectionType?,bands?,systems?,room?,checkedAt?,presence`.

`presence` vaut `online`, `offline`, `unknown` ou `configured`. Une référence domotique n’est pas une présence IP. `kind` choisit une icône (phone,computer,server,router,wifi,cloud,device…) ; une icône inconnue utilise le repli neutre.

Une entité `access` a `accessKind:vpn|tunnel|relay|proxy|gateway|direct|other`, `provider` libre et éventuellement `endpoint:{ip,port}`. Un `host` peut avoir `provider` et `providerRole:'hosting'` : ce nom d’hébergeur ne crée aucun trajet. Un `parentId` décrit l’organisation configurée, pas une mesure de flux.

## Document produit par un connecteur

```json
{
  "version": 2,
  "checkedAt": "2001-01-01T00:00:00+00:00",
  "completeSnapshot": false,
  "entities": [],
  "links": [],
  "observations": [],
  "accounts": [],
  "capabilities": {"routes":{"state":"unknown","reason":"Non fourni par cette source"}}
}
```

Chaque source active porte un `id` stable. Les entités découvertes sont dans son namespace (`source-id:device-id`) ; une entité de configuration ne peut être mise à jour que si elle est énumérée dans `entityIds`. Les services observés sont énumérés dans `serviceIds`. Les champs inconnus sont éliminés ; aucun secret, payload brut, commande ou géométrie ne traverse cette frontière.

Le producteur conserve les vraies dates de collecte et écrit atomiquement un fichier privé (0600 POSIX) ; ne pas réhorodater un cache ancien comme frais. Source maximale 4 Mio, 1000 entités/observations et 2000 liens. Une source fraîche complète peut confirmer une disparition. Un relevé partiel garde les éléments manquants inconnus ; une erreur conserve les dernières informations grisées.

### Liens et preuves

`links:[{id,from,to,kind,transport,evidence,checkedAt,traffic?}]` ; endpoints existants, pas de boucle sur soi-même. `kind` indique connexion, appartenance ou hébergement. `evidence` vaut `observed`, `configured` ou `unknown`. Un lien déclaré n’atteste aucun usage.

`observations:[{id,deviceId?,serviceId?,kind,state,usageEvidence,path,evidence,checkedAt,expiresAt?,traffic?,accountName?,deviceName?,mediaTitle?,quality?}]`.

- `kind` : connection,transfer,foreground,playback. Une lecture en pause reste une session de service jusqu’au départ confirmé.
- `usageEvidence:'observed'` est nécessaire pour attribuer un service. Une session d’authentification valide ou un compteur VPN ne suffit pas.
- `path` liste les IDs dans l’ordre appareil → accès éventuels → réseaux/hôtes → service. S’il est fourni, premier ID = appareil, dernier ID = service, sans doublon. Aucun élément intermédiaire n’est ajouté d’après un nom de fournisseur.
- `evidence` décrit la preuve du chemin, indépendamment de l’usage. Exemple : lecture observée, trajet de tunnel seulement configuré. Un trajet inconnu est une liste vide.
- Une présence d’application sans `deviceId` peut éclairer le service, sans créer de chemin vers un appareil supposé.
- Les titres de médias sont supprimés sauf `includeMediaTitles:true` sur la source, avec choix explicite.

### Mesures

`traffic:{status,downBps?,upBps?,windowSeconds?,scope?}`. États : measured,estimated,partial,warming,reset,unavailable. Bits/s, pas octets/s ; affichage Mbps. Une direction non fournie reste inconnue. `estimated` est affiché avec ≈ ; ne pas transformer une estimation en mesure exacte. `scope` distingue session, connexion, interface, etc. Les mêmes octets peuvent être présents sur plusieurs cartes : aucune addition implicite.

Un hôte peut fournir `hostNetwork:{total,internet,local}` avec ces mêmes métriques. Le compteur d’interface seul ne sait pas séparer Internet/local. L’hébergement n’impose pas que tous les accès traversent ce compteur.

### Comptes et capacités

`accounts:[{id,serviceId,name,username,expirations:[ISO8601]}]` : accès encore valides, sans jeton ni hash, séparés de l’usage actuel.

`capabilities` accepte identity,presence,routes,traffic,usage,accounts,power,switches,ipv4,ipv6,guestNetworks. Chaque valeur : `{state:'available'|'partial'|'unavailable'|'unknown',reason}`. Une donnée non fournie devient inconnue ; un connecteur absent est signalé par `unsupported / missing_connector` et un guide d’adaptation.

## Activation des connecteurs

`collectors:[{id,name,provider,type,enabled,approved,path?,entityIds:[],serviceIds:[],ttlSeconds?:45}]`.

- `network-json` consomme le contrat v2 d’un lecteur spécifique, sans exécuter du code ou des commandes fournis par HTTP. C’est le raccordement commun pour tout VPN, tunnel, relais, modem, service ou hébergeur qui offre une source exploitable.
- `tailscale` conserve son parseur natif ; `accessId` désigne l’entité VPN déclarée, `siteId/localNetworks` permettent la portée locale. Les pairs et leurs compteurs deviennent des entités/observations communes. Les chemins non communiqués restent inconnus.
- `plex` conserve son parseur natif ; `serviceId` et `serviceIds` sélectionnent le service destinataire, `pathToService` optionnel décrit le chemin configuré (IDs déclarés), jamais attesté automatiquement. Token dans un fichier protégé ; titres désactivés par défaut.
- `host-interface` conserve le compteur local natif ; `hostId` explicite et présent dans `entityIds`. Toutes les marques et OS utilisent le même champ `hostNetwork` après normalisation.
- `home-assistant` reste un lecteur natif de métadonnées/mesures sélectionnées ; ses références domotiques et sa télémétrie sont séparées de la présence IP. Les clés peuvent être plus larges que les opérations utilisées ; l’expliquer avant création.
- Un autre type n’est pas exécuté automatiquement. Il est déclaré manquant, puis l’IA prépare le lecteur selon [connecteur-manquant.md](connecteur-manquant.md). Aucun moteur générique ne peut extraire des données qu’un produit n’expose pas.

Le format de télémétrie domotique `electricity/homeDevices` reste disponible pour les intégrations d’états/puissance ; IDs physiques stables, W distinct de kWh, compteurs partagés dédoublonnés. Le routage et les paramètres de relais sont hors du périmètre du tableau de lecture.

## Sources dépendantes

`dependsOn:[<connectorId>]` est optionnel pour référencer les entités courantes d’autres lecteurs. Les sources sont collectées par niveaux (quatre lectures en parallèle au maximum), puis leurs documents validés. Le consommateur ne peut pas modifier le namespace de l’amont. L’amont doit être actif, autorisé et frais ; sinon le consommateur est signalé `dependency_unavailable`. Un cycle est signalé et aucune de ses lectures n’est lancée. Cet ordre technique de collecte n’est jamais dessiné comme une relation entre applications.

### Regroupement visuel de Maison et box

Le plan principal regroupe un site et son unique routeur explicitement rattaché, et masque la carte séparée de son unique LAN. Les IDs et chemins canoniques restent intacts, y compris dans les détails et sur Infrastructure. Un seul groupe visuel partage leurs couleurs, liens et mesures sans les sommer. Plusieurs routeurs ou plusieurs LAN conservent des cartes distinctes. `profile.mapDisplay.combineSiteRouter:false` ou `hideSingleLan:false` permet une autre représentation si le destinataire la demande ; ne pas changer le modèle par défaut sans raison.

## Extension optionnelle 2.2 : inventaire et disponibilité

Les entités `service` découvertes gardent un ID dans le namespace du connecteur et
un `hostId` qui référence un hôte connu. Deux sources ne peuvent pas se remplacer
silencieusement. Le champ optionnel `health` contient `reachable` (booléen ou
null), `method`, `detail` et `discovered`. Un port joignable n’autorise aucune
observation de session ou d’usage ; `serviceIds` reste un scope distinct.

Le lecteur `service-inventory` produit directement ce contrat. Un observateur
sur un autre système peut publier la même structure via `network-json` ; voir
[plans-decouverte.md](plans-decouverte.md). Les capacités de compteurs, comptes
et usage sont indisponibles tant qu’un lecteur propre ne les fournit pas.
