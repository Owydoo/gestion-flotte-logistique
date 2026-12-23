# 0007 — Les camions circulent entre villes voisines

**Type** : AFK

## Parent

`prd/0001-flotte-simulee.md`

## What to build

Les camions de la flotte ne restent plus garés : chacun vit sa journée. Il reste garé dans sa ville pendant une durée tirée entre 30 min et 2 h. Puis il roule à 70 km/h, en ligne droite, vers une voisine tirée au hasard, c'est-à-dire une ville à moins de 300 km. Il s'y gare, puis repart. Au démarrage, environ la moitié de la flotte est déjà en route, à un point tiré au hasard de son trajet. Les autres sont garés, avec un temps restant tiré au hasard.

Un camion en route publie sa position toutes les secondes réelles ; un camion garé, toutes les 10 secondes réelles. Le rythme change quand le camion part ou arrive.

Ce comportement « circule au hasard » est isolé derrière une interface de comportement d'un camion. Pour une heure donnée, elle renvoie la position du camion et s'il roule. Un comportement « conducteur qui exécute ses missions » pourra la remplacer plus tard. Chaque camion a son propre générateur aléatoire, dérivé de la graine et de son rang. Le temps est encore le temps réel : l'horloge simulée accélérée vient au ticket 0008.

## Acceptance criteria

- [ ] Tests du comportement :
  - un camion garé reste exactement à sa ville pendant une durée comprise entre 30 min et 2 h ;
  - sa destination est toujours une voisine ;
  - il arrive au bout de « longueur / 70 km/h » ;
  - il est garé à son arrivée ;
  - sa position reste sur le trajet en cours ;
  - même graine, même suite de positions.
- [ ] Au démarrage, une part significative de la flotte est en route et une autre garée (test avec des bornes larges autour de la moitié).
- [ ] La planification des envois publie toutes les secondes en route et toutes les 10 secondes à l'arrêt, et change de rythme quand l'état change (tests avec un temps injecté).
- [ ] Les logs donnent régulièrement le nombre de camions en route et garés.
- [ ] Le test de fumée vérifie aussi qu'au moins un camion change de position.
- [ ] Avec `just up`, on voit à l'œil des camions garés et d'autres qui avancent.
- [ ] `docs/03-architecture.md` (section « Simulateur » et décision de la flotte simulée : comportement « circule au hasard », voisines à moins de 300 km) et `simulator/CLAUDE.md` sont à jour.
- [ ] `just check` et `just e2e` passent.

## Blocked by

- `issues/0006-flotte-garee-dans-les-villes.md`
