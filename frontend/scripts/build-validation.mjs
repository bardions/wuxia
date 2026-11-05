import { spawn } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

const projectRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const build = spawn(process.execPath, [path.join(projectRoot, "node_modules/next/dist/bin/next"), "build"], {
  cwd: projectRoot,
  env: {
    ...process.env,
    FASTAPI_INTERNAL_URL: process.env.FASTAPI_INTERNAL_URL || "https://frontend-build.invalid",
    NEXT_PUBLIC_DEMO_MODE: "false",
    NEXT_PUBLIC_STORY_ISSUES_ENABLED: "true",
  },
  stdio: "inherit",
});

build.on("error", () => process.exit(1));
build.on("exit", (code) => process.exit(code ?? 1));