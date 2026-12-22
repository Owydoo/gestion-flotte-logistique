# Gestion de flotte logistique

Projet de gestion d'une flotte de véhicules logistiques : suivi des véhicules, des chauffeurs, des tournées et de la maintenance.

## État

Le squelette de bout en bout est en cours : un camion simulé fait l'aller-retour entre Lyon et Grenoble et publie
sa position dans Kafka toutes les secondes ; le module Suivi du back-end l'enregistre, l'expose en REST et la pousse
en temps réel (flux SSE) ; l'application web déplace le camion sur la carte sans rechargement.

- [Vision et périmètre](docs/01-vision.md)
- [Event Storming](docs/02-evenements.md)
- [Architecture technique](docs/03-architecture.md)
- [Contrats des messages Kafka](contracts/README.md)

## Prérequis

- Docker (ici avec Colima) et Docker Compose ;
- JDK 25 (par exemple `brew install openjdk@25`) ;
- [uv](https://docs.astral.sh/uv/) (il installe lui-même Python 3.15) ;
- Node.js 24 et npm.

## Lancer l'ensemble à la main

Dans quatre terminaux, depuis la racine du dépôt :

```bash
# 1. Infrastructure : Kafka (KRaft) sur localhost:9092, PostgreSQL sur localhost:5432 (base, utilisateur et mot de passe : fleet)
docker compose up -d --wait

# 2. Back-end (Spring Boot) sur http://localhost:8080
cd backend
export JAVA_HOME=/opt/homebrew/opt/openjdk@25/libexec/openjdk.jdk/Contents/Home   # si le JDK par défaut n'est pas le 25
./gradlew bootRun

# 3. Simulateur : truck-001 roule entre Lyon et Grenoble à 70 km/h et publie sa position toutes les secondes
cd simulator
uv run simulator

# 4. Application web sur http://localhost:4200
cd web
npm install
npm start
```

Vérifier que la position arrive : `curl http://localhost:8080/api/tracking/positions`.
Suivre le flux temps réel : `curl -N http://localhost:8080/api/tracking/positions/stream`
(un événement `positions` environ chaque seconde, avec les camions qui ont bougé).

Tout arrêter : `Ctrl+C` dans les terminaux du back-end, du simulateur et de l'application web, puis `docker compose down`
(ajouter `-v` pour effacer aussi les données PostgreSQL).

## Lancer les tests

```bash
cd backend && ./gradlew build          # domaine (JUnit 5, MockK), ArchUnit, intégration (Testcontainers : Docker doit tourner)
cd simulator && uv run pytest          # trajets et déplacement, messages conformes aux JSON Schema de contracts/, code généré à jour
cd web && npm test -- --watch=false    # tests unitaires Angular (Vitest)
```

## Régénérer le code des contrats

Les modèles de messages sont générés depuis les JSON Schema de [`contracts/`](contracts/README.md) :

```bash
cd simulator && uv run datamodel-codegen   # modèles Pydantic du simulateur (code commité : commiter le résultat)
cd backend && ./gradlew generate           # data classes Kotlin (dans build/, aussi faites à chaque build)
```

Testcontainers et Colima : si `DOCKER_HOST` n'est pas défini et que le socket `~/.colima/default/docker.sock` existe,
la tâche Gradle `test` définit elle-même `DOCKER_HOST` et `TESTCONTAINERS_DOCKER_SOCKET_OVERRIDE=/var/run/docker.sock`.
Avec un autre Docker, définir ces variables soi-même si besoin.

## Démarrer une session Claude

```bash
cd ~/Documents/work/gestion-flotte-logistique
claude
```
