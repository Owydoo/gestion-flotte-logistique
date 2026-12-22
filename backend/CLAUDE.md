# Back-end — repères pour Claude

Monolithe modulaire Spring Boot 4 + Kotlin, Java 25. Un paquet par module sous `com.fleetlogistics` ; seul `tracking` (Suivi) existe, Flotte et Commandes viendront. Les modules ne s'appellent pas entre eux : ils communiquent par Kafka.

## Architecture hexagonale (vérifiée par `ArchitectureTest`)

```
com.fleetlogistics.<module>
├── domain/            # modèle métier : Kotlin pur, sans framework
├── application/       # cas d'usage (ports d'entrée), ports de sortie (ex. TruckTrackingRepository), service
└── adapters/
    ├── <Module>Configuration.kt   # câble application/ dans Spring (@Bean), topics Kafka
    ├── inbound/       # kafka/, rest/, sse/ : appellent les cas d'usage
    └── outbound/      # persistence/ : implémente les ports de sortie (JPA)
```

- `inbound` / `outbound`, pas `in` / `out` : `in` est un mot réservé en Kotlin.
- `domain` et `application` ne dépendent d'aucun framework : pas d'annotation Spring, les beans sont déclarés dans la configuration du module.
- Seuls les adaptateurs `..adapters..kafka..` utilisent les classes générées depuis les contrats (`com.fleetlogistics.contracts`).

## Base de données

- Un schéma PostgreSQL par module (`tracking`), déclaré dans `spring.flyway.schemas` de `application.yaml`.
- Migrations Flyway dans `src/main/resources/db/migration/<schéma>/V<n>__<description>.sql` ; ne jamais modifier une migration déjà fusionnée, en ajouter une.
- `ddl-auto: validate` : une entité JPA qui ne correspond pas aux migrations fait échouer le démarrage.

## Commandes

- `./gradlew check --console=plain` : compilation, génération des contrats, tous les tests (ArchUnit, domaine, intégration).
- `./gradlew test --tests '*ArchitectureTest'` : une classe de tests.
- `./gradlew bootRun` : démarre le serveur et **reste bloqué tant qu'il tourne**, c'est normal. Dans l'environnement `just up`, il tourne déjà : ne pas le relancer à côté (port 8080).
- JDK : `JAVA_HOME` du shell, sinon `/opt/homebrew/opt/openjdk@25/...` (voir le `justfile`).

## Pièges connus

- Les tests d'intégration utilisent Testcontainers (Kafka, PostgreSQL) : Docker (Colima) doit tourner. La tâche `test` règle `DOCKER_HOST` et `TESTCONTAINERS_DOCKER_SOCKET_OVERRIDE` pour Colima.
- Les classes de messages sont générées dans `build/generated-sources/kotlin` : elles n'existent qu'après un build (tâche `generate`).
- Le flux SSE envoie un lot par seconde (`@Scheduled`, `PositionStreamBroadcaster`), avec seulement les camions changés.
