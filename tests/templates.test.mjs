import { describe, it } from "node:test";
import { strict as assert } from "node:assert";
import {
  findTemplateFiles,
  readMarkdown,
  extractHeadings,
} from "./helpers.mjs";

describe("template structure", () => {
  it("every template has a level-1 heading", async () => {
    const templates = await findTemplateFiles();
    const failures = [];
    for (const tmpl of templates) {
      const content = await readMarkdown(tmpl.path);
      const headings = extractHeadings(content);
      if (!headings.length || headings[0].level !== 1) {
        failures.push(tmpl.relative);
      }
    }
    assert.equal(
      failures.length,
      0,
      `Templates missing level-1 heading: ${failures.join(", ")}`
    );
  });

  it("every template has fillable placeholder sections", async () => {
    const templates = await findTemplateFiles();
    const failures = [];
    for (const tmpl of templates) {
      const content = await readMarkdown(tmpl.path);
      const hasPlaceholders =
        content.includes("```text") ||
        content.includes("```sql") ||
        content.includes("- [ ]") ||
        /:\s*$/.test(content);
      if (!hasPlaceholders) {
        failures.push(tmpl.relative);
      }
    }
    assert.equal(
      failures.length,
      0,
      `Templates missing fillable placeholders: ${failures.join(", ")}`
    );
  });

  it("every template has at least 3 sections", async () => {
    const templates = await findTemplateFiles();
    const failures = [];
    for (const tmpl of templates) {
      const content = await readMarkdown(tmpl.path);
      const h2s = extractHeadings(content).filter((h) => h.level === 2);
      if (h2s.length < 3) {
        failures.push(`${tmpl.relative} (${h2s.length} sections)`);
      }
    }
    assert.equal(
      failures.length,
      0,
      `Templates with too few sections: ${failures.join(", ")}`
    );
  });

  it("templates end with a status or verdict section", async () => {
    const templates = await findTemplateFiles();
    const failures = [];
    for (const tmpl of templates) {
      const content = await readMarkdown(tmpl.path);
      const headings = extractHeadings(content);
      if (!headings.length) {
        failures.push(tmpl.relative);
        continue;
      }
      const last = headings[headings.length - 1].text.toLowerCase();
      const hasClosing =
        /status|verdict|next|risks|remaining|summary|conclusion/.test(last);
      if (!hasClosing) {
        failures.push(`${tmpl.relative} (last section: "${headings[headings.length - 1].text}")`);
      }
    }
    assert.equal(
      failures.length,
      0,
      `Templates missing a closing status/verdict section: ${failures.join(", ")}`
    );
  });
});
