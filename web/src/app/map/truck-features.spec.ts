import { toTruckFeatures } from './truck-features';

describe('toTruckFeatures', () => {
  it('places each truck at [longitude, latitude]', () => {
    const features = toTruckFeatures([
      {
        truckId: 'truck-001',
        latitude: 45.7578,
        longitude: 4.832,
        reportedAt: '2026-12-22T10:00:00Z',
      },
    ]);

    expect(features.features).toHaveLength(1);
    expect(features.features[0].geometry.coordinates).toEqual([4.832, 45.7578]);
    expect(features.features[0].properties.truckId).toBe('truck-001');
  });
});
