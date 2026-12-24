# 0008 — Horloge simulée accélérée

**Type** : AFK

## Parent

`prd/0001-flotte-simulee.md`

## What to build

Le simulateur a sa propre horloge simulée. Elle se définit par un point de référence (heure simulée de départ, instant réel correspondant) et un facteur d'accélération, réglé par `--time-factor` (1 par défaut). Le comportement des camions avance en temps simulé (durées garées, trajets à 70 km/h). Les messages portent l'heure simulée dans `simulatedTime`. Les intervalles d'envoi restent en secondes réelles (1 s en route, 10 s à l'arrêt).

`just up` lance le simulateur avec `--time-factor 10` : la flotte bouge visiblement, environ 200 m entre deux positions d'un camion en route. L'horloge n'est pas encore diffusée par Kafka : pas de `HorlogeRéglée` ni de topic `clock`.

## Acceptance criteria

- [ ] Tests de l'horloge :
  - au facteur 1, l'heure simulée avance comme le temps réel ;
  - au facteur 10, elle avance dix fois plus vite ;
  - le point de référence est respecté.
- [ ] Le comportement et la flotte prennent l'heure simulée. Un test montre qu'au facteur 10, un trajet se termine dix fois plus vite en temps réel.
- [ ] `simulatedTime` des messages publiés vient de l'horloge simulée (test).
- [ ] Les logs de démarrage donnent le facteur de temps.
- [ ] process-compose passe `--time-factor 10` au simulateur ; le simulateur reste à x1 par défaut.
- [ ] Le test de fumée tourne au facteur par défaut et reste vert.
- [ ] `docs/03-architecture.md` :
  - la section « Horloge simulée » précise que l'horloge est pour l'instant interne au simulateur ;
  - une décision est ajoutée au tableau (horloge interne accélérée : x1 par défaut, x10 dans `just up`) ;
  - « vitesse de l'horloge par défaut » est retirée des questions ouvertes.
- [ ] `simulator/CLAUDE.md` et `docs/guides/poste-de-pilotage.md` mentionnent le facteur de temps.
- [ ] `just check` et `just e2e` passent.

## Blocked by

- `issues/0007-camions-circulent-entre-villes.md`
