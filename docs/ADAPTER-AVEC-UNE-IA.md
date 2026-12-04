# Adapter Réseau maison avec votre IA

**Français** · [English](ADAPT-WITH-AI.en.md)

Le code de l’application est libre, sous licence MIT. Vous pouvez le modifier, ajouter des connecteurs et compiler votre variante. Le DMG et l’installateur ne verrouillent pas le projet contre son utilisateur. Le moteur local exige une session authentifiée pour protéger vos données ; cela ne constitue pas une restriction sur la modification du code.

## Commencer sans développement

Dans **Connexions et réglages → Votre matériel et vos services**, ajoutez des lieux, box, réseaux, appareils, serveurs, applications, VPN, tunnels et relais. Les fournisseurs sont des libellés libres. Choisissez les rattachements réels ; vous pouvez les modifier ensuite. Une information déclarée ne devient pas une mesure en direct.

Les lectures universelles proposées dans **Ajouter une lecture** sont :

| Méthode | Usage | Ce qu’elle ne prouve pas |
| --- | --- | --- |
| HTTP(S) | Vérifier une application à une adresse précise, y compris un chemin | Trafic, comptes et utilisateurs actifs |
| TCP | Vérifier un port précis sur une IP choisie | Fonctionnement complet de l’application |
| DNS | Vérifier une réponse DNS UDP valide et la disponibilité TCP | Filtrage de toutes les pubs ou qualité de toute la connexion |
| Cache local des voisins | Repérer les adresses déjà connues de cet ordinateur, sur Mac/Windows | Inventaire complet de la box, présence actuelle, propriétaire ou connexion Wi-Fi |
| CSV / liste JSON | Importer un export de n’importe quel fournisseur avec les champs choisis | Actualisation en direct ; les états d’un import ponctuel restent inconnus |
| API JSON | Actualiser par GET une liste avec un mapping ou un document v2 | Accès aux API privées ou protocoles propriétaires qui ne sont pas disponibles |

Le connecteur JSON accepte sans authentification, Bearer, HTTP Basic ou un en-tête d’authentification personnalisé. Les clés sont en mémoire par défaut ou mémorisées dans le coffre système à votre demande. Pas de clés dans l’URL, pas de redirection, pas de script ou d’expression exécuté par le mapping. Un service distant doit utiliser HTTPS ; pour HTTP local, indiquez une IP privée ou localhost.

Pour une liste JSON, indiquez son emplacement, puis les chemins des champs. Les chemins suivent JSON Pointer : `/data/devices` désigne une liste ; `/name` lit un champ dans chaque ligne ; `~1` représente `/` dans un nom de champ et `~0` représente `~`. Pour un CSV, `/Nom` lit la colonne `Nom`. Un identifiant stable est obligatoire ; les autres champs sont facultatifs. Une clé ou un champ non sélectionné n’est pas conservé.

Les identifiants sont stables tant que la source et l’identifiant fourni ne changent pas. Le lecteur ne fusionne pas des appareils uniquement parce qu’ils ont le même nom ou la même IP. Un changement de nom ne transforme pas automatiquement une personne en propriétaire d’un appareil.

## Donner le contexte à une IA

Dans **Adapter avec mon IA**, téléchargez le contexte si vous souhaitez lui communiquer les noms, adresses et rattachements déclarés du plan. L’application demande cet accord et télécharge seulement un fichier local. Elle ne l’envoie à aucun modèle. Ce contexte n’inclut pas les clés du coffre, cookies, mots de passe, journaux de navigation ou chemins des fichiers d’accès. Il n’est pas une sauvegarde restaurable des connexions. Relisez-le avant de le transmettre à un service extérieur.

Fournissez à l’IA le dépôt ou son archive source, le prompt ci-dessous et, si vous le choisissez, ce contexte. Un assistant qui ne sait pas lire/écrire les fichiers pourra vous guider ; un agent disposant de ces outils peut effectuer l’adaptation autorisée. Vous pouvez aussi lui fournir le [skill d’adaptation](../skills/adapter-reseau/SKILL.md), ou installer son dossier dans les skills de votre outil. Les autres IA peuvent utiliser son contenu comme instructions.

## Prompt à copier

> Adapte Réseau maison Local à mon réseau, dans le périmètre que je t’autorise. Le dépôt est https://github.com/wirdman03/reseau-maison. Lis le README, docs/ADAPTER-AVEC-UNE-IA.md et skills/adapter-reseau/SKILL.md. Identifie d’abord les équipements, hôtes et mesures utiles avec les informations que je fournis. Utilise les objets et méthodes universels existants avant d’écrire un lecteur. N’impose aucune marque de box, aucun VPN, tunnel, relais ou hébergeur. Réutilise mes identifiants d’éléments et ma disposition. Si une source manque, vérifie son interface de lecture dans la documentation officielle, explique l’accès nécessaire et ajoute le connecteur approprié ou propose un import. Laisse les données absentes inconnues. Garde les secrets dans les formulaires/coffres locaux et ne les affiche pas. Une autorisation déjà donnée couvre les opérations nécessaires à ce périmètre ; demande un accord pour un nouvel accès ou un changement qui le dépasse. Ne change pas mon DNS, mes routes, mes comptes ou mes autres services sans demande correspondante. Teste l’adaptation avec des données fictives puis donne les résultats et les limites réelles.

## Ajouter un protocole manquant

Lire [le contrat v2](CONTRATS.md) et [le guide des connecteurs](CONNECTEUR-MANQUANT.md). Le contrat exprime des rôles, liens, provenances et mesures ; il ne choisit pas la technologie du fournisseur. Une API JSON existante peut souvent être configurée dans l’interface. Un protocole différent demande un lecteur explicite dans le code, des tests sur simulateur et une compilation de l’application. Il n’est pas exécuté automatiquement à partir d’un fichier importé.

Les configurations se trouvent dans le dossier utilisateur indiqué dans le README. Préférer l’interface pour les changements ordinaires. Si une modification de fichier est nécessaire, fermer l’application, conserver une copie du fichier et garder les identifiants et références `vault:` existants. Ne pas copier les accès chiffrés dans le dépôt. Modifier une API ne crée pas un droit sur les équipements ; les comptes et droits doivent appartenir à l’utilisateur ou lui être accordés.

Pour vérifier une adaptation : tests Python et Node, source fictive qui change de données, interruption/reprise, absence de clés dans les fichiers publics, et réouverture avec la configuration conservée. Une recette fictive ne certifie pas tous les firmwares du marché.
