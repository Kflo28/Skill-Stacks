import { describe, it } from "node:test";
import { strict as assert } from "node:assert";
import { readdir, stat } from "node:fs/promises";
import { join } from "node:path";
import {
  ROOT,
  SKILL_DIRS,
  findSkillFiles,
  readMarkdown,
  extractHeadings,
} from "./helpers.mjs";

describe("repository structure", () => {
  it("each skill directory contains a SKILL.md file", async () => {
    const skills = await findSkillFiles();
    const missing = skills.filter((s) => s.missing);
    assert.equal(
      missing.length,
      0,
      `Missing SKILL.md in: ${missing.map((s) => s.relative).join(", ")}`
    );
  });

  it("no unexpected files in skill directories", async () => {
    const unexpected = [];
    for (const dir of SKILL_DIRS) {
      const base = join(ROOT, dir);
      let subdirs;
      try {
        subdirs = await readdir(base, { withFileTypes: true });
      } catch {
        continue;
      }
      for (const entry of subdirs) {
        if (!entry.isDirectory()) {
          unexpected.push(join(dir, entry.name));
        }
      }
    }
    assert.equal(
      unexpected.length,
      0,
      `Unexpected files at skill category level (files should be inside skill subdirectories): ${unexpected.join(", ")}`
    );
  });

  it("skill directory names use lowercase kebab-case", async () => {
    const skills = await findSkillFiles();
    const bad = skills.filter((s) => !/^[a-z0-9]+(-[a-z0-9]+)*$/.test(s.name));
    assert.equal(
      bad.length,
      0,
      `Non-kebab-case directories: ${bad.map((s) => s.name).join(", ")}`
    );
  });
});

describe("SKILL.md content structure", () => {
  it("every SKILL.md starts with a level-1 heading", async () => {
    const skills = await findSkillFiles();
    const failures = [];
    for (const skill of skills) {
      if (skill.missing) continue;
      const content = await readMarkdown(skill.path);
      const headings = extractHeadings(content);
      const firstContentLine = content.replace(/^---\n[\s\S]*?\n---\n/, "").trim();
      if (!firstContentLine.startsWith("# ")) {
        failures.push(skill.relative);
      }
    }
    assert.equal(
      failures.length,
      0,
      `SKILL.md files missing level-1 heading at start: ${failures.join(", ")}`
    );
  });

  it("every SKILL.md has a Purpose section", async () => {
    const skills = await findSkillFiles();
    const failures = [];
    for (const skill of skills) {
      if (skill.missing) continue;
      const content = await readMarkdown(skill.path);
      const headings = extractHeadings(content);
      const hasPurpose = headings.some(
        (h) =>
          h.level === 2 &&
          /purpose|when to use|overview|core goal|core identity/i.test(h.text)
      );
      if (!hasPurpose) {
        failures.push(skill.relative);
      }
    }
    assert.equal(
      failures.length,
      0,
      `SKILL.md files missing a Purpose/Overview/When To Use section: ${failures.join(", ")}`
    );
  });

  it("every SKILL.md has at least two level-2 sections", async () => {
    const skills = await findSkillFiles();
    const failures = [];
    for (const skill of skills) {
      if (skill.missing) continue;
      const content = await readMarkdown(skill.path);
      const h2s = extractHeadings(content).filter((h) => h.level === 2);
      if (h2s.length < 2) {
        failures.push(`${skill.relative} (found ${h2s.length} h2 sections)`);
      }
    }
    assert.equal(
      failures.length,
      0,
      `SKILL.md files with fewer than 2 sections: ${failures.join(", ")}`
    );
  });

  it("no SKILL.md is empty or trivially short", async () => {
    const skills = await findSkillFiles();
    const failures = [];
    for (const skill of skills) {
      if (skill.missing) continue;
      const content = await readMarkdown(skill.path);
      if (content.trim().length < 100) {
        failures.push(`${skill.relative} (${content.trim().length} chars)`);
      }
    }
    assert.equal(
      failures.length,
      0,
      `SKILL.md files that are too short: ${failures.join(", ")}`
    );
  });
});

describe("README accuracy", () => {
  it("README lists all skill categories that exist on disk", async () => {
    const readme = await readMarkdown(join(ROOT, "README.md"));
    const missing = [];
    for (const dir of SKILL_DIRS) {
      let subdirs;
      try {
        subdirs = await readdir(join(ROOT, dir), { withFileTypes: true });
      } catch {
        continue;
      }
      for (const entry of subdirs) {
        if (!entry.isDirectory()) continue;
        const refPath = `${dir}/${entry.name}`;
        if (!readme.includes(refPath)) {
          missing.push(refPath);
        }
      }
    }
    assert.equal(
      missing.length,
      0,
      `Skill directories not referenced in README.md: ${missing.join(", ")}`
    );
  });
});
