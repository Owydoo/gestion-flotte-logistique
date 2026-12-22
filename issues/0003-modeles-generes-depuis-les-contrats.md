# 0003 — Les modèles de messages sont générés depuis les contrats

**Type** : AFK

Références : `docs/03-architecture.md` (section « Messages et contrats », décisions 5 et 6).

## What to build

Le dossier `contracts/` devient la seule source de vérité des messages Kafka : les modèles écrits à la main dans `0001` sont remplacés par du code généré, des deux côtés, et des tests de contrat vérifient les messages réellement produits.

- **Contrats** : un fichier **AsyncAPI** (YAML) décrit le topic des positions et le message `PositionSignalée`, en s'appuyant sur les JSON Schema de l'enveloppe et des données.
- **Python** : modèles Pydantic générés avec `datamodel-code-generator`, utilisés par le simulateur.
- **Kotlin** : data classes générées par un plugin Gradle à partir des JSON Schema, utilisées par l'adaptateur Kafka du module Suivi (jamais par le domaine).
- **Tests de contrat** : de chaque côté, un test valide les messages produits contre les JSON Schema de `contracts/`.
- **Commande de régénération** : documentée dans le `README.md` (elle deviendra `just contracts` dans `0004`).

## Acceptance criteria

- [ ] `contracts/` contient le fichier AsyncAPI, le JSON Schema de l'enveloppe et celui de `PositionSignalée`.
- [ ] Le simulateur utilise les modèles Pydantic générés ; il ne reste aucun modèle de message écrit à la main côté Python.
- [ ] Le back-end utilise les data classes générées dans son adaptateur Kafka ; il ne reste aucun modèle de message écrit à la main côté Kotlin ; le domaine ne dépend pas des classes générées (vérifié par ArchUnit).
- [ ] La génération Kotlin s'exécute pendant le build Gradle ; la génération Python s'exécute par une commande documentée.
- [ ] Un test de contrat Python et un test de contrat Kotlin valident les messages produits contre les JSON Schema.
- [ ] Rendre un champ obligatoire dans le schéma sans mettre à jour le code fait échouer la compilation ou les tests des deux côtés.
- [ ] Le comportement de bout en bout de `0001` est inchangé (le camion apparaît toujours sur la carte).

## Blocked by

- `issues/0001-camion-fixe-sur-la-carte.md`
