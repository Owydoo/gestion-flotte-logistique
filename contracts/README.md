# Contrats des messages Kafka

Source de vérité des messages échangés entre le simulateur et le back-end.

- `asyncapi.yaml` : topics (canaux) et messages.
- `schemas/envelope.v1.schema.json` : enveloppe commune (`type`, `version`, `id`, `simulatedTime`, `data`).
- `schemas/truck-position-reported.v1.schema.json` : `TruckPositionReported` (« PositionSignalée » dans l'Event Storming).
  Il respecte l'enveloppe, mais en reprend les champs un à un (`$ref` vers `envelope.v1.schema.json#/properties/...`)
  plutôt qu'avec un `allOf` : les générateurs produisent ainsi une classe simple de chaque côté.
- `schemas/clock-set.v1.schema.json` : `ClockSet` (« HorlogeRéglée »), le point de référence de l'horloge simulée
  (`referenceSimulatedTime`, `referenceRealTime` en heure murale UTC, `speed` ≥ 0, 0 = pause) ; `simulatedTime` = l'heure
  simulée de référence. Heure simulée courante = `referenceSimulatedTime + (maintenant réel − referenceRealTime) × speed`.

| Topic | Message | Clé |
|---|---|---|
| `tracking.positions` | `TruckPositionReported` | identifiant du camion |
| `clock` (compacté, une partition) | `ClockSet` | `simulation` (fixe : une seule horloge) |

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

```json
{
  "type": "ClockSet",
  "version": 1,
  "id": "0b6b9a4e-58f4-4c55-9a52-7c0d1f6f6c11",
  "simulatedTime": "2026-12-23T18:00:00Z",
  "data": { "referenceSimulatedTime": "2026-12-23T18:00:00Z", "referenceRealTime": "2026-12-23T09:00:00Z", "speed": 10.0 }
}
```

## Code généré

Aucun modèle de message n'est écrit à la main : on modifie les schémas, puis on régénère.

| Côté | Outil | Code généré | Régénération |
|---|---|---|---|
| Python (simulateur) | `datamodel-code-generator` (modèles Pydantic v2) | `simulator/src/simulator/generated/`, **commité** | `cd simulator && uv run datamodel-codegen` |
| Kotlin (back-end) | plugin Gradle `json-kotlin-gradle` (data classes) | `backend/build/generated-sources/kotlin/`, **non commité**, package `com.fleetlogistics.contracts` | automatique à chaque build Gradle (tâche `generate`) |

- Côté Python, les options de génération sont dans `[tool.datamodel-codegen]` de `simulator/pyproject.toml`.
  Le test `tests/test_generated_models.py` régénère dans un dossier temporaire et échoue si le code commité n'est plus à jour.
- Côté Kotlin, seuls les adaptateurs Kafka peuvent utiliser les classes générées (règle ArchUnit).

## Tests de contrat

- Python : `simulator/tests/test_messages.py` valide les octets réellement envoyés à Kafka contre l'enveloppe et le schéma du message (`jsonschema`).
- Kotlin : `TruckPositionContractTest` valide un message sérialisé contre les mêmes schémas (`com.networknt:json-schema-validator`)
  et vérifie que le consommateur l'accepte. `ClockSetContractTest` (paquet `com.fleetlogistics.contracts`, car aucun module
  ne lit encore le topic `clock`) valide `ClockSet` et vérifie que la classe générée lit un message du simulateur.

Rendre un champ obligatoire dans un schéma sans mettre à jour le code fait échouer les tests Python et la compilation des tests Kotlin.
