# Tests de bout en bout — repères pour Claude

Tests pytest, sans navigateur, **sur l'environnement en cours** (`just up`) : ils publient dans Kafka et vérifient ce qui ressort du back-end (REST et SSE). Ils ne démarrent rien eux-mêmes ; sans environnement, la session s'arrête tout de suite avec un message clair.

## Écrire un test

- Les fixtures de `tests/conftest.py` donnent l'accès à l'environnement : `publisher` (joue le simulateur), `positions_api` (REST, avec attente), `position_stream` (flux SSE déjà ouvert), `truck_id` (un camion `e2e-<uuid>` inconnu du back-end).
- Toujours attendre avec une échéance (`wait_for`), jamais avec un `sleep` fixe : le flux SSE envoie environ un lot par seconde.
- Raconter les étapes avec la fixture `narrate` : quelques phrases courtes, en anglais, affichées sous le résultat du test.
- Placer chaque camion de test dans une ville différente des autres tests (Lyon pour le test de fumée, Paris, Grenoble), sinon ils se superposent sur la carte.
- Construire les messages avec les modèles générés du simulateur (`simulator.generated`), jamais à la main.

## Commandes

- `uv run pytest` (ou `just e2e` à la racine) ; `uv run pytest -k sse` pour un seul test.
- Les camions `e2e-…` restent en base et apparaissent sur la carte ; `just clean-e2e` les efface, à lancer seulement si l'utilisateur le demande.
