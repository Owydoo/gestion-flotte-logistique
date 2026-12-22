# Simulateur

Joue le monde extérieur. Pour l'instant : publie toutes les 10 secondes, dans le topic
`tracking.positions`, la position fixe d'un camion garé à Lyon (`truck-001`).

```bash
uv run simulator                 # Kafka sur localhost:9092
uv run simulator --interval 2    # autre intervalle, en secondes
uv run pytest                    # tests
```
