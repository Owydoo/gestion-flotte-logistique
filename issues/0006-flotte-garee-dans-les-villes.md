# 0006 — Une flotte de camions garés dans leurs villes

**Type** : AFK

## Parent

`prd/0001-flotte-simulee.md`

## What to build

Au lancement de `just up`, la carte affiche vingt camions, `truck-001` à `truck-020`, chacun garé dans une ville française. Un seul processus simulateur génère cette flotte et publie la position de chaque camion toutes les 10 secondes réelles. Les envois sont décalés d'un camion à l'autre, et chaque camion publie dès le démarrage.

La flotte est déterministe : une graine fixe par défaut, modifiable par `--seed`. La ville de départ de chaque camion est tirée uniformément parmi une quarantaine de villes. Ces villes sont lues depuis un fichier de données JSON versionné : nom et coordonnées du centre, choisies pour que chaque ville ait au moins trois voisines à moins de 300 km.

Les options `--fleet-size` (20 par défaut) et `--id-prefix` (`truck` par défaut) remplacent `--truck-id`. L'option `--speed` disparaît, et le trajet Lyon–Grenoble aussi. Contrat, back-end et web restent inchangés.

## Acceptance criteria

- [ ] Le fichier des villes contient environ 40 villes de France métropolitaine, aux noms uniques. Un test vérifie que chaque ville a au moins trois voisines à moins de 300 km, et que le voisinage est symétrique.
- [ ] La flotte générée respecte la taille demandée. Les identifiants suivent `<préfixe>-NNN` et sont uniques. Chaque camion est garé dans une ville de la liste.
- [ ] Même graine, même flotte ; deux graines différentes, deux flottes différentes (tests).
- [ ] La planification des envois fait publier chaque camion au démarrage, puis toutes les 10 secondes réelles, avec des envois décalés et sans dérive. Elle est testée avec un temps injecté, sans attente réelle.
- [ ] Un seul processus et un seul producteur Kafka pour toute la flotte. L'arrêt par SIGTERM vide le producteur.
- [ ] Les logs résument la flotte au démarrage : taille, préfixe, graine.
- [ ] Les tests des options couvrent les valeurs par défaut (`--fleet-size 20`, `--id-prefix truck`, graine fixe) et leur lecture. `--truck-id` et `--speed` n'existent plus.
- [ ] Le test de fumée de `e2e/` lance le vrai simulateur avec `--id-prefix e2e-<uuid> --fleet-size 3`, et vérifie que les trois camions arrivent dans le flux SSE.
- [ ] Avec `just up`, on voit vingt camions sur la carte. C'est vérifié à l'œil, et par `curl -s localhost:8080/api/tracking/positions`.
- [ ] La section « Simulateur » de `docs/03-architecture.md` décrit l'état actuel (flotte garée) ; une décision est ajoutée au tableau (flotte simulée : taille par défaut 20, graine fixe) ; « taille de la flotte par défaut » est retirée des questions ouvertes.
- [ ] `simulator/CLAUDE.md` est à jour : structure, options, et le piège « lancer une flotte d'essai avec un autre préfixe ». La description du processus dans process-compose est à jour.
- [ ] `just check` et `just e2e` passent.

## Blocked by

None - can start immediately
