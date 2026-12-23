# Simulateur — repères pour Claude

Python 3.15, géré avec `uv`. Joue le monde extérieur : aujourd'hui, une flotte de 20 camions (`truck-001` à `truck-020`), chacun garé dans une ville française, publie ses positions dans `tracking.positions` (clé = identifiant du camion), toutes les 10 secondes réelles. Un seul processus, un seul producteur Kafka. À terme : camions qui circulent, horloge simulée, commandes et conducteurs (voir `docs/03-architecture.md`).

## Structure

- `src/simulator/main.py` : point d'entrée, couche fine (options, assemblage, boucle de publication, arrêt propre).
- `src/simulator/cities.py` : villes et voisines (< 300 km), lues depuis `src/simulator/data/cities.json` (fichier de données versionné, livré avec le paquet).
- `src/simulator/geo.py` : `GeoPoint` et distance à vol d'oiseau.
- `src/simulator/behaviour.py` : comportement d'un camion (`TruckBehaviour` : position et « roule ou non » à une heure simulée) ; aujourd'hui `Parked`.
- `src/simulator/fleet.py` : génération déterministe de la flotte (villes de départ tirées sans remise, un générateur aléatoire par camion dérivé de la graine et du rang).
- `src/simulator/schedule.py` : planification des envois en temps réel (1 s en route, 10 s garé, envois décalés, sans dérive).
- `src/simulator/routes.py` : trajets (`Route`, `RouteCalculator`), en ligne droite pour l'instant.
- `src/simulator/messages.py` : construction des messages à partir des modèles générés.
- `src/simulator/generated/` : modèles Pydantic **générés** depuis `contracts/schemas`. Ne pas les modifier à la main.

## Options

`--fleet-size` (20), `--id-prefix` (`truck`), `--seed` (42 : même graine, même flotte), `--driving-interval` (1.0 s), `--parked-interval` (10.0 s), `--bootstrap-servers` (`localhost:9092`).

## Commandes

- `uv run pytest` : tests, dont `test_generated_models_are_up_to_date`, qui échoue si `generated/` n'est plus à jour. Le temps y est toujours injecté : aucun test n'attend.
- `uv run datamodel-codegen` : régénère `generated/` après une modification de `contracts/schemas` (ou `just contracts` à la racine, qui régénère aussi le Kotlin). Le code généré est commité.
- `uv run simulator --id-prefix essai --fleet-size 3` : une petite flotte d'essai à côté de l'environnement en cours.

## Pièges connus

- Dans l'environnement `just up`, le simulateur tourne déjà avec `truck-001…020` : pour essayer, lancer une flotte avec un autre préfixe, par exemple `uv run simulator --id-prefix essai --fleet-size 3`, plutôt que de l'arrêter. Avec le même préfixe, les deux simulateurs publieraient pour les mêmes camions.
- `localhost` est d'abord résolu en IPv6 (`::1`), que Colima ne sert pas : la première connexion à Kafka prend quelques secondes. `broker.address.family: v4` dans la configuration du producteur l'évite (déjà fait dans `main.py`, `e2e/` et `just tail`).
- Appeler `producer.poll(0)` après chaque `produce`, et `flush()` à l'arrêt (SIGTERM), sinon des messages restent en attente.
- Le flux SSE du back-end ne pousse que les positions qui ont changé : un camion garé n'y apparaît qu'à sa première position, même s'il publie toutes les 10 s.
