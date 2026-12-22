# 02 — Event Storming

> Première version de l'Event Storming, construite à partir de la partie [Prototype (v1)](01-vision.md#prototype-v1) de la vision : elle ne couvre que le prototype.
> Les noms métier sont en français ici ; ils seront traduits en anglais dans le code.
> Dans le prototype, le conducteur est joué par le simulateur : les commandes envoyées « par le conducteur » viennent du simulateur.

## Légende

- **Événement** (orange) : un fait passé, qui a eu lieu dans le système.
- **Commande** (bleu) : une intention, envoyée par un acteur ou un système.
- **Acteur** (jaune) : la personne ou le système qui envoie une commande.
- **Agrégat** (jaune clair) : l'objet qui reçoit la commande, vérifie les règles et émet l'événement.
- **Politique** (violet) : une réaction automatique, « quand tel événement arrive, alors faire telle commande ».
- **Vue** (vert) : les données lues par un écran.

## Les événements, dans l'ordre du parcours

1. `HorlogeRéglée` : l'horloge simulée démarre, change de vitesse ou se met en pause.
2. `CamionEnregistré` : un camion (et son conducteur) rejoint la flotte. Pour l'exercice, la flotte est générée par le simulateur au démarrage.
3. `CommandeCréée` : le simulateur a généré une commande (lieu et heure théoriques de chargement et de livraison), qui est proposée à l'exploitant.
4. `CommandeAffectée` : l'exploitant a confié la commande à un camion. La commande devient une mission.
5. `PositionSignalée` : le simulateur (à terme, l'application mobile) a envoyé un point GPS. C'est l'événement le plus fréquent.
6. `ChargementSignalé` : le conducteur a indiqué « chargé ».
7. `LivraisonSignalée` : le conducteur a indiqué « livré ». Le camion redevient disponible.

## Commandes, acteurs et règles

- **RéglerHorloge**, par le développeur, via le simulateur, sur l'**Horloge** → `HorlogeRéglée`.
  - Règle : la vitesse est positive ; 0 veut dire pause.
- **EnregistrerCamion**, par le simulateur, sur le **Camion** → `CamionEnregistré`.
- **CréerCommande**, par le simulateur, sur la **Commande** → `CommandeCréée`.
  - Règle : l'heure de chargement est avant l'heure de livraison.
  - Règle : aucune autre commande n'est `à affecter`.
- **AffecterCommande**, par l'exploitant, sur la **Commande** → `CommandeAffectée`.
  - Règle : la commande n'est pas déjà affectée.
- **SignalerPosition**, par le simulateur (à terme, l'application mobile), sur le **Suivi de camion** → `PositionSignalée`.
- **SignalerChargement**, par le conducteur, sur la **Commande** → `ChargementSignalé`.
  - Règle : la commande est affectée à ce camion et pas encore chargée.
- **SignalerLivraison**, par le conducteur, sur la **Commande** → `LivraisonSignalée`.
  - Règle : la commande est chargée.

## Agrégats

Le module du back-end (ou le composant) qui porte chaque agrégat est indiqué entre parenthèses ; voir [03-architecture.md](03-architecture.md).

- **Horloge** (simulateur) : l'heure simulée et sa vitesse. Il n'y en a qu'une.
- **Camion** (module Flotte) : son identité et son conducteur.
- **Suivi de camion** (module Suivi) : la dernière position connue du camion et sa disponibilité. La position est séparée du Camion, parce que c'est un flux très fréquent, qui n'a pas le même rythme que les données de référence de la flotte.
- **Commande** (module Commandes) : les lieux et heures théoriques, le camion affecté et le statut :
  `à affecter` → `affectée` → `chargée` → `livrée`.

## Politiques

- Au démarrage du simulateur, puis quand `CommandeAffectée`, alors **le simulateur génère une commande**. Il y a ainsi toujours une commande à affecter.
- Quand `CommandeAffectée`, alors **notifier le conducteur**. Dans le prototype, c'est le simulateur qui est notifié et qui fait rouler le camion vers le chargement.
- Quand `CommandeAffectée`, `ChargementSignalé` ou `LivraisonSignalée`, alors **recalculer la disponibilité** du camion.
- Quand `PositionSignalée`, alors **mettre à jour la carte** en temps réel.

## Vues

- **Carte de la flotte** (web, exploitant) : pour chaque camion, sa position, son statut (libre ou en mission) et sa disponibilité (heure et lieu).
- **Détail d'un camion** (web, exploitant) : son conducteur, sa mission en cours et sa disponibilité.
- **Commande à affecter** (web, exploitant) : la commande `à affecter`, avec son point de chargement sur la carte.
- **Ma mission** (mobile, conducteur) : la mission en cours, avec les boutons « chargé » et « livré ». Dans le prototype, cette vue n'existe que sous forme de maquette.

## Diagramme

```mermaid
flowchart LR
    EXP([Exploitant]):::actor
    CON([Conducteur<br/>joué par le simulateur]):::actor
    SIM([Simulateur<br/>à terme : application mobile]):::actor
    GEN([Simulateur]):::actor

    C1[CréerCommande]:::cmd --> A1[Commande]:::agg --> E1[CommandeCréée]:::evt
    C2[AffecterCommande]:::cmd --> A2[Commande]:::agg --> E2[CommandeAffectée]:::evt
    C3[SignalerPosition]:::cmd --> A3[Suivi de camion]:::agg --> E3[PositionSignalée]:::evt
    C4[SignalerChargement]:::cmd --> A4[Commande]:::agg --> E4[ChargementSignalé]:::evt
    C5[SignalerLivraison]:::cmd --> A5[Commande]:::agg --> E5[LivraisonSignalée]:::evt

    GEN --> C1
    EXP --> C2
    SIM --> C3
    CON --> C4
    CON --> C5

    E2 --> P1{{Notifier le conducteur}}:::policy
    E2 & E4 & E5 --> P2{{Recalculer la disponibilité}}:::policy
    E3 --> P3{{Mettre à jour la carte}}:::policy
    START([Démarrage du simulateur]):::actor --> P4{{Générer une commande}}:::policy
    E2 --> P4
    P4 --> C1

    P1 --> V4[Ma mission]:::view
    P2 --> V1[Carte de la flotte]:::view
    P3 --> V1
    E1 --> V3[Commande à affecter]:::view

    classDef evt fill:#f4a261,stroke:#c0702f,color:#000
    classDef cmd fill:#8ecae6,stroke:#3a86a8,color:#000
    classDef actor fill:#ffd166,stroke:#c9a227,color:#000
    classDef agg fill:#fff3b0,stroke:#c9a227,color:#000
    classDef policy fill:#cdb4db,stroke:#8e6aa8,color:#000
    classDef view fill:#b7e4c7,stroke:#52a06f,color:#000
```

## Questions ouvertes

- **Missions enchaînées** : peut-on affecter une commande à un camion déjà en mission, pour qu'il la fasse ensuite ? Si oui, sa disponibilité devient l'heure et le lieu de livraison de sa *dernière* mission prévue, et l'application mobile affiche une file de missions.
- **Annulation et réaffectation** : l'exploitant peut-il annuler une commande, ou la retirer à un camion pour la donner à un autre ?
- **Retard** (reprise de 01-vision.md) : quand l'heure théorique est dépassée sans que la mission soit `chargée` ou `livrée`, émet-on un événement `RetardConstaté` et l'affiche-t-on sur la carte ?
- **Positions perdues** : si un camion n'envoie plus de position depuis un moment, l'affiche-t-on comme « hors ligne » ?
