// Generated from /contracts by `pnpm generate`. Do not edit.
export interface paths {
    "/v1/lines": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["listLines"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/v1/lines/{lineId}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getLine"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/v1/stops/nearby": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["findNearbyStops"];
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
    schemas: {
        NearbyStop: {
            stop: components["schemas"]["Stop"];
            lineId: string;
            /** @enum {string} */
            direction: "northbound" | "southbound";
            distanceMeters: number;
        };
        LineSummary: {
            /** @example trole-c1 */
            id: string;
            /** @example C1 */
            code: string;
            name: string;
            /** @enum {string} */
            system: "trolebus" | "ecovia";
            southTerminal: string;
            northTerminal: string;
        };
        Line: components["schemas"]["LineSummary"] & {
            directions: components["schemas"]["Direction"][];
        };
        Direction: {
            /** @enum {string} */
            direction: "northbound" | "southbound";
            lengthMeters: number;
            /** @description Ordered [longitude, latitude] pairs. */
            path: number[][];
            /** @description Ordered by progress. */
            stops: components["schemas"]["Stop"][];
        };
        Stop: {
            /** @description Unique per line and direction, for example trole-c1:northbound:villaflora. */
            id: string;
            name: string;
            latitude: number;
            longitude: number;
            progressMeters: number;
        };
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
    listLines: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description All lines */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LineSummary"][];
                };
            };
        };
    };
    getLine: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                lineId: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description The line */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Line"];
                };
            };
            /** @description Unknown line */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/problem+json": components["schemas"]["Problem"];
                };
            };
        };
    };
    findNearbyStops: {
        parameters: {
            query: {
                latitude: number;
                longitude: number;
                radiusMeters?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Up to 20 stops ordered by distance */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["NearbyStop"][];
                };
            };
            /** @description Invalid coordinates */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/problem+json": components["schemas"]["Problem"];
                };
            };
        };
    };
}
