# Ajouter un connecteur sans changer le moteur du tableau

Lire ce document lorsque la technologie du destinataire n’a pas de lecteur livré, ou qu’une capacité manque dans un lecteur existant. Un fournisseur d’hébergement (OVH, Infomaniak ou autre) est une métadonnée de l’hôte ; il ne crée jamais à lui seul un relais ou un passage réseau.

## Diagnostic avant adaptation

Demander le produit/protocole et sa version, la machine qui l’héberge, la manière d’y accéder et le périmètre de lecture autorisé. Expliquer quelles métadonnées seront lues. Consulter la documentation officielle actuelle du produit : API, export, commandes de statut ou événements. Un autre nom de VPN ne suffit pas pour réutiliser le parseur Tailscale. Un autre lecteur multimédia ne fournit pas nécessairement les mêmes métriques que Plex.

Établir pour chaque capacité : `available`, `partial`, `unavailable` ou `unknown`, avec une raison. Capacités communes : identité, présence, routes, trafic, usage d’un service, comptes avec session valide, électricité, états des actionneurs, IPv4, IPv6 et réseau invité. Une capacité inconnue reste inconnue ; ne pas masquer l’absence par un zéro ou un faux trajet direct.

## Choisir la bonne représentation

- Un appareil physique est une entité `device`, un hôte `host`, un service `service` lié par `hostId`.
- Un VPN, tunnel, relais, proxy ou accès direct est une entité `access` avec `accessKind`. Son fournisseur est une étiquette libre.
- Les réseaux/sites sont des entités `network`/`site` ; plusieurs modems, VLAN ou sites sont admis.
- Une déclaration de configuration ne confirme ni une présence ni un trajet. Un chemin observé est fourni comme une liste ordonnée d’IDs ; un trajet configuré reste marqué `configured`, un trajet inconnu n’a pas de liste inventée.
- L’usage prouvé d’un service est une observation avec `serviceId` et `usageEvidence:'observed'`. Une connexion VPN globale ne prouve pas l’usage de tous les services.
- Un service extérieur peut avoir un trajet qui ne passe pas par la maison. Ne pas ajouter automatiquement box/maison ni Cloudflare/Tailscale en fonction d’un nom.

## Développer seulement le lecteur spécifique

Créer le lecteur dans un dossier séparé. Le modèle exécutable `connectors/reader_template.py` fournit : entrée fixture sans réseau, lecture GET fixe avec accord explicite, secret dans un fichier protégé, réponse bornée, validation du contrat et écriture atomique. Adapter `normalise(payload)` au protocole du fournisseur ; ne pas modifier le rendu des plans.

Ne pas charger un plugin arbitraire depuis une requête web. Le tableau consomme les résultats via `type:'network-json'`, fichier privé et liste de services/entités autorisés. Un lecteur particulier doit être lancé explicitement dans le périmètre approuvé ; son installation permanente est une autre autorisation.

Les IDs découverts sont préfixés par l’ID du connecteur, par exemple `vpn-a:phone-123`. Une mise à jour d’une entité déjà déclarée exige son ID dans `entityIds`. Les services dont l’activité est collectée sont énumérés dans `serviceIds`. Les identités stables ne sont pas basées uniquement sur l’IP. Ne pas fusionner des appareils inconnus parce qu’ils portent le même nom ou partagent une adresse.

Les métriques du contrat sont en bits/s. Conserver leur portée et leur fenêtre ; `estimated`, `partial`, `unavailable` restent distincts d’une mesure complète. L’estimation d’un flux média ne devient pas un débit exact de tunnel. Ne pas sommer les mêmes octets vus à plusieurs endroits.

## Recette hors ligne obligatoire

1. Fabriquer des réponses fictives au format natif du produit, sans copier de données réelles ni secrets. Tester normalisation, champs manquants, réponses tronquées, refus et limites.
2. Tester le document normalisé avec :
   `python3 check_connector.py --profile profil.json --connector connecteur.json --input observation.json`
   Le vérificateur ne contacte aucun réseau. Il contrôle les IDs, références, namespace, services autorisés, preuves et métriques.
3. Vérifier ajout/départ, panne de source, rétablissement, changement d’IP, route partielle, usage sans chemin et mesure absente. Un relevé complet actuel peut confirmer un départ ; une erreur de lecture ne le peut pas.
4. Charger le fichier fictif dans un état de test, vérifier les trois plans, les personnes/couleurs jusqu’aux seuls services utilisés et les dispositions partagées. Tester un hébergement extérieur sans détour imposé par la maison.
5. Rejouer les tests de sécurité/confidentialité ; vérifier que les données brutes, cookies, tokens et commandes ne parviennent pas au frontend.

## Activation et remise

Présenter les capacités réellement disponibles et celles qui restent partielles. Préparer la configuration, puis obtenir l’autorisation nécessaire avant d’activer le lecteur sur les vraies cibles (`enabled` et `approved`). Conserver les limites du compte natif utilisé : certains produits ne disposent pas de jeton strictement limité à la lecture voulue.

Qualifié = fixture et contrat passent, périmètre réel autorisé, lecture réelle limitée vérifiée. Une démonstration ne certifie pas la compatibilité avec tous les produits. Si aucun moyen officiel ou raisonnablement vérifiable ne fournit une donnée, garder la capacité indisponible et expliquer la limite. Ne pas contourner une authentification ni changer les règles réseau pour obtenir une métrique.

### Croiser plusieurs lecteurs sans réunir les appareils par leur seule IP

Un lecteur d’usage peut référencer l’ID matériel/canonique publié par un lecteur d’appareils. Déclarer `dependsOn:['lecteur-appareils']` dans sa configuration. Le runtime collecte d’abord cette dépendance, puis valide les références du consommateur contre les entités fraîches qu’elle vient de publier. La dépendance décrit l’ordre des lecteurs de métadonnées, pas une dépendance entre services et pas un trajet réseau. Si elle manque, échoue ou expire, l’usage dépendant devient inconnu ; l’ancien résultat n’est pas réaffirmé comme actuel.

Pour la recette hors ligne, `check_connector.py --references fixture-amont.json` fournit ces IDs sans aucun réseau. Le lecteur produit simplement leurs références ; il ne republie pas leurs identités sous un faux namespace et ne réutilise pas des IP historiques. Les IDs inconnus, mises à jour étrangères et services hors périmètre restent refusés. Si les deux produits n’ont aucun identifiant commun fiable, laisser l’attribution inconnue ou demander une confirmation au propriétaire.
