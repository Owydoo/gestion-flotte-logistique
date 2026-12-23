# Poste de pilotage

Le poste de pilotage lance, surveille et outille tout le projet depuis le terminal. Il repose sur deux outils :

- **[just](https://just.systems/)** : les commandes du projet (`just up`, `just test`…), définies dans le `justfile` ;
- **[process-compose](https://f1bonacc1.github.io/process-compose/)** : une interface terminal, manipulable au clavier, qui lance les processus dans l'ordre et affiche leurs logs. Configuré dans `process-compose.yaml`.

Pour comprendre ce que font les processus lancés, voir le [fonctionnement du projet](fonctionnement.md).

## Installation

```bash
brew install just f1bonacc1/tap/process-compose kcat jq uv openjdk@25
```

Il faut aussi Docker (ici avec [Colima](https://github.com/abiosoft/colima) : `colima start`) et Node.js 24.

`just doctor` vérifie ensuite que tout est prêt : les outils, le JDK 25, Node.js 24, Python 3.15, Docker, et les ports libres (4200, 5432, 8080, 8081, 8090, 9092). Il dit quoi faire pour chaque problème.

Le back-end a besoin du **JDK 25**. Le `justfile` et `process-compose.yaml` utilisent le `JAVA_HOME` du shell s'il est défini, sinon le chemin Homebrew `/opt/homebrew/opt/openjdk@25/libexec/openjdk.jdk/Contents/Home`. Si le JDK 25 est ailleurs : `JAVA_HOME=/chemin/vers/jdk-25 just up`.

## Les commandes `just`

`just` seul liste les commandes :

```
$ just
Available recipes:
    contracts                                  # Regenerate the Python (simulator) and Kotlin (backend) code from contracts/
    down                                       # Stop the applications and the infrastructure (data volumes are kept)
    e2e *pytest_args                           # Run the end-to-end tests against the running environment (`just up`); extra arguments go to pytest
    kafka                                      # Open Kafka UI in the browser
    tail topic="tracking.positions" *kcat_args # Follow a topic live (from its end; extra arguments go to kcat, e.g. `just tail tracking.positions -c 5`)
    test                                       # Run all the tests: backend, simulator, web
    up                                         # Open the process-compose TUI and start infrastructure, backend, simulator and web
```

| Commande | Effet |
|---|---|
| `just up` | Ouvre l'interface process-compose et lance l'infrastructure, le back-end, le simulateur et l'application web. |
| `just down` | Arrête les applications, puis l'infrastructure. Les données PostgreSQL sont gardées. |
| `just kafka` | Ouvre Kafka UI (<http://localhost:8081>) dans le navigateur. |
| `just tail [topic] [arguments kcat]` | Suit un topic en direct, en JSON lisible (par défaut `tracking.positions`). Exemple : `just tail tracking.positions -c 5` s'arrête après 5 messages. |
| `just doctor` | Vérifie les prérequis : outils, versions, Docker, ports libres. |
| `just check` | Vérification rapide après une modification (~30 s) : formatage, puis les tests qui n'ont pas besoin de Docker (domaine, cas d'usage, ArchUnit, contrats, simulateur, web). |
| `just test` | Lance tous les tests : back-end (`./gradlew check`, avec Testcontainers), simulateur (pytest), web (Vitest), et vérifie le formatage. Sans les tests de bout en bout. |
| `just fmt` | Formate tout le code : Kotlin (ktlint, par spotless), Python (ruff), web (prettier). |
| `just clean-e2e` | Efface de la base les camions `e2e-…` laissés par les tests de bout en bout ; recharger la carte ensuite. |
| `just e2e [arguments pytest]` | Lance les tests de bout en bout sur l'environnement en cours (voir [plus bas](#les-tests-de-bout-en-bout)). Exemple : `just e2e -k sse`. |
| `just contracts` | Régénère le code Python et Kotlin depuis `contracts/`. |

## L'interface process-compose

`just up` ouvre l'interface. En haut, la liste des processus avec leur état (`Running`, `Disabled` pour les processus à la demande), leur santé (`Ready`), leur mémoire et leur CPU ; en bas, les logs du processus sélectionné ; tout en bas, la barre des raccourcis.

La colonne NAMESPACE indique d'un coup d'œil la nature de chaque processus, et la liste est triée par cette colonne :

| Namespace | Nature | Processus |
|---|---|---|
| `app` | Nos applications | `backend`, `simulator`, `web` |
| `codegen` | Génération de code | `contracts` |
| `infra` | Infrastructure Docker | `infrastructure` |
| `kafka` | Outils pour observer Kafka | `tail-positions`, `kafka-ui` |
| `test` | Lancement de tests | `tests`, `e2e-tests` |

L'interface est au clavier : il n'y a pas d'infobulle au survol de la souris. Le détail d'un processus (commande, dossier) s'obtient avec `F3`.

![Interface process-compose : les processus et leur état en haut, les logs du back-end en bas](../images/process-compose.png)

### Les processus

Lancés automatiquement, dans cet ordre :

| Processus | Commande | Démarre quand… | Est « prêt » quand… |
|---|---|---|---|
| `infrastructure` | `docker compose up` (Kafka, PostgreSQL, Kafka UI) | tout de suite | Kafka et PostgreSQL sont *healthy* |
| `backend` | `./gradlew bootRun` dans `backend/` | `infrastructure` est prêt | il répond sur `/api/tracking/positions` (jusqu'à 5 min pour la première compilation) |
| `simulator` | `uv run simulator --time-factor 10` dans `simulator/` (horloge simulée dix fois plus rapide que le temps réel, pour que la flotte bouge à vue d'œil ; x1 par défaut hors de `just up` ; l'heure simulée reprend au redémarrage, depuis le topic `clock`, et cette flotte publie l'horloge) | `backend` est prêt | — |
| `web` | `npm install && npm start` dans `web/` | `backend` est prêt | il répond sur le port 4200 |

À lancer à la demande (sélectionner, puis `F7`) ; le résultat s'affiche dans le panneau des logs :

| Processus | Effet |
|---|---|
| `tail-positions` | Affiche en direct les messages du topic `tracking.positions` (`just tail`). |
| `kafka-ui` | Ouvre Kafka UI dans le navigateur (`just kafka`). |
| `tests` | Lance tous les tests (`just test`). |
| `e2e-tests` | Lance les tests de bout en bout sur l'environnement en cours (`just e2e`). |
| `contracts` | Régénère le code depuis `contracts/` (`just contracts`). |

Les processus à la demande appellent les recettes du `justfile` : chaque commande n'est définie qu'à un endroit.

### Raccourcis clavier

Raccourcis de process-compose 1.130, tels que les affiche la barre du bas de l'interface :

| Touche | Action |
|---|---|
| `↑` / `↓` | Choisir un processus ; ses logs s'affichent en bas. |
| `F1` | Afficher tous les raccourcis. |
| **Processus** | |
| `F7` | Démarrer le processus sélectionné (processus à la demande, ou processus arrêté). |
| `F9` | Arrêter le processus sélectionné. |
| `Ctrl+R` | Redémarrer le processus sélectionné, par exemple le back-end après une modification du code. |
| `F3` | Informations sur le processus (commande, dossier, variables). |
| `F8` | Agrandir la liste des processus. |
| `F2` | Lancer plusieurs instances du processus (*scale*) ; inutile ici. |
| **Logs** | |
| `F4` | Logs en plein écran ou en demi-écran. |
| `F5` | Suspendre ou reprendre le suivi automatique des logs. |
| `F6` | Retour à la ligne dans les logs (activé ou non). |
| `Ctrl+F` | Chercher dans les logs. |
| `Ctrl+S` | Mode sélection, pour copier du texte des logs. |
| **Quitter** | |
| `F10` | Tout arrêter et quitter (l'infrastructure est arrêtée par `docker compose down`). |

### Piloter depuis un autre terminal

process-compose expose une API locale sur le port **8090** (réglé dans `.pc_env`, car son port par défaut, 8080, est celui du back-end). Pendant que `just up` tourne :

```bash
process-compose process list               # état des processus
process-compose process restart backend    # redémarrer le back-end
process-compose process start tail-positions
process-compose process logs backend       # logs d'un processus
```

## Les adresses utiles

| Adresse | Contenu |
|---|---|
| <http://localhost:4200> | Application web (carte). |
| <http://localhost:8080/api/tracking/positions> | Dernière position de chaque camion (REST). |
| <http://localhost:8080/api/tracking/positions/stream> | Flux temps réel (SSE) : `curl -N` pour le suivre. |
| <http://localhost:8081> | Kafka UI. |
| `localhost:9092` | Kafka, depuis la machine. |
| `localhost:5432` | PostgreSQL (base, utilisateur et mot de passe : `fleet`). |

## Observer Kafka

**Dans le terminal**, `just tail` (ou le processus `tail-positions`) affiche chaque message en JSON lisible, grâce à kcat et `jq` :

```
$ just tail tracking.positions -c 1
{
  "type": "TruckPositionReported",
  "version": 1,
  "id": "dc6caa27-96e3-4f07-85a4-0dd1f5eec9c6",
  "simulatedTime": "2026-12-22T12:32:32.150136Z",
  "data": {
    "truckId": "truck-001",
    "latitude": 45.73567812768755,
    "longitude": 4.866680785243039
  }
}
```

**Dans le navigateur**, Kafka UI permet d'explorer les topics, leurs partitions, leurs messages et les groupes de consommateurs. C'est une page web, pas une vue de l'interface terminal : elle tourne dès que `just up` a démarré l'infrastructure.

1. Ouvrir <http://localhost:8081> : directement dans le navigateur, par `just kafka` dans un autre terminal, ou par `F7` sur le processus `kafka-ui` (il ouvre la page puis s'arrête).
2. Dans le menu de gauche, sous le cluster `fleet-logistics`, cliquer sur **Topics**, puis sur **`tracking.positions`**.
3. Onglet **Messages** : une ligne par position publiée. Le **+** en début de ligne déplie le message JSON complet (enveloppe et `data`).
4. Onglet **Consumers** : le groupe `backend-tracking` du back-end, et son retard éventuel sur chaque partition.

![Kafka UI : messages du topic tracking.positions](../images/kafka-ui.png)

## Les tests de bout en bout

`just e2e`, ou `F7` sur le processus `e2e-tests`, lance quatre tests sur l'environnement en cours. Ils jouent le rôle du simulateur, ou lancent le vrai : ils publient des positions dans Kafka, puis vérifient ce qui ressort du back-end, sans navigateur. Aucun ne change l'horloge de la flotte de `just up` : le vrai simulateur y est lancé avec `--follow-clock`, ou avec son propre topic d'horloge. Chaque test raconte ce qu'il fait sous sa ligne de résultat, avec le temps écoulé depuis son début :

```text
tests/test_smoke.py::test_the_real_simulator_fleet_reaches_the_sse_stream_and_moves PASSED [ 33%]
       0.0 s  Started the real simulator for 3 trucks: e2e-d79f276b-…-001 to …-003
       1.1 s  The SSE stream pushed a position for each of the 3 trucks
       2.1 s  e2e-d79f276b-…-001 moved: the SSE stream pushed a new position for it, on its way to another city

tests/test_truck_positions.py::test_rest_api_returns_the_position_of_a_new_truck PASSED [ 66%]
       0.0 s  Published a position of e2e-e3bbfb11-… in Paris to Kafka
       0.0 s  GET /api/tracking/positions returned it

tests/test_truck_positions.py::test_sse_stream_pushes_a_reported_position PASSED [100%]
       0.0 s  Opened the SSE stream /api/tracking/positions/stream
       0.0 s  Published a position of e2e-c4e5ee02-… in Grenoble to Kafka
       0.9 s  The SSE stream pushed it

============================== 3 passed in 2.02s ===============================
```

| Test | Ce qu'il prouve |
|---|---|
| Reprise de l'horloge (`test_clock_restart.py`) | Le vrai simulateur, lancé deux fois de suite à x20 pour un camion en route (parti de Pau) avec son propre topic d'horloge (`e2e-clock-<uuid>`), reprend l'heure simulée au redémarrage : les positions du camion reviennent dans le flux temps réel en quelques secondes, et continuent de changer. Dure environ 25 s. |
| Test de fumée (`test_smoke.py`) | Le **vrai** simulateur, lancé quelques secondes pour sa propre flotte de trois camions, alimente le flux temps réel : chacun des trois camions y arrive, et au moins un camion en route y change de position. |
| API REST (`test_truck_positions.py`) | Une position publiée dans Kafka est enregistrée par le back-end et renvoyée par `GET /api/tracking/positions`. |
| Flux SSE (`test_truck_positions.py`) | Une position publiée dans Kafka est poussée dans le flux temps réel en une seconde environ, comme pour la carte. |

Dans l'interface process-compose, le processus passe à `Completed` à la fin des tests : c'est une tâche qui se termine, pas un service. Le code de sortie (`EXIT CODE`) vaut `0` si tous les tests passent.

Chaque lancement laisse **six camions `e2e-…`** en base, qui apparaissent sur la carte : les trois du test de fumée (qui s'arrête au bout de quelques secondes), là où ils se trouvaient à son arrêt (garés dans leur ville, ou quelque part sur leur trajet pour les deux camions partis en route), celui du test de reprise de l'horloge, sur la route au départ de Pau, un à Paris et un à Grenoble. Il laisse aussi un petit topic `e2e-clock-<uuid>` dans Kafka, sans effet sur l'environnement. Les tests de scénario placent leur camion dans une ville différente pour qu'ils ne se superposent pas. Voir le [dépannage](#dépannage) pour les effacer. Le détail des tests est dans [`e2e/README.md`](../../e2e/README.md).

## Dépannage

| Symptôme | Cause probable | Solution |
|---|---|---|
| `just up` : `infrastructure` ne devient jamais prêt | Docker n'est pas lancé | `colima start`, puis relancer `just up`. |
| `start http server on localhost:8090 failed` | Un autre process-compose tourne déjà | Le retrouver (`process-compose process list`) ou l'arrêter (`just down`). Un seul environnement à la fois : les ports sont fixes. |
| Le back-end met longtemps à être prêt | Première compilation Gradle | Normal au premier lancement (jusqu'à quelques minutes). |
| PostgreSQL ne démarre pas après un changement de version de l'image | Le volume a été créé par une autre version | `docker compose down -v` (efface les données), puis `just up`. |
| Des camions `e2e-…` encombrent la carte | Laissés par `just e2e` | `just clean-e2e`, puis recharger la page. |
| `just check` ou `just test` échoue sur le formatage | Code non formaté | `just fmt`. |
| La carte n'affiche que le relief, sans routes ni camions | Le worker MapLibre n'est pas servi | Redémarrer le processus `web` après toute modification d'`angular.json`. |
| `just tail` ou le simulateur met quelques secondes à se connecter à Kafka | `localhost` est d'abord résolu en IPv6 (`::1`), que Colima ne sert pas | `just tail` et les tests e2e forcent déjà l'IPv4 ; pour le simulateur, c'est une lenteur au démarrage seulement. |

## Sans le poste de pilotage

Pour lancer chaque partie à la main, chacune dans son terminal :

```bash
docker compose up -d --wait                       # infrastructure
cd backend && JAVA_HOME=/opt/homebrew/opt/openjdk@25/libexec/openjdk.jdk/Contents/Home ./gradlew bootRun
cd simulator && uv run simulator --time-factor 10   # comme dans just up (x1 sans l'option) ; publie l'horloge dans `clock`
cd web && npm install && npm start
```

`Ctrl+C` arrête chaque application ; `docker compose down` arrête l'infrastructure (`-v` efface aussi les données PostgreSQL).
