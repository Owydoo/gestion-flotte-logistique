# Tests de bout en bout

Tests pytest, sans navigateur, du back-end et des échanges de données, en boîte noire, **sur l'environnement en
cours** (`just up` à la racine) : ils publient dans Kafka, appellent l'API REST et écoutent le flux SSE.

```bash
uv run pytest        # ou `just e2e` à la racine (arguments suivants passés à pytest)
uv run pytest -k sse # un seul test
```

La sortie est détaillée (`-v`, dans `pyproject.toml`) et chaque test **raconte ce qu'il fait** sous sa ligne de
résultat, avec le temps écoulé depuis son début. Un test le fait par la fixture `narrate` de `tests/conftest.py` :

```python
def test_rest_api_returns_the_position_of_a_new_truck(publisher, positions_api, truck_id, narrate):
    publisher.publish(truck_id, latitude=latitude, longitude=longitude)
    narrate(f"Published a position of {truck_id} in Paris to Kafka")
```

Exemple de sortie dans le [guide du poste de pilotage](../docs/guides/poste-de-pilotage.md#les-tests-de-bout-en-bout).

| Fichier | Contenu |
|---|---|
| `tests/test_truck_positions.py` | Scénarios : le test joue le simulateur, publie une `TruckPositionReported` pour un camion inconnu (`e2e-<uuid>`) et la retrouve dans `GET /api/tracking/positions` (camion à Paris) et dans le flux SSE (camion à Grenoble). |
| `tests/test_smoke.py` | Test de fumée : lance le vrai simulateur quelques secondes pour une petite flotte (`--id-prefix e2e-<uuid> --fleet-size 3 --follow-clock`, à côté des `truck-001…020` de `just up`, sans changer leur horloge) attend chacun de ses trois camions dans le flux SSE, puis une nouvelle position d'un camion en route. |
| `tests/test_clock_restart.py` | Reprise de l'horloge : lance deux fois de suite le vrai simulateur à x20 pour un camion en route (`--fleet-size 1 --seed 7`, parti de Pau), avec son propre topic d'horloge (`--clock-topic e2e-clock-<uuid>`) ; vérifie que l'heure simulée publiée au redémarrage ne recule pas, et que les positions du camion reviennent dans le flux SSE en moins de 10 s et changent. |
| `tests/conftest.py` | Accès à l'environnement : vérification qu'il tourne, publication Kafka, API REST, flux SSE, lancement du vrai simulateur (`run_simulator`), lecture d'un topic d'horloge de test (`clock_topic`) ; récit des tests (`narrate`). |

- **Modèles des messages** : ceux générés depuis `contracts/` dans le simulateur (`simulator.generated`), dont ce
  projet dépend par un chemin (`[tool.uv.sources]`). Rien à générer ici.
- **Configuration** : `E2E_BACKEND_URL` (par défaut `http://localhost:8080`) et `E2E_KAFKA_BOOTSTRAP_SERVERS`
  (par défaut `localhost:9092`).
- **Environnement absent** : si le back-end ou Kafka ne répond pas, la session s'arrête en échec dès le début, avec
  un message qui dit quoi lancer.
- **Horloge** : un test qui lance le vrai simulateur passe `--follow-clock` ou un `--clock-topic` à lui, pour ne jamais
  publier dans le topic `clock` de la flotte de `just up`. Les topics `e2e-clock-<uuid>` restent dans Kafka.
- Les camions `e2e-…` restent enregistrés dans la base (volume PostgreSQL) et apparaissent sur la carte, chacun
  dans sa ville (Paris, Grenoble, sur la route au départ de Pau pour celui du test de reprise de l'horloge, et, pour les trois camions du test de fumée, leur ville, ou un point de leur trajet pour les deux camions partis en route) ;
  `docker compose down -v`
  efface les données.
