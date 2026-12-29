// Runs the fake server and Vite together.
import { spawn } from "node:child_process";

const children = ["pnpm fake", "pnpm dev"].map((command) =>
  spawn(command, { shell: true, stdio: "inherit" }),
);
for (const child of children) child.on("exit", () => children.forEach((other) => other.kill()));
