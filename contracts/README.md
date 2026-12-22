# Contrats des messages Kafka

Source de vérité des messages échangés entre le simulateur et le back-end.

- `asyncapi.yaml` : topics (canaux) et messages.
- `schemas/envelope.v1.schema.json` : enveloppe commune (`type`, `version`, `id`, `simulatedTime`, `data`).
- `schemas/truck-position-reported.v1.schema.json` : `TruckPositionReported` (« PositionSignalée » dans l'Event Storming).

| Topic | Message | Clé |
|---|---|---|
| `tracking.positions` | `TruckPositionReported` | identifiant du camion |

Exemple de message :

```json
{
  "type": "TruckPositionReported",
  "version": 1,
  "id": "6f1c1f0e-1d6b-4c8e-9a43-1f0f3f6b2a01",
  "simulatedTime": "2026-12-22T10:00:00Z",
  "data": { "truckId": "truck-001", "latitude": 45.7578, "longitude": 4.832 }
}
```

Pour l'instant, les modèles sont écrits à la main de chaque côté :
`TruckPositionReportedMessage` (Kotlin) et `simulator/src/simulator/messages.py` (Python).
La génération de code depuis ces schémas viendra dans un ticket suivant.
