# Contrats — repères pour Claude

Source de vérité des messages Kafka. Aucun modèle de message n'est écrit à la main : on modifie les schémas, puis on régénère. Détails dans `README.md`.

## Ajouter ou modifier un message

1. Écrire ou modifier le JSON Schema (draft-07) dans `schemas/<nom>.v<version>.schema.json`. Reprendre les champs de l'enveloppe un à un (`$ref` vers `envelope.v1.schema.json#/properties/...`), **sans `allOf`** : les générateurs produisent alors une classe simple de chaque côté.
2. Déclarer le canal (topic) et le message dans `asyncapi.yaml` (AsyncAPI 3.0), et la clé du message (l'identifiant de l'entité).
3. `just contracts` à la racine : régénère les modèles Python (`simulator/src/simulator/generated/`, commités) et Kotlin (`backend/build/`, non commités).
4. Ajouter un exemple de message valide et invalide aux tests de contrat des deux côtés (`simulator/tests/test_messages.py`, `backend/.../adapters/inbound/kafka/*ContractTest.kt`).
5. Mettre à jour la liste des topics de `docs/03-architecture.md` et le tableau du `README.md`.

## Règles

- Un changement incompatible (champ retiré ou renommé, type changé) crée une nouvelle version : `.v2.schema.json` et `version: 2`, sans modifier la v1.
- Noms des messages en anglais, au passé (`TruckPositionReported`) ; noms des topics `<module>.<sujet>` (`tracking.positions`).
- `just test` vérifie que le code Python commité est à jour (`test_generated_models_are_up_to_date`).
