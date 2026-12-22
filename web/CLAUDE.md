# Application web — repères pour Claude

Angular 22 **zoneless**, composants standalone et **signals** ; MapLibre GL 6 avec le fond OpenFreeMap. Tests avec Vitest.

## Structure

- `src/app/tracking/truck-positions.service.ts` : charge `GET /api/tracking/positions`, puis suit le flux SSE `/api/tracking/positions/stream` ; expose `positions`, `live`, `error` en signals et rouvre le flux après une coupure.
- `src/app/tracking/server-sent-events.ts` : jeton d’injection `EVENT_SOURCE_FACTORY` qui crée l’`EventSource` ; les tests le remplacent par `src/testing/fake-event-source.ts` (pas d’`EventSource` dans jsdom).
- `src/app/map/fleet-map.ts` : la carte ; `truck-features.ts` convertit les positions en GeoJSON.
- `proxy.conf.json` : `npm start` renvoie `/api` vers le back-end (`localhost:8080`).

## Commandes

- `npm test -- --watch=false` : tests une fois (sans `--watch=false`, Vitest reste en attente).
- `npm run build` : build de production.
- `npm start` : serveur de développement sur le port 4200. Dans l'environnement `just up`, il tourne déjà : ne pas en lancer un second.

## Pièges connus

- Pas de zone.js : l'état passe par des signals ; une valeur changée hors signal n'est pas affichée.
- Le worker de MapLibre (`maplibre-gl-worker.mjs`) est copié comme asset par `angular.json` et déclaré avec `setWorkerUrl` : sans lui, la carte n'affiche ni les routes ni les camions, sans erreur visible.
- Toute modification d'`angular.json` demande de redémarrer `npm start` (processus `web` dans process-compose).
- Le style de carte et les tuiles viennent d'OpenFreeMap : il faut un accès à Internet.
