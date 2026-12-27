#!/usr/bin/env node
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { basename, dirname, join } from "node:path";

const usage = `Usage: npx realistic install [options]

Install Realistic in your project using the Skills CLI.
Choose your agent when prompted, or pass Skills options directly.

  npx realistic install
  npx realistic install -a codex -y`;

function install(options) {
  // Reuse the calling npm, including on Windows where npx.cmd needs a shell.
  const env = { ...process.env };
  for (const key of Object.keys(env)) {
    if (/^npm_config_(package|call)$/i.test(key)) delete env[key];
  }
  const npm = env.npm_execpath;
  const args = ["skills", "add", "Haoming9527/realistic", ...options];
  const io = { stdio: "inherit", env };
  let child;
  if (npm && basename(npm) === "npm-cli.js") {
    child = spawnSync(process.execPath, [npm, "exec", "--", ...args], io);
  } else if (process.platform === "win32") {
    const npx = join(dirname(process.execPath), "node_modules", "npm", "bin", "npx-cli.js");
    child = spawnSync(process.execPath, [npx, ...args], io);
  } else {
    child = spawnSync("npx", args, io);
  }
  if (child.error) console.error(`realistic: ${child.error.message}`);
  if (child.signal) process.kill(process.pid, child.signal);
  process.exitCode = child.status ?? 1;
}

const [command, ...options] = process.argv.slice(2);
if (command === "install") {
  install(options);
} else if (command === "--version" || command === "-v") {
  console.log(JSON.parse(readFileSync(new URL("./package.json", import.meta.url), "utf8")).version);
} else if (!command || command === "--help" || command === "-h") {
  console.log(usage);
} else {
  console.error(usage);
  process.exitCode = 2;
}
