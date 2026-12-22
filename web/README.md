# Application web

Interface de l'exploitant : carte de France (MapLibre GL + fond OpenFreeMap) avec la dernière position de chaque camion.

```bash
npm install
npm start          # ng serve sur http://localhost:4200 ; /api est relayé vers le back-end (proxy.conf.json)
npm run build      # build de production dans dist/
npm test -- --watch=false   # tests unitaires (Vitest, sans navigateur)
```

Au démarrage, l'application charge les positions par `GET /api/tracking/positions`
(service `TruckPositionsService`, exposé en signals) et dessine les camions dans un calque GeoJSON.
