/** Last known position of a truck, as returned by GET /api/tracking/positions. */
export interface TruckPosition {
  truckId: string;
  latitude: number;
  longitude: number;
  reportedAt: string;
}
