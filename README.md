# Gestion de flotte logistique

Application de gestion d'une flotte de camions : un exploitant suit ses camions en temps réel sur une carte de France et confie chaque commande au bon camion. Les conducteurs, leurs camions et les commandes sont joués par un simulateur.

> Projet d'exercice, sans usage commercial : réaliser un projet complet, avec des données gérées de bout en bout (simulation, événements Kafka, back-end, interface web).

![Carte de l'application web, en direct (capture du squelette de bout en bout, avec un seul camion)](docs/images/carte-web.jpg)

## État

Le **[squelette de bout en bout](docs/features/squelette-bout-en-bout.md)** est en place : un camion simulé, `truck-001`, fait l'aller-retour entre Lyon et Grenoble et publie sa position dans Kafka chaque seconde. Le back-end l'enregistre et la pousse en temps réel vers la carte, qui déplace le camion sans rechargement.

Prochaine étape : le parcours complet du [prototype](docs/01-vision.md#prototype-v1) (flotte, commande à affecter, affectation, mission jusqu'à la livraison).

## Les briques du projet

```mermaid
flowchart LR
    subgraph MACHINE[Applications]
        SIM[Simulateur<br/>Python]
        BACK[Back-end<br/>Spring Boot + Kotlin<br/>module Suivi]
        WEB[Application web<br/>Angular + MapLibre]
    end

    subgraph DOCKER[Infrastructure — Docker Compose]
        KAFKA[(Kafka)]
        PG[(PostgreSQL)]
        KUI[Kafka UI]
    end

    subgraph OUTILS[Outillage]
        CONTRACTS[/"contracts/<br/>AsyncAPI + JSON Schema"/]
        PILOT[Poste de pilotage<br/>just + process-compose]
        E2E[Tests e2e<br/>pytest]
    end

    SIM -- positions --> KAFKA
    KAFKA --> BACK
    BACK --> PG
    BACK -- REST + SSE --> WEB
    KUI -.-> KAFKA
    CONTRACTS -. code généré .-> SIM & BACK
    PILOT -. lance et surveille .-> MACHINE & DOCKER
    E2E -. vérifie .-> KAFKA & BACK
```

| Brique | Dossier | Rôle |
|---|---|---|
| **Simulateur** | [`simulator/`](simulator/README.md) | Joue le monde extérieur : fait rouler les camions et publie leurs positions dans Kafka. Python, géré avec `uv`. |
| **Back-end** | `backend/` | Logique métier, en monolithe modulaire et architecture hexagonale. Aujourd'hui, le module Suivi : dernière position de chaque camion, API REST et flux temps réel (SSE). Spring Boot, Kotlin, JPA, Flyway. |
| **Application web** | [`web/`](web/README.md) | Interface de l'exploitant : carte de France en temps réel. Angular, MapLibre GL, fond OpenFreeMap. |
| **Kafka** | `compose.yaml` | Transporte tous les messages entre le simulateur et le back-end. |
| **PostgreSQL** | `compose.yaml` | Stockage du back-end, un schéma par module. |
| **Kafka UI** | `compose.yaml` | Explorer les topics et les messages dans le navigateur. |
| **Contrats** | [`contracts/`](contracts/README.md) | Source de vérité des messages Kafka ; le code des messages est généré depuis ces fichiers, en Python et en Kotlin. |
| **Poste de pilotage** | `justfile`, `process-compose.yaml` | Lance tout dans l'ordre et donne accès aux logs et aux outils, au clavier. |
| **Tests de bout en bout** | [`e2e/`](e2e/README.md) | Vérifient le back-end et les échanges de données sur l'environnement lancé. |

Le trajet détaillé d'une position, du simulateur jusqu'à la carte, est expliqué dans **[Fonctionnement du projet](docs/guides/fonctionnement.md)**.

## Démarrage rapide

Prérequis (macOS, avec Homebrew) :

```bash
brew install colima docker just f1bonacc1/tap/process-compose kcat jq uv openjdk@25
colima start
```

Il faut aussi Node.js 24 et npm. Le JDK 25 est trouvé automatiquement à son chemin Homebrew (voir le [poste de pilotage](docs/guides/poste-de-pilotage.md#installation) pour un autre chemin).

Puis, à la racine du dépôt :

```bash
just doctor   # vérifie les outils, les versions, Docker et les ports libres
just up
```

L'interface de process-compose s'ouvre et lance, dans l'ordre, l'infrastructure (Kafka, PostgreSQL, Kafka UI), le back-end, puis le simulateur et l'application web. Le premier lancement prend quelques minutes (compilation Gradle, dépendances npm).

| Adresse | Contenu |
|---|---|
| <http://localhost:4200> | Application web : la carte. |
| <http://localhost:8081> | Kafka UI. |
| <http://localhost:8080/api/tracking/positions> | API REST du back-end. |

`F10` dans l'interface, ou `just down` dans un autre terminal, arrête tout.

## Le poste de pilotage

Tout se pilote depuis le terminal : `just` pour les commandes, l'interface de process-compose pour suivre les logs de chaque application, redémarrer l'une d'elles ou lancer un outil au clavier.

| Commande | Effet |
|---|---|
| `just up` | Ouvre l'interface et lance tout. |
| `just down` | Arrête tout (les données sont gardées). |
| `just doctor` | Vérifie que tout est prêt pour lancer le projet. |
| `just check` | Vérification rapide après une modification : formatage et tests sans Docker (~30 s). |
| `just test` | Lance tous les tests (back-end, simulateur, web) et vérifie le formatage. |
| `just fmt` | Formate tout le code (ktlint, ruff, prettier). |
| `just clean-e2e` | Efface les camions laissés par les tests de bout en bout. |
| `just e2e` | Lance les tests de bout en bout sur l'environnement en cours. |
| `just tail [topic]` | Suit un topic Kafka en direct, en JSON lisible. |
| `just kafka` | Ouvre Kafka UI. |
| `just contracts` | Régénère le code des messages depuis `contracts/`. |

Dans l'interface, `↑`/`↓` choisit un processus et affiche ses logs, `Ctrl+F` cherche dans les logs, `Ctrl+R` redémarre le processus, `F7` lance un processus à la demande (`tail-positions`, `kafka-ui`, `tests`, `e2e-tests`, `contracts`), `F10` quitte.

![Interface process-compose : les processus et leur état en haut, les logs du back-end en bas](docs/images/process-compose.png)

Kafka UI montre les messages publiés par le simulateur :

![Kafka UI : messages du topic tracking.positions](docs/images/kafka-ui.png)

Tout le détail (processus, raccourcis, API de process-compose, dépannage, lancement sans le poste de pilotage) est dans **[Poste de pilotage](docs/guides/poste-de-pilotage.md)**.

## Tests

- `just test` lance les tests du back-end (domaine, ArchUnit, intégration avec Testcontainers, contrats), du simulateur (pytest) et de l'application web (Vitest). Docker doit tourner, pour Testcontainers.
- `just e2e` lance les tests de bout en bout sur l'environnement lancé par `just up` : ils publient des positions dans Kafka et vérifient qu'elles ressortent par l'API REST et par le flux SSE. Sans environnement, ils s'arrêtent en quelques secondes avec un message qui dit quoi lancer.

Testcontainers et Colima : si `DOCKER_HOST` n'est pas défini et que le socket `~/.colima/default/docker.sock` existe, la tâche Gradle `test` règle elle-même `DOCKER_HOST` et `TESTCONTAINERS_DOCKER_SOCKET_OVERRIDE`.

## Documentation

| Document | Contenu |
|---|---|
| [Vision et périmètre](docs/01-vision.md) | Le problème, la vision à terme et le périmètre du prototype. |
| [Event Storming](docs/02-evenements.md) | Les événements, commandes, agrégats et règles métier du prototype. |
| [Architecture technique](docs/03-architecture.md) | Architecture cible, versions, et tableau des décisions. |
| [Fonctionnement du projet](docs/guides/fonctionnement.md) | Comment les briques travaillent ensemble aujourd'hui. |
| [Poste de pilotage](docs/guides/poste-de-pilotage.md) | Les commandes, l'interface, le dépannage. |
| [Fonctionnalités livrées](docs/features/) | Une page par fonctionnalité : ce qu'elle fait, ses décisions, ses tickets. |
| [Contrats](contracts/README.md) | Les messages Kafka et la génération du code. |

Les tickets de développement sont dans [`issues/`](issues/).

## Travailler avec Claude

Le dépôt est aussi utilisé avec Claude Code (terminal) et un projet Claude (application). Les conventions sont dans [`CLAUDE.md`](CLAUDE.md).

```bash
cd ~/Documents/work/gestion-flotte-logistique
claude
```
