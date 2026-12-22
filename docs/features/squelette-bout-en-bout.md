# Squelette de bout en bout

Livré le 2026-12-22, à partir des tickets `issues/0001` à `issues/0005` (sans PRD : la référence est `docs/03-architecture.md`, étape 1 des « Prochaines étapes »).

## Ce que ça fait

Un camion simulé (`truck-001`) fait l'aller-retour entre Lyon et Grenoble et publie sa position chaque seconde dans Kafka. Le module Tracking du back-end enregistre la dernière position de chaque camion et la diffuse en temps réel. L'application web affiche le camion qui se déplace sur la carte de France. Le tout se lance avec `just up` et se vérifie avec `just test` et `just e2e`.

## Surface technique

- **Topic Kafka** : `tracking.positions` (message `TruckPositionReported`, clé = identifiant du camion).
- **API du back-end** : `GET /api/tracking/positions` (dernières positions) et `GET /api/tracking/positions/stream` (SSE, événement `positions`, lots regroupés environ une fois par seconde).
- **Base** : schéma PostgreSQL `tracking`, table `truck_position` (une ligne par camion), migration Flyway `V1__create_truck_position.sql`.
- **Code** :
  - `contracts/` : AsyncAPI et JSON Schema, source de vérité des messages ;
  - `backend/` : package `com.fleetlogistics.tracking` (hexagonal : `domain`, `application`, `adapters.inbound`, `adapters.outbound`) ; classes de messages générées dans `com.fleetlogistics.contracts` ;
  - `simulator/` : trajet derrière l'interface `Route` / `RouteCalculator`, modèles Pydantic générés dans `simulator/generated/` ;
  - `web/` : service `TruckPositionsService` (REST + SSE en signals), composant `FleetMap` (MapLibre + OpenFreeMap) ;
  - `e2e/` : tests de bout en bout (pytest), sans navigateur.
- **Poste de pilotage** : `process-compose.yaml`, `justfile`, `.pc_env` (API de process-compose sur 8090), Kafka UI sur 8081.

## Décisions à connaître

- **Worker MapLibre** : MapLibre 6 décode les tuiles vectorielles et le GeoJSON dans un web worker. Le fichier `maplibre-gl-worker.mjs` est copié comme asset (`angular.json`) et déclaré avec `setWorkerUrl` ; sans lui, la carte n'affiche que le relief, sans routes ni camions.
- **Kafka et IPv6** : avec Colima, `localhost` est d'abord résolu en `::1`, que Kafka ne sert pas. `kcat` et les tests e2e forcent IPv4 (`broker.address.family=v4`). Le simulateur ne le fait pas encore : son premier envoi peut prendre quelques secondes.
- **Schéma des contrats** : `TruckPositionReported` reprend les champs de l'enveloppe au lieu d'un `allOf`, que le générateur Kotlin traduit mal.
- **Code généré** : commité côté Python (avec un test de fraîcheur), généré au build côté Kotlin. Seuls les adaptateurs Kafka utilisent les classes générées (règle ArchUnit).
- **Regroupement SSE** : en mémoire, dans la couche `application`. Suffisant pour une seule instance du back-end.
- **Camions `e2e-…`** : chaque exécution de `just e2e` laisse des camions de test en base, visibles sur la carte. `docker compose down -v` les efface.
- **Écart temporaire** : plus de camion garé ni d'envoi toutes les 10 s ; ça reviendra avec la flotte complète.

## Tickets

- `issues/0001-camion-fixe-sur-la-carte.md` — Un camion fixe apparaît sur la carte — commit `3f6d5cb`
- `issues/0002-camion-bouge-en-temps-reel.md` — Le camion bouge en temps réel — commit `4c15eaa`
- `issues/0003-modeles-generes-depuis-les-contrats.md` — Les modèles sont générés depuis les contrats — commit `8a9ea3c`
- `issues/0004-poste-de-pilotage.md` — Le poste de pilotage lance tout au clavier — commit `d93cacb`
- `issues/0005-premier-test-de-bout-en-bout.md` — Premier test de bout en bout du back-end — commit `4ae78cb`
