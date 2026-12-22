# 0001 — Un camion fixe apparaît sur la carte

**Type** : HITL — cette tranche pose la structure de tout le projet ; la faire relire avant de construire dessus.

Références : `docs/03-architecture.md` (architecture, organisation du dépôt, tableau des décisions), `docs/02-evenements.md` (événement `PositionSignalée`, agrégat Suivi de camion).

## What to build

Première tranche de bout en bout : le simulateur publie la position d'**un seul camion garé**, le module Suivi du back-end la reçoit par Kafka et la stocke, et l'application web l'affiche sur la carte de France.

- **Infrastructure** : `compose.yaml` à la racine, avec Kafka (mode KRaft) et PostgreSQL.
- **Contrats** : dossier `contracts/` avec l'enveloppe commune (`type`, `version`, `id`, `simulatedTime`, `data`) et le JSON Schema de `PositionSignalée`. Les modèles sont écrits à la main de chaque côté dans cette tranche (la génération de code vient dans `0003`). Le topic des positions est nommé ici (nom provisoire proposé : `suivi.positions`), avec l'identifiant du camion comme clé.
- **Simulateur** (`simulator/`, Python géré avec `uv`) : publie toutes les 10 secondes la position fixe d'un camion garé dans une ville française. Pas d'horloge simulée : `simulatedTime` reçoit l'heure réelle.
- **Back-end** (`backend/`, Spring Boot + Kotlin, Gradle) : application unique avec le module **Suivi** structuré en architecture hexagonale (`domain/`, `application/`, `adapters/in`, `adapters/out`). Il consomme le topic des positions, enregistre la dernière position de chaque camion (Spring Data JPA, migration Flyway, schéma `suivi`) et l'expose par une API REST.
- **Application web** (`web/`, Angular avec composants autonomes et signals) : au chargement, récupère les positions par REST et affiche les camions sur une carte MapLibre GL avec le fond OpenFreeMap, centrée sur la France.
- **Documentation** : un court paragraphe dans le `README.md` pour lancer l'ensemble à la main (le poste de pilotage vient dans `0004`).

## Acceptance criteria

- [ ] `docker compose up` lance Kafka et PostgreSQL.
- [ ] Le simulateur publie une `PositionSignalée` toutes les 10 secondes, enveloppe comprise, conforme au JSON Schema de `contracts/`.
- [ ] Le back-end consomme ces messages et enregistre la dernière position du camion dans le schéma `suivi` (une ligne par camion, mise à jour à chaque message).
- [ ] Une API REST renvoie la dernière position de chaque camion.
- [ ] L'application web affiche le camion à sa position sur la carte MapLibre / OpenFreeMap.
- [ ] Le domaine du module Suivi est testé en Kotlin pur (JUnit 5, MockK), sans Spring.
- [ ] Les tests ArchUnit vérifient les règles de l'hexagonal : `domain` ne dépend ni de Spring, ni de JPA, ni de Kafka ; `application` ne dépend que de `domain` ; seuls les `adapters` dépendent des frameworks.
- [ ] Un test d'intégration Testcontainers (Kafka et PostgreSQL) vérifie qu'un message publié aboutit à la position enregistrée.
- [ ] Le simulateur a au moins un test pytest (construction du message).
- [ ] Le `README.md` explique comment lancer l'infrastructure et les trois applications.
- [ ] Les versions utilisées (Spring Boot, Kotlin, Java, Angular, Python) sont les dernières stables, et sont indiquées dans `docs/03-architecture.md`.

## Blocked by

None - can start immediately
