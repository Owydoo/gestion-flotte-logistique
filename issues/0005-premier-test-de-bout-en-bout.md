# 0005 — Premier test de bout en bout du back-end

**Type** : AFK

Références : `docs/03-architecture.md` (section « Tests », décision 19).

## What to build

Les premiers tests de bout en bout, en Python avec pytest dans `e2e/`, qui vérifient le back-end et les échanges de données en boîte noire, sans navigateur.

- **Scénario** : le test joue lui-même le simulateur. Il publie une `PositionSignalée` dans Kafka (avec les modèles générés depuis `contracts/`), puis vérifie que la position ressort par l'API REST et par le flux SSE.
- **Test de fumée** : il lance le vrai simulateur quelques secondes et vérifie que des positions arrivent jusqu'au flux SSE.
- **Lancement** : `just e2e` et un processus à la demande « tests de bout en bout » dans process-compose, sur l'environnement en cours.

## Acceptance criteria

- [ ] `e2e/` est un projet Python géré avec `uv`, qui réutilise les modèles générés depuis `contracts/`.
- [ ] Un test publie une `PositionSignalée` pour un camion inconnu et vérifie que l'API REST renvoie cette position.
- [ ] Un test publie une `PositionSignalée` et vérifie qu'elle apparaît dans le flux SSE dans un délai raisonnable (quelques secondes).
- [ ] Un test de fumée lance le vrai simulateur et vérifie que des positions arrivent dans le flux SSE.
- [ ] Les tests n'utilisent pas de navigateur.
- [ ] Les tests sont indépendants entre eux (identifiants de camion uniques par test).
- [ ] `just e2e` lance les tests ; un processus à la demande les lance depuis l'interface process-compose.
- [ ] Le `README.md` explique comment lancer les tests de bout en bout.

## Blocked by

- `issues/0002-camion-bouge-en-temps-reel.md`
- `issues/0003-modeles-generes-depuis-les-contrats.md`
- `issues/0004-poste-de-pilotage.md`
