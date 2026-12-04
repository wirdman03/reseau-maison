# Vérification · 1.0.0-beta.1

Recette du 4 décembre 2026. Données, comptes et clés exclusivement fictifs. Aucun réseau personnel ni service en production modifié.

## Réussi

- 12 scénarios Python : état initial vide, accès natif obligatoire, consentement, refus d’origine étrangère, connexion puis activation séparées, services HTTP protégés, hôte extérieur, choix Home Assistant, validation JSON, secrets absents du fichier de configuration et reprise des références de coffre.
- 27 scénarios Node : fournisseurs et identifiants libres, topologie, services sous leur hôte, nouveaux services sans déplacement du plan personnel, débits partiels, états périmés, couleurs et caches sans données privées.
- AES-256-CBC comparé au vecteur de référence ; RSA PKCS#1 déchiffré par la clé synthétique ; simulation du dialogue Zyxel et contrôle des seules routes de lecture.
- Tests avec le Python embarqué, en arm64 puis en x86_64 sous Rosetta, sans dépendance au Python système.
- Vrai bundle universel ouvert par macOS en arm64 et x86_64 sous Rosetta. À chaque essai : profil vierge, accueil, connexion à un service fictif, chiffrement par le coffre système, fermeture, puis réouverture avec configuration et accès conservés. Le premier lancement traduit peut prendre davantage de temps.
- DMG monté en lecture seule, signature locale du bundle vérifiée, même essai complet depuis le DMG.
- Navigateur : accueil et parcours guidé, refus avant consentement, activation d’une box limitée et d’un service, affichage du tableau, déplacement au clavier, enregistrement et rechargement, alternance personnel/automatique sans écrasement, thème gris, agrandissement du plan et retour Échap. Le harnais a utilisé le repli agrandi dans la fenêtre ; il ne prouve pas un plein écran natif sur tous les systèmes.
- ZIP Windows : CRC vérifié, exécutable PE amd64, Python Windows inclus, moteur et ressources comparés aux sources, aucun état personnel ou runtime Mac inclus.
- Recherche d’identifiants de l’installation privée dans les sources, données de test, fichiers compilés et documentation : aucun trouvé. Les licences et runtimes officiels tiers sont distincts de ce contrôle.

## Limites à conserver

**Windows n’a pas été exécuté sur un PC dans cette recette.** Les tests CNG/DPAPI et le lancement natif sont préparés dans le workflow GitHub Windows ; ils ne sont pas déclarés passés. Le ZIP est livré comme bêta Windows à qualifier. L’installateur NSIS n’est pas livré : son outil de compilation Intel est resté bloqué sur le Mac et la tentative a été arrêtée ; le script Windows permet de le construire sur Windows. L’archive compilée sur Mac conserve certaines métadonnées/icônes de l’exécutable Electron.

Le mode Intel a été testé sous Rosetta sur le Mac Apple Silicon, pas sur un Mac Intel physique. macOS 13 est le minimum déclaré par Electron ; l’essai réel a été fait sur ce Mac, pas sur chaque version de macOS.

Les paquets n’ont pas de certificat de distribution de l’éditeur. Le Mac est signé localement et n’est pas notarié ; Windows n’est pas signé. Les contrôles de téléchargement peuvent demander une validation du système. Une mise à jour non signée par une identité stable peut aussi refaire demander l’accès au trousseau.

La compatibilité des firmwares Zyxel et des installations réelles Home Assistant/Plex dépend de leurs versions et droits. Les autres box disposent seulement d’une identification limitée tant qu’un connecteur spécifique n’est pas développé. Aucun débit, câblage ou utilisateur absent des sources n’est inventé. La surveillance s’arrête avec l’application.

Les reçus JSON voisins détaillent les contrôles. Le code source et les paquets sont prêts à transmettre ; aucun nouveau dépôt GitHub n’a été publié pendant cette tâche.
