# Réseau maison Local

**Français** · [English](README.en.md)

[![Tests et téléchargements](https://github.com/wirdman03/reseau-maison/actions/workflows/desktop.yml/badge.svg)](https://github.com/wirdman03/reseau-maison/actions/workflows/desktop.yml)

[Télécharger la dernière bêta](https://github.com/wirdman03/reseau-maison/releases) · [Toutes les versions](https://github.com/wirdman03/reseau-maison/releases) · [Rapport de la recette locale](verification/UNIVERSAL-1.1.md)

Une application de bureau libre pour comprendre son réseau : appareils, services, connexions et domotique, avec des plans personnels et une disposition automatique fondée sur les liens connus.

**Bêta 1.1.0-beta.1 · macOS 13 ou plus récent, Intel et Apple Silicon · Windows 10/11 x64.** Les contrôles natifs Windows et macOS sont exécutés par GitHub Actions avant la publication des téléchargements. La recette locale et ses limites sont conservées dans `verification/`. Les appareils et firmwares réels restent à vérifier selon leur connecteur.

Qualification actuelle : macOS 15 Intel et Apple Silicon, et machine Windows GitHub. **macOS 26 reste à qualifier** après un blocage du moteur sur le runner GitHub 26.7.2 ; voir le [rapport détaillé](verification/UNIVERSAL-1.1.md). Le minimum macOS 13 déclaré par le moteur ne signifie pas que toutes les versions ont été testées.

## Installer et commencer

- **Mac** : ouvrir le DMG, glisser **Reseau maison Local** dans Applications, puis l’ouvrir normalement.
- **Windows** : utiliser l’installateur `.exe` de la version publiée, ou extraire entièrement le ZIP puis ouvrir `Reseau maison Local.exe`. Garder tous les dossiers voisins avec l’exécutable du ZIP.
- Python et Node sont inclus ou réservés à la compilation : aucune commande Terminal n’est nécessaire pour utiliser les paquets.

Les paquets de cette bêta n’ont pas de certificat de distribution Apple/Microsoft. Le Mac utilise une signature locale ; il n’est pas notarié. Le système peut donc demander une validation ou bloquer un téléchargement provenant d’Internet. Les paquets destinés à une diffusion publique sans cette friction devront être signés avec les certificats de l’éditeur. L’application ne modifie pas les protections du système.

L’accueil propose les vues à activer, une identification locale facultative, puis les connexions à la box et aux services. Chaque connexion décrit ses lectures, demande l’accord, effectue un test et propose ensuite son activation. On peut tout ignorer et commencer avec un tableau vide.

![Accueil sans données personnelles](docs/accueil.png)

## En images

Captures de la bêta 1.1 sur des données entièrement fictives : aucun appareil, compte ou relevé du réseau personnel de référence. Les noms et mesures servent uniquement à illustrer les vues. Cliquez sur une image pour l’ouvrir en grand.

**Vue d’ensemble** — appareils présents, services et mesures disponibles.

![Vue d’ensemble · données fictives](docs/screenshots/vue-ensemble-1.1.png)

**Arborescence automatique, thème sombre gris** — réseau local, hébergement extérieur, accès et services sous leurs hôtes. Le plan personnel reste indépendant.

![Arborescence automatique en thème gris · données fictives](docs/screenshots/carte-automatique-1.1.png)

**Carte domotique** — pièces, groupes dépliables, états et puissance lorsqu’une source la fournit.

![Carte domotique dépliée · données fictives](docs/screenshots/domotique-1.1.png)

**État des services** — hôte, résultat du contrôle et activité observée, avec la distinction entre une réponse TCP et une réponse applicative.

![État des services · données fictives](docs/screenshots/services-1.1.png)

## Utilisable avec tout fournisseur

Le plan accepte toute marque de box, tout hébergeur, VPN, tunnel ou relais. **Ajouter un élément** permet de déclarer et modifier les lieux, box, réseaux, serveurs, applications et appareils. Les lumières, prises et capteurs déclarés apparaissent aussi en domotique avec des noms de systèmes libres. Aucun connecteur particulier ne conditionne l’utilisation du plan.

Pour les données, les méthodes génériques complètent les lecteurs spécialisés : HTTP(S), TCP, DNS, cache de voisins Mac/Windows sans scan, import CSV/JSON avec choix des champs, et API JSON actualisée avec Bearer, HTTP Basic ou un en-tête de clé personnalisé. Les identifiants sont stables, les rattachements restent explicites et les champs non choisis ne sont pas conservés.

**Universel pour organiser et adapter ne signifie pas une lecture automatique de toutes les API propriétaires.** Les données non exposées par un équipement restent inconnues. Le cache local est partiel ; un export ne devient pas une mesure en direct. Une API JSON peut être configurée dans l’interface ; un protocole différent peut être ajouté au code libre.

[Adapter avec votre IA : guide et prompt](docs/ADAPTER-AVEC-UNE-IA.md) · [Skill prêt à utiliser](skills/adapter-reseau/SKILL.md). L’interface propose un export volontaire du contexte déclaré, sans clés du coffre et sans envoi à un modèle.

## Les connexions disponibles

| Source | Lectures proposées | Limite |
| --- | --- | --- |
| Zyxel NR | Session personnelle, associations Wi-Fi 2,4/5 GHz et clients du modem | Protocole qualifié sur équipement fictif. Autres modèles/firmwares à vérifier. Aucun réglage écrit. |
| Autre box | Vérification de l’adresse indiquée | Ne découvre pas ses clients sans connecteur adapté. |
| HTTP / HTTPS | Disponibilité, latence et accès protégé, sur un chemin choisi | Ne fournit pas le trafic ni les utilisateurs. |
| TCP / DNS | Contrôle d’une IP et d’un port précis | Pas de balayage ni de mesure de toute la connexion. |
| Voisins locaux | Cache ARP macOS / Get-NetNeighbor Windows, interface au choix | Partiel ; ne prouve ni présence actuelle ni liste complète de la box. |
| Export CSV / JSON | Champs et rattachements choisis, toute provenance | Import ponctuel ; pas de présence actuelle déduite. |
| API JSON | GET actualisé, champs choisis ou contrat v2 | Seulement les données effectivement exposées et autorisées. |
| Déclaration manuelle | Tous les rôles du plan et les objets domotiques | Configuration déclarée, pas de télémétrie. |
| Home Assistant | Entités choisies et leurs états | Jeton personnel requis, aucune commande sur les appareils. |
| Plex | Sessions, lecteurs et débit annoncé par Plex | Clé personnelle requise ; aucun titre de média collecté par défaut. |
| Tailscale local | Pairs et trajets communiqués par le CLI | Application Tailscale déjà installée et connectée. Aucune route ou ACL changée. |
| Docker local | Noms, ports et état des conteneurs | Docker doit déjà fonctionner ; aucun conteneur créé ou relancé. |
| Services macOS | Inventaire launchd | Facultatif, réservé au Mac. |
| Fichier réseau v2 | Métadonnées validées d’un autre outil | Import ponctuel, pas une découverte continue. |

L’utilisateur choisit le **véritable serveur hôte** et son emplacement. Un service distant reste à l’extérieur de la maison. Les liens inconnus, débits manquants et propriétaires non identifiés restent explicitement inconnus. Un consentement ne crée pas un connecteur universel pour toutes les box.

Les trois plans, les vues appareils/services, les thèmes clair/sombre/gris, le plein écran et les dispositions personnelles/automatiques sont conservés depuis le kit. Les nouveaux services d’un inventaire autorisé se placent sous leur hôte connu. La disposition automatique n’écrase pas les positions personnelles.

## Données et accès

Tout reste dans le dossier de l’application du compte courant :

- macOS : `~/Library/Application Support/ReseauMaisonLocal/` ;
- Windows : `%APPDATA%\ReseauMaisonLocal\`.

Configuration et dispositions sont enregistrées automatiquement. Les fichiers contiennent les noms, adresses et observations que l’utilisateur a autorisés. Ils ne sont jamais inclus dans les paquets ou le code source. Une copie de ce dossier conserve les réglages et les dispositions ; les accès chiffrés sont liés au système/compte et peuvent nécessiter une reconnexion sur une autre machine.

Les clés sont gardées en mémoire par défaut. Avec « Mémoriser », elles sont chiffrées grâce au trousseau macOS ou à la protection du compte Windows (DPAPI). Aucun repli en texte clair. Le mot de passe de la box n’est pas conservé ; seule sa session peut l’être. Une session de box peut expirer : le bouton **Reconnecter** reprend son accès en gardant les cartes et leurs positions.

Le moteur inclus écoute exclusivement sur `127.0.0.1`, avec une session privée attribuée par l’application. Aucun compte chez un opérateur de l’application, aucun port public, aucun changement DNS/box et aucune télémétrie. La surveillance fonctionne pendant que l’application est ouverte. Les requêtes de lecture ne doivent viser que les équipements dont l’utilisateur autorise l’accès.

## Connecteur manquant

Le [contrat v2](docs/CONTRATS.md), le [guide d’adaptation](docs/CONNECTEUR-MANQUANT.md) et le [fichier fictif](docs/connecteur-fictif.json) décrivent comment fournir hôtes, services, liens et observations sans dépendre d’un fournisseur de VPN, tunnel ou hébergeur. Les fichiers JSON importés ne peuvent pas exécuter de commandes. Ajouter un nouveau protocole nécessite un lecteur et des tests ; l’interface signale les capacités manquantes.

## Recompiler

Node.js 24 et Python 3.13+ sont nécessaires uniquement au développement. Les runtimes distribués sont les paquets officiels Python 3.15.2, vérifiés par SHA-256 ; le paquet macOS est aussi contrôlé par sa signature PSF, puis extrait sans installation système. Electron 45.6.1 et electron-builder 26.18.0 sont épinglés.

Sur macOS, sur un volume APFS :

```sh
bash script/build_and_run.sh --verify
```

Ce script construit, vérifie la signature locale et ouvre le vrai bundle. Il ne ferme que ce bundle de développement. Le bouton Run de ce projet l’utilise. `--build` construit seulement ; `--debug`, `--logs` et `--telemetry` servent au diagnostic.

Sur Windows, depuis PowerShell :

```powershell
./script/build_windows.ps1
```

Le script crée un espace de compilation séparé dans le cache utilisateur. Les installateurs sortent dans son dossier `release`. Pour le Mac universel, préparer les sources et le runtime, puis utiliser `npm run dist:mac` depuis cet espace ; le script applique la signature locale avant de fabriquer et vérifier le DMG final.

Les scénarios `tests/test_guided.py` et `tests/test_crypto.py` n’utilisent que des équipements et clés fictifs. `tests/desktop_smoke.py` vérifie l’application native, le moteur inclus, le coffre système et la réouverture. Le workflow fournit ces mêmes contrôles sur Windows et macOS. Consulter son résultat pour le commit concerné ; une version téléchargeable est publiée uniquement après la réussite des deux jobs.

Voir [les résultats et limites de validation](verification/UNIVERSAL-1.1.md).

## Licence

Code sous licence MIT. Les licences de React, Lucide, Vite, Electron/Chromium et Python sont conservées dans `licenses/`. Les captures ne contiennent que des données fictives. Aucun compte, adresse de serveur, appareil ou journal de l’installation personnelle ayant servi de référence n’est fourni.

## Publier une version

Le workflow `Desktop installation checks and release` construit les deux plateformes et vérifie les accès chiffrés après réouverture. La publication est réservée à un lancement manuel avec `publish=true`, ou à un commit sur `main` dont le message contient `[publish release]`. Le job de publication dispose uniquement du droit d’écrire dans ce dépôt et utilise le jeton éphémère fourni par GitHub. Aucun identifiant de réseau, certificat éditeur ou serveur privé n’est nécessaire. Une version déjà publiée n’est pas remplacée : augmenter `package.json.version` avant une nouvelle diffusion.
