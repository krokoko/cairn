/**
 * Validates SKILL.md YAML frontmatter against skill-frontmatter.schema.json.
 *
 * No YAML parser is installed for this rule. It accepts only the forms for which it knows what
 * a parser reads, and reports every other line: a value that a parser rejects, cuts short or
 * reads as another type must fail here, not in the client that loads the skill.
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

// ponytail: valid YAML outside the forms below is refused too: a value that runs over several
// lines without a block scalar, a backslash in double quotes (an escape, and this rule decodes
// none), a comment after a value, a flow mapping, a quoted key. The message says how to write
// the value instead; read another form here only when a skill needs it.

// "key: value": spaces after the colon, no tab; the value may be absent.
const ENTRY = "([A-Za-z][\\w.-]*):(?: +([^\\t]*))?$";
// Header of a block scalar: | or >, then an optional chomping sign. An indentation digit is not read:
// no skill needs one and parsers disagree on it.
const BLOCK = /^[|>][+-]?$/;
// One quoted string up to the end of the line, with no backslash inside double quotes.
const QUOTED = /^(?:'((?:[^']|'')*)'|"([^"\\]*)")$/;
// Unquoted text that some parser reads as null, a boolean, a number or a date (YAML 1.1 or 1.2).
// A number is matched after "," and "_" are taken out: the parsers that allow them drop them.
// ponytail: the patterns are wider than what the common parsers read this way, so a few texts that
// every parser keeps as text ("0x", "y") are refused too; in quotes they pass. Not covered: a sign
// after 0o or 0b ("0o-7"), a doubled sign ("+-8") and a bare exponent ("e1"), each read as a number
// by one less common parser.
const WORD = /^(?:~|=|<<|null|true|false|yes|no|on|off|y|n|[-+]?\.(?:inf|nan))$/i;
const NUMBER = /^[-+]?(?=.*[0-9])(?:0x[0-9a-f]*|0b[01]*|0o[0-7]*|(?:[0-9]+(?::[0-9]+)*\.?[0-9]*|\.[0-9]*)(?:e[-+]?[0-9]+)?)$/i;
const DATE = /^[0-9]{4}-[0-9]{1,2}-[0-9]{1,2}(?:(?:t| +)[0-9]{1,2}:[0-9]{1,2}.*)?$/i;
const isOtherType = (text) => WORD.test(text) || NUMBER.test(text.replace(/[,_]/g, "")) || DATE.test(text);
// A character a parser rejects (a control character) or reads as a line break (U+0085, U+2028,
// U+2029).
const UNREADABLE = /[^\t\n\x20-\x7e\xa0-\u2027\u202a-\ud7ff\ue000-\ufffd\u{10000}-\u{10ffff}]/u;
const HOW_TO_WRITE = 'Put the value in quotes, or write "|" after the colon and the text on indented lines below.';
// YAML counts only the space as indentation and strips only spaces around a value: a line that
// holds a tab or another Unicode space is text.
const isBlank = (line) => /^ *$/.test(line);

// The "key: value" entries at one indentation. An entry keeps the text after its colon (rest)
// and the blank or deeper lines below it (below). `stray` holds the lines that are neither an
// entry, part of one, a comment nor blank, and `repeated` the keys that appear a second time.
function readEntries(lines, indent) {
  const entryLine = new RegExp(`^${indent}${ENTRY}`);
  const found = { entries: [], stray: [], repeated: [] };
  let current = null;
  for (const line of lines) {
    const match = line.match(entryLine);
    const deeper = line.startsWith(indent) && /^[ \t]/.test(line.slice(indent.length));
    if (match) {
      current = { key: match[1], rest: (match[2] || "").replace(/ +$/, ""), below: [] };
      if (found.entries.some((entry) => entry.key === current.key)) {
        found.repeated.push(current.key);
      } else {
        found.entries.push(current);
      }
    } else if (current && (isBlank(line) || deeper)) {
      current.below.push(line);
    } else if (!isBlank(line)) {
      current = null;
      if (!/^ *#/.test(line)) {
        found.stray.push(line);
      }
    }
  }
  return found;
}

// Why a parser does not read unquoted text as that very text, or "" when it does.
function plainProblem(text) {
  if (/^[-?:,[\]{}#&*!|>%@`]/.test(text)) {
    return `starts with "${text[0]}", which YAML reads as syntax and not as text.`;
  }
  if (/: |:$/.test(text)) {
    return 'holds ": " or ends with ":", where a YAML parser reads a nested key.';
  }
  if (text.includes(" #")) {
    return 'holds " #", where a YAML parser starts a comment and drops the rest. Move a comment to its own line. To keep the text in the value:';
  }
  if (isOtherType(text)) {
    return "is read by a YAML parser as a number, a date, a boolean or null, not as text.";
  }
  return "";
}

// The text a parser reads for an entry: { value }, or { error }
// with what is wrong and how to write the value when the entry is in no form this rule reads.
function readScalar({ rest, below }) {
  const header = rest.match(BLOCK);
  const first = below.findIndex((line) => !isBlank(line));
  if (header) {
    const textIndent = first === -1 ? "" : below[first].match(/^ */)[0];
    const uneven = below.some((line, index) =>
      isBlank(line) ? index < first && line.length > textIndent.length : !line.startsWith(textIndent) || /^ *\t/.test(line)
    );
    if (uneven) {
      return {
        error:
          "is a block scalar whose text a YAML parser cannot read. Indent every line of the text with " +
          "spaces, at least as far as its first line, and leave no spaces on an empty line above the text.",
      };
    }
    // The value is the text with each run of line breaks and indentation replaced by one space, plus the
    // line break a parser adds at the end unless the header has "-": a parser never reads fewer characters.
    // `longest` counts every line as written after the indentation of the first one, which is what a parser
    // reads under "|" and never less than what it reads under ">": a maximum is checked against it.
    const text = below.join("\n").replace(/\s*\n\s*/g, " ").trim();
    const longest = below.map((line) => line.slice(textIndent.length)).join("\n").length + (rest.includes("-") ? 0 : 1);
    return { value: text && !rest.includes("-") ? `${text}\n` : text, longest };
  }
  if (first !== -1) {
    return {
      error:
        "has indented lines below it, and only a block scalar continues on the next line. Write the " +
        'value on the key line, or write "|" after the colon and the text on indented lines below.',
    };
  }
  if (rest === "") {
    return { error: "has no value, which a YAML parser reads as null. Write the value after the colon, or remove the key." };
  }
  const quoted = rest.match(QUOTED);
  if (quoted) {
    return { value: quoted[1] === undefined ? quoted[2] : quoted[1].replace(/''/g, "'") };
  }
  if (/^['"]/.test(rest)) {
    return {
      error:
        "opens with a quote but is not one quoted string up to the end of the line. Close the quote, put " +
        "nothing after it, write '' for a ' inside single quotes and use no backslash inside double quotes; " +
        'or write "|" after the colon and the text on indented lines below.',
    };
  }
  const problem = plainProblem(rest);
  return problem ? { error: `${problem} ${HOW_TO_WRITE}` } : { value: rest };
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

    const lines = frontMatterLines.filter((line) => line !== "---");
    const fail = (context, detail) => onError({ lineNumber: 1, detail, context });

    const unreadable = lines.find((line) => UNREADABLE.test(line));
    if (unreadable !== undefined) {
      const code = unreadable.match(UNREADABLE)[0].codePointAt(0).toString(16).toUpperCase().padStart(4, "0");
      const shown = JSON.stringify(unreadable.replace(UNREADABLE, `<U+${code}>`));
      fail("Invalid character", `Frontmatter line ${shown} holds the character U+${code} where <U+${code}> stands: a YAML parser rejects it or reads it as a line break. Remove it.`);
    }

    // The entries at one indentation; the lines a parser would not read as entries are reported.
    const entriesOf = (entryLines, indent) => {
      const { entries, stray, repeated } = readEntries(entryLines, indent);
      for (const line of stray) {
        fail(
          "Invalid line",
          `Frontmatter line ${JSON.stringify(line)} is not in a form this rule reads. Write "key: value" with a space ` +
            'after the colon and no tab, and indent only the text of a block scalar or the entries of "metadata".'
        );
      }
      for (const key of repeated) {
        fail("Repeated property", `Frontmatter property "${key}" appears more than once: a YAML parser keeps one of them or rejects the file. Keep one.`);
      }
      return entries;
    };
    // The text of an entry, or null when its form was reported.
    // The most characters a parser reads for a block scalar, by label; other values have one reading.
    const longest = new Map();
    const textOf = (entry, label) => {
      const { value, error, longest: most } = readScalar(entry);
      if (error) {
        fail("Invalid value", `"${label}" ${error}`);
        return null;
      }
      longest.set(label, most === undefined ? value.length : most);
      return value;
    };

    // The text of each allowed key that is present; null stands for a value reported in this loop.
    const values = new Map();
    for (const entry of entriesOf(lines, "")) {
      const { key } = entry;
      values.set(key, null);
      if (!ALLOWED_PROPERTIES.has(key)) {
        onError({
          lineNumber: 1,
          detail: `Unknown frontmatter property: "${key}"`,
          context: "Unknown property",
        });
      } else if (key === "metadata") {
        // The one key that holds entries and not text: "key: value" lines, indented alike.
        const indent = (entry.below.find((line) => !isBlank(line)) || "").match(/^ */)[0];
        const children = entriesOf(entry.below, indent);
        if (entry.rest !== "" || children.length === 0) {
          fail("Invalid metadata", '"metadata" must hold "key: value" entries: write "metadata:" alone on its line and each entry on an indented line below it.');
        }
        for (const child of children) {
          if (isOtherType(child.key)) {
            fail("Invalid metadata", `The metadata key "${child.key}" is read by a YAML parser as a boolean or null, not as text. Rename it.`);
          }
          textOf(child, `metadata.${child.key}`);
        }
      } else if (key === "description" && !BLOCK.test(entry.rest)) {
        fail(
          "Description not a block scalar",
          'Write the description as a block scalar: "description: |" on the key line and the text on indented lines ' +
            'below it. On the key line, a YAML parser rejects a description that holds ": " and cuts one short at " #".'
        );
      } else if (key === "name" && BLOCK.test(entry.rest)) {
        // The name is compared letter for letter, and a block scalar adds line breaks and keeps spaces.
        fail("Name in a block scalar", 'Write the name on the key line ("name: my-skill"), not in a block scalar.');
      } else if (key === "allowed-tools" && (entry.rest.startsWith("[") || entry.below.some((line) => /^ *- /.test(line)))) {
        fail("Tools written as a list", 'Write "allowed-tools" as one line of tool names separated by spaces ("allowed-tools: Read Glob Grep"), not as a YAML list.');
      } else {
        values.set(key, textOf(entry, key));
      }
    }

    const name = values.get("name");
    if (name === undefined) {
      onError({
        lineNumber: 1,
        detail: 'Frontmatter must include "name" field',
        context: "Missing name",
      });
    } else if (name !== null) {
      if (!/^[a-z][a-z0-9]*(-[a-z0-9]+)*$/.test(name)) {
        onError({
          lineNumber: 1,
          detail: `Skill name must start with a lowercase letter and use only a-z, 0-9 and single hyphens, with no leading, trailing or doubled hyphen: ${JSON.stringify(name)}`,
          context: "Invalid name format",
        });
      }
      if (name.length > 64) {
        onError({
          lineNumber: 1,
          detail: `Skill name exceeds 64 characters (current: ${name.length})`,
          context: "Name too long",
        });
      }
      const dirName = path.basename(path.dirname(params.name));
      if (name !== dirName) {
        onError({
          lineNumber: 1,
          detail: `Skill name ${JSON.stringify(name)} must match directory "${dirName}"`,
          context: "Name/directory mismatch",
        });
      }
    }

    const description = values.get("description");
    if (description === null) {
      // Its form was reported above.
    } else if (!description) {
      onError({
        lineNumber: 1,
        detail: 'Frontmatter must include "description" field',
        context: "Missing description",
      });
    } else if (description.length < 20) {
      onError({
        lineNumber: 1,
        detail: `Description must be at least 20 characters (current: ${description.length})`,
        context: "Description too short",
      });
    } else if (longest.get("description") > 1024) {
      onError({
        lineNumber: 1,
        detail: `Description exceeds 1024 characters (current: ${longest.get("description")})`,
        context: "Description too long",
      });
    }

    const compatibility = values.get("compatibility");
    if (typeof compatibility === "string" && (compatibility.length < 1 || longest.get("compatibility") > 500)) {
      onError({
        lineNumber: 1,
        detail: `"compatibility" must be 1-500 characters when present (current: ${compatibility.length < 1 ? 0 : longest.get("compatibility")})`,
        context: "Invalid compatibility",
      });
    }

    // A skill does not pre-approve the whole shell (docs/DESIGN_GUIDELINES.md, YAML frontmatter).
    const tools = values.get("allowed-tools");
    if (typeof tools === "string" && /(?:^|[\s,])Bash(?:\(\s*:?\*?\s*\))?(?=$|[\s,])/.test(tools)) {
      fail(
        "Shell pre-approved",
        '"allowed-tools" lists "Bash" with no command: a client that pre-approves the listed tools then runs every ' +
          "shell command without asking. Leave Bash out, so that shell commands follow the user's permission settings."
      );
    }
  },
};
