# 0001 — Flotte simulée

Références : `docs/01-vision.md` (prototype), `docs/03-architecture.md` (section « Simulateur », décisions 13 à 16), [squelette de bout en bout](../docs/features/squelette-bout-en-bout.md).

## Problem Statement

Quand l'exploitant lance l'application, la carte n'affiche qu'un seul camion, `truck-001`, qui fait l'aller-retour Lyon–Grenoble en ligne droite. Avec un seul camion, l'écran ne ressemble pas à celui d'un exploitant de transport qui pilote sa flotte. On ne peut pas non plus juger si la carte, le flux SSE et le module Suivi tiennent avec plusieurs camions. Enfin, les prochaines fonctionnalités (affecter une commande au bon camion) n'ont de sens que s'il y a plusieurs camions entre lesquels choisir.

## Solution

Le simulateur génère au démarrage une flotte d'une vingtaine de camions, répartis dans une quarantaine de villes françaises. Chaque camion vit sa journée :
- il reste garé un moment dans une ville ;
- il roule vers une ville voisine ;
- il s'y gare, puis repart.

Au lancement de `just up`, l'exploitant voit une vingtaine de points sur la carte de France. Environ la moitié roule déjà, l'autre est garée. Les camions bougent visiblement, car le temps simulé est accéléré dix fois dans l'environnement local.

La fonctionnalité est livrée en deux étapes :
1. La flotte se déplace en ligne droite entre les villes.
2. Les camions suivent de vraies routes, précalculées une fois pour toutes à partir d'OSRM.

Le contrat `PositionSignalée`, le back-end et l'application web ne changent pas : ils gèrent déjà plusieurs camions.

## User Stories

1. En tant qu'exploitant, je veux voir une vingtaine de camions sur la carte dès le lancement, afin d'avoir une vue d'ensemble de ma flotte comme dans une vraie exploitation.
2. En tant qu'exploitant, je veux que les camions soient répartis dans toute la France, afin que la carte ressemble à celle d'un transporteur national.
3. En tant qu'exploitant, je veux voir certains camions rouler pendant que d'autres sont garés, afin que la flotte paraisse vivante et réaliste.
4. En tant qu'exploitant, je veux que, dès le démarrage, une partie de la flotte soit déjà en route, afin de ne pas attendre plusieurs minutes avant de voir du mouvement.
5. En tant qu'exploitant, je veux que les camions garés le soient dans une ville, afin que leur position ait un sens métier (chargement, livraison, stationnement).
6. En tant qu'exploitant, je veux qu'un camion roule vers une ville proche plutôt qu'à l'autre bout du pays, afin que les trajets aient des durées réalistes.
7. En tant qu'exploitant, je veux voir les camions bouger à une vitesse perceptible, afin de suivre leur progression sans attendre des heures.
8. En tant qu'exploitant, je veux que chaque camion garde un identifiant stable (`truck-001` à `truck-020`), afin de le retrouver d'un lancement à l'autre.
9. En tant qu'exploitant, je veux que, une fois la deuxième étape livrée, les camions suivent les routes, afin qu'aucun ne traverse les Alpes ou la mer en ligne droite.
10. En tant que développeur, je veux choisir la taille de la flotte avec une option (`--fleet-size`), afin de tester avec un camion, vingt ou plusieurs centaines.
11. En tant que développeur, je veux choisir le préfixe des identifiants (`--id-prefix`), afin de lancer une flotte d'essai à côté de celle de `just up` sans mélanger les camions.
12. En tant que développeur, je veux régler le facteur d'accélération du temps (`--time-factor`), afin de rejouer une journée d'exploitation en quelques minutes ou de rester en temps réel.
13. En tant que développeur, je veux que le simulateur reste en temps réel par défaut, afin que les tests et les lancements manuels soient prévisibles.
14. En tant que développeur, je veux que `just up` lance le simulateur avec un temps accéléré dix fois, afin de voir la flotte bouger sans rien régler.
15. En tant que développeur, je veux que la flotte soit la même à chaque lancement (graine fixe par défaut), afin de reproduire un comportement observé et de comparer deux versions.
16. En tant que développeur, je veux changer de graine (`--seed`), afin d'explorer d'autres situations de départ.
17. En tant que développeur, je veux que les camions en route publient leur position toutes les secondes réelles et les camions garés toutes les 10 secondes réelles, afin de respecter la décision 16 et d'avoir une charge Kafka réaliste.
18. En tant que développeur, je veux que les envois des camions soient décalés dans le temps, afin d'éviter une rafale de vingt messages à chaque seconde.
19. En tant que développeur, je veux que `simulatedTime` dans les messages vienne de l'horloge simulée du simulateur, afin que les messages soient déjà cohérents avec la future horloge commune.
20. En tant que développeur, je veux un seul processus simulateur pour toute la flotte, afin de garder un seul producteur Kafka, une seule horloge et un seul processus dans process-compose.
21. En tant que développeur, je veux que la liste des villes soit un fichier de données versionné, afin de la relire, de la modifier et de la réutiliser dans le script des trajets.
22. En tant que développeur, je veux que chaque ville ait au moins trois voisines à moins de 300 km, afin qu'aucun camion ne soit bloqué ni condamné à des allers-retours entre deux villes.
23. En tant que développeur, je veux que le comportement « circule au hasard » soit isolé derrière une interface, afin de le remplacer plus tard par un conducteur qui exécute ses missions sans toucher à la boucle ni à la publication.
24. En tant que développeur, je veux que les trajets routiers soient précalculés par un script versionné et commités, afin que le simulateur ne dépende d'aucun service réseau pour démarrer.
25. En tant que développeur, je veux que le script des trajets interroge la démo publique d'OSRM lentement (une requête par seconde) et une seule fois par paire de villes, afin de respecter ce service gratuit.
26. En tant que développeur, je veux que le simulateur refuse de démarrer s'il manque le trajet d'une paire de villes voisines, afin de détecter tout de suite un fichier de trajets incomplet.
27. En tant que développeur, je veux que le test de fumée lance une petite flotte avec son propre préfixe et vérifie que tous ses camions arrivent jusqu'au flux SSE, afin de valider la flotte de bout en bout sans gêner `just up`.
28. En tant que développeur, je veux que les logs du simulateur résument la flotte au démarrage (taille, graine, facteur de temps) et donnent régulièrement le nombre de camions en route et garés, afin de suivre la simulation dans le panneau de process-compose.
29. En tant que développeur, je veux que l'arrêt du simulateur (SIGTERM) vide le producteur Kafka, afin de ne perdre aucun message, comme aujourd'hui.
30. En tant que lecteur de la documentation, je veux que `docs/03-architecture.md`, `simulator/CLAUDE.md` et la page de la fonctionnalité décrivent la flotte simulée, afin de comprendre le simulateur sans lire le code.

## Implementation Decisions

**Périmètre**
- Le simulateur ne publie que des `PositionSignalée`, avec le contrat existant, inchangé. Le module Flotte et l'événement `CamionEnregistré` sont reportés à la fonctionnalité qui en aura besoin. Le back-end continue de découvrir un camion à sa première position.
- Aucun changement dans le back-end ni dans l'application web. La carte masque déjà les étiquettes qui se chevauchent, et le calque GeoJSON tient des milliers de points ; on vérifiera le rendu à l'œil.

**Découpage en deux tickets**
- Étape 1 : la flotte de vingt camions, en ligne droite entre les villes. Elle met en place les villes, l'horloge, le comportement, la flotte, la planification des envois et le nouveau point d'entrée.
- Étape 2 : les trajets routiers précalculés. Ils se branchent derrière l'interface existante de calcul de trajet, sans changer le reste.

**Modules du simulateur**
- **Villes** : charge une liste d'environ 40 villes françaises (nom, coordonnées du centre) depuis un fichier JSON versionné, livré avec le paquet. Elle donne aussi les voisines d'une ville, c'est-à-dire les villes à moins de 300 km à vol d'oiseau. Il y a de grandes agglomérations et quelques pôles logistiques, répartis pour que chaque ville ait au moins trois voisines.
- **Horloge simulée** : un point de référence (heure simulée de départ, instant réel correspondant) et un facteur d'accélération. Elle donne l'heure simulée courante. C'est la même forme que la future `HorlogeRéglée` (décision 14), mais elle n'est pas encore diffusée par Kafka : pas de topic `clock` dans cette fonctionnalité. Le facteur vaut 1 par défaut ; process-compose passe 10.
- **Calcul de trajet** (existant) : l'interface qui renvoie un trajet entre deux villes (longueur, point à une distance donnée). Elle a deux implémentations : la ligne droite (existante), puis les trajets précalculés (étape 2).
- **Comportement d'un camion** : une interface qui, pour une heure simulée, donne la position du camion et s'il roule. Sa première implémentation, « circule au hasard », enchaîne :
  - une période garée, d'une durée tirée entre 30 min et 2 h simulées ;
  - un trajet vers une voisine tirée au hasard, à 70 km/h ;
  - puis à nouveau une période garée, et ainsi de suite.

  Chaque camion a son propre générateur aléatoire, dérivé de la graine et de son rang : le comportement d'un camion ne dépend pas des autres. Le comportement avance au fil des heures demandées, qui ne reculent jamais. Plus tard, un comportement « conducteur qui exécute ses missions » le remplacera.
- **Flotte** : génère une flotte de façon déterministe à partir de sa taille, du préfixe des identifiants, de la graine, des villes et du calcul de trajet.
  - Identifiants : `<préfixe>-001`, `<préfixe>-002`… Avec les valeurs par défaut, `truck-001` garde son identifiant actuel.
  - Ville de départ : tirée uniformément.
  - État au démarrage : environ la moitié des camions est déjà en route, à un point tiré au hasard de son trajet ; les autres sont garés, avec un temps restant tiré au hasard.
- **Planification des envois** : à partir du temps réel et de l'état de chaque camion (en route ou garé), elle dit quels camions doivent publier maintenant et quand a lieu le prochain envoi.
  - Rythme : toutes les secondes réelles en route, toutes les 10 secondes réelles à l'arrêt (décision 16).
  - Les premiers envois sont décalés d'un camion à l'autre, pour éviter les rafales.
  - Chaque camion publie dès le démarrage, pour apparaître tout de suite sur la carte.
  - Les instants d'envoi sont calculés depuis le départ, pour ne pas dériver.
- **Point d'entrée** : une couche fine. Elle lit les options, assemble les modules, fait tourner une seule boucle (attendre le prochain envoi, publier les positions dues), et gère l'arrêt propre (SIGTERM, `flush`).

**Options en ligne de commande**
- `--fleet-size` (20 par défaut), `--id-prefix` (`truck` par défaut), `--seed` (valeur fixe par défaut), `--time-factor` (1 par défaut), `--bootstrap-servers`.
- L'option `--truck-id` disparaît, remplacée par `--id-prefix` avec `--fleet-size 1`.
- L'option `--speed` disparaît : la vitesse est fixée à 70 km/h dans le comportement.
- Les intervalles d'envoi restent réglables, pour les tests (le test de fumée publie aujourd'hui toutes les 0,5 s).

**Trajets précalculés (étape 2)**
- Un script versionné, lancé à la main par une recette `just`, calcule les trajets. Pour chaque paire de villes voisines, il interroge une fois la démo publique d'OSRM, à une requête par seconde, avec un User-Agent générique.
- Le retour B→A réutilise le tracé de l'aller A→B, inversé : environ 150 requêtes au lieu de 300.
- Le résultat est stocké sous forme de polylignes encodées, simplifiées, dans un fichier de données JSON commité avec le simulateur.
- À l'exécution, le simulateur ne fait aucun appel réseau. S'il manque le trajet d'une paire de voisines, il refuse de démarrer, avec un message qui nomme la paire.

**Environnement local et documentation**
- process-compose lance le simulateur avec `--time-factor 10`. Sa description devient « Flotte simulée publiant ses positions dans Kafka ».
- `docs/03-architecture.md` :
  - mettre à jour la section « Simulateur » (état actuel, horloge interne non diffusée, voisines à moins de 300 km au lieu de toutes les paires) ;
  - ajouter au tableau des décisions la flotte simulée (taille par défaut 20, graine fixe, comportement « circule au hasard ») et l'horloge interne accélérée ;
  - retirer « taille de la flotte par défaut » des questions ouvertes. La vitesse de l'horloge par défaut est tranchée elle aussi : x1 dans le simulateur, x10 dans `just up`.
- `simulator/CLAUDE.md` est mis à jour : structure, options, pièges (lancer une flotte d'essai avec un autre préfixe).
- Une page `docs/features/flotte-simulee.md` est ajoutée et référencée dans « Fonctionnalités livrées » du `CLAUDE.md` racine.

## Testing Decisions

**Ce qu'est un bon test ici**
- Il vérifie le comportement visible depuis l'interface du module : positions, états, instants d'envoi, identifiants. Il ne vérifie pas les détails internes : structure des états, ordre des tirages aléatoires.
- Le temps est toujours injecté : une fausse horloge, ou des heures passées en paramètre. Aucun test n'attend en temps réel, sauf le test de fumée.
- Les tests aléatoires utilisent une graine fixe. Ils vérifient des propriétés vraies pour toute graine (bornes, invariants), ou le déterminisme (même graine, même résultat), plutôt que des valeurs tirées précises.

**Modules testés (pytest, dans le simulateur)**
- **Villes** :
  - le fichier se charge ;
  - toutes les coordonnées sont en France métropolitaine ;
  - les noms sont uniques ;
  - chaque ville a au moins trois voisines à moins de 300 km ;
  - la relation de voisinage est symétrique.
- **Horloge simulée** :
  - au facteur 1, l'heure simulée avance comme le temps réel ;
  - au facteur 10, elle avance dix fois plus vite ;
  - le point de référence est respecté.
- **Comportement « circule au hasard »** :
  - un camion garé reste exactement à sa ville pendant une durée comprise entre 30 min et 2 h ;
  - un camion en route n'a pour destination qu'une voisine ;
  - il arrive à sa destination au bout de « longueur / 70 km/h » ;
  - il est garé à son arrivée ;
  - sa position reste toujours sur le trajet en cours ;
  - même graine, même suite de positions.
- **Flotte** :
  - la taille demandée est respectée ;
  - les identifiants suivent `<préfixe>-NNN` et sont uniques ;
  - la flotte est déterministe pour une graine ;
  - deux graines donnent des flottes différentes ;
  - au démarrage, une part significative de la flotte est en route et une autre garée (bornes larges autour de la moitié) ;
  - chaque camion démarre dans une ville de la liste ou sur un trajet entre voisines.
- **Planification des envois** :
  - tous les camions publient au démarrage ;
  - un camion en route publie toutes les secondes et un camion garé toutes les 10 secondes ;
  - le rythme change quand l'état change ;
  - les envois sont décalés ;
  - pas de dérive sur une longue durée simulée.
- **Point d'entrée** : les valeurs par défaut et la lecture des options (prolonge les tests existants des options).
- **Trajets précalculés (étape 2)** :
  - décodage d'une polyligne connue ;
  - point à une distance donnée sur le tracé ;
  - inversion d'un trajet ;
  - présence d'un trajet pour chaque paire de voisines ;
  - refus de démarrer s'il en manque une.
  - Le script OSRM n'est pas testé contre le service réel : seule sa partie pure (paires à interroger, mise en forme du résultat) est testée.

**Tests existants à suivre**
- Tests du simulateur : `test_routes.py` (trajets et aller-retour, sans Kafka), `test_messages.py` (construction des messages), `test_main.py` (options), `test_generated_models.py`.

**Test de bout en bout**
- Le test de fumée de `e2e/` lance le vrai simulateur avec `--id-prefix e2e-<uuid> --fleet-size 3`. Il vérifie que les trois camions apparaissent dans le flux SSE, et qu'au moins un camion en route change de position.
- Il reste indépendant du simulateur de `just up`.

## Out of Scope

- L'événement `CamionEnregistré`, le contrat associé et le module Flotte du back-end.
- La diffusion de l'horloge par Kafka (`HorlogeRéglée`, topic `clock`), la pause et le changement de vitesse en cours de route.
- Les commandes, les missions et le comportement « conducteur qui exécute ses missions ».
- Tout changement de l'application web : couleur selon le statut, liste des camions, cadrage automatique.
- La notion de dépôt ou d'agence, et la répartition des camions selon la taille des villes.
- La vitesse variable par camion, le trafic et les temps de conduite réglementaires.
- Un moteur d'itinéraire à l'exécution (OSRM local ou autre service).
- Le nettoyage des anciennes positions en base (par exemple les camions des tests e2e) : `just clean-e2e` existe déjà.

## Further Notes

- **Distance des voisines** : le seuil de 300 km est mesuré à vol d'oiseau. Sur route, les trajets seront un peu plus longs, ce qui reste acceptable : quelques heures simulées au plus, soit moins de 30 min réelles à x10.
- **Ordre de grandeur de la charge** : avec 20 camions, au plus environ 20 messages par seconde. C'est négligeable pour Kafka et pour le flux SSE regroupé.
- **Facteur x10 et cadence d'envoi** : en route à x10, deux positions successives sont espacées d'environ 200 m. Le mouvement reste fluide à l'échelle d'une région.
- **Questions ouvertes reprises de 02-evenements.md** : l'affichage « hors ligne » d'un camion qui n'émet plus reste ouvert. Avec une flotte, il deviendra plus visible si le simulateur est arrêté.
- Le travail se fait sur une branche dédiée, dans un worktree sous `.claude/worktrees/`, pour ne pas perturber l'environnement `just up` en cours.
