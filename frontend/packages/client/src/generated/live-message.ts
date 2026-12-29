// Generated from /contracts by `pnpm generate`. Do not edit.

/**
 * Server to client messages on GET /api/live/v1/lines/{lineId}/stream (WebSocket). The first message is always a snapshot; a reconnecting client gets a new one and replaces its state. The client sends nothing. Close codes: 4404 unknown line, 1013 client too slow.
 */
export type LiveMessage = Snapshot | VehicleUpdate | ArrivalsUpdate | VehicleGone;

export interface Snapshot {
  type: "snapshot";
  sentAt: string;
  vehicles: VehicleMoved[];
  arrivals: ArrivalsPredicted[];
}
/**
 * Accepted position snapped to its line. Producer: tracking. Consumers: arrivals, live. Event id: `moved:{vehicleId}:{recordedAt epoch ms}`.
 */
export interface VehicleMoved {
  vehicleId: string;
  tripId: string;
  lineId: string;
  direction: "northbound" | "southbound";
  recordedAt: string;
  /**
   * Snapped to the path.
   */
  latitude: number;
  /**
   * Snapped to the path.
   */
  longitude: number;
  speedKmh: number;
  /**
   * Distance from the first stop of the direction.
   */
  progressMeters: number;
  offRouteMeters: number;
}
/**
 * Predicted arrivals of one vehicle at its remaining stops. Producer: arrivals. Consumer: live. Replaces any earlier prediction of the same vehicle. Event id: `arrivals:{vehicleId}:{basedOn epoch ms}`.
 */
export interface ArrivalsPredicted {
  vehicleId: string;
  tripId: string;
  lineId: string;
  direction: "northbound" | "southbound";
  /**
   * recordedAt of the position used.
   */
  basedOn: string;
  arrivals: {
    stopId: string;
    earliestAt: string;
    expectedAt: string;
    latestAt: string;
  }[];
}
export interface VehicleUpdate {
  type: "vehicle";
  vehicle: VehicleMoved;
}
export interface ArrivalsUpdate {
  type: "arrivals";
  arrivals: ArrivalsPredicted;
}
export interface VehicleGone {
  type: "vehicle-gone";
  /**
   * No position for 60 s.
   */
  vehicleId: string;
}
