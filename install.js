#!/usr/bin/env node
// Installs the GroundingSense Claude Code skill into the current folder:
//     npx github:pukyong-Grounding/2026-physical-ai-system            (from any folder)
// -> ./.claude/skills/grounding-setup/   (the runbook Claude follows)
// -> ./GroundingSense/                    (the repo itself, cloned if missing)
// Then:  cd <that folder> && claude  ->  /grounding-setup
"use strict";
const fs = require("fs");
const path = require("path");
const { execSync } = require("child_process");

const here = __dirname;                                   // the npx cache checkout of this repo
const target = process.argv[2] ? path.resolve(process.argv[2]) : process.cwd();
const skillSrc = path.join(here, ".claude", "skills", "grounding-setup");
const skillDst = path.join(target, ".claude", "skills", "grounding-setup");
const repoDst = path.join(target, "GroundingSense");

function copyDir(src, dst) {
  fs.mkdirSync(dst, { recursive: true });
  for (const e of fs.readdirSync(src, { withFileTypes: true })) {
    const s = path.join(src, e.name), d = path.join(dst, e.name);
    if (e.isDirectory()) copyDir(s, d); else fs.copyFileSync(s, d);
  }
}

if (!fs.existsSync(skillSrc)) { console.error("skill folder missing in package: " + skillSrc); process.exit(1); }
copyDir(skillSrc, skillDst);
for (const f of fs.readdirSync(path.join(skillDst, "scripts"))) { try { fs.chmodSync(path.join(skillDst, "scripts", f), 0o755); } catch {} }
console.log("✔ skill installed -> " + path.relative(process.cwd(), skillDst));

const insideRepo = fs.existsSync(path.join(target, "firmware", "csi-node", "csi-node.ino"));
if (!insideRepo && !fs.existsSync(repoDst)) {
  try {
    console.log("… cloning the repo into " + path.relative(process.cwd(), repoDst) + " (private: GitHub 로그인이 필요합니다)");
    execSync("git clone https://github.com/pukyong-Grounding/2026-physical-ai-system.git " + JSON.stringify(repoDst), { stdio: "inherit" });
  } catch (e) {
    console.log("  clone failed (no access / offline). 나중에 직접: git clone https://github.com/pukyong-Grounding/2026-physical-ai-system.git");
  }
}
fs.writeFileSync(path.join(skillDst, "repo_path.txt"), insideRepo ? target : repoDst);
console.log(`
다음 단계:
  cd ${path.relative(process.cwd(), insideRepo ? target : repoDst) || "."}
  claude                      # Claude Code 실행
  /grounding-setup            # 조립 → 펌웨어 → 랩 스테이션 → 데이터 수집까지 안내
`);
