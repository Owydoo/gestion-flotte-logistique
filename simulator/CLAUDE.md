# Simulateur — repères pour Claude

Python 3.15, géré avec `uv`. Joue le monde extérieur : aujourd'hui, `truck-001` fait l'aller-retour Lyon–Grenoble et publie sa position dans `tracking.positions` (clé = identifiant du camion). À terme : flotte, commandes, conducteurs et horloge simulée (voir `docs/03-architecture.md`).

## Structure

- `src/simulator/main.py` : point d'entrée et options (`--truck-id`, `--interval`, `--speed`, `--bootstrap-servers`).
- `src/simulator/routes.py` : trajets (`Route`, `RouteCalculator`).
- `src/simulator/messages.py` : construction des messages à partir des modèles générés.
- `src/simulator/generated/` : modèles Pydantic **générés** depuis `contracts/schemas`. Ne pas les modifier à la main.

## Commandes

- `uv run pytest` : tests, dont `test_generated_models_are_up_to_date`, qui échoue si `generated/` n'est plus à jour.
- `uv run datamodel-codegen` : régénère `generated/` après une modification de `contracts/schemas` (ou `just contracts` à la racine, qui régénère aussi le Kotlin). Le code généré est commité.
- `uv run python -m simulator.main --truck-id essai-1 --interval 0.5` : un second camion à côté de l'environnement en cours.

## Pièges connus

- Dans l'environnement `just up`, le simulateur tourne déjà avec `truck-001` : pour essayer, lancer un autre identifiant de camion plutôt que de l'arrêter.
- `localhost` est d'abord résolu en IPv6 (`::1`), que Colima ne sert pas : la première connexion à Kafka prend quelques secondes. Ajouter `broker.address.family: v4` à la configuration du producteur l'évite (déjà fait dans `e2e/` et `just tail`).
- Appeler `producer.poll(0)` après chaque `produce`, et `flush()` à l'arrêt (SIGTERM), sinon des messages restent en attente.
