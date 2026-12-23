# Tests de bout en bout — repères pour Claude

Tests pytest, sans navigateur, **sur l'environnement en cours** (`just up`) : ils publient dans Kafka et vérifient ce qui ressort du back-end (REST et SSE). Ils ne démarrent rien eux-mêmes ; sans environnement, la session s'arrête tout de suite avec un message clair.

## Écrire un test

- Les fixtures de `tests/conftest.py` donnent l'accès à l'environnement : `publisher` (joue le simulateur), `positions_api` (REST, avec attente), `position_stream` (flux SSE déjà ouvert), `truck_id` (un camion `e2e-<uuid>` inconnu du back-end).
- Toujours attendre avec une échéance (`wait_for`), jamais avec un `sleep` fixe : le flux SSE envoie environ un lot par seconde.
- Raconter les étapes avec la fixture `narrate` : quelques phrases courtes, en anglais, affichées sous le résultat du test.
- Placer chaque camion de scénario dans une ville différente des autres tests (Paris, Grenoble), sinon ils se superposent sur la carte. Le test de fumée lance une flotte de 3 camions (`e2e-<uuid>-001…003`) partis des villes où le simulateur les place (avec la graine par défaut, les mêmes villes que `truck-001…003`) ; 001 et 003 démarrent en route.
- Un camion garé n'apparaît dans le flux SSE qu'à sa première position (le back-end ne pousse que les positions qui changent) : attendre chaque camion une fois, pas plusieurs positions. Un camion en route (70 km/h, environ 20 m/s en temps réel) y apparaît à chaque envoi : c'est ainsi que le test de fumée vérifie qu'un camion avance.
- Construire les messages avec les modèles générés du simulateur (`simulator.generated`), jamais à la main.
- Lancer le vrai simulateur avec la fixture `run_simulator(id_prefix, fleet_size, *options)`, et **toujours** avec `--follow-clock` (il lit l'horloge partagée sans publier) ou avec une horloge isolée (`--clock-topic e2e-clock-<uuid>`) : un test ne doit jamais publier dans le topic `clock`, sinon il décale l'horloge de la flotte de `just up`. La fixture `clock_topic` lit les `ClockSet` d'un topic de test.
- Le test de redémarrage (`test_clock_restart.py`) lance deux fois un camion à x20 (graine 7, parti de Pau), avec son propre topic d'horloge, et vérifie que ses positions reviennent dans le flux SSE moins de 10 s après le redémarrage : avec une horloge qui repartirait de l'heure actuelle, le back-end les ignorerait pendant environ 15 s. Il dure environ 25 s.

## Commandes

- `uv run pytest` (ou `just e2e` à la racine) ; `uv run pytest -k sse` pour un seul test.
- Les camions `e2e-…` restent en base et apparaissent sur la carte ; `just clean-e2e` les efface, à lancer seulement si l'utilisateur le demande.
- Les topics d'horloge `e2e-clock-<uuid>` du test de redémarrage restent dans Kafka (un petit topic compacté par lancement) ; ils sont sans effet sur l'environnement.
