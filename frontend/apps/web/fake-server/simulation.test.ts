// @vitest-environment node
import { readFileSync } from "node:fs";
import Ajv from "ajv/dist/2020.js";
import addFormats from "ajv-formats";
import type { Line } from "@yaviene/client";
import { expect, it } from "vitest";
import { snapshotOf, updatesOf } from "./simulation";

const contracts = new URL("../../../../contracts/", import.meta.url);
const read = (url: URL) => JSON.parse(readFileSync(url, "utf8"));

function liveValidator() {
  const ajv = new Ajv({ strict: false });
  addFormats(ajv);
  const message = read(new URL("websocket/live-message.schema.json", contracts));
  // The live schema points to its siblings by relative path; register them under the resolved ids.
  for (const name of ["vehicle-moved", "arrivals-predicted"]) {
    const schema = read(new URL(`events/${name}.schema.json`, contracts));
    ajv.addSchema({ ...schema, $id: `https://x/events/${name}.schema.json` });
  }
  return ajv.compile({ ...message, $id: "https://x/websocket/live-message.schema.json" });
}

it("sends messages that satisfy the live contract", () => {
  const validate = liveValidator();
  const lines = read(new URL("fixture.json", import.meta.url)) as Line[];
  for (const line of lines) {
    const messages = [snapshotOf(line, Date.now()), ...updatesOf(line, Date.now())];
    for (const message of messages) {
      expect(validate(message), JSON.stringify(validate.errors)).toBe(true);
    }
  }
});
