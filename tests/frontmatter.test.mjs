import { describe, it } from "node:test";
import { strict as assert } from "node:assert";
import {
  findSkillFiles,
  readMarkdown,
  extractFrontmatter,
} from "./helpers.mjs";

const REQUIRED_FIELDS = ["name", "description"];

describe("YAML frontmatter", () => {
  it("every SKILL.md has frontmatter with name and description", async () => {
    const skills = await findSkillFiles();
    const failures = [];
    for (const skill of skills) {
      if (skill.missing) continue;
      const content = await readMarkdown(skill.path);
      const fm = extractFrontmatter(content);
      if (!fm) {
        failures.push(`${skill.relative}: missing frontmatter block`);
        continue;
      }
      for (const field of REQUIRED_FIELDS) {
        if (!fm[field] || fm[field].trim().length === 0) {
          failures.push(`${skill.relative}: missing field '${field}'`);
        }
      }
    }
    assert.equal(failures.length, 0, `Frontmatter issues:\n${failures.join("\n")}`);
  });

  it("frontmatter name matches directory name", async () => {
    const skills = await findSkillFiles();
    const mismatches = [];
    for (const skill of skills) {
      if (skill.missing) continue;
      const content = await readMarkdown(skill.path);
      const fm = extractFrontmatter(content);
      if (!fm || !fm.name) continue;
      if (fm.name !== skill.name) {
        mismatches.push(
          `${skill.relative}: frontmatter name '${fm.name}' != directory '${skill.name}'`
        );
      }
    }
    assert.equal(
      mismatches.length,
      0,
      `Frontmatter name mismatches:\n${mismatches.join("\n")}`
    );
  });

  it("frontmatter description is non-trivial (>20 chars)", async () => {
    const skills = await findSkillFiles();
    const short = [];
    for (const skill of skills) {
      if (skill.missing) continue;
      const content = await readMarkdown(skill.path);
      const fm = extractFrontmatter(content);
      if (!fm || !fm.description) continue;
      if (fm.description.length < 20) {
        short.push(
          `${skill.relative}: description too short (${fm.description.length} chars)`
        );
      }
    }
    assert.equal(
      short.length,
      0,
      `Short descriptions:\n${short.join("\n")}`
    );
  });
});
