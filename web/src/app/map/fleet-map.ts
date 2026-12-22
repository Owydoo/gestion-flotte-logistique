import {
  Component,
  DestroyRef,
  ElementRef,
  afterNextRender,
  effect,
  inject,
  input,
  signal,
  viewChild,
} from '@angular/core';
import type { GeoJSONSource, Map as MapLibreMap } from 'maplibre-gl';
import { TruckPosition } from '../tracking/truck-position';
import { toTruckFeatures } from './truck-features';

const OPENFREEMAP_STYLE = 'https://tiles.openfreemap.org/styles/liberty';
const FRANCE_CENTER: [number, number] = [2.4, 46.6];
const TRUCKS_SOURCE = 'trucks';
/**
 * MapLibre decodes vector tiles and GeoJSON in a web worker that it looks for next to its own module.
 * Angular bundles MapLibre into its own chunks, so the worker file is copied as an asset (see angular.json)
 * and its URL is set explicitly; without it, only raster layers are drawn.
 */
const MAPLIBRE_WORKER_URL = '/maplibre-gl-worker.mjs';

/** Map of France (MapLibre GL + OpenFreeMap) with one dot per truck. */
@Component({
  selector: 'app-fleet-map',
  template: `<div #container class="map"></div>`,
  styles: `
    :host {
      display: block;
    }
    .map {
      width: 100%;
      height: 100%;
    }
  `,
})
export class FleetMap {
  readonly positions = input<readonly TruckPosition[]>([]);

  private readonly container = viewChild.required<ElementRef<HTMLElement>>('container');
  private readonly map = signal<MapLibreMap | null>(null);

  constructor() {
    const destroyRef = inject(DestroyRef);

    afterNextRender(async () => {
      // Loaded lazily: MapLibre is large and only needed once the page is displayed.
      const { Map, NavigationControl, setWorkerUrl } = await import('maplibre-gl');
      setWorkerUrl(MAPLIBRE_WORKER_URL);
      const map = new Map({
        container: this.container().nativeElement,
        style: OPENFREEMAP_STYLE,
        center: FRANCE_CENTER,
        zoom: 5,
      });
      map.addControl(new NavigationControl(), 'top-right');
      map.on('load', () => {
        map.addSource(TRUCKS_SOURCE, { type: 'geojson', data: toTruckFeatures([]) });
        map.addLayer({
          id: 'trucks',
          type: 'circle',
          source: TRUCKS_SOURCE,
          paint: {
            'circle-radius': 8,
            'circle-color': '#1d4ed8',
            'circle-stroke-width': 2,
            'circle-stroke-color': '#ffffff',
          },
        });
        map.addLayer({
          id: 'truck-labels',
          type: 'symbol',
          source: TRUCKS_SOURCE,
          layout: {
            'text-field': ['get', 'truckId'],
            'text-font': ['Noto Sans Regular'],
            'text-size': 12,
            'text-offset': [0, 1.4],
            'text-anchor': 'top',
          },
          paint: { 'text-halo-color': '#ffffff', 'text-halo-width': 1.5 },
        });
        this.map.set(map);
      });
      destroyRef.onDestroy(() => map.remove());
    });

    // Redraws the trucks whenever the map is ready or the positions change.
    effect(() => {
      const map = this.map();
      const features = toTruckFeatures(this.positions());
      map?.getSource<GeoJSONSource>(TRUCKS_SOURCE)?.setData(features);
    });
  }
}
