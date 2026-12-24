# Flotte simulée

Livrée le 2026-12-23, à partir du PRD `prd/0001-flotte-simulee.md` et des tickets `issues/0006` à `issues/0010`.

## Ce que ça fait

Au lancement de `just up`, la carte affiche vingt camions, `truck-001` à `truck-020`, répartis dans une quarantaine de villes françaises. Chaque camion vit sa journée : il reste garé dans une ville de 30 min à 2 h, puis roule à 70 km/h, sur la route, vers une ville voisine (à moins de 300 km), où il se gare à son tour. Au démarrage, la moitié de la flotte est déjà en route. Le temps simulé est accéléré dix fois dans `just up` : on voit les camions avancer. Après un redémarrage du simulateur, l'horloge reprend où elle en était et la flotte continue de bouger.

## Surface technique

- **Simulateur** (`simulator/src/simulator/`), un seul processus pour toute la flotte :
  - `cities.py` et `data/cities.json` : 42 villes et leurs voisines (< 300 km) ;
  - `fleet.py` : génération déterministe (graine 42 par défaut, villes de départ sans remise, rangs impairs en route au démarrage) ;
  - `behaviour.py` : `TruckBehaviour` et `Wandering` (« circule au hasard ») ;
  - `schedule.py` : envois toutes les secondes réelles en route, toutes les 10 secondes à l'arrêt, décalés et sans dérive ;
  - `clock.py` et `clock_topic.py` : horloge simulée (point de référence + facteur), publiée et relue dans le topic `clock` ;
  - `road_routes.py` et `data/routes.json` : 235 trajets routiers précalculés (polylignes encodées), le retour étant l'aller inversé ;
  - `osrm.py` : le script `just routes`, qui interroge la démo publique d'OSRM (1 requête par seconde) ;
  - options : `--fleet-size`, `--id-prefix`, `--seed`, `--time-factor`, `--routes`, `--follow-clock`, `--clock-topic`, `--driving-interval`, `--parked-interval`.
- **Contrats** : nouveau message `ClockSet` v1 (« HorlogeRéglée »), topic compacté `clock`, clé `simulation`. `TruckPositionReported` est inchangé.
- **Back-end et web** : aucun changement de code (le back-end gérait déjà plusieurs camions). Un test de contrat `ClockSetContractTest` a été ajouté côté back-end.
- **Poste de pilotage** : `process-compose.yaml` lance le simulateur avec `--time-factor 10` ; nouvelle recette `just routes`.
- **Tests e2e** : le test de fumée lance une flotte de 3 camions (`--follow-clock`) ; `test_clock_restart.py` redémarre le simulateur, avec son propre topic d'horloge, et vérifie que le camion bouge encore.

## Décisions à connaître

- Décisions 25 (flotte simulée), 26 (horloge interne accélérée) et 27 (reprise de l'horloge) de `docs/03-architecture.md` ; la décision 15 (trajets) est précisée.
- **Le temps simulé ne recule jamais.** Le back-end ignore une position plus ancienne que la dernière connue. Une horloge qui repartait de l'heure actuelle à chaque démarrage figeait donc la flotte (défaut trouvé au contrôle de 0009, corrigé par 0010). Le temps simulé continue de s'écouler pendant l'arrêt du simulateur.
- **Flottes d'essai** : toujours avec un autre préfixe et `--follow-clock`, pour ne pas dérégler l'horloge de la flotte de `just up`.
- **Intervalles d'envoi en secondes réelles, durées des camions en temps simulé** : ne pas mélanger `time.monotonic()` (planification) et `clock.now()` (comportement, messages).
- **Trajets** : géométrie « simplified » d'OSRM (environ 30 points par trajet). À l'échelle d'une région, les camions suivent les routes ; de très près, ils coupent un peu les virages. Le simulateur ne fait aucun appel réseau, et refuse de démarrer s'il manque une paire de voisines.
- **Flux SSE** : il ne pousse que les positions qui changent ; un camion garé n'y apparaît qu'à sa première position.
- **Restes des tests** : chaque `just e2e` laisse des camions `e2e-…` en base et un topic `e2e-clock-<uuid>` dans Kafka.
- **À corriger à part** : `just contracts` met en forme les modèles Python générés autrement que `test_generated_models_are_up_to_date` (lignes de 120 contre 88 caractères).

## Tickets

- `issues/0006-flotte-garee-dans-les-villes.md` — Une flotte de camions garés dans leurs villes — commit `f6eacd0`
- `issues/0007-camions-circulent-entre-villes.md` — Les camions circulent entre villes voisines — commit `fb9fb62`
- `issues/0008-horloge-simulee-acceleree.md` — Horloge simulée accélérée — commit `139fb76`
- `issues/0009-trajets-routiers-precalcules.md` — Trajets routiers précalculés depuis OSRM — commit `5753178`
- `issues/0010-horloge-reprise-au-redemarrage.md` — L'horloge simulée reprend au redémarrage du simulateur — commit `ad2dc9a`
