# Simulateur — repères pour Claude

Python 3.15, géré avec `uv`. Joue le monde extérieur : aujourd'hui, une flotte de 20 camions (`truck-001` à `truck-020`), qui circulent au hasard entre villes françaises voisines (garés 30 min à 2 h, puis 70 km/h sur la route, le long de trajets précalculés depuis OSRM ; la moitié en route au démarrage), publie ses positions dans `tracking.positions` (clé = identifiant du camion), toutes les secondes réelles en route et toutes les 10 secondes à l'arrêt. Un seul processus, un seul producteur Kafka. Une horloge simulée (`--time-factor`, x1 par défaut, x10 dans `just up`) : le comportement des camions et `simulatedTime` suivent l'heure simulée, les intervalles d'envoi restent en secondes réelles. Son point de référence (`ClockSet`, « HorlogeRéglée ») est relu au démarrage dans le topic compacté `clock`, puis republié : l'heure simulée reprend au redémarrage (le temps continue pendant l'arrêt). À terme : commandes et conducteurs (voir `docs/03-architecture.md`).

## Structure

- `src/simulator/main.py` : point d'entrée, couche fine (options, assemblage, boucle de publication, arrêt propre).
- `src/simulator/cities.py` : villes et voisines (< 300 km), lues depuis `src/simulator/data/cities.json` (fichier de données versionné, livré avec le paquet).
- `src/simulator/clock.py` : l'horloge simulée, en code pur : `ClockReference` (point de référence en heure murale UTC + vitesse), `resume` (calcul de reprise), `start_clock` (reprise ou suivi au démarrage, via l'interface `ClockStore`), `SimulationClock` (heure simulée courante ; heure murale injectable, ne recule jamais).
- `src/simulator/clock_topic.py` : `KafkaClockStore`, l'implémentation Kafka de `ClockStore` (crée le topic compacté s'il manque, lit le dernier message par les watermarks, publie avec la clé `simulation`). Fine : la logique est dans `clock.py`, testée avec un faux magasin en mémoire.
- `src/simulator/geo.py` : `GeoPoint` et distance à vol d'oiseau.
- `src/simulator/behaviour.py` : comportement d'un camion (`TruckBehaviour` : position et « roule ou non » à une heure simulée) ; `Wandering` (circule au hasard entre voisines, tirages paresseux depuis le générateur du camion), et `Parked` (garé pour toujours, utile aux tests).
- `src/simulator/fleet.py` : génération déterministe de la flotte (villes de départ tirées sans remise, camions de rang impair en route au démarrage, un générateur aléatoire par camion dérivé de la graine et du rang).
- `src/simulator/schedule.py` : planification des envois en temps réel (1 s en route, 10 s garé, envois décalés, sans dérive).
- `src/simulator/routes.py` : trajets (`Route`, `RouteCalculator`) et la ligne droite (`--routes straight`).
- `src/simulator/road_routes.py` : trajets routiers précalculés (`PrecomputedRouteCalculator`, décodage des polylignes, retour = aller inversé), lus depuis `src/simulator/data/routes.json` ; refus de démarrer s'il manque une paire de voisines.
- `src/simulator/osrm.py` : script de calcul des trajets (`just routes`), qui interroge la démo publique d'OSRM ; lancé à la main seulement.
- `src/simulator/messages.py` : construction des messages à partir des modèles générés.
- `src/simulator/generated/` : modèles Pydantic **générés** depuis `contracts/schemas`. Ne pas les modifier à la main.

## Options

`--fleet-size` (20), `--id-prefix` (`truck`), `--seed` (42 : même graine, même flotte), `--driving-interval` (1.0 s), `--parked-interval` (10.0 s), `--time-factor` (1.0 : temps réel ; 10 dans `just up` ; strictement positif), `--routes` (`road` : trajets précalculés ; `straight` : ligne droite), `--follow-clock` (lit l'horloge du topic sans jamais publier, et en suit la vitesse ; `--time-factor` ne sert que si le topic est vide), `--clock-topic` (`clock` ; un autre topic isole l'horloge d'un test), `--bootstrap-servers` (`localhost:9092`).

## Commandes

- `uv run pytest` : tests, dont `test_generated_models_are_up_to_date`, qui échoue si `generated/` n'est plus à jour. Le temps y est toujours injecté : aucun test n'attend.
- `uv run datamodel-codegen` : régénère `generated/` après une modification de `contracts/schemas` (ou `just contracts` à la racine, qui régénère aussi le Kotlin). Le code généré est commité.
- `uv run simulator --id-prefix essai --fleet-size 3 --follow-clock` : une petite flotte d'essai à côté de l'environnement en cours, qui suit son horloge sans la changer.
- `just routes` (racine) : recalcule les trajets manquants de `routes.json` après une modification de `cities.json` (1 requête par seconde ; les paires déjà présentes ne sont pas redemandées), puis commiter le fichier. `test_the_committed_routes_cover_every_pair_of_neighbours` échoue tant qu'il manque une paire.

## Pièges connus

- Dans l'environnement `just up`, le simulateur tourne déjà avec `truck-001…020` : pour essayer, lancer une flotte avec un autre préfixe **et `--follow-clock`**, par exemple `uv run simulator --id-prefix essai --fleet-size 3 --follow-clock`, plutôt que de l'arrêter. Avec le même préfixe, les deux simulateurs publieraient pour les mêmes camions. Sans `--follow-clock`, la flotte d'essai publierait son horloge dans `clock` (avec son propre facteur) : la flotte de `just up` la reprendrait à son prochain démarrage.
- L'horloge repose sur l'heure murale (`datetime.now(UTC)`), pas sur `time.monotonic()` : c'est ce qui permet de la reprendre d'un processus à l'autre. `SimulationClock.now()` ne recule jamais, même si l'heure murale recule. Le back-end ignore les positions plus anciennes que la dernière connue : une horloge qui repartirait de l'heure actuelle figerait la flotte après un redémarrage (voir « Horloge simulée » dans `docs/03-architecture.md`).
- Si Kafka ne répond pas au démarrage, ou si le dernier message de `clock` ne respecte pas le contrat, le simulateur s'arrête (`ClockTopicError`, `ValidationError`) plutôt que de repartir d'une heure devinée.
- `localhost` est d'abord résolu en IPv6 (`::1`), que Colima ne sert pas : la première connexion à Kafka prend quelques secondes. `broker.address.family: v4` dans la configuration du producteur l'évite (déjà fait dans `main.py`, `e2e/` et `just tail`).
- Appeler `producer.poll(0)` après chaque `produce`, et `flush()` à l'arrêt (SIGTERM), sinon des messages restent en attente.
- `TruckBehaviour.state_at` ne doit jamais être appelé avec une heure antérieure à l'appel précédent : `Wandering` avance ses étapes et ne revient pas en arrière. Dans les tests, parcourir le temps une seule fois, vers l'avant.
- Les intervalles d'envoi sont en secondes **réelles**, les durées des camions (garés 30 min à 2 h, 70 km/h) en temps **simulé** : à x10, un camion en route avance d'environ 200 m entre deux positions. Ne pas mélanger `time.monotonic()` (planification) et `clock.now()` (comportement, messages).
- Ne jamais appeler la démo OSRM depuis les tests ni depuis le simulateur : c'est un service public gratuit, limité à 1 requête par seconde. Les tests de `osrm.py` injectent un faux `fetch`.
- Le flux SSE du back-end ne pousse que les positions qui ont changé : un camion garé n'y apparaît qu'à sa première position, même s'il publie toutes les 10 s.
