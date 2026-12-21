# 01 — Vision et périmètre

> Projet d'exercice, sans usage commercial : le but est de pratiquer le front, le back, le mobile et l'architecture événementielle sur un scénario métier réaliste mais fictif.

## Problème

Un exploitant de transport doit confier chaque nouvelle commande au bon camion.
Pour cela, il doit savoir à tout moment :

- où se trouve chaque camion ;
- si le camion est en mission ou non ;
- quand et où il sera disponible.

## Acteurs

- **Exploitant** : crée les commandes, regarde la carte et affecte chaque commande à un camion.
- **Conducteur** : conduit un camion et réalise les missions. Son application mobile envoie la position GPS et l'avancement de la mission.

## Concepts

- **Camion** : un véhicule de la flotte et son conducteur. Pour l'instant, le camion et le conducteur ne forment qu'une seule entité.
- **Commande** : un seul trajet, avec un lieu et une heure théorique de chargement, et un lieu et une heure théorique de livraison.
- **Mission** : une commande affectée à un camion. Le conducteur fait avancer son statut depuis l'application mobile :
  `affectée` → `chargée` → `livrée`.
- **Position** : un point GPS (latitude, longitude, horodatage) envoyé par l'application mobile du conducteur.
- **Disponibilité** : l'heure et le lieu où un camion sera libre. Pour un camion en mission (non `livrée`), c'est l'heure théorique et le lieu de livraison de la mission en cours. Pour un camion sans mission, c'est maintenant, à sa position actuelle. Aucune prédiction n'est calculée.
- **Horloge simulée** : tout le système (simulateur, back-end, web, mobile) lit l'heure sur une même horloge, qui peut être accélérée. Les heures théoriques des commandes et la disponibilité sont exprimées dans ce temps simulé.

## Parcours principal

1. L'exploitant crée une commande (chargement et livraison, avec lieux et heures théoriques).
2. Il voit sur la carte de France le point de chargement de la commande et les camions autour, en temps réel.
3. Il clique sur un camion pour voir qui le conduit, s'il est en mission, et quand et où il sera disponible.
4. Il choisit un camion et lui affecte la commande, qui devient une mission.
5. Le conducteur reçoit la mission sur son application mobile.
6. Il signale « chargé » au point de chargement, puis « livré » au point de livraison : le camion redevient disponible.

## Données temps réel

- L'application mobile du conducteur envoie ses positions GPS, qui passent par Kafka.
- **Simulateur** : un outil local remplace les téléphones. Il génère des trajets réalistes pour des centaines ou des milliers de camions.
- **Temps accéléré** : l'horloge simulée peut être accélérée (par exemple, 1 heure simulée par minute réelle) pour voir une mission se dérouler rapidement. Le simulateur joue aussi les actions des conducteurs (« chargé », « livré »).

## Hors périmètre, pour l'instant

- Commandes à plusieurs arrêts (tournées).
- Prédiction de l'heure d'arrivée, calcul d'itinéraire, temps de conduite réglementaires.
- Suggestion automatique du meilleur camion.
- Types de camions, capacités, contraintes de chargement.
- Autres données télématiques (vitesse, carburant, kilométrage, alertes).
- Maintenance, facturation, portail client.

## Vue d'ensemble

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

## Décisions

- Une horloge simulée unique sert de référence à tout le système.
- Le conducteur fait avancer la mission depuis l'application mobile.
- Le camion et le conducteur ne forment qu'une seule entité, pour l'instant.

## Questions ouvertes

- **Retard** : que montre la carte quand l'heure théorique de livraison est passée alors que la mission n'est pas `livrée` ?
