# Tests de bout en bout

Tests pytest, sans navigateur, du back-end et des échanges de données, en boîte noire, **sur l'environnement en
cours** (`just up` à la racine) : ils publient dans Kafka, appellent l'API REST et écoutent le flux SSE.

```bash
uv run pytest        # ou `just e2e` à la racine (arguments suivants passés à pytest)
uv run pytest -v -k sse
```

| Fichier | Contenu |
|---|---|
| `tests/test_truck_positions.py` | Scénarios : le test joue le simulateur, publie une `TruckPositionReported` pour un camion inconnu (`e2e-<uuid>`) et la retrouve dans `GET /api/tracking/positions` et dans le flux SSE. |
| `tests/test_smoke.py` | Test de fumée : lance le vrai simulateur quelques secondes (`--truck-id e2e-<uuid>`, à côté du `truck-001` de `just up`) et attend ses positions dans le flux SSE. |
| `tests/conftest.py` | Accès à l'environnement : vérification qu'il tourne, publication Kafka, API REST, flux SSE. |

- **Modèles des messages** : ceux générés depuis `contracts/` dans le simulateur (`simulator.generated`), dont ce
  projet dépend par un chemin (`[tool.uv.sources]`). Rien à générer ici.
- **Configuration** : `E2E_BACKEND_URL` (par défaut `http://localhost:8080`) et `E2E_KAFKA_BOOTSTRAP_SERVERS`
  (par défaut `localhost:9092`).
- **Environnement absent** : si le back-end ou Kafka ne répond pas, la session s'arrête en échec dès le début, avec
  un message qui dit quoi lancer.
- Les camions `e2e-…` restent enregistrés dans la base (volume PostgreSQL) et apparaissent sur la carte ;
  `docker compose down -v` efface les données.
