# 0004 — Le poste de pilotage lance tout au clavier

**Type** : AFK

Références : `docs/03-architecture.md` (section « Poste de pilotage du développement », décisions 21 et 22).

## What to build

Une seule commande, `just up`, ouvre l'interface terminal de process-compose, lance l'infrastructure puis les trois applications dans le bon ordre, et permet ensuite de tout piloter au clavier.

- **Kafka UI** est ajouté à `compose.yaml`.
- **`process-compose.yaml`** :
  - processus lancés automatiquement : l'infrastructure (Docker Compose), le back-end une fois Kafka et PostgreSQL prêts (contrôles de disponibilité), le simulateur une fois le back-end prêt, l'application web ;
  - processus lancés à la demande : suivre le topic des positions en direct (par exemple kcat combiné à `jq`), ouvrir Kafka UI dans le navigateur, lancer les tests, régénérer les contrats (si `0003` est livrée).
- **`justfile`** : `up`, `down`, `kafka`, `tail <topic>`, `test`, et `contracts` si `0003` est livrée.
- **Documentation** : le `README.md` explique les prérequis (Docker, process-compose, just, outil terminal Kafka) et remplace le lancement à la main par `just up`.

## Acceptance criteria

- [ ] `just up` ouvre l'interface process-compose et lance l'infrastructure, le back-end, le simulateur et l'application web dans cet ordre, en attendant que Kafka et PostgreSQL soient prêts.
- [ ] Dans l'interface, on navigue au clavier entre les processus, on lit les logs de chacun et on peut redémarrer le back-end seul.
- [ ] Le processus à la demande « suivre les positions » affiche les messages du topic en direct dans le panneau des logs.
- [ ] Le processus à la demande « ouvrir Kafka UI » ouvre l'interface web, où le topic des positions et ses messages sont visibles.
- [ ] Le processus à la demande « tests » lance les tests du back-end, du simulateur et de l'application web.
- [ ] `just down` arrête les applications et l'infrastructure.
- [ ] `just tail <topic>` suit un topic sans l'interface.
- [ ] Le `README.md` liste les prérequis et la manière de lancer le projet avec `just up`.
- [ ] L'outil terminal choisi pour Kafka est noté dans `docs/03-architecture.md` (question ouverte « Outil terminal pour Kafka » résolue).

## Blocked by

- `issues/0002-camion-bouge-en-temps-reel.md`
