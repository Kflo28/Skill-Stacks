import { describe, it } from "node:test";
import { strict as assert } from "node:assert";
import { stat } from "node:fs/promises";
import { join, dirname } from "node:path";
import {
  ROOT,
  findAllMarkdown,
  readMarkdown,
  extractLinks,
} from "./helpers.mjs";

describe("internal links", () => {
  it("all relative file references point to existing files", async () => {
    const files = await findAllMarkdown();
    const broken = [];
    for (const file of files) {
      const content = await readMarkdown(file.path);
      const links = extractLinks(content);
      for (const link of links) {
        if (link.href.startsWith("http://") || link.href.startsWith("https://")) {
          continue;
        }
        if (link.href.startsWith("#")) continue;
        if (link.href.startsWith("mailto:")) continue;

        const href = link.href.split("#")[0];
        if (!href) continue;

        const resolved = href.startsWith("/")
          ? join(ROOT, href)
          : join(dirname(file.path), href);

        try {
          await stat(resolved);
        } catch {
          broken.push(`${file.relative}: [${link.text}](${link.href})`);
        }
      }
    }
    assert.equal(
      broken.length,
      0,
      `Broken internal links:\n${broken.join("\n")}`
    );
  });
});

describe("cross-references", () => {
  it("backtick file paths in README point to real files or directories", async () => {
    const readme = await readMarkdown(join(ROOT, "README.md"));
    const pathRefs = [];
    const backtickPattern = /`([a-z][\w-]*(?:\/[\w-]*(?:\.[\w]+)?)*)`/g;
    let m;
    while ((m = backtickPattern.exec(readme))) {
      const ref = m[1];
      if (ref.includes("/")) {
        pathRefs.push(ref);
      }
    }

    const broken = [];
    for (const ref of pathRefs) {
      const resolved = join(ROOT, ref);
      try {
        await stat(resolved);
      } catch {
        broken.push(ref);
      }
    }
    assert.equal(
      broken.length,
      0,
      `README references non-existent paths:\n${broken.join("\n")}`
    );
  });
});
