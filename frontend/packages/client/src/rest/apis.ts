import type { AccuracyReport, Line, LineSummary, NearbyStop, Pipeline } from "../types";
import type { HttpClient } from "./http";

export class NetworkApi {
  constructor(private readonly http: HttpClient) {}

  listLines(): Promise<LineSummary[]> {
    return this.http.get("/v1/lines");
  }

  getLine(lineId: string): Promise<Line> {
    return this.http.get(`/v1/lines/${encodeURIComponent(lineId)}`);
  }

  /** Ordered by distance, within the contract's default radius. */
  findNearbyStops(latitude: number, longitude: number): Promise<NearbyStop[]> {
    return this.http.get(`/v1/stops/nearby?latitude=${latitude}&longitude=${longitude}`);
  }
}

export class ArrivalsApi {
  constructor(private readonly http: HttpClient) {}

  getAccuracy(): Promise<AccuracyReport> {
    return this.http.get("/v1/accuracy");
  }
}

export class OperationsApi {
  constructor(private readonly http: HttpClient) {}

  getPipeline(): Promise<Pipeline> {
    return this.http.get("/v1/operations/pipeline");
  }

  crashTrackingWorker(): Promise<void> {
    return this.http.post("/v1/operations/faults");
  }
}
