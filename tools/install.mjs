#!/usr/bin/env node
import { cpSync, lstatSync, mkdirSync, mkdtempSync, renameSync, rmSync } from "node:fs";
import { basename, join } from "node:path";
import { fileURLToPath } from "node:url";

const source = fileURLToPath(new URL("../skills/realistic", import.meta.url));
const skills = join(".agents", "skills");
const target = join(skills, "realistic");
const usage = "Usage: npx github:Haoming9527/realistic install";

function install() {
  // Never follow a project symlink into a different installation.
  for (const path of [".agents", skills]) {
    const entry = lstatSync(path, { throwIfNoEntry: false });
    if (!entry) mkdirSync(path);
    else if (!entry.isDirectory()) throw new Error(`Expected a directory at ${path}`);
  }
  if (lstatSync(target, { throwIfNoEntry: false })) {
    throw new Error(`${target} already exists. Move it aside before installing.`);
  }

  const staging = mkdtempSync(join(skills, ".realistic-"));
  try {
    cpSync(source, staging, {
      recursive: true,
      filter: path => !/^(\.|__pycache__$)|\.py[co]$/.test(basename(path)),
    });
    renameSync(staging, target);
  } catch (error) {
    rmSync(staging, { recursive: true, force: true });
    throw error;
  }
  console.log(`Installed Realistic in ${target}`);
}

const args = process.argv.slice(2);
if (args.length === 1 && args[0] === "install") {
  try {
    install();
  } catch (error) {
    console.error(`realistic: ${error.message}`);
    process.exitCode = 1;
  }
} else if (args.length === 1 && ["--help", "-h"].includes(args[0])) {
  console.log(usage);
} else {
  console.error(usage);
  process.exitCode = 2;
}
