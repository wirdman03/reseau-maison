Première bêta publique de Réseau maison Local, sous licence MIT.

- Accueil et connexions guidées, avec test et consentement avant activation.
- Plans réseau, domotique et infrastructure ; disposition personnelle et arborescence automatique indépendantes.
- Lecteurs HTTP(S), Zyxel NR, Home Assistant, Plex, Tailscale et inventaires locaux ; import de métadonnées v2 pour les autres outils.
- Configuration enregistrée localement ; accès mémorisés par le trousseau macOS ou la protection du compte Windows.
- Sources, licences, documentation et captures sur données fictives ; aucune donnée du réseau personnel de référence.

Les fichiers de cette release sont produits seulement après les tests natifs Windows et macOS. Les reçus `verification-windows.json` et `verification-macos.json` sont joints. Les firmwares réels, tous les modèles de box et toutes les versions de système ne sont pas certifiés par ces essais.

Mac : ouvrir le DMG, puis glisser l’application dans Applications. Windows : ouvrir l’installateur, ou extraire entièrement le ZIP et lancer `Reseau maison Local.exe`.

Les paquets ne disposent pas encore de certificats de distribution Apple/Microsoft ; le Mac est signé localement et n’est pas notarié. Le système peut demander une validation à l’ouverture. La surveillance fonctionne tant que l’application est ouverte. Certaines box nécessitent un connecteur supplémentaire ; une donnée manquante reste inconnue.
