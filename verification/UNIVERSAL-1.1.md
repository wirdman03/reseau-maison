# Vérification de la version universelle 1.1.0-beta.1

Recette du 4 décembre 2026 sur données fictives, sans lecture d’un réseau personnel, sans changement de DNS, route ou service en production. Cette recette complète les comptes rendus historiques 1.0, qu’elle ne remplace pas.

## Fonctionnement contrôlé

- Déclaration, modification et suppression d’un lieu, d’une box, d’un réseau, d’un point d’accès, d’un serveur, d’un service ou d’un appareil sans fournisseur imposé. Références typées et refus des cycles ; suppression conservée après réouverture.
- Import CSV/JSON avec champs choisis, JSON Pointer échappés et identifiants stables. Un import ponctuel ne prétend pas mesurer une présence actuelle. Les champs non sélectionnés ne sont pas persistés.
- API JSON : lecture GET, activation distincte du test, authentification et coffre, refus des redirections et des clés dans l’URL, interruption/reprise et lecture après réouverture.
- Cache des voisins Mac/Windows : commande locale bornée, filtre d’interface, statut partiel et inconnu. Pas de scan ni d’invention de présence ou de propriétaire.
- Vérification d’un service HTTP ou d’un port TCP/DNS explicitement choisi ; une réponse TCP ne certifie pas le fonctionnement de l’application entière.
- Carte domotique sans marque obligatoire : type et systèmes libres, rattachements déclarés, état d’actionneur inconnu quand aucune source ne le fournit. Le plan personnel reste distinct de la topologie automatique.
- Guide et skill d’adaptation par une IA, contexte téléchargé seulement à la demande sans clés d’accès. Validation du skill réussie.

## Tests locaux

Les 28 scénarios Python passent sur Mac à l’exception des trois scénarios DPAPI réservés à Windows, ignorés sur cette plateforme. Les 30 tests Node passent, dont la topologie et la domotique génériques. Les tests Windows correspondants sont également exécutés par la CI.

Le bundle natif local Apple Silicon a été ouvert normalement via macOS sur un profil vierge : sources absentes par défaut, accès local authentifié, coffre chiffré, lecteur API JSON générique et rattachement manuel conservés après fermeture/réouverture. L’accueil ne réapparaît pas. Les rapports natifs joints à la release testent ces mêmes conditions sur les paquets Mac Intel et Windows.

Parcours navigateur synthétique : accueil, déclaration d’une box libre et de son LAN, ajout d’une lampe de marque libre avec deux systèmes arbitraires, import CSV avec aperçu/consentement/activation, puis affichage domotique de cette lampe et de ses systèmes. Après rechargement de la compilation finale, la console ne présente aucune erreur ni avertissement. Le serveur de ce parcours est un harnais sans boucle de surveillance ; l’actualisation continue et sa reprise sont couvertes par les tests du moteur et de l’application native, pas par ce harnais.

La [publication 1.1](https://github.com/wirdman03/reseau-maison/releases/tag/v1.1.0-beta.1) est compilée depuis `517081fce0b15290ad50bcc7b15bbcb03951eea1`. Le DMG public a aussi été téléchargé, monté en lecture seule, sa signature locale vérifiée puis lancé normalement sur Apple Silicon macOS 15 : [reçu](public-dmg-1.1-arm64.json). Les sept fichiers publics et leurs empreintes, l’archive source (176 fichiers identiques au commit) et le CRC du ZIP Windows ont été vérifiés.

Son [workflow](https://github.com/wirdman03/reseau-maison/actions/runs/47390576632), les rapports natifs de téléchargement et le reçu [universal-1.1.json](universal-1.1.json) précisent les contrôles des fichiers réellement publiés.

## Limites

Universel décrit les objets, fournisseurs et méthodes configurables. Cela ne signifie pas que toutes les API propriétaires de toutes les box sont automatiquement accessibles : un protocole absent demande encore un connecteur ou un import. Les données absentes restent inconnues.

macOS 26 reste à qualifier : le précédent essai GitHub Apple Silicon avait dépassé le délai de démarrage du moteur embarqué. Les contrôles de publication utilisent macOS 15 Intel, complétés par Apple Silicon local. Le minimum macOS 13 déclaré ne constitue pas un essai sur chaque version.

Le Mac est signé localement, sans notarisation, et Windows sans certificat d’éditeur. Les protections du système peuvent demander une validation du téléchargement. Aucun mécanisme de protection n’a été désactivé. La surveillance locale s’arrête avec l’application.
