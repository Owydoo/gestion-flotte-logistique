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
- Node.js 24 et npm ;
- [just](https://just.systems/) (commandes du projet), [process-compose](https://f1bonacc1.github.io/process-compose/)
  (poste de pilotage), [kcat](https://github.com/edenhill/kcat) et [jq](https://jqlang.org/) (suivre un topic Kafka) :
  `brew install just f1bonacc1/tap/process-compose kcat jq`.

**JDK 25** : le back-end est lancé avec le `JAVA_HOME` du shell s'il est défini, sinon avec le chemin Homebrew
`/opt/homebrew/opt/openjdk@25/libexec/openjdk.jdk/Contents/Home` (valeur par défaut écrite dans le `justfile` et dans
`process-compose.yaml`). Si le JDK 25 est ailleurs, ou si le `JAVA_HOME` du shell pointe vers un autre JDK :
`JAVA_HOME=/chemin/vers/jdk-25 just up`.

## Lancer le projet

```bash
just up
```

`just up` ouvre l'interface terminal de process-compose et lance, dans l'ordre :

1. `infrastructure` : Docker Compose démarre Kafka (KRaft, `localhost:9092`), PostgreSQL (`localhost:5432`, base,
   utilisateur et mot de passe : `fleet`) et Kafka UI (<http://localhost:8081>) ;
2. `backend` : le back-end Spring Boot sur <http://localhost:8080>, une fois Kafka et PostgreSQL prêts ;
3. `simulator` et `web` : le simulateur (truck-001 roule entre Lyon et Grenoble et publie sa position toutes les
   secondes) et l'application web sur <http://localhost:4200>, une fois le back-end prêt.

D'autres processus se lancent à la demande depuis l'interface (sélectionner, puis `F7`) :

| Processus | Effet |
|---|---|
| `tail-positions` | Affiche en direct les messages du topic `tracking.positions` (kcat et jq). |
| `kafka-ui` | Ouvre Kafka UI dans le navigateur. |
| `tests` | Lance les tests du back-end, du simulateur et de l'application web. |
| `e2e-tests` | Lance les tests de bout en bout sur l'environnement en cours. |
| `contracts` | Régénère le code Python et Kotlin depuis `contracts/`. |

Raccourcis utiles de process-compose (version 1.130, rappelés en bas de l'interface) :

| Touche | Action |
|---|---|
| `↑` / `↓` | Choisir un processus ; ses logs s'affichent à droite. |
| `F7` / `F9` | Démarrer / arrêter le processus sélectionné. |
| `Ctrl+R` | Redémarrer le processus sélectionné (par exemple le back-end après une modification). |
| `F4` | Logs en plein écran ou en demi-écran. |
| `F5` / `F6` | Suivi automatique des logs / retour à la ligne. |
| `:` | Palette de commandes. |
| `F10` | Tout arrêter et quitter (l'infrastructure est arrêtée par `docker compose down`). |

L'API de process-compose écoute sur le port 8090 (réglé dans `.pc_env`), car son port par défaut, 8080, est celui du
back-end. Elle permet de piloter l'ensemble depuis un autre terminal, par exemple
`process-compose process restart backend` ou `process-compose process logs backend`.

## Commandes du projet

`just` seul liste les commandes :

| Commande | Effet |
|---|---|
| `just up` | Ouvre l'interface process-compose et lance tout. |
| `just down` | Arrête les applications et l'infrastructure (les données PostgreSQL sont gardées). |
| `just kafka` | Ouvre Kafka UI (<http://localhost:8081>) dans le navigateur. |
| `just tail [topic]` | Suit un topic en direct sans l'interface (par défaut `tracking.positions`) ; les arguments suivants vont à kcat, par exemple `just tail tracking.positions -c 5`. |
| `just test` | Lance tous les tests (sauf ceux de bout en bout). |
| `just e2e` | Lance les tests de bout en bout sur l'environnement en cours ; les arguments suivants vont à pytest, par exemple `just e2e -v`. |
| `just contracts` | Régénère le code des contrats. |

Vérifier que la position arrive : `curl http://localhost:8080/api/tracking/positions`.
Suivre le flux temps réel : `curl -N http://localhost:8080/api/tracking/positions/stream`
(un événement `positions` environ chaque seconde, avec les camions qui ont bougé).

## Tests

`just test` lance, dans l'ordre :

```bash
cd backend && ./gradlew check          # domaine (JUnit 5, MockK), ArchUnit, intégration (Testcontainers : Docker doit tourner)
cd simulator && uv run pytest          # trajets et déplacement, messages conformes aux JSON Schema de contracts/, code généré à jour
cd web && npm test -- --watch=false    # tests unitaires Angular (Vitest)
```

Testcontainers et Colima : si `DOCKER_HOST` n'est pas défini et que le socket `~/.colima/default/docker.sock` existe,
la tâche Gradle `test` définit elle-même `DOCKER_HOST` et `TESTCONTAINERS_DOCKER_SOCKET_OVERRIDE=/var/run/docker.sock`.
Avec un autre Docker, définir ces variables soi-même si besoin.

### Tests de bout en bout

Les tests de [`e2e/`](e2e/README.md) (pytest, sans navigateur) vérifient le back-end et les échanges de données en
boîte noire, **sur l'environnement en cours** : ils ne font pas partie de `just test`. Pour les lancer :

1. lancer l'environnement avec `just up` (au moins `infrastructure` et `backend` prêts) ;
2. dans un autre terminal, `just e2e` (ou `just e2e -v` pour le détail), ou, dans l'interface process-compose,
   sélectionner `e2e-tests` puis `F7` (résultat dans le panneau des logs).

Les tests publient eux-mêmes des `TruckPositionReported` dans Kafka (camions `e2e-<uuid>`, un par test) et vérifient
qu'elles ressortent par l'API REST et par le flux SSE ; un test de fumée lance aussi le vrai simulateur quelques
secondes, pour un camion à lui, à côté de celui de `just up`. Si le back-end ou Kafka ne répond pas, `just e2e`
s'arrête en quelques secondes avec un message qui dit quoi lancer. Autre environnement : variables
`E2E_BACKEND_URL` (par défaut `http://localhost:8080`) et `E2E_KAFKA_BOOTSTRAP_SERVERS` (par défaut `localhost:9092`).

## Régénérer le code des contrats

Les modèles de messages sont générés depuis les JSON Schema de [`contracts/`](contracts/README.md). `just contracts` lance :

```bash
cd simulator && uv run datamodel-codegen   # modèles Pydantic du simulateur (code commité : commiter le résultat)
cd backend && ./gradlew generate           # data classes Kotlin (dans build/, aussi faites à chaque build)
```

## Annexe : lancer à la main, sans process-compose

```bash
docker compose up -d --wait                       # infrastructure
cd backend && JAVA_HOME=/opt/homebrew/opt/openjdk@25/libexec/openjdk.jdk/Contents/Home ./gradlew bootRun
cd simulator && uv run simulator
cd web && npm install && npm start
```

Chaque application dans son terminal ; `Ctrl+C` pour l'arrêter, puis `docker compose down`
(ajouter `-v` pour effacer aussi les données PostgreSQL).

## Démarrer une session Claude

```bash
cd ~/Documents/work/gestion-flotte-logistique
claude
```
