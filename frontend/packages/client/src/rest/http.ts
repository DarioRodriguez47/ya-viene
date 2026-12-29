export interface HttpResponse {
  readonly ok: boolean;
  readonly status: number;
  readonly headers: { get(name: string): string | null };
  json(): Promise<unknown>;
}

export type Fetch = (url: string, init?: { method?: string }) => Promise<HttpResponse>;

/** The server answered with an error. */
export class ApiError extends Error {
  override readonly name = "ApiError";

  constructor(
    readonly status: number,
    title: string,
    readonly retryAfterSeconds: number | null,
  ) {
    super(title);
  }
}

/** No answer at all: network down, timeout or a broken body. */
export class UnreachableError extends Error {
  override readonly name = "UnreachableError";
}

function retryAfter(response: HttpResponse): number | null {
  const header = response.headers.get("Retry-After");
  const seconds = Number(header);
  return header && Number.isFinite(seconds) ? seconds : null;
}

async function problemTitle(response: HttpResponse): Promise<string> {
  const fallback = `HTTP ${response.status}`;
  try {
    const body = (await response.json()) as { title?: unknown };
    return typeof body.title === "string" ? body.title : fallback;
  } catch {
    return fallback;
  }
}

export class HttpClient {
  constructor(
    private readonly baseUrl: string,
    private readonly fetch: Fetch,
  ) {}

  async get<T>(path: string): Promise<T> {
    const response = await this.send(path);
    try {
      return (await response.json()) as T;
    } catch (cause) {
      throw new UnreachableError("The response was not valid JSON", { cause });
    }
  }

  async post(path: string): Promise<void> {
    await this.send(path, { method: "POST" });
  }

  private async send(path: string, init?: { method: string }): Promise<HttpResponse> {
    let response: HttpResponse;
    try {
      response = await this.fetch(`${this.baseUrl}${path}`, init);
    } catch (cause) {
      throw new UnreachableError("The server did not answer", { cause });
    }
    if (response.ok) return response;
    throw new ApiError(response.status, await problemTitle(response), retryAfter(response));
  }
}
