# CLAUDE.md

## Contexte du projet

Application de gestion de flotte logistique : véhicules, chauffeurs, tournées, maintenance.
Le squelette de bout en bout est en place (voir « Fonctionnalités livrées »). Tout se lance avec `just up` ; `just check` vérifie vite une modification (formatage et tests sans Docker), `just test` lance tous les tests, `just e2e` les tests de bout en bout sur l'environnement lancé, `just fmt` formate le code. Un hook formate chaque fichier modifié par Claude (`.claude/hooks/format-file.sh`).

Documentation de référence, à lire avant de travailler :

- `docs/01-vision.md` : vision à terme et périmètre du prototype.
- `docs/02-evenements.md` : Event Storming du prototype.
- `docs/03-architecture.md` : architecture technique et tableau des décisions.
- `docs/guides/fonctionnement.md` : comment les briques travaillent ensemble aujourd'hui.
- `docs/guides/poste-de-pilotage.md` : commandes `just`, interface process-compose, dépannage.

## Stack et architecture

- **Back-end** : Spring Boot + Kotlin, monolithe modulaire (modules Flotte, Commandes, Suivi), architecture hexagonale vérifiée par ArchUnit, Spring Data JPA + Flyway sur PostgreSQL (un schéma par module).
- **Événements** : Kafka, messages JSON avec enveloppe commune ; les modules ne communiquent que par Kafka.
- **Contrats** : AsyncAPI + JSON Schema dans `contracts/`, source de vérité ; le code Kotlin et Python est généré depuis les schémas.
- **Simulateur** : Python (`uv`) ; il génère la flotte, les commandes et les positions, joue les conducteurs et détient l'horloge simulée.
- **Web** : Angular (signals), MapLibre GL + OpenFreeMap ; SSE pour le temps réel, REST pour les actions.
- **Tests de bout en bout** : Python (pytest) dans `e2e/`, sur le back-end et les échanges de données, sans navigateur.
- **Local** : Docker Compose pour l'infrastructure (Kafka, PostgreSQL, Kafka UI) ; les applications tournent sur la machine.
- **Poste de pilotage** : process-compose (lancement ordonné, logs par application au clavier) et `just` pour les commandes du projet (`just up`, `just kafka`, `just tail <topic>`…).

Toute nouvelle décision technique est ajoutée au tableau des décisions de `docs/03-architecture.md`.

## Conventions

- Langue : documentation et échanges en français ; code (noms de variables, fonctions) en anglais.
- Commits : messages courts en français, à l'impératif (ex. « Ajoute le modèle Véhicule »).
- Travailler sur une branche dédiée pour chaque changement significatif ; `main` reste stable.
- Ne rien pousser vers un dépôt distant sans demande explicite. Le dépôt distant est `origin`, un dépôt GitHub privé.

## Organisation des docs et tickets

- `docs/01-vision.md`, `docs/02-evenements.md`, `docs/03-architecture.md` : documents de référence, tenus à jour à chaque changement.
- `prd/<NNNN>-<slug>.md` : un PRD par fonctionnalité, avec sa propre numérotation.
- `issues/<NNNN>-<slug>.md` : tous les tickets, **à plat** (pas de sous-dossier par fonctionnalité), avec une **numérotation unique pour tout le projet** : un nouveau ticket prend le numéro qui suit le plus grand existant, sans jamais repartir à 0001. Les commits citent le ticket par `(#NNNN)`.
- Un ticket renvoie à son PRD par son champ `Parent` ; c'est ce lien qui regroupe les tickets d'une fonctionnalité.
- `docs/features/<slug>.md` : une page par fonctionnalité livrée (ce qu'elle fait, surface technique, décisions, tickets et commits), référencée dans « Fonctionnalités livrées » ci-dessous.
- Ne pas déplacer ni renuméroter un ticket existant : les commits, les champs « Blocked by » et `docs/features/` y renvoient. Si `issues/` devient trop chargé, les tickets terminés pourront être archivés dans `issues/done/` en gardant leur numéro, à condition que la numérotation des nouveaux tickets en tienne compte.

## Travail partagé terminal / projet Claude

Ce dossier est utilisé à la fois depuis le terminal (`claude` lancé ici) et depuis le projet Claude dans l'app.
Git est la source de vérité entre les deux :

- Une seule source modifie les mêmes fichiers à la fois. Ne pas éditer un fichier en parallèle depuis le terminal et depuis le projet Claude.
- Avant de commencer : `git status` pour voir les changements en cours de l'autre côté.
- Terminer une session de travail par un commit, pour que l'autre côté reparte d'un état propre.

## Fonctionnalités livrées

- [Squelette de bout en bout](docs/features/squelette-bout-en-bout.md) — un camion simulé roule sur la carte, de Kafka au web
