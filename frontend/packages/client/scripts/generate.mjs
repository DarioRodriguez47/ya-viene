// Generates the TypeScript types from /contracts. `--check` fails when the committed files differ.
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { compileFromFile } from "json-schema-to-typescript";
import openapiTS, { astToString } from "openapi-typescript";

const contracts = new URL("../../../../contracts/", import.meta.url);
const generated = new URL("../src/generated/", import.meta.url);
const banner = "// Generated from /contracts by `pnpm generate`. Do not edit.\n";

const openapi = (name) => async () =>
  banner + astToString(await openapiTS(new URL(`openapi/${name}.yaml`, contracts)));

const jsonSchema = (path) => () =>
  compileFromFile(fileURLToPath(new URL(path, contracts)), { bannerComment: banner.trim() });

const OUTPUTS = {
  "network.ts": openapi("network"),
  "arrivals.ts": openapi("arrivals"),
  "live.ts": openapi("live"),
  "live-message.ts": jsonSchema("websocket/live-message.schema.json"),
};

const normalize = (text) => text.replaceAll("\r\n", "\n");

function readCurrent(url) {
  try {
    return normalize(readFileSync(url, "utf8"));
  } catch {
    return "";
  }
}

const checking = process.argv.includes("--check");
mkdirSync(generated, { recursive: true });

for (const [name, build] of Object.entries(OUTPUTS)) {
  const url = new URL(name, generated);
  const content = normalize(await build());
  if (!checking) {
    writeFileSync(url, content);
    continue;
  }
  if (readCurrent(url) === content) continue;
  console.error(`src/generated/${name} is out of date. Run \`pnpm generate\`.`);
  process.exitCode = 1;
}
