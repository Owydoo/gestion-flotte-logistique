import type { FeatureCollection, Point } from 'geojson';
import { TruckPosition } from '../tracking/truck-position';

export interface TruckProperties {
  truckId: string;
}

/** Converts truck positions into the GeoJSON drawn by the map (longitude first). */
export function toTruckFeatures(
  positions: readonly TruckPosition[],
): FeatureCollection<Point, TruckProperties> {
  return {
    type: 'FeatureCollection',
    features: positions.map((position) => ({
      type: 'Feature',
      id: position.truckId,
      geometry: { type: 'Point', coordinates: [position.longitude, position.latitude] },
      properties: { truckId: position.truckId },
    })),
  };
}
