// Generated from /contracts by `pnpm generate`. Do not edit.
export interface paths {
    "/v1/accuracy": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Compares past predictions with observed arrivals over the last hour, grouped by how far ahead they were made. */
        get: operations["getAccuracy"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: never;
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
    getAccuracy: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Accuracy report. `buckets` is empty until arrivals are observed. */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        windowMinutes: number;
                        observedArrivals: number;
                        buckets: {
                            /** @enum {string} */
                            horizonMinutes: "0-3" | "3-10" | "10-30";
                            samples: number;
                            meanAbsoluteErrorSeconds: number;
                            /** @description Same error for a constant 18 km/h prediction. */
                            baselineErrorSeconds: number;
                            /** @description Share of arrivals inside [earliestAt, latestAt], 0 to 1. Target 0.8. */
                            intervalCoverage: number;
                        }[];
                    };
                };
            };
        };
    };
}
