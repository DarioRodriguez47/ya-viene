import { cleanup, configure } from "@testing-library/react";
import { afterEach, vi } from "vitest";

// The first render of a run pays for transforming the whole app.
configure({ asyncUtilTimeout: 5_000 });

afterEach(() => {
  cleanup();
  vi.useRealTimers();
});
