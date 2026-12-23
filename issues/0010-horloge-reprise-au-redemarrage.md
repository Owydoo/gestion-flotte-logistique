# 0010 — L'horloge simulée reprend au redémarrage du simulateur

**Type** : AFK

## Parent

`prd/0001-flotte-simulee.md`

Ce ticket corrige un défaut constaté au contrôle de 0009, introduit par 0008. Il avance une partie de ce que le PRD laissait hors périmètre : la diffusion de l'horloge par Kafka, mais seulement pour le simulateur lui-même.

## Le défaut

L'horloge simulée accélérée (0008) repart de l'heure actuelle à chaque démarrage. Le back-end garde, pour chaque camion, la position la plus récente selon `simulatedTime`, et ignore les plus anciennes (agrégat `TruckTracking`). Après un redémarrage, toutes les nouvelles positions paraissent donc plus anciennes que celles en base : la flotte reste figée sur la carte jusqu'à ce que l'heure réelle rattrape l'heure simulée. Par exemple, après 1 h de `just up` à x10, elle reste figée pendant environ 9 h.

## What to build

Le simulateur publie le point de référence de son horloge, `HorlogeRéglée` (`ClockSet` dans le code), dans le topic compacté `clock`, comme le prévoit la décision 14. Au démarrage, il relit le dernier point de référence et en déduit l'heure simulée courante :

`heure simulée = heure de référence + (maintenant réel − instant réel de référence) × vitesse`

Le temps simulé continue donc de s'écouler pendant que le simulateur est arrêté, et l'heure simulée ne recule jamais, même après un plantage ou un changement de `--time-factor`. Le simulateur publie ensuite un nouveau point de référence, avec l'heure simulée courante, l'instant réel et son facteur. Si le topic est vide, il part de l'heure actuelle, comme aujourd'hui.

Les flottes d'essai et le test de fumée ne doivent pas changer l'horloge de la flotte de `just up`. Avec l'option `--follow-clock`, le simulateur lit l'horloge partagée sans jamais publier dessus. Il en suit alors la vitesse, et `--time-factor` ne sert que si le topic est vide.

Le topic `clock` a une seule partition, est compacté (`cleanup.policy=compact`), et le simulateur le crée s'il n'existe pas. La clé est fixe (`simulation`), car il n'y a qu'une horloge. Le back-end ne lit pas encore ce topic.

## Acceptance criteria

- [ ] Le contrat `ClockSet` v1 (« HorlogeRéglée ») est dans `contracts/schemas/` et déclaré dans `asyncapi.yaml` (canal `clock`, clé `simulation`).
  - Il reprend l'enveloppe commune champ par champ. `simulatedTime` = l'heure simulée de référence.
  - `data` contient : `referenceSimulatedTime`, `referenceRealTime` (date-time UTC) et `speed` (nombre ≥ 0, 0 = pause, prévu pour plus tard).
  - Les modèles sont régénérés avec `just contracts`. Des tests de contrat, valides et invalides, existent côté simulateur et côté back-end, comme pour `TruckPositionReported`.
- [ ] L'horloge se construit à partir d'un point de référence existant, en heure réelle « murale » (UTC). Elle calcule l'heure simulée courante avec la formule ci-dessus, et produit le nouveau point de référence. Tests avec un temps injecté :
  - reprise à x10 après 1 h d'arrêt : l'heure simulée a avancé de 10 h ;
  - changement de facteur sans saut ;
  - point de référence à la vitesse 0 ;
  - l'heure simulée ne recule jamais d'un démarrage à l'autre.
- [ ] Au démarrage, le simulateur relit le dernier `ClockSet` du topic `clock`, avec une échéance courte. Il crée le topic compacté s'il manque, puis publie son point de référence. Avec `--follow-clock`, il ne publie rien et suit la vitesse lue. Le log de démarrage dit d'où vient l'heure : « reprise » ou « nouvelle horloge », et « suivie » avec `--follow-clock`.
- [ ] La lecture et l'écriture de l'horloge passent par une petite interface, testée sans Kafka avec un faux magasin. La boucle et l'assemblage restent fins.
- [ ] Le test de fumée lance le simulateur avec `--follow-clock`. Un nouveau test e2e lance le vrai simulateur (avec `--follow-clock` et son propre préfixe, ou avec une horloge de test isolée si c'est plus simple) deux fois de suite, accéléré. Il vérifie qu'après le redémarrage, les positions d'un camion en route continuent d'arriver dans le flux SSE et de changer. Ce test ne doit pas modifier l'horloge de la flotte de `just up`.
- [ ] Dans `just up` (process-compose), la flotte principale publie l'horloge, comme c'est le comportement par défaut. L'aide de `--id-prefix` et `simulator/CLAUDE.md` recommandent `--follow-clock` pour une flotte d'essai.
- [ ] Documentation :
  - `docs/03-architecture.md` : la section « Horloge simulée » décrit l'état actuel (point de référence publié dans `clock`, relu au démarrage, temps qui continue pendant l'arrêt, `--follow-clock`) ; la ligne du topic `clock` est à jour ; la décision 26 est complétée, ou une décision 27 est ajoutée ; le piège du redémarrage est expliqué.
  - `contracts/README.md` (tableau), `simulator/CLAUDE.md`, `simulator/README.md`, `e2e/CLAUDE.md` et `docs/guides/` sont à jour.
- [ ] `just check`, `just test` (pour les tests de contrat du back-end) et `just e2e` passent.

## Blocked by

- `issues/0008-horloge-simulee-acceleree.md`
