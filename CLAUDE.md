# CLAUDE.md

## Contexte du projet

Application de gestion de flotte logistique : véhicules, chauffeurs, tournées, maintenance.
Le projet démarre : stack et architecture ne sont pas encore choisies. Mettre ce fichier à jour dès qu'elles le sont.

## Conventions

- Langue : documentation et échanges en français ; code (noms de variables, fonctions) en anglais.
- Commits : messages courts en français, à l'impératif (ex. « Ajoute le modèle Véhicule »).
- Travailler sur une branche dédiée pour chaque changement significatif ; `main` reste stable.
- Ne rien pousser vers un dépôt distant sans demande explicite (aucun remote configuré pour l'instant).

## Travail partagé terminal / projet Claude

Ce dossier est utilisé à la fois depuis le terminal (`claude` lancé ici) et depuis le projet Claude dans l'app.
Git est la source de vérité entre les deux :

- Une seule source modifie les mêmes fichiers à la fois. Ne pas éditer un fichier en parallèle depuis le terminal et depuis le projet Claude.
- Avant de commencer : `git status` pour voir les changements en cours de l'autre côté.
- Terminer une session de travail par un commit, pour que l'autre côté reparte d'un état propre.
