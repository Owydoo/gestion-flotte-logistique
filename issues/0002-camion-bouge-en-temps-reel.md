# 0002 — Le camion bouge en temps réel

**Type** : AFK

Références : `docs/03-architecture.md` (sections « Temps réel vers le web » et « Application web »).

## What to build

Le camion de la tranche `0001` se déplace, et la carte le suit en temps réel sans rechargement de la page.

- **Simulateur** : le camion roule en boucle le long d'un segment simple entre deux villes (aller-retour en ligne droite, à vitesse réaliste) et publie sa position **toutes les secondes** quand il roule. Les trajets précalculés entre villes viendront plus tard ; le calcul de trajet est déjà caché derrière une interface, pour les brancher sans changer le reste.
- **Back-end, module Suivi** : expose un flux **SSE** qui envoie des mises à jour **regroupées** environ une fois par seconde, contenant seulement les camions dont la position a changé depuis l'envoi précédent.
- **Application web** : consomme le flux SSE avec RxJS, le convertit en signals dans un service, et met à jour le calque GeoJSON des camions sur la carte. Le chargement initial par REST de `0001` est conservé.

## Acceptance criteria

- [ ] Le simulateur publie une position par seconde pour le camion en mouvement, le long d'un segment entre deux villes.
- [ ] Le calcul du trajet est derrière une interface dans le simulateur, testée avec pytest (position attendue après un temps donné).
- [ ] Le back-end expose un flux SSE qui regroupe les mises à jour environ une fois par seconde et n'envoie que les camions qui ont changé.
- [ ] Le regroupement est testé (plusieurs positions reçues dans la même seconde donnent une seule mise à jour par camion).
- [ ] L'application web déplace le camion sur la carte sans rechargement.
- [ ] Après une coupure du back-end, l'application web se reconnecte au flux et reprend l'affichage.
- [ ] Le service Angular qui convertit le flux en état est couvert par des tests unitaires.
- [ ] Les tests ArchUnit passent toujours (le flux SSE est un adaptateur d'entrée/sortie du module Suivi, pas du domaine).

## Blocked by

- `issues/0001-camion-fixe-sur-la-carte.md`
