# 01 — Vision et périmètre

> Projet d'exercice, sans usage commercial : le but est de pratiquer le front, le back, le mobile et l'architecture événementielle sur un scénario métier réaliste mais fictif.

Ce document a deux parties :

- **[Vision à terme](#vision-à-terme)** : où le projet pourrait aller, sans engagement.
- **[Prototype (v1)](#prototype-v1)** : ce qui est détaillé et construit maintenant.

## Vision à terme

> Cette partie décrit où le projet pourrait aller, sans engagement. Seul le prototype (partie suivante) est détaillé et construit.

### Ambition

Donner à un exploitant de transport un outil unique pour piloter sa flotte au quotidien. L'outil doit couvrir quatre besoins : savoir où sont ses camions, leur confier les bonnes commandes, suivre leur exécution et garder la flotte en état de rouler.

### Domaines

Légende : ✅ dans le prototype, ⚠️ partiellement, ❌ hors prototype.

| Domaine | Ce qu'il couvre | Prototype |
|---|---|---|
| **Commandes et missions** | Création des commandes, affectation à un camion, suivi de l'avancement. Plus tard : commandes à plusieurs arrêts (tournées). | ✅ trajet simple |
| **Suivi temps réel** | Positions GPS, carte de la flotte, disponibilité des camions. Plus tard : retards, prédiction de l'heure d'arrivée. | ✅ positions et disponibilité |
| **Flotte** | Camions, types, capacités, contraintes de chargement. | ⚠️ camion minimal |
| **Conducteurs** | Conducteurs distincts des camions, temps de conduite réglementaires. | ⚠️ fusionné avec le camion |
| **Aide à la décision** | Calcul d'itinéraire, suggestion automatique du meilleur camion pour une commande. | ❌ |
| **Télématique** | Vitesse, carburant, kilométrage, alertes. | ❌ |
| **Maintenance** | Entretiens planifiés, pannes, immobilisation des camions. | ❌ |
| **Facturation et clients** | Facturation des commandes, portail client pour suivre ses livraisons. | ❌ |

### Principes qui resteront valables

- Architecture événementielle : les domaines communiquent par événements (Kafka), ce qui permet d'en ajouter sans réécrire les autres.
- Une horloge simulée commune, pour pouvoir jouer des scénarios en temps accéléré.
- Le simulateur reste un acteur à part entière pour tester à grande échelle.

## Prototype (v1)

### Problème

Un exploitant de transport doit confier chaque nouvelle commande au bon camion.
Pour cela, il doit savoir à tout moment :

- où se trouve chaque camion ;
- si le camion est en mission ou non ;
- quand et où il sera disponible.

### Acteurs

- **Exploitant** : crée les commandes, regarde la carte et affecte chaque commande à un camion.
- **Conducteur** : conduit un camion et réalise les missions. Son application mobile envoie la position GPS et l'avancement de la mission.

### Concepts

- **Camion** : un véhicule de la flotte et son conducteur. Pour l'instant, le camion et le conducteur ne forment qu'une seule entité.
- **Commande** : un seul trajet, avec un lieu et une heure théorique de chargement, et un lieu et une heure théorique de livraison.
- **Mission** : une commande affectée à un camion. Le conducteur fait avancer son statut depuis l'application mobile :
  `affectée` → `chargée` → `livrée`.
- **Position** : un point GPS (latitude, longitude, horodatage) envoyé par l'application mobile du conducteur.
- **Disponibilité** : l'heure et le lieu où un camion sera libre. Pour un camion en mission (non `livrée`), c'est l'heure théorique et le lieu de livraison de la mission en cours. Pour un camion sans mission, c'est maintenant, à sa position actuelle. Aucune prédiction n'est calculée.
- **Horloge simulée** : tout le système (simulateur, back-end, web, mobile) lit l'heure sur une même horloge, qui peut être accélérée. Les heures théoriques des commandes et la disponibilité sont exprimées dans ce temps simulé.

### Parcours principal

1. L'exploitant crée une commande (chargement et livraison, avec lieux et heures théoriques).
2. Il voit sur la carte de France le point de chargement de la commande et les camions autour, en temps réel.
3. Il clique sur un camion pour voir qui le conduit, s'il est en mission, et quand et où il sera disponible.
4. Il choisit un camion et lui affecte la commande, qui devient une mission.
5. Le conducteur reçoit la mission sur son application mobile.
6. Il signale « chargé » au point de chargement, puis « livré » au point de livraison : le camion redevient disponible.

### Données temps réel

- L'application mobile du conducteur envoie ses positions GPS, qui passent par Kafka.
- **Simulateur** : un outil local remplace les téléphones. Il génère des trajets réalistes pour des centaines ou des milliers de camions.
- **Temps accéléré** : l'horloge simulée peut être accélérée (par exemple, 1 heure simulée par minute réelle) pour voir une mission se dérouler rapidement. Le simulateur joue aussi les actions des conducteurs (« chargé », « livré »).

### Hors périmètre

Tout ce qui est marqué ⚠️ ou ❌ dans le tableau des [domaines](#domaines) : tournées, prédiction d'arrivée, itinéraires, temps de conduite, suggestion de camion, types et capacités de camions, télématique, maintenance, facturation et portail client.

### Vue d'ensemble

```mermaid
flowchart LR
    subgraph Terrain
        APP[Application mobile conducteur]
        SIM[Simulateur GPS<br/>temps accéléré]
    end
    KAFKA[(Kafka<br/>positions)]
    BACK[Back-end<br/>camions, conducteurs,<br/>commandes, missions]
    WEB[Application web exploitant<br/>carte de France temps réel]
    EXP((Exploitant))
    CON((Conducteur))

    CON --> APP
    APP -- positions GPS,<br/>avancement mission --> KAFKA
    SIM -. remplace les téléphones .-> KAFKA
    KAFKA --> BACK
    BACK -- positions en temps réel --> WEB
    EXP --> WEB
    WEB -- crée et affecte les commandes --> BACK
    BACK -- mission affectée --> APP
    CLOCK[Horloge simulée] -. heure commune .-> SIM & BACK & WEB & APP
```

### Décisions

- Une horloge simulée unique sert de référence à tout le système.
- Le conducteur fait avancer la mission depuis l'application mobile.
- Le camion et le conducteur ne forment qu'une seule entité, pour l'instant.

### Questions ouvertes

- **Retard** : que montre la carte quand l'heure théorique de livraison est passée alors que la mission n'est pas `livrée` ?
