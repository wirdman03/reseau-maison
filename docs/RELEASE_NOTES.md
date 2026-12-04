Bêta 1.1.0-beta.1 · configuration indépendante des fournisseurs.

- Ajout, modification et retrait des lieux, box, réseaux, hôtes, services, VPN, tunnels, relais et appareils depuis l’interface.
- Objets domotiques et noms de systèmes libres, sans obligation de Home Assistant ou d’une marque donnée.
- API JSON en lecture seule avec choix des champs, Bearer/Basic/en-tête personnalisé et reprise des accès chiffrés après réouverture.
- Imports CSV/JSON, cache de voisins Mac/Windows sans balayage, contrôle HTTP(S), TCP ou DNS ciblé.
- Rattachements déclarés affichés sur le plan sans inventer de connexion Wi-Fi ou de trafic. Les imports ponctuels et caches partiels restent distingués des mesures en direct.
- Guide, prompt et skill pour adapter l’application avec sa propre IA. Export volontaire des seuls éléments déclarés ; aucune clé du coffre ni transmission à une IA.

Le code, les licences et les données de test sont publics, sous licence MIT pour l’application. Aucun réseau personnel de référence n’est inclus. Une API propriétaire non exposée nécessite encore un connecteur : l’autorisation de l’utilisateur ne crée pas cette interface.

Les téléchargements sont publiés après les tests du vrai paquet Windows et macOS 15 Intel, sur profils vierges, avec lecture générique et accès chiffrés conservés après fermeture. Des essais locaux Apple Silicon complètent cette recette. Les reçus et sommes SHA-256 sont joints.

**macOS 26 reste à qualifier** : le moteur du paquet avait dépassé le délai de démarrage sur le runner GitHub 26.7.2. Les paquets n’ont pas de certificat de distribution Apple/Microsoft ; le Mac est signé localement et n’est pas notarié. Ces limites sont conservées dans la documentation.

Mac : ouvrir le DMG puis glisser l’application dans Applications. Windows : utiliser l’installateur ou extraire entièrement le ZIP. Les configurations de la version précédente sont conservées ; pour les nouvelles fonctions, télécharger cette version.
