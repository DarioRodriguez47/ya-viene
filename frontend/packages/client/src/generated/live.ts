// Generated from /contracts by `pnpm generate`. Do not edit.
export interface paths {
    "/v1/operations/pipeline": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getPipeline"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/v1/operations/faults": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description Crashes one tracking worker on purpose. Only when FAULTS_ENABLED is true. One fault every 30 s. */
        post: operations["crashTrackingWorker"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: {
        /** @description RFC 9457 problem details. */
        Problem: {
            type: string;
            title: string;
            status: number;
            detail?: string;
        };
    };
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
    getPipeline: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Current health of the event pipeline */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        /**
                         * @description stopped: no movement in 10 s. delayed: any lag above 200.
                         * @enum {string}
                         */
                        status: "flowing" | "delayed" | "stopped";
                        /** @description Vehicles that moved in the last 60 s. */
                        activeVehicles: number;
                        /** Format: date-time */
                        lastMovementAt: string | null;
                        consumers: {
                            /** @enum {string} */
                            group: "tracking" | "arrivals";
                            lag: number;
                            pending: number;
                        }[];
                        /** @description Which tracking worker holds each partition. owner is null between a crash and the takeover. */
                        partitions: {
                            partition: number;
                            owner: string | null;
                        }[];
                    };
                };
            };
        };
    };
    crashTrackingWorker: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Fault requested */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Fault injection is disabled */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/problem+json": components["schemas"]["Problem"];
                };
            };
            /** @description A fault was injected less than 30 s ago */
            429: {
                headers: {
                    "Retry-After"?: number;
                    [name: string]: unknown;
                };
                content: {
                    "application/problem+json": components["schemas"]["Problem"];
                };
            };
        };
    };
}
