/**
 * Validates SKILL.md YAML frontmatter against skill-frontmatter.schema.json.
 */

"use strict";

const path = require("path");
const fs = require("fs");

function loadAllowedProperties() {
  const fallback = new Set([
    "name",
    "description",
    "license",
    "compatibility",
    "metadata",
    "allowed-tools",
  ]);

  try {
    const schemaPath = path.resolve(__dirname, "..", "schemas", "skill-frontmatter.schema.json");
    const schema = JSON.parse(fs.readFileSync(schemaPath, "utf8"));
    if (schema && schema.properties) {
      return new Set(Object.keys(schema.properties));
    }
  } catch {
    // use fallback
  }
  return fallback;
}

const ALLOWED_PROPERTIES = loadAllowedProperties();

// Value of a top-level scalar key, or null when the key is absent. Handles plain and quoted
// scalars on the key line, block scalars (`|`, `>`, with indentation or chomping indicators)
// and a plain scalar that starts on the next line.
function extractScalar(frontmatter, key) {
  // When the key line holds nothing but an optional block-scalar header, the value is the
  // indented lines that follow; the capture stops at the next top-level key, so multi-line
  // values are read in full and an empty value never swallows the next key.
  const block = frontmatter.match(
    new RegExp(`^${key}:[ \\t]*(?:[|>][0-9+-]*)?[ \\t]*\\n((?:[ \\t]+[^\\n]*\\n?|\\n)*)`, "m")
  );
  if (block) {
    return block[1].replace(/\s*\n\s*/g, " ").trim();
  }
  const single = frontmatter.match(new RegExp(`^${key}:[ \\t]*(.*)$`, "m"));
  if (single) {
    return single[1].trim().replace(/^["']|["']$/g, "");
  }
  return null;
}

module.exports = {
  names: ["skill-frontmatter", "SKILL002"],
  description: "SKILL.md files must have valid frontmatter",
  tags: ["skill", "frontmatter"],
  parser: "none",
  function: function skillFrontmatter(params, onError) {
    if (!params.name.endsWith("SKILL.md")) {
      return;
    }

    const frontMatterLines = params.frontMatterLines || [];
    if (frontMatterLines.length === 0) {
      onError({
        lineNumber: 1,
        detail: "SKILL.md must have YAML frontmatter (---)",
        context: "Missing frontmatter",
      });
      return;
    }

    const frontmatter = frontMatterLines.filter((line) => line !== "---").join("\n");

    const nameMatch = frontmatter.match(/^name:\s*(.+)$/m);
    if (!nameMatch) {
      onError({
        lineNumber: 2,
        detail: 'Frontmatter must include "name" field',
        context: "Missing name",
      });
    } else {
      const name = nameMatch[1].trim().replace(/^["']|["']$/g, "");
      if (!/^[a-z][a-z0-9]*(-[a-z0-9]+)*$/.test(name)) {
        onError({
          lineNumber: 2,
          detail: `Skill name must start with a lowercase letter and use only a-z, 0-9 and single hyphens, with no leading, trailing or doubled hyphen: "${name}"`,
          context: "Invalid name format",
        });
      }
      if (name.length > 64) {
        onError({
          lineNumber: 2,
          detail: `Skill name exceeds 64 characters (current: ${name.length})`,
          context: "Name too long",
        });
      }
      const dirName = path.basename(path.dirname(params.name));
      if (name !== dirName) {
        onError({
          lineNumber: 2,
          detail: `Skill name "${name}" must match directory "${dirName}"`,
          context: "Name/directory mismatch",
        });
      }
    }

    const description = extractScalar(frontmatter, "description");
    if (!description) {
      onError({
        lineNumber: 2,
        detail: 'Frontmatter must include "description" field',
        context: "Missing description",
      });
    } else if (description.length < 20) {
      onError({
        lineNumber: 2,
        detail: `Description must be at least 20 characters (current: ${description.length})`,
        context: "Description too short",
      });
    } else if (description.length > 1024) {
      onError({
        lineNumber: 2,
        detail: `Description exceeds 1024 characters (current: ${description.length})`,
        context: "Description too long",
      });
    }

    const compatibility = extractScalar(frontmatter, "compatibility");
    if (compatibility !== null && (compatibility.length < 1 || compatibility.length > 500)) {
      onError({
        lineNumber: 2,
        detail: `"compatibility" must be 1-500 characters when present (current: ${compatibility.length})`,
        context: "Invalid compatibility",
      });
    }

    const topLevelKeys = frontmatter.match(/^[a-z][\w-]*(?=:)/gm) || [];
    for (const key of topLevelKeys) {
      if (!ALLOWED_PROPERTIES.has(key)) {
        onError({
          lineNumber: 2,
          detail: `Unknown frontmatter property: "${key}"`,
          context: "Unknown property",
        });
      }
    }
  },
};
