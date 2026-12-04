# Vérification · 1.0.0-beta.1

Recette du 4 décembre 2026. Données, comptes et clés exclusivement fictifs. Aucun réseau personnel ni service en production modifié.

## Publication GitHub

La [bêta publique](https://github.com/wirdman03/reseau-maison/releases/tag/v1.0.0-beta.1) a été produite depuis le commit `7bb82b1e333ae93299c32008e41e696194e2361a`. Les jobs Windows, macOS Intel 15 et publication du [workflow 47378055938](https://github.com/wirdman03/reseau-maison/actions/runs/47378055938) ont réussi. Ils contrôlent le lancement du vrai paquet sur un profil vierge, l’accès authentifié, les accès mémorisés chiffrés et leur reprise après fermeture. Les reçus JSON et les sommes SHA-256 accompagnent les téléchargements.

Le DMG téléchargé depuis la release a aussi été monté en lecture seule et ouvert normalement par macOS sur Apple Silicon : profil vierge, authentification locale, accès chiffré puis réouverture ont réussi. Voir [le reçu Apple Silicon](public-dmg-arm64.json) et [les empreintes des sept fichiers publics contrôlés](publication.json). L’archive source correspond exactement aux 167 fichiers du commit de release.

Le coffre Windows utilise DPAPI directement, sans dépendre de la clé du profil Chromium. Ses trois tests spécifiques passent sur Windows, dont une lecture dans un nouveau processus et le refus d’un fichier chiffré modifié ou associé à une autre référence. Les 28 tests Node incluent les scénarios Python exécutés avec le moteur distribué.

**macOS 26 reste à qualifier.** Sur le runner Apple Silicon GitHub macOS 26.7.2, le moteur Python du paquet n’a pas démarré dans le délai imparti. Cet essai n’est pas déclaré réussi ; la cause précise n’est pas encore établie. Le contrôle Mac publié utilise macOS 15 Intel, complété par la recette locale Apple Silicon ci-dessous. Ne pas extrapoler ces résultats à toutes les versions de macOS.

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

La recette locale initiale n’avait pas exécuté Windows et la compilation NSIS depuis le Mac était restée bloquée. La publication GitHub décrite plus haut complète cette limite : Windows natif, CNG/DPAPI, ZIP et installateur NSIS sont maintenant qualifiés sur une machine de test GitHub Windows. Cela ne constitue pas un essai physique sur chaque PC ni chaque version de Windows. Certaines métadonnées/icônes de l’exécutable Electron sont conservées.

Le mode Intel a été testé sous Rosetta sur le Mac Apple Silicon, pas sur un Mac Intel physique. macOS 13 est le minimum déclaré par Electron ; l’essai réel a été fait sur ce Mac, pas sur chaque version de macOS.

Les paquets n’ont pas de certificat de distribution de l’éditeur. Le Mac est signé localement et n’est pas notarié ; Windows n’est pas signé. Les contrôles de téléchargement peuvent demander une validation du système. Une mise à jour non signée par une identité stable peut aussi refaire demander l’accès au trousseau.

La compatibilité des firmwares Zyxel et des installations réelles Home Assistant/Plex dépend de leurs versions et droits. Les autres box disposent seulement d’une identification limitée tant qu’un connecteur spécifique n’est pas développé. Aucun débit, câblage ou utilisateur absent des sources n’est inventé. La surveillance s’arrête avec l’application.

Les reçus JSON voisins détaillent la recette locale initiale. Les reçus joints à la release décrivent les contrôles de publication ; ne pas confondre leurs périmètres.
