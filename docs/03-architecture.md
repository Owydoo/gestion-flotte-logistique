# 03 — Architecture technique

> Architecture du [prototype (v1)](01-vision.md#prototype-v1), construite à partir de l'[Event Storming](02-evenements.md).
> Les décisions sont résumées dans le [tableau des décisions](#tableau-des-décisions). Pour changer une décision, mettre à jour sa ligne et noter la date et la raison du changement.

## Vue d'ensemble

```mermaid
flowchart LR
    subgraph SIMU[Simulateur — Python]
        SIM[Conducteurs simulés<br/>flotte, commandes, positions]
        CLK[Horloge simulée]
    end

    KAFKA[(Kafka<br/>messages JSON)]

    subgraph BACK[Back-end — Spring Boot + Kotlin, monolithe modulaire]
        FLO[Module Flotte]
        CMD[Module Commandes]
        SUI[Module Suivi]
    end

    PG[(PostgreSQL<br/>un schéma par module)]
    WEB[Application web — Angular<br/>MapLibre GL + OpenFreeMap]
    EXP((Exploitant))

    SIM -- camions, commandes,<br/>positions, chargé / livré --> KAFKA
    CLK -- HorlogeRéglée --> KAFKA
    KAFKA -- CommandeAffectée --> SIM
    KAFKA <--> FLO & CMD & SUI
    FLO & CMD & SUI --> PG
    SUI -- flux SSE regroupé --> WEB
    WEB -- REST : affecter la commande --> CMD
    EXP --> WEB
```

Tous les échanges entre le simulateur et le back-end, et entre les modules du back-end, passent par Kafka. L'application web ne parle qu'au back-end : REST pour les actions, SSE pour le temps réel.

## Composants

| Composant | Technologies | Rôle |
|---|---|---|
| **Back-end** | Spring Boot, Kotlin, Spring Kafka, Spring Data JPA, Flyway | Logique métier, découpée en trois modules qui communiquent par Kafka. |
| **Simulateur** | Python, géré avec `uv` | Joue le monde extérieur : génère la flotte, les commandes et les positions, joue les conducteurs, détient l'horloge simulée. |
| **Application web** | Angular (composants autonomes, signals), RxJS, MapLibre GL, OpenFreeMap | Interface de l'exploitant : carte temps réel, commande à affecter, détail d'un camion. |
| **Kafka** | Kafka en mode KRaft (sans ZooKeeper) | Transport de tous les messages. |
| **PostgreSQL** | PostgreSQL, sans PostGIS | Stockage, avec un schéma par module. |
| **Contrats** | AsyncAPI, JSON Schema | Source de vérité des messages Kafka, partagée entre Kotlin et Python. |
| **Maquette mobile** | HTML et CSS statiques | Écrans du conducteur, non développés dans le prototype. |

Versions retenues à l'initialisation du projet (2026-12-22), les dernières stables à cette date :

| Outil | Version |
|---|---|
| Java (toolchain Gradle) | 25 (LTS) |
| Kotlin | 2.4.21 |
| Spring Boot | 4.2.1 (Spring Kafka, Spring Data JPA, Flyway gérés par Spring Boot) |
| Gradle (wrapper) | 9.9.4 |
| ArchUnit / MockK | 1.5.1 / 1.14.13 |
| Python | 3.15.3 (installé par `uv`) |
| confluent-kafka (Python) | 2.16.2 |
| Angular | 22.3 (TypeScript 6.0, Vitest 5) |
| MapLibre GL JS | 6.23.1 |
| Node.js / npm | 24.24 / 11.21 |
| Kafka (image `apache/kafka`) | 4.4.0 |
| PostgreSQL (image `postgres`) | 18 |
| Kafka UI (image `ghcr.io/kafbat/kafka-ui`) | 1.5.1 |
| process-compose / just | 1.130.0 / 1.60.0 |

## Back-end

### Monolithe modulaire

Une seule application Spring Boot, découpée en trois modules alignés sur les domaines. Chaque module pourra devenir un microservice ([vision à terme](01-vision.md#évolutions-techniques-envisagées)) sans changer sa logique.

| Module | Responsabilité | Agrégats | Événements émis |
|---|---|---|---|
| **Flotte** | Identité des camions et de leurs conducteurs (données de référence). | Camion | `CamionEnregistré` |
| **Commandes** | Cycle de vie des commandes et des missions, API REST d'affectation. | Commande | `CommandeCréée`, `CommandeAffectée`, `ChargementSignalé`, `LivraisonSignalée` |
| **Suivi** | Dernière position de chaque camion, disponibilité, flux SSE de la carte. | Suivi de camion | `PositionSignalée` |

Règles entre modules :

- Un module ne lit jamais les tables ni les classes internes d'un autre module.
- Les modules ne s'échangent que des événements, par Kafka. Quand un module a besoin de données d'un autre (par exemple, Suivi a besoin du nom du conducteur), il en garde une copie locale, alimentée par les événements.

### Architecture hexagonale

Chaque module suit la même structure :

```
<module>/
├── domain/        # Modèle métier en Kotlin pur : agrégats, règles, événements. Aucune dépendance à Spring, JPA ou Kafka.
├── application/   # Cas d'utilisation et ports (interfaces) d'entrée et de sortie.
└── adapters/
    ├── inbound/   # REST, SSE, consommateurs Kafka.
    └── outbound/  # Persistance JPA, producteurs Kafka.
```

Les dossiers d'adaptateurs s'appellent `inbound` et `outbound` (et non `in` et `out`) parce que `in` est un mot réservé en Kotlin.
Chaque module est un package de l'application unique, sous `com.fleetlogistics` : par exemple `com.fleetlogistics.tracking` pour le module Suivi.
La configuration Spring qui assemble un module (beans des cas d'utilisation, topics) est rangée à la racine de son package `adapters`.

Des **tests ArchUnit** vérifient ces règles à chaque build :

- `domain` ne dépend de rien d'autre que de lui-même (ni Spring, ni JPA, ni Kafka) ;
- `application` ne dépend que de `domain` ;
- seuls les `adapters` dépendent des frameworks ;
- aucun module ne dépend des classes internes d'un autre module.

### Persistance

- **PostgreSQL**, avec un schéma par module (`fleet`, `orders`, `tracking`), nommés en anglais comme le code.
- **Spring Data JPA** : les entités JPA vivent dans `adapters/outbound` et sont distinctes du modèle du domaine. L'adaptateur fait la conversion.
- **Flyway** pour les migrations, rangées par module.
- Seule la **dernière position** de chaque camion est stockée. L'historique reste dans Kafka, le temps de sa durée de conservation.

### Temps réel vers le web

- **SSE** (Server-Sent Events) pour le flux du serveur vers le navigateur : positions, disponibilités, commande à affecter, statut des missions.
- Les mises à jour sont **regroupées** : environ une fois par seconde, le module Suivi envoie seulement les camions qui ont changé.
  - Point d'accès : `GET /api/tracking/positions/stream` (`text/event-stream`). Chaque événement `positions` contient un tableau JSON des camions dont la position a changé depuis l'envoi précédent, au même format que `GET /api/tracking/positions`. Un commentaire est envoyé après 15 s sans changement, pour garder la connexion ouverte.
  - Dans l'hexagone, la couche `application` garde les positions changées (au plus une par camion) et le cas d'utilisation `TakeChangedPositions` les rend une fois par seconde à l'adaptateur d'entrée SSE (`adapters/inbound/sse`), qui les diffuse à tous les navigateurs connectés.
  - Côté web, le service reconnecte le flux après une coupure, puis recharge l'état complet par REST.
- **REST** pour les actions de l'exploitant (affecter la commande) et le chargement initial des données.

## Messages et contrats

### Format

Tous les messages Kafka sont en **JSON**, avec une enveloppe commune :

| Champ | Contenu |
|---|---|
| `type` | Nom de l'événement, par exemple `CommandeAffectee`. |
| `version` | Version du schéma de ce type de message. |
| `id` | Identifiant unique du message. |
| `simulatedTime` | Heure simulée à laquelle le fait a eu lieu. |
| `data` | Contenu propre au type de message. |

La **clé Kafka** est l'identifiant de l'entité concernée (camion ou commande), pour que Kafka garde l'ordre des messages d'une même entité.

### Contrats partagés

- Le dossier `contracts/` est la **source de vérité** : un fichier **AsyncAPI** (YAML) décrit les topics et les messages, et les données sont décrites en **JSON Schema**.
- Le code est **généré** depuis les schémas :
  - côté Python, des modèles Pydantic avec `datamodel-code-generator` (code commité, régénéré par `uv run datamodel-codegen`) ;
  - côté Kotlin, des data classes avec le plugin Gradle `json-kotlin-gradle` (code généré pendant le build, dans `build/`), utilisées uniquement par les adaptateurs Kafka.
- Des **tests de contrat**, des deux côtés, vérifient que les messages réellement produits respectent les schémas (`jsonschema` en Python, `com.networknt:json-schema-validator` en Kotlin).

### Topics (provisoire)

| Topic | Messages | Particularité |
|---|---|---|
| `clock` | `HorlogeRéglée` (`ClockSet` dans le code) | Compacté, une seule partition : seul le dernier réglage compte. Clé fixe : `simulation`. Publié par le simulateur à son démarrage, relu par lui seul pour l'instant. Défini dans `contracts/`. |
| `fleet.trucks` | `CamionEnregistré` | Compacté : la liste des camions reste lisible au démarrage. |
| `orders.events` | `CommandeCréée`, `CommandeAffectée`, `ChargementSignalé`, `LivraisonSignalée` | Clé : identifiant de la commande. |
| `tracking.positions` | `PositionSignalée` (`TruckPositionReported` dans le code) | Le topic le plus chargé. Clé : identifiant du camion. Défini dans `contracts/`. |

Les noms des topics, des événements et du code sont en anglais ; les noms français de l'Event Storming restent ceux de la documentation.
Les noms définitifs seront fixés dans `contracts/`.

## Horloge simulée

- Le **simulateur détient l'horloge**. On la règle par sa configuration ou par une commande en ligne.
- Il ne diffuse pas l'heure en continu, mais un **point de référence** : `HorlogeRéglée` contient l'heure simulée de référence, l'instant réel correspondant et la vitesse (0 = pause).
- Ce message est publié dans le topic compacté `clock`. Chaque composant le lit au démarrage, puis calcule lui-même l'heure simulée courante :
  `heure simulée = heure de référence + (maintenant réel − instant réel de référence) × vitesse`.
- Chaque message porte aussi son heure simulée dans l'enveloppe.
- L'application web affiche l'heure simulée et la vitesse, sans pouvoir les modifier.

> Aujourd'hui (décisions 26 et 27), seul le simulateur lit le topic `clock` ; le back-end et le web ne le lisent pas encore, et il n'y a pas de pause en pratique (la vitesse 0 est prévue par le contrat, mais aucune commande ne la règle).
>
> - Au démarrage, le simulateur relit le dernier `HorlogeRéglée` (`ClockSet` dans le code) du topic `clock`, avec une échéance courte (10 s), et en déduit l'heure simulée courante avec la formule ci-dessus : le temps simulé **continue de s'écouler pendant l'arrêt**, et l'heure simulée ne recule jamais, même après un plantage ou un changement de `--time-factor`. Il publie ensuite un nouveau point de référence : l'heure simulée courante, l'instant réel et son facteur (`--time-factor`, x1 par défaut, x10 dans `just up`). Si le topic est vide, il part de l'heure actuelle (« nouvelle horloge »).
> - L'instant réel de référence est une heure murale UTC, et non une horloge monotone, pour qu'un autre processus, ou le simulateur après un redémarrage, retrouve la même heure simulée.
> - Avec `--follow-clock`, le simulateur lit l'horloge sans jamais publier dessus, et en suit la vitesse ; `--time-factor` ne sert alors que si le topic est vide. C'est le mode des flottes d'essai et des tests de bout en bout, qui ne doivent pas changer l'horloge de la flotte de `just up`. `--clock-topic` choisit un autre topic, pour isoler l'horloge d'un test.
> - Le topic `clock` a une seule partition et est compacté ; le simulateur le crée s'il manque. La clé est fixe (`simulation`) : il n'y a qu'une horloge.
>
> **Piège du redémarrage** : le back-end garde, pour chaque camion, la position la plus récente selon `simulatedTime`, et ignore les plus anciennes. Une horloge qui repartirait de l'heure actuelle à chaque démarrage (comme avant la décision 27) rendrait toutes les nouvelles positions plus anciennes que celles en base : la flotte resterait figée sur la carte jusqu'à ce que la nouvelle heure simulée rattrape l'ancienne, soit à peu près la durée du lancement précédent. Pour la même raison, une flotte d'essai qui publierait sa propre horloge dans `clock` (sans `--follow-clock`) décalerait celle de la flotte de `just up` à son prochain démarrage.

## Simulateur

> Cette section décrit la cible. Aujourd'hui, un seul processus simulateur génère une flotte de 20 camions (`truck-001` à `truck-020`, décision 25), partis chacun de l'une des quarante villes de `simulator/src/simulator/data/cities.json`. Ils circulent au hasard, sans mission : garés dans une ville de 30 min à 2 h, puis en route à 70 km/h, sur la route (trajets précalculés depuis OSRM), vers une ville voisine (à moins de 300 km) tirée au hasard, où ils se garent à leur tour. Au démarrage, la moitié de la flotte (les camions de rang impair) est déjà en route, à un point tiré au hasard de son trajet ; les autres sont garés, avec un temps restant tiré au hasard. Les durées et la vitesse des camions sont en temps simulé, selon l'horloge simulée du simulateur (x1 par défaut, x10 dans `just up`, décision 26), qui reprend au redémarrage là où le temps simulé en est (topic `clock`, décision 27) ; il publie leurs positions toutes les secondes réelles en route et toutes les 10 secondes réelles à l'arrêt, avec des envois décalés, et sans `CamionEnregistré` : le back-end découvre un camion à sa première position.

- **Langage** : Python, géré avec `uv`.
- **Flotte** : le simulateur génère la flotte au démarrage (camions et conducteurs) et publie `CamionEnregistré`. Chaque camion est placé dans une ville.
- **Lieux** : une liste d'environ **40 villes françaises**. Les chargements, les livraisons et les positions de stationnement sont toujours dans ces villes.
- **Villes voisines** : un camion ne roule que d'une ville vers l'une de ses voisines, à moins de 300 km à vol d'oiseau, pour que les trajets durent quelques heures au plus.
- **Trajets précalculés** : les trajets routiers entre villes voisines (235 paires) sont calculés **une seule fois** par `just routes`, à partir du serveur de démonstration public d'OSRM, interrogé lentement (1 requête par seconde, User-Agent générique). Une seule requête par paire : le retour réutilise le tracé de l'aller, inversé. Ils sont stockés dans `simulator/src/simulator/data/routes.json` sous forme de polylignes encodées (géométrie « simplified » d'OSRM), commitées. Le simulateur ne fait aucun appel réseau, et refuse de démarrer s'il manque le trajet d'une paire de voisines. Le calcul de trajet est caché derrière l'interface `RouteCalculator` (`--routes straight` garde la ligne droite), pour pouvoir brancher plus tard un moteur d'itinéraire.
- **Camions sans mission** : ils restent garés dans leur ville et envoient leur position **toutes les 10 secondes réelles**. Un camion en mission envoie sa position **toutes les secondes réelles**.
- **Commandes** : une commande est générée au démarrage, puis une nouvelle à chaque `CommandeAffectée`.
- **Conducteurs** : à la réception de `CommandeAffectée`, le camion roule vers le point de chargement, signale « chargé », roule vers le point de livraison, puis signale « livré ».

## Application web

- **Angular**, avec des composants autonomes.
- **État** : des services qui exposent des **signals**. Le flux SSE est consommé avec RxJS, puis converti en signals.
- **Carte** : **MapLibre GL** (rendu WebGL, adapté à des milliers de camions), avec le fond de carte **OpenFreeMap** (tuiles OpenStreetMap, sans clé). Les camions sont dessinés dans un calque GeoJSON mis à jour par le flux SSE.

## Organisation du dépôt

Un dépôt unique (monorepo) :

```
gestion-flotte-logistique/
├── contracts/      # AsyncAPI et JSON Schema : source de vérité des messages
├── backend/        # Spring Boot + Kotlin (Gradle), modules Flotte, Commandes, Suivi
├── simulator/      # Python (uv), données des villes et des trajets précalculés
├── web/            # Angular
├── e2e/            # Tests de bout en bout en Python (pytest)
├── docs/           # Vision, Event Storming, architecture, maquettes
│   └── maquettes/  # Maquette HTML statique de l'application mobile
├── compose.yaml          # Infrastructure locale
├── process-compose.yaml  # Processus du poste de pilotage
└── justfile              # Commandes du projet
```

## Environnement local

- **Docker Compose** lance l'infrastructure : Kafka (KRaft), PostgreSQL et **Kafka UI** (pour voir les topics et les messages), sur <http://localhost:8081>.
  Kafka a deux listeners : `localhost:9092` pour les applications de la machine, `kafka:29092` pour les conteneurs du réseau Compose (Kafka UI).
- Le **back-end**, le **simulateur** et l'**application web** tournent directement sur la machine (IDE ou terminal), pour déboguer et recharger rapidement.
- Plus tard : un profil Compose qui lance tout d'une seule commande, pour les démos.

### Poste de pilotage du développement

Une interface terminal, manipulable au clavier, pour lancer et surveiller l'ensemble. On la démarre avec `just up`, puis tout se fait depuis l'interface.

**process-compose** (configuré dans `process-compose.yaml`) :

- **Lancement ordonné** : l'infrastructure Docker Compose d'abord, puis le back-end une fois Kafka et PostgreSQL prêts (contrôles de santé Docker), puis le simulateur et l'application web une fois le back-end prêt (il répond sur `/api/tracking/positions`).
- **Navigation au clavier** : la liste des processus et leur état (en cours, prêt, en erreur, arrêté, désactivé) s'affiche en haut ; on se déplace avec les flèches.
- **Logs** : les logs du processus sélectionné s'affichent en dessous de la liste, avec recherche (`Ctrl+F`), suivi automatique et plein écran.
- **Pilotage** : démarrer, arrêter ou redémarrer un processus seul (par exemple, le back-end après une modification).
- **Arrêt** : quitter l'interface ou `just down` arrête les applications, puis l'infrastructure (`docker compose down`, les volumes sont gardés).
- L'API de process-compose écoute sur le port 8090 (`.pc_env`), car son port par défaut, 8080, est celui du back-end.

Les processus sont de deux sortes :

| Processus | Nom dans process-compose | Démarrage | Rôle |
|---|---|---|---|
| Infrastructure (Kafka, PostgreSQL, Kafka UI) | `infrastructure` | Automatique | Lancée par Docker Compose. |
| Back-end | `backend` | Automatique, après l'infrastructure | Application Spring Boot. |
| Simulateur | `simulator` | Automatique, après le back-end | Application Python. |
| Application web | `web` | Automatique, après le back-end | Serveur de développement Angular. |
| Suivre un topic | `tail-positions` (positions ; un processus par topic à venir : commandes, flotte, horloge) | À la demande | Affiche en direct les messages du topic dans le panneau des logs, avec kcat et `jq`. |
| Ouvrir Kafka UI | `kafka-ui` | À la demande | Ouvre l'interface web de Kafka dans le navigateur, pour explorer les topics et les messages. |
| Tests | `tests` | À la demande | Lance les tests et affiche le résultat dans le panneau des logs. |
| Tests de bout en bout | `e2e-tests` | À la demande | Lance les tests de `e2e/` sur l'environnement en cours. |
| Régénérer les contrats | `contracts` | À la demande | Régénère le code Kotlin et Python depuis `contracts/`. |

Chaque processus porte un *namespace* qui dit sa nature : `infra`, `app`, `kafka` (outils d'observation), `test`, `codegen` (génération de code). Il s'affiche dans la colonne NAMESPACE, et `just up` trie la liste par cette colonne.

Les processus à la demande appellent les recettes du `justfile` : une seule définition de chaque commande.

**just** (configuré dans le `justfile`) reste le point d'entrée en ligne de commande. Il sert à démarrer l'interface, et à lancer les mêmes actions dans des scripts ou en intégration continue, sans l'interface :

| Commande | Effet |
|---|---|
| `just up` | Démarre l'interface process-compose et lance tout. |
| `just down` | Arrête les applications et l'infrastructure. |
| `just kafka` | Ouvre Kafka UI dans le navigateur. |
| `just tail <topic>` | Suit les messages d'un topic en direct, avec kcat et `jq` (par défaut `tracking.positions`). |
| `just contracts` | Régénère le code depuis `contracts/`. |
| `just test` / `just e2e` | Lance les tests / les tests de bout en bout. |

## Tests

| Niveau | Outils | Ce qui est vérifié |
|---|---|---|
| Domaine (back-end) | JUnit 5, MockK | Règles métier des agrégats, en Kotlin pur, sans Spring. |
| Architecture | ArchUnit | Règles de l'hexagonal et isolement des modules. |
| Intégration (back-end) | Testcontainers (Kafka, PostgreSQL) | Adaptateurs de persistance et Kafka, avec de vrais conteneurs. |
| Contrats | Validation JSON Schema (Kotlin et Python) | Les messages produits respectent `contracts/`. |
| Simulateur | pytest | Déplacement le long des trajets, respect de l'horloge, comportement des conducteurs. |
| Web | Outil de test par défaut d'Angular | Services et conversion du flux SSE en état. |
| Bout en bout | pytest, dans `e2e/` | Le back-end et les échanges de données, sans navigateur. |

Les **tests de bout en bout** traitent le système comme une boîte noire. Ils injectent des messages dans Kafka, appellent l'API REST, écoutent le flux SSE et les topics, et vérifient le résultat :

- **Scénarios** : le test joue lui-même le simulateur (commandes, positions, « chargé », « livré »), avec des horaires précis. Les scénarios sont déterministes, rapides, et couvrent les cas limites.
- **Test de fumée** : il lance le vrai simulateur quelques secondes et vérifie que l'ensemble tourne.

En pratique :

- `e2e/` est un projet `uv` qui dépend du paquet `simulator` (dépendance de chemin) pour réutiliser ses modèles générés depuis `contracts/` : ils ne sont générés qu'une fois, par `just contracts`.
- Les tests visent l'environnement en cours (`just up`), configurable par `E2E_BACKEND_URL` et `E2E_KAFKA_BOOTSTRAP_SERVERS`. Si le back-end ou Kafka ne répond pas, la session s'arrête aussitôt en échec, avec un message clair : `just e2e` est lancé exprès sur un environnement en cours.
- Chaque test utilise son propre camion (`e2e-<uuid>`), d'où des tests indépendants entre eux et du simulateur de `just up`. Le test de fumée lance une petite flotte avec son propre préfixe (`--id-prefix e2e-<uuid> --fleet-size 3`) pour la même raison.
- `just e2e` (et le processus `e2e-tests`) les lance ; `just test` ne les lance pas, car ils demandent l'environnement en cours.

Les tests de bout en bout passant par le navigateur sont dans les [évolutions envisagées](01-vision.md#évolutions-techniques-envisagées).

## Tableau des décisions

Décisions prises le 2026-12-22.

| # | Sujet | Décision | Pourquoi | Options écartées |
|---|---|---|---|---|
| 1 | Découpage du back-end | Monolithe modulaire Spring Boot + Kotlin | Simple à lancer et à déboguer, tout en préparant les microservices. | Plusieurs services dès le prototype ; monolithe sans modules. |
| 2 | Modules | Flotte, Commandes, Suivi | Aligné sur l'Event Storming. Les positions, très fréquentes, sont isolées dans Suivi, qui pourra passer à l'échelle seul. | Quatre modules (avec un BFF « Carte ») ; deux modules (Flotte et Suivi fusionnés). |
| 3 | Structure des modules | Architecture hexagonale, vérifiée par ArchUnit | Domaine indépendant des frameworks ; les règles sont vérifiées automatiquement. | — |
| 4 | Communication entre modules | Événements par Kafka | C'est déjà l'architecture des microservices, et on pratique Kafka sur tout le parcours. | Spring Modulith (événements en mémoire) ; appels directs. |
| 5 | Format des messages | JSON avec une enveloppe commune ; clé = identifiant de l'entité | Simple et lisible, suffisant pour le prototype. | Avro et Schema Registry ; Protobuf. |
| 6 | Contrats | AsyncAPI et JSON Schema dans `contracts/`, génération de code et tests de contrat | Deux langages côté serveur : une source de vérité unique, et toute dérive est détectée. | Classes écrites à la main ; documentation seule. |
| 7 | Stockage | PostgreSQL, un schéma par module, Flyway, dernière position seulement | Chaque module possède ses données ; l'historique reste dans Kafka. | PostGIS ; event sourcing. |
| 8 | Persistance | Spring Data JPA, entités séparées du domaine | Standard du marché, compétence Spring la plus utile ; l'hexagonal limite ses inconvénients. | Spring Data JDBC ; jOOQ. |
| 9 | Temps réel vers le web | SSE regroupé (environ 1 fois par seconde) et REST pour les actions | Le flux ne va que du serveur vers le navigateur ; SSE est simple et se reconnecte seul. | WebSocket + STOMP ; WebSocket brut. |
| 10 | Application web | Angular, signals et services | Technologie éprouvée et structurée, proche de Spring (TypeScript, classes, injection de dépendances). | React ; NgRx SignalStore ; NgRx Store. |
| 11 | Carte | MapLibre GL et OpenFreeMap | Rendu WebGL adapté à des milliers de camions ; fond de carte gratuit, sans clé. | Leaflet ; MapTiler ; PMTiles local. |
| 12 | Langage du simulateur | Python | Choix d'apprentissage ; les contrats partagés compensent le deuxième langage. | Kotlin avec Spring Boot ; Kotlin seul ; Go. |
| 13 | Flotte initiale | Générée par le simulateur, qui publie `CamionEnregistré` | Permet de faire varier facilement la taille de la flotte. | Fichier chargé par le module Flotte ; fichier partagé sans événement. |
| 14 | Horloge simulée | Détenue par le simulateur ; point de référence publié dans un topic compacté | Le simulateur joue le monde ; la pause s'applique d'abord chez lui. | Module Horloge dans le back-end avec panneau web ; service dédié. |
| 15 | Trajets | Environ 40 villes, trajets précalculés une fois via la démo OSRM, entre villes voisines (< 300 km) seulement, une requête par paire et le retour inversé (précisé le 2026-12-23) | Routes réalistes sans service à lancer ; 235 requêtes au lieu d'environ 1 600 ménagent le service public gratuit. | Ligne droite ; OSRM local ; OpenRouteService ; toutes les paires de villes ; aller et retour demandés séparément ; ligne droite en secours si un trajet manque. |
| 16 | Camions sans mission | Garés dans leur ville, position toutes les 10 s (1 s en roulant) | Modèle cohérent et charge Kafka réaliste. | Trajets hors système ; aucun envoi à l'arrêt. |
| 17 | Environnement local | Monorepo ; Docker Compose pour Kafka, PostgreSQL et Kafka UI ; applications sur la machine | Débogage et rechargement rapides. | Tout dans Compose ; dev containers. |
| 18 | Tests | Domaine, ArchUnit, Testcontainers, contrats, pytest, tests unitaires Angular | Chaque couche est vérifiée au bon niveau. | — |
| 19 | Tests de bout en bout | Python dans `e2e/`, back-end et échanges de données ; le test joue le simulateur, plus un test de fumée | Importants pour la maintenabilité ; les tests par navigateur sont coûteux à maintenir. | Playwright par le navigateur (reporté) ; vrai simulateur seulement. |
| 20 | Maquette mobile | HTML statique dans `docs/maquettes/` | Versionnée avec le reste, modifiable sans outil. | Figma ; artefact Claude ; croquis en Markdown. |
| 21 | Poste de pilotage | process-compose et just | Lancement ordonné, logs par application et redémarrage au clavier, sans code à maintenir. | tmux ; interface terminal faite maison (Textual). |
| 22 | Surveillance de Kafka | Kafka UI (navigateur, image `ghcr.io/kafbat/kafka-ui`) et kcat avec `jq` pour suivre un topic dans le terminal (2026-12-22, question ouverte résolue) | Le terminal pour le quotidien, le navigateur pour explorer. kcat est léger, s'intègre au panneau des logs de process-compose, et `jq` affiche le JSON lisiblement. | Kafka UI seul ; terminal seul ; interface terminal plus riche (par exemple kaskade), qui ne s'affiche pas dans un panneau de logs. |
| 23 | Workspace Claude Code | `.claude/settings.json` versionné (permissions de lecture et de test, confirmations), hook `guard-environment.sh` sur les commandes qui démarrent, arrêtent ou effacent l'environnement, et un `CLAUDE.md` court par brique (2026-12-22) | Claude vérifie seul son travail sans interruption, ne peut pas casser l'environnement de l'utilisateur sans confirmation, et trouve les pièges de chaque brique là où il travaille. Un hook est appliqué par Claude Code, contrairement à une consigne. | Consignes dans le `CLAUDE.md` racine seulement ; règle `deny` (empêcherait aussi les actions voulues) ; sous-agents et skills dédiés (plus tard, avec les modules Flotte et Commandes). |
| 24 | Formatage du code | ktlint 1.8 par spotless (style IntelliJ IDEA, lignes de 120 caractères), ruff (Python), prettier (web) ; vérifié par `just check` et `just test`, appliqué par `just fmt` et par un hook Claude Code après chaque modification (2026-12-22) | Un style unique sans discussion, appliqué automatiquement : les relectures portent sur le fond. Le style IntelliJ IDEA de ktlint change le moins le code existant. | Pas de formateur ; style officiel de ktlint (éclate les signatures sur plusieurs lignes) ; ktfmt. |
| 25 | Flotte simulée | Un seul processus simulateur génère la flotte : 20 camions par défaut (`--fleet-size`), identifiants `<préfixe>-NNN` (`--id-prefix`, `truck` par défaut), graine fixe par défaut (`--seed`, 42) ; villes de départ tirées sans remise, un générateur aléatoire par camion dérivé de la graine et du rang (2026-12-23, question ouverte résolue) ; sans mission, chaque camion « circule au hasard » entre villes voisines (garé 30 min à 2 h, puis 70 km/h en ligne droite), la moitié de la flotte en route au démarrage, derrière l'interface `TruckBehaviour` (2026-12-23) | Vingt camions donnent une carte vivante sans la surcharger. Un seul processus garde un seul producteur Kafka, une seule future horloge et une seule ligne dans process-compose. La graine fixe reproduit une situation d'un lancement à l'autre ; le préfixe permet de lancer une flotte d'essai, ou celle du test de fumée, à côté de celle de `just up`. Le comportement « circule au hasard » donne dès maintenant une carte qui bouge ; isolé derrière `TruckBehaviour`, il sera remplacé par le conducteur qui exécute ses missions sans toucher à la publication. Démarrer avec la moitié de la flotte en route montre des camions qui avancent dès le lancement. | Un processus par camion ; graine aléatoire à chaque lancement. ; tous les camions garés au démarrage ; vitesse variable. |
| 26 | Horloge simulée interne et accélérée | Le simulateur a sa propre horloge, définie par un point de référence (heure simulée et instant réel de départ) et un facteur d'accélération (`--time-factor`) : x1 par défaut, x10 dans `just up` ; le comportement des camions avance en temps simulé et les messages portent l'heure simulée, mais les intervalles d'envoi restent en secondes réelles (1 s en route, 10 s à l'arrêt) ; l'horloge n'est pas encore diffusée (ni `HorlogeRéglée`, ni topic `clock`, ni pause) (2026-12-23, question ouverte résolue) ; complétée par la décision 27 : point de référence publié dans `clock` et relu au démarrage | À 70 km/h en temps réel, un camion avance d'environ 20 m par seconde : la carte semble figée. À x10, il avance d'environ 200 m entre deux positions et la flotte bouge visiblement, sans multiplier les messages, puisque le rythme d'envoi reste en temps réel. La forme « point de référence + facteur » est celle de `HorlogeRéglée` : la diffuser plus tard ne changera pas le calcul. x1 par défaut garde un simulateur prévisible hors de `just up` (essais, test de fumée). | Horloge complète dès maintenant, avec `HorlogeRéglée`, topic `clock` et pause (aucun consommateur ne la lit encore) ; temps réel sans horloge (carte figée) ; accéléré par défaut dans le simulateur lui-même. |
| 27 | Reprise de l'horloge au redémarrage | Le simulateur publie le point de référence de son horloge (`ClockSet`, « HorlogeRéglée ») dans le topic compacté `clock` (une partition, clé `simulation`, créé par le simulateur s'il manque) ; au démarrage, il relit le dernier (watermarks de la partition 0, puis lecture de l'offset le plus haut − 1, échéance de 10 s), en déduit l'heure simulée courante (le temps continue pendant l'arrêt) et publie un nouveau point de référence avec son facteur ; topic vide : nouvelle horloge à partir de maintenant ; instant de référence en heure murale UTC ; `--follow-clock` lit sans publier et suit la vitesse lue (flottes d'essai, tests de bout en bout) ; `--clock-topic` isole l'horloge d'un test ; lecture et écriture derrière l'interface `ClockStore` (2026-12-23, ticket 0010) | Le back-end ignore les positions plus anciennes que la dernière connue : une horloge qui repart de l'heure actuelle à chaque démarrage fige la flotte sur la carte après un redémarrage (décision 26). Relire le point de référence publié réalise la décision 14 sans attendre les autres consommateurs. L'heure murale permet à un autre processus de retrouver la même heure ; l'heure simulée ne recule jamais, même après un plantage ou un changement de facteur. `--follow-clock` évite qu'une flotte d'essai décale l'horloge partagée. | Repartir de la dernière position connue (lire la base ou `tracking.positions`) ; publier l'heure courante en continu ; sauvegarder l'horloge dans un fichier local ; geler le temps pendant l'arrêt (reprendre à l'heure simulée de l'arrêt, ce qui demande de publier régulièrement). |

## Questions ouvertes

- **Messages du simulateur** : le simulateur publie-t-il des *commandes* (par exemple `EnregistrerCamion`), que le back-end valide avant d'émettre l'événement, ou directement des *événements* (`CamionEnregistré`) ? À trancher en écrivant les contrats.
- **Noms des topics** et durée de conservation des positions.

## Prochaines étapes

1. ✅ **Squelette de bout en bout** (livré le 2026-12-22, voir [la page de la fonctionnalité](features/squelette-bout-en-bout.md)) : un camion simulé envoie sa position, qui passe par Kafka et le module Suivi, puis s'affiche sur la carte. Il a mis en place `contracts/`, `compose.yaml`, le poste de pilotage, les trois applications et les premiers tests de bout en bout.
   ✅ **Flotte simulée** (livrée le 2026-12-23, voir [la page de la fonctionnalité](features/flotte-simulee.md)) : vingt camions circulent sur les routes entre une quarantaine de villes, avec une horloge simulée accélérée, publiée dans `clock` et reprise au redémarrage.
2. **Workspace Claude** : une fois le squelette en place,
   - enrichir le `CLAUDE.md` (stack, commandes pour lancer et tester chaque partie, règles d'architecture), éventuellement avec un `CLAUDE.md` par sous-dossier ;
   - ajouter un dossier `.claude/` versionné : permissions préautorisées pour les commandes courantes, hooks (formatage, tests), skills ou commandes du projet ;
   - préciser l'articulation avec le projet Claude dans l'app.
3. **Parcours complet** : commande à affecter, affectation, mission jusqu'à la livraison.
4. **Tests de bout en bout** du parcours complet (le projet `e2e/` existe déjà), puis la **maquette mobile**.
