import { describe, expect, it } from "vitest";
import { ArrivalsApi, NetworkApi, OperationsApi } from "./apis";
import { ApiError, HttpClient, UnreachableError, type HttpResponse } from "./http";

const response = (status: number, body: unknown, headers: Record<string, string> = {}): HttpResponse => ({
  ok: status < 300,
  status,
  headers: { get: (name) => headers[name] ?? null },
  json: async () => {
    if (body instanceof Error) throw body;
    return body;
  },
});

function client(answer: HttpResponse) {
  const calls: string[] = [];
  const http = new HttpClient("/api", async (url, init) => {
    calls.push(`${init?.method ?? "GET"} ${url}`);
    return answer;
  });
  return { http, calls };
}

describe("REST clients", () => {
  it("call the paths of the contracts", async () => {
    const { http, calls } = client(response(200, []));
    await new NetworkApi(http).listLines();
    await new NetworkApi(http).getLine("trole c1");
    await new NetworkApi(http).findNearbyStops(-0.25, -78.5);
    await new ArrivalsApi(http).getAccuracy();
    await new OperationsApi(http).getPipeline();
    await new OperationsApi(http).crashTrackingWorker();
    expect(calls).toEqual([
      "GET /api/v1/lines",
      "GET /api/v1/lines/trole%20c1",
      "GET /api/v1/stops/nearby?latitude=-0.25&longitude=-78.5",
      "GET /api/v1/accuracy",
      "GET /api/v1/operations/pipeline",
      "POST /api/v1/operations/faults",
    ]);
  });

  it("reports problem details and how long to wait", async () => {
    const { http } = client(response(429, { title: "Too soon" }, { "Retry-After": "12" }));
    const error = await new OperationsApi(http).crashTrackingWorker().catch((caught: unknown) => caught);
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 429, message: "Too soon", retryAfterSeconds: 12 });
  });

  it("copes with an error that has no problem body", async () => {
    const { http } = client(response(502, new SyntaxError()));
    await expect(http.get("/x")).rejects.toMatchObject({ status: 502, retryAfterSeconds: null });
  });

  it("reports an unreachable server", async () => {
    const down = new HttpClient("", () => Promise.reject(new TypeError("failed")));
    await expect(down.get("/x")).rejects.toBeInstanceOf(UnreachableError);
    const garbled = client(response(200, new SyntaxError())).http;
    await expect(garbled.get("/x")).rejects.toBeInstanceOf(UnreachableError);
  });
});
