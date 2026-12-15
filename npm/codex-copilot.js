#!/usr/bin/env node
// npm entry point: find Python 3.11+ and run the bundled CLI.
// Install copies the product into the managed share directory, so the npx cache
// can disappear afterwards.
"use strict";
const { spawnSync } = require("node:child_process");
const os = require("node:os");
const path = require("node:path");

const args = process.argv.slice(2);
const entry = path.join(__dirname, "..", "bin", "codex-copilot.py");
const probe = ["-c", "import sys; sys.exit(sys.version_info < (3, 11))"];
const candidates = process.platform === "win32"
  ? [["py", "-3"], ["python"], ["python3"]]
  : [["python3"], ["python"]];

// A symlink install would point into the temporary npx cache.
// argparse keeps the last --mode, including prefix abbreviations such as --mo.
const modeIndex = args.findLastIndex((arg) => /^--m(?:o(?:de?)?)?(?:=|$)/.test(arg));
if (args[0] === "install" && modeIndex >= 0) {
  const value = args[modeIndex].includes("=") ? args[modeIndex].split("=")[1] : args[modeIndex + 1];
  if (value === "symlink") {
    console.error("error: symlink installs need a git checkout; npx installs use copy mode.");
    process.exit(2);
  }
}

for (const [command, ...prefix] of candidates) {
  const check = spawnSync(command, [...prefix, ...probe], { stdio: "ignore" });
  if (check.error || check.status !== 0) continue;
  const run = spawnSync(command, [...prefix, entry, ...args], { stdio: "inherit" });
  if (run.error) {
    console.error(`error: ${run.error.message}`);
    process.exit(1);
  }
  if (run.signal) process.exit(128 + (os.constants.signals[run.signal] ?? 0));
  process.exit(run.status ?? 1);
}
console.error("Codex-Copilot requires Python 3.11+ available as "
  + (process.platform === "win32" ? "py -3 or python." : "python3 or python."));
process.exit(127);
