import { memoryStore } from "../testing/memoryStore";
import { readJson, writeJson, type KeyValueStore } from "./storage";

const isText = (value: unknown): value is string => typeof value === "string";

describe("stored values", () => {
  it("come back as they were written", async () => {
    const store = memoryStore();
    await writeJson(store, "a", "hola");
    expect(await readJson(store, "a", isText)).toBe("hola");
  });

  it("are ignored when missing, of another shape or unreadable", async () => {
    const store = memoryStore({ a: 7 });
    await store.set("broken", "{");
    expect(await readJson(store, "a", isText)).toBeNull();
    expect(await readJson(store, "broken", isText)).toBeNull();
    expect(await readJson(store, "missing", isText)).toBeNull();
  });

  it("do not break the app when the device refuses to keep them", async () => {
    const warn = jest.spyOn(console, "warn").mockImplementation(() => undefined);
    const full: KeyValueStore = { get: async () => null, set: () => Promise.reject(new Error("full")) };
    await expect(writeJson(full, "a", 1)).resolves.toBeUndefined();
    expect(warn).toHaveBeenCalled();
    warn.mockRestore();
  });
});
