# Simulateur

Joue le monde extérieur. Pour l'instant : une flotte de 20 camions (`truck-001` à `truck-020`), qui circulent au
hasard entre les quarante villes françaises de `src/simulator/data/cities.json` : garé dans une ville de 30 min à
2 h, un camion roule ensuite à 70 km/h, sur la route (trajets précalculés depuis OSRM), vers une ville voisine (à moins de 300 km) tirée au hasard,
s'y gare, puis repart. Au démarrage, la moitié de la flotte est déjà en route. Un seul processus publie la position
de chaque camion dans le topic `tracking.positions`, **toutes les secondes** en route et **toutes les 10 secondes**
à l'arrêt, avec des envois décalés d'un camion à l'autre ; chaque camion publie dès le démarrage.

Le simulateur détient l'horloge simulée (`src/simulator/clock.py`) : un point de référence (heure simulée, instant
réel en heure murale UTC) et une vitesse, réglée par `--time-factor` (1 par défaut, 10 dans `just up`). Les durées et
la vitesse des camions sont en temps simulé, et les messages portent l'heure simulée (`simulatedTime`) ; les
intervalles d'envoi restent en secondes réelles. À x10, un camion en route avance d'environ 200 m entre deux positions.

Au démarrage, le simulateur relit le dernier point de référence (`ClockSet`) du topic compacté `clock`, en déduit
l'heure simulée courante (le temps simulé continue pendant l'arrêt), puis publie un nouveau point de référence avec
son facteur ; si le topic est vide, il part de l'heure actuelle. Le log de démarrage dit d'où vient l'heure : `Clock:
resumed` (reprise), `Clock: new` (nouvelle horloge) ou `Clock: followed` (suivie). Avec `--follow-clock`, il lit
l'horloge sans jamais publier dessus et en suit la vitesse : c'est le mode des flottes d'essai et des tests.

La flotte est déterministe : même graine, même flotte. Le comportement d'un camion est caché derrière l'interface
`TruckBehaviour` (`src/simulator/behaviour.py`), et le calcul du trajet derrière `Route` et `RouteCalculator`
(`src/simulator/routes.py`) : les trajets routiers précalculés (`road_routes.py`, `data/routes.json`, recalculés par `just routes`) l'implémentent, et le conducteur qui exécute ses missions s'y branchera.

```bash
uv run simulator                                # 20 camions, Kafka sur localhost:9092
uv run simulator --id-prefix essai --fleet-size 3 --follow-clock  # flotte d'essai, à côté de celle de `just up`
uv run simulator --seed 7                       # une autre flotte (graine 42 par défaut)
uv run simulator --time-factor 10              # horloge simulée dix fois plus rapide (1 par défaut)
uv run simulator --parked-interval 2            # intervalle d'envoi d'un camion garé, en secondes (10 par défaut)
uv run pytest                                   # tests
uv run datamodel-codegen                        # régénère src/simulator/generated/ depuis contracts/schemas (à commiter)
```

Options : `--fleet-size`, `--id-prefix`, `--seed`, `--driving-interval` (1 s), `--parked-interval` (10 s),
`--time-factor` (1), `--follow-clock`, `--clock-topic` (`clock`), `--bootstrap-servers`.

Les modèles de messages (`src/simulator/generated/`) sont générés depuis `contracts/schemas` : ne pas les modifier à la main.
