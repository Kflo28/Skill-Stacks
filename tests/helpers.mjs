import { readdir, readFile, stat } from "node:fs/promises";
import { join, relative } from "node:path";

const ROOT = new URL("..", import.meta.url).pathname.replace(/\/$/, "");

const SKILL_DIRS = ["kflo", "codex", "skills"];
const TEMPLATE_DIR = "templates";

export { ROOT, SKILL_DIRS, TEMPLATE_DIR };

export async function findSkillFiles() {
  const files = [];
  for (const dir of SKILL_DIRS) {
    const base = join(ROOT, dir);
    let entries;
    try {
      entries = await readdir(base, { withFileTypes: true });
    } catch {
      continue;
    }
    for (const entry of entries) {
      if (entry.isDirectory()) {
        const skillPath = join(base, entry.name, "SKILL.md");
        try {
          await stat(skillPath);
          files.push({
            path: skillPath,
            relative: relative(ROOT, skillPath),
            category: dir,
            name: entry.name,
          });
        } catch {
          files.push({
            path: null,
            relative: join(dir, entry.name, "SKILL.md"),
            category: dir,
            name: entry.name,
            missing: true,
          });
        }
      }
    }
  }
  return files;
}

export async function findTemplateFiles() {
  const base = join(ROOT, TEMPLATE_DIR);
  const entries = await readdir(base);
  return entries
    .filter((f) => f.endsWith(".md"))
    .map((f) => ({
      path: join(base, f),
      relative: join(TEMPLATE_DIR, f),
      name: f.replace(/\.md$/, ""),
    }));
}

export async function findAllMarkdown() {
  const results = [];
  async function walk(dir) {
    const entries = await readdir(dir, { withFileTypes: true });
    for (const entry of entries) {
      const full = join(dir, entry.name);
      if (entry.name === "node_modules" || entry.name === ".git") continue;
      if (entry.isDirectory()) {
        await walk(full);
      } else if (entry.name.endsWith(".md")) {
        results.push({ path: full, relative: relative(ROOT, full) });
      }
    }
  }
  await walk(ROOT);
  return results;
}

export async function readMarkdown(filePath) {
  return readFile(filePath, "utf-8");
}

export function extractFrontmatter(content) {
  const match = content.match(/^---\n([\s\S]*?)\n---\n/);
  if (!match) return null;
  const pairs = {};
  for (const line of match[1].split("\n")) {
    const colon = line.indexOf(":");
    if (colon > 0) {
      pairs[line.slice(0, colon).trim()] = line.slice(colon + 1).trim();
    }
  }
  return pairs;
}

export function extractHeadings(content) {
  const lines = content.split("\n");
  return lines
    .filter((l) => /^#{1,6}\s/.test(l))
    .map((l) => {
      const match = l.match(/^(#{1,6})\s+(.*)/);
      return { level: match[1].length, text: match[2].trim() };
    });
}

export function extractLinks(content) {
  const links = [];
  const mdLink = /\[([^\]]*)\]\(([^)]+)\)/g;
  let m;
  while ((m = mdLink.exec(content))) {
    links.push({ text: m[1], href: m[2] });
  }
  return links;
}
