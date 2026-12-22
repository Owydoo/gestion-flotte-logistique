# Application web

Interface de l'exploitant : carte de France (MapLibre GL + fond OpenFreeMap) avec la position de chaque camion, mise à jour en temps réel.

```bash
npm install
npm start          # ng serve sur http://localhost:4200 ; /api est relayé vers le back-end (proxy.conf.json)
npm run build      # build de production dans dist/
npm test -- --watch=false   # tests unitaires (Vitest, sans navigateur)
```

Au démarrage, le service `TruckPositionsService` charge les positions par `GET /api/tracking/positions`, puis suit le flux
temps réel `GET /api/tracking/positions/stream` (SSE, un lot de positions changées par seconde). Il expose l'état en
signals (`positions`, `live`, `error`) et rouvre le flux après une coupure. Le composant `FleetMap` dessine les camions
dans un calque GeoJSON.

Le worker de MapLibre (`maplibre-gl-worker.mjs`) est copié comme asset par `angular.json` et déclaré avec
`setWorkerUrl` : sans lui, la carte n'affiche ni les routes ni les camions. Redémarrer `npm start` après toute
modification d'`angular.json`.

Voir aussi [Fonctionnement du projet](../docs/guides/fonctionnement.md).
