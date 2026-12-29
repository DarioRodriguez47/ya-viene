import type { paths as ArrivalsPaths } from "./generated/arrivals";
import type { ArrivalsPredicted, LiveMessage, VehicleMoved } from "./generated/live-message";
import type { paths as LivePaths } from "./generated/live";
import type { components as Network } from "./generated/network";

export type { LiveMessage };
export type Vehicle = VehicleMoved;
export type Prediction = ArrivalsPredicted;
export type Direction = Vehicle["direction"];

export type LineSummary = Network["schemas"]["LineSummary"];
export type Line = Network["schemas"]["Line"];
export type LineDirection = Network["schemas"]["Direction"];
export type Stop = Network["schemas"]["Stop"];
export type NearbyStop = Network["schemas"]["NearbyStop"];

export type Pipeline =
  LivePaths["/v1/operations/pipeline"]["get"]["responses"][200]["content"]["application/json"];
export type AccuracyReport =
  ArrivalsPaths["/v1/accuracy"]["get"]["responses"][200]["content"]["application/json"];
export type AccuracyBucket = AccuracyReport["buckets"][number];
