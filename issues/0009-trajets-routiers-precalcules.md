# 0009 — Trajets routiers précalculés depuis OSRM

**Type** : HITL. Le script interroge un service public externe, et les tracés comme le fichier commité sont à contrôler à l'œil avant de fusionner.

## Parent

`prd/0001-flotte-simulee.md`

## What to build

Les camions suivent les routes au lieu de rouler en ligne droite : plus aucun ne traverse les Alpes ou la mer.

Les trajets sont calculés par un script versionné, lancé à la main par une recette `just`. Pour chaque paire de villes voisines, il interroge une fois la démo publique d'OSRM, à une requête par seconde, avec un User-Agent générique. Le retour B→A réutilise le tracé de l'aller A→B, inversé. Le résultat est stocké sous forme de polylignes encodées, simplifiées, dans un fichier de données JSON commité avec le simulateur.

Un calcul de trajet « précalculé » remplace la ligne droite derrière l'interface existante, sans toucher au comportement ni à la boucle. Le simulateur ne fait aucun appel réseau. S'il manque le trajet d'une paire de voisines, il refuse de démarrer, avec un message qui nomme la paire.

## Acceptance criteria

- [ ] Le script calcule les paires de voisines à interroger, avec une seule requête par paire, à une requête par seconde, et un User-Agent générique sans donnée personnelle. Sa partie pure (paires, mise en forme du résultat) est testée ; le service réel ne l'est pas.
- [ ] Le fichier des trajets est commité. Un test vérifie qu'il contient un trajet pour chaque paire de voisines.
- [ ] Tests du calcul de trajet précalculé : décodage d'une polyligne connue, point à une distance donnée sur le tracé, longueur, inversion d'un trajet.
- [ ] Le simulateur refuse de démarrer si une paire manque, avec un message explicite (test).
- [ ] Le simulateur utilise les trajets précalculés par défaut ; la ligne droite reste disponible pour les tests.
- [ ] Contrôle humain : à l'œil, avec `just up`, les camions suivent les routes ; le volume du fichier commité est raisonnable.
- [ ] `docs/03-architecture.md` (section « Simulateur », décision 15 précisée : voisines à moins de 300 km et retour inversé) et `simulator/CLAUDE.md` (recette pour recalculer les trajets) sont à jour.
- [ ] La page `docs/features/flotte-simulee.md` est ajoutée : ce que fait la fonctionnalité, surface technique, décisions, tickets 0006 à 0009 et commits. Elle est référencée dans « Fonctionnalités livrées » du `CLAUDE.md` racine.
- [ ] `just check` et `just e2e` passent.

## Blocked by

- `issues/0007-camions-circulent-entre-villes.md`
