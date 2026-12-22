# Gestion de flotte logistique

Projet de gestion d'une flotte de véhicules logistiques : suivi des véhicules, des chauffeurs, des tournées et de la maintenance.

## État

Le squelette de bout en bout est en cours : un camion simulé, garé à Lyon, publie sa position dans Kafka ;
le module Suivi du back-end l'enregistre et l'expose en REST ; l'application web l'affiche sur la carte.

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

# 3. Simulateur : publie la position de truck-001 toutes les 10 s
cd simulator
uv run simulator

# 4. Application web sur http://localhost:4200
cd web
npm install
npm start
```

Vérifier que la position arrive : `curl http://localhost:8080/api/tracking/positions`.

Tout arrêter : `Ctrl+C` dans les terminaux du back-end, du simulateur et de l'application web, puis `docker compose down`
(ajouter `-v` pour effacer aussi les données PostgreSQL).

## Lancer les tests

```bash
cd backend && ./gradlew build          # domaine (JUnit 5, MockK), ArchUnit, intégration (Testcontainers : Docker doit tourner)
cd simulator && uv run pytest          # construction des messages et conformité au JSON Schema de contracts/
cd web && npm test -- --watch=false    # tests unitaires Angular (Vitest)
```

Testcontainers et Colima : si `DOCKER_HOST` n'est pas défini et que le socket `~/.colima/default/docker.sock` existe,
la tâche Gradle `test` définit elle-même `DOCKER_HOST` et `TESTCONTAINERS_DOCKER_SOCKET_OVERRIDE=/var/run/docker.sock`.
Avec un autre Docker, définir ces variables soi-même si besoin.

## Démarrer une session Claude

```bash
cd ~/Documents/work/gestion-flotte-logistique
claude
```
