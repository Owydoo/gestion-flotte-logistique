# Fonctionnement du projet

Ce guide explique comment les briques du projet travaillent ensemble aujourd'hui, en suivant le trajet d'une position de camion, du simulateur jusqu'à la carte. Pour l'architecture cible et les décisions, voir [03-architecture.md](../03-architecture.md) ; pour lancer et piloter le projet, voir le [poste de pilotage](poste-de-pilotage.md).

> **État** : le [squelette de bout en bout](../features/squelette-bout-en-bout.md) et la [flotte simulée](../features/flotte-simulee.md) sont en place. Vingt camions, `truck-001` à `truck-020`, circulent sur les routes entre une quarantaine de villes françaises, avec une horloge simulée accélérée (x10 dans `just up`). Seul le module Suivi (`tracking`) du back-end existe ; les modules Flotte et Commandes et le parcours des commandes viendront ensuite.

## Les briques

```mermaid
flowchart LR
    subgraph MACHINE[Applications lancées sur la machine]
        SIM[Simulateur<br/>Python]
        subgraph BACK[Back-end — Spring Boot + Kotlin]
            TRK[Module Suivi<br/>tracking]
        end
        WEB[Application web<br/>Angular + MapLibre]
    end

    subgraph DOCKER[Infrastructure — Docker Compose]
        KAFKA[(Kafka<br/>tracking.positions)]
        PG[(PostgreSQL<br/>schéma tracking)]
        KUI[Kafka UI]
    end

    CONTRACTS[/"contracts/<br/>AsyncAPI + JSON Schema"/]
    E2E[Tests e2e<br/>pytest]

    SIM -- TruckPositionReported<br/>1 par seconde --> KAFKA
    KAFKA --> TRK
    TRK -- dernière position --> PG
    TRK -- REST : état initial --> WEB
    TRK -- SSE : positions changées<br/>1 lot par seconde --> WEB
    KUI -. lit les topics .-> KAFKA
    CONTRACTS -. modèles générés .-> SIM
    CONTRACTS -. modèles générés .-> TRK
    E2E -. publie et vérifie .-> KAFKA
    E2E -. vérifie REST et SSE .-> TRK
```

| Brique | Dossier | Rôle aujourd'hui |
|---|---|---|
| Contrats | `contracts/` | Décrivent les messages Kafka (AsyncAPI, JSON Schema). Source de vérité : le code des messages est généré depuis ces fichiers. |
| Simulateur | `simulator/` | Joue le monde extérieur : une flotte de 20 camions (`truck-001` à `truck-020`) qui circulent au hasard entre villes françaises voisines, et publient leur position toutes les secondes en route, toutes les 10 secondes à l'arrêt (secondes réelles) ; leur horloge simulée va dix fois plus vite que le temps réel dans `just up`. |
| Kafka | `compose.yaml` | Transporte les messages. Topic `tracking.positions`, clé = identifiant du camion. |
| Back-end | `backend/` | Module Suivi : reçoit les positions, garde la dernière de chaque camion, les sert en REST et en temps réel (SSE). |
| PostgreSQL | `compose.yaml` | Stocke la dernière position de chaque camion (schéma `tracking`, table `truck_position`). |
| Application web | `web/` | Carte de France : charge l'état par REST, puis suit le flux SSE et déplace les camions. |
| Kafka UI | `compose.yaml` | Interface web pour explorer les topics et les messages (<http://localhost:8081>). |
| Tests e2e | `e2e/` | Vérifient le back-end et les échanges de données en boîte noire, sur l'environnement lancé. |
| Poste de pilotage | `process-compose.yaml`, `justfile` | Lance tout dans l'ordre et donne accès aux logs et aux outils, au clavier. |

## Le trajet d'une position

```mermaid
sequenceDiagram
    autonumber
    participant SIM as Simulateur
    participant K as Kafka
    participant C as Back-end<br/>consommateur Kafka
    participant S as Back-end<br/>TrackingService
    participant DB as PostgreSQL
    participant B as Back-end<br/>diffuseur SSE
    participant W as Application web

    W->>B: GET /api/tracking/positions (état initial)
    W->>B: GET /api/tracking/positions/stream (flux SSE ouvert)
    loop chaque seconde
        SIM->>K: TruckPositionReported (clé truck-001)
        K->>C: message JSON
        C->>S: ReportTruckPosition (port d'entrée)
        S->>DB: enregistre la dernière position
        S->>S: note le camion comme « changé »
    end
    loop chaque seconde
        B->>S: TakeChangedPositions
        S-->>B: positions changées (au plus une par camion)
        B->>W: événement « positions »
        W->>W: met à jour la carte
    end
```

### 1. Le simulateur publie la position

- `simulator/src/simulator/fleet.py` génère la flotte au démarrage, de façon déterministe (graine fixe par défaut) : chaque camion part d'une ville tirée parmi la quarantaine de `simulator/src/simulator/data/cities.json`, la moitié déjà en route. Ensuite, chacun circule au hasard (`Wandering`) : garé de 30 min à 2 h, puis 70 km/h vers une ville voisine (à moins de 300 km), sur la route : les trajets sont précalculés une fois depuis OSRM (`just routes`) et lus depuis `data/routes.json`, sans appel réseau. Le comportement d'un camion (où il est, s'il roule) est caché derrière l'interface `TruckBehaviour` (`behaviour.py`), et le calcul de trajet derrière `Route` et `RouteCalculator` (`routes.py`).
- `simulator/src/simulator/clock.py` donne l'heure simulée : un point de référence (heure simulée, instant réel) et une vitesse (`--time-factor`, 1 par défaut, 10 dans `just up`). Le comportement des camions avance selon cette heure ; à x10, une heure garée dure six minutes réelles et un camion en route avance d'environ 200 m par seconde réelle.
- Au démarrage, le simulateur relit le dernier point de référence (`ClockSet`, « HorlogeRéglée ») dans le topic compacté `clock`, en déduit l'heure simulée courante, puis publie le sien. L'heure simulée reprend donc là où elle en serait si le simulateur ne s'était pas arrêté : sans cela, après un redémarrage, le back-end ignorerait les nouvelles positions, plus anciennes que celles en base, et la flotte resterait figée. Les flottes d'essai et les tests de bout en bout lancent le simulateur avec `--follow-clock` : ils suivent cette horloge sans jamais la changer.
- `simulator/src/simulator/schedule.py` dit quels camions doivent publier : toutes les 10 secondes pour un camion garé, toutes les secondes en route, avec des envois décalés d'un camion à l'autre ; le rythme change dès qu'un camion part ou arrive.
- `simulator/src/simulator/messages.py` construit le message avec les modèles Pydantic **générés** depuis `contracts/` (`simulator/src/simulator/generated/`).
- `simulator/src/simulator/main.py` fait tourner une seule boucle, avec un seul producteur Kafka pour toute la flotte : il publie les positions dues dans le topic `tracking.positions`, avec l'identifiant du camion comme clé.

Exemple de message, tel que l'affiche `just tail` :

```json
{
  "type": "TruckPositionReported",
  "version": 1,
  "id": "dc6caa27-96e3-4f07-85a4-0dd1f5eec9c6",
  "simulatedTime": "2026-12-22T12:32:32.150136Z",
  "data": {
    "truckId": "truck-001",
    "latitude": 45.73567812768755,
    "longitude": 4.866680785243039
  }
}
```

Tous les messages ont la même enveloppe (`type`, `version`, `id`, `simulatedTime`, `data`). `simulatedTime` contient l'heure simulée de l'horloge du simulateur, au moment de l'état publié : dans `just up`, elle avance dix fois plus vite que l'heure réelle, et elle continue d'avancer pendant que le simulateur est arrêté. Le topic `clock` porte le point de référence de cette horloge (`ClockSet`), relu par le simulateur à son démarrage ; le back-end ne le lit pas encore.

### 2. Le back-end reçoit et enregistre la position

Le back-end suit l'**architecture hexagonale** : le métier est au centre, sans dépendre d'aucun framework, et les technologies (Kafka, REST, SSE, JPA) sont branchées autour par des adaptateurs.

```
backend/src/main/kotlin/com/fleetlogistics/tracking/
├── domain/        TruckId, GeoPosition, TruckTracking (agrégat)
├── application/   ports d'entrée (ReportTruckPosition, ListLatestPositions, TakeChangedPositions),
│                  port de sortie (TruckTrackingRepository), TrackingService, ChangedPositions
└── adapters/
    ├── inbound/   kafka/ (TruckPositionConsumer), rest/ (TruckPositionController), sse/ (flux temps réel)
    ├── outbound/  persistence/ (entité et dépôt JPA)
    └── TrackingConfiguration.kt (assemblage Spring)
```

- **`adapters/inbound/kafka/TruckPositionConsumer`** lit le message, vérifie son type et sa version, et le désérialise avec les classes Kotlin **générées** depuis `contracts/` (package `com.fleetlogistics.contracts`). Il appelle le port d'entrée `ReportTruckPosition`.
- **`application/TrackingService`** applique les règles du domaine (`TruckTracking`) : une position plus ancienne que la dernière connue est ignorée. Il enregistre la position par le port de sortie `TruckTrackingRepository`, puis note le camion comme « changé » dans `ChangedPositions` si sa position a bougé.
- **`adapters/outbound/persistence`** implémente ce port avec Spring Data JPA : une ligne par camion dans `tracking.truck_position`, créée par la migration Flyway `V1__create_truck_position.sql`.

Des tests **ArchUnit** vérifient à chaque build que ces règles de dépendance sont respectées (le domaine ne dépend ni de Spring, ni de JPA, ni de Kafka ; seuls les adaptateurs Kafka utilisent les classes générées…).

### 3. Le back-end pousse les positions vers la carte

- **REST**, pour l'état initial : `GET /api/tracking/positions` renvoie la dernière position de chaque camion.

  ```json
  [{"truckId":"truck-001","latitude":45.7546,"longitude":4.8369,"reportedAt":"2026-12-22T12:29:51.149545Z"}]
  ```

- **SSE**, pour le temps réel : `GET /api/tracking/positions/stream`. Une fois par seconde, `adapters/inbound/sse/PositionStreamBroadcaster` demande les positions changées (`TakeChangedPositions`) et les envoie à tous les navigateurs connectés, dans un événement `positions` :

  ```
  event:positions
  data: [{"truckId":"truck-001","latitude":45.7356,"longitude":4.8666,"reportedAt":"2026-12-22T12:32:32.150136Z"}]
  ```

  Regrouper les mises à jour évite d'envoyer chaque message Kafka au navigateur : avec des milliers de camions, la carte ne reçoit qu'un lot par seconde, avec au plus une position par camion. Après 15 s sans changement, un commentaire garde la connexion ouverte.

### 4. L'application web affiche les camions

- `web/src/app/tracking/truck-positions.service.ts` charge l'état initial par REST, puis s'abonne au flux SSE (`server-sent-events.ts` enveloppe `EventSource` dans un Observable RxJS). Il fusionne les deux et expose le résultat en **signals** Angular : `positions`, `live` (« En direct » / « Hors ligne ») et `error`.
- En cas de coupure, le service rouvre le flux après 3 s, puis recharge l'état complet par REST.
- `web/src/app/map/fleet-map.ts` affiche la carte **MapLibre GL** avec le fond **OpenFreeMap** et dessine les camions dans un calque GeoJSON, mis à jour à chaque changement des positions.
- Le serveur de développement Angular relaie `/api` vers le back-end (`web/proxy.conf.json`) : le navigateur ne parle qu'au port 4200.

![Carte de l'application web, en direct (capture du squelette de bout en bout, avec un seul camion)](../images/carte-web.jpg)

> MapLibre décode les tuiles vectorielles et le GeoJSON dans un *web worker* (`maplibre-gl-worker.mjs`), copié comme asset par `angular.json` et déclaré avec `setWorkerUrl`. Sans lui, la carte n'affiche que le relief, sans routes ni camions.

## Les contrats, source de vérité des messages

```mermaid
flowchart LR
    SCHEMAS[/"contracts/schemas<br/>JSON Schema"/] -- uv run datamodel-codegen --> PY[Modèles Pydantic<br/>simulator/generated/<br/>commités]
    SCHEMAS -- ./gradlew generate<br/>à chaque build --> KT[Data classes Kotlin<br/>backend/build/<br/>non commitées]
    PY --> SIM[Simulateur]
    PY --> E2E[Tests e2e]
    KT --> CONS[Adaptateur Kafka<br/>du back-end]
```

- On modifie toujours les **schémas** dans `contracts/`, jamais le code généré. `just contracts` régénère les deux côtés.
- Des **tests de contrat** vérifient, côté Python et côté Kotlin, que les messages réellement produits respectent les schémas. Ajouter un champ obligatoire sans mettre à jour le code fait échouer la compilation ou les tests.
- Le détail est dans [contracts/README.md](../../contracts/README.md).

## Les tests

| Niveau | Où | Lancement | Ce qui est vérifié |
|---|---|---|---|
| Domaine et application | `backend/src/test` | `just test` | Règles métier et service, en Kotlin pur (JUnit 5, MockK). |
| Architecture | `ArchitectureTest` | `just test` | Règles de l'hexagonal, usage des classes générées (ArchUnit). |
| Intégration | `backend/src/test` | `just test` | Kafka → base → REST, et Kafka → SSE, avec de vrais conteneurs (Testcontainers). |
| Contrats | back-end et simulateur | `just test` | Messages conformes aux JSON Schema ; code Python généré à jour. |
| Simulateur | `simulator/tests` | `just test` | Trajets, déplacement, construction des messages, options. |
| Web | `web/src/**/*.spec.ts` | `just test` | Service temps réel (flux simulé, reconnexion), conversion en GeoJSON. |
| Bout en bout | `e2e/tests` | `just e2e` | Sur l'environnement lancé : une position publiée dans Kafka ressort par REST et par SSE ; le vrai simulateur fonctionne. |

Les tests de bout en bout publient des camions `e2e-<uuid>`, qui restent en base et apparaissent sur la carte. `docker compose down -v` efface les données.
