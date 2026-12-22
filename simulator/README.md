# Simulateur

Joue le monde extérieur. Pour l'instant : le camion `truck-001` fait l'aller-retour en ligne droite
entre Lyon et Grenoble (environ 95 km) à 70 km/h, et publie sa position **toutes les secondes**
dans le topic `tracking.positions`. Le temps est le temps réel (pas encore d'horloge simulée).

Le calcul du trajet est caché derrière les interfaces `Route` et `RouteCalculator`
(`src/simulator/routes.py`) : les trajets routiers précalculés les implémenteront plus tard.

```bash
uv run simulator                 # Kafka sur localhost:9092
uv run simulator --interval 2    # autre intervalle, en secondes
uv run simulator --speed 500     # autre vitesse, en km/h (pratique pour voir le camion bouger de loin)
uv run simulator --truck-id t-2  # autre identifiant de camion (par défaut truck-001)
uv run pytest                    # tests
uv run datamodel-codegen         # régénère src/simulator/generated/ depuis contracts/schemas (à commiter)
```

Les modèles de messages (`src/simulator/generated/`) sont générés depuis `contracts/schemas` : ne pas les modifier à la main.
