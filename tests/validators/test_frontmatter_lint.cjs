#!/usr/bin/env node
/**
 * Tests of tools/markdownlint-frontmatter.cjs. Each test calls the rule function with the lines
 * of a frontmatter, as markdownlint passes them, and reads the errors the rule reports. No sample
 * SKILL.md is committed: the build lints every Markdown file of the repository.
 *
 * Prints one PASS or FAIL line per test, as tests/validators/run.sh counts them. No dependency.
 *
 * ponytail: the tests call the rule function and cut the frontmatter out themselves. markdownlint
 * runs the rule only in `mise run lint:md`, on the skills of the repository, so a change in how
 * markdownlint passes the frontmatter would show there and not here.
 */

"use strict";

const fs = require("fs");
const path = require("path");

const REPO_ROOT = path.resolve(__dirname, "..", "..");
const rule = require(path.join(REPO_ROOT, "tools", "markdownlint-frontmatter.cjs"));

const NAME = "name: sample-skill";
const DESCRIPTION = ["description: |", "  Checks whether the build is green. Use when asked about the build."];
const SAMPLE_FILE = "plugins/sample/skills/sample-skill/SKILL.md";

// The frontmatter lines of a sample skill: the given lines between the two --- lines, after a
// name and a description that pass unless a given line sets that key.
function skill(...lines) {
  const sets = (key) => lines.some((line) => line.startsWith(`${key}:`));
  return ["---", ...(sets("name") ? [] : [NAME]), ...(sets("description") ? [] : DESCRIPTION), ...lines, "---"];
}

// What the rule reports for a SKILL.md with these frontmatter lines, as "context: detail" texts.
function errorsOf(frontMatterLines, file = SAMPLE_FILE) {
  const errors = [];
  rule.function({ name: file, frontMatterLines, lines: ["", "# Sample", ""] }, (error) => errors.push(`${error.context}: ${error.detail}`));
  return errors;
}

function check(condition, message) {
  if (!condition) {
    throw new Error(message);
  }
}

function passes(frontMatterLines, file) {
  const errors = errorsOf(frontMatterLines, file);
  check(errors.length === 0, `expected no error for ${JSON.stringify(frontMatterLines)}, got ${JSON.stringify(errors)}`);
}

// One error and no more, with the text that says what is wrong or how to write the value.
function fails(frontMatterLines, pattern, file) {
  const errors = errorsOf(frontMatterLines, file);
  check(
    errors.length === 1 && pattern.test(errors[0]),
    `expected one error like ${pattern} for ${JSON.stringify(frontMatterLines)}, got ${JSON.stringify(errors)}`
  );
}

function contexts(frontMatterLines, file) {
  return errorsOf(frontMatterLines, file).map((error) => error.split(":")[0]);
}

// The frontmatter of a Markdown text, cut out and split as markdownlint does with the pattern
// that .markdownlint-cli2.yaml sets.
const CONFIG = fs.readFileSync(path.join(REPO_ROOT, ".markdownlint-cli2.yaml"), "utf8");
const FRONT_MATTER = new RegExp(JSON.parse(CONFIG.match(/^frontMatter: (".*")$/m)[1]), "u");
function frontMatterOf(text) {
  const match = text.match(FRONT_MATTER);
  check(match && match.index === 0, `no frontmatter at the start of ${JSON.stringify(text.slice(0, 40))}`);
  const lines = match[0].split(/\r\n?|\n/);
  return lines[lines.length - 1] === "" ? lines.slice(0, -1) : lines;
}

// The same frontmatter with the text of its description moved to the key line, as a plain value.
function withPlainDescription(frontMatterLines) {
  const start = frontMatterLines.findIndex((line) => /^description: [|>]/.test(line));
  check(start !== -1, `no block scalar description in ${JSON.stringify(frontMatterLines)}`);
  let end = start + 1;
  while (/^\s/.test(frontMatterLines[end])) {
    end += 1;
  }
  const text = frontMatterLines.slice(start + 1, end).map((line) => line.trim()).join(" ");
  return [...frontMatterLines.slice(0, start), `description: ${text}`, ...frontMatterLines.slice(end)];
}

const BLOCK_SCALAR = /Description not a block scalar: .*"description: \|"/;

const tests = {
  // The first sample of issue #13: a YAML parser rejects the line ("mapping values are not allowed here").
  test_plain_description_with_colon_space_fails() {
    fails(skill("description: Checks one thing: whether the build is green. Use when asked about the build."), BLOCK_SCALAR);
    // The third sample of the issue holds the same text in a block scalar, which is valid.
    passes(skill("description: |", "  Checks one thing: whether the build is green. Use when asked about the build."));
  },

  // The second sample: a parser reads "Checks the build" and drops the rest as a comment.
  test_plain_description_with_space_hash_fails() {
    fails(skill("description: Checks the build #1 priority first. Use when asked about the build status."), BLOCK_SCALAR);
    passes(skill("description: |", "  Checks the build #1 priority first. Use when asked about the build status."));
  },

  test_description_must_be_a_block_scalar() {
    const text = "Checks whether the build is green. Use when asked about the build.";
    fails(skill(`description: ${text}`), BLOCK_SCALAR);
    fails(skill(`description: "${text}"`), BLOCK_SCALAR);
    fails(skill(`description: '${text}'`), BLOCK_SCALAR);
    fails(skill("description:", `  ${text}`), BLOCK_SCALAR);
    for (const header of ["|", ">", "|-", ">+"]) {
      passes(skill(`description: ${header}`, `  ${text}`));
    }
    // An indentation digit is not read, and a header that a parser rejects starts no block scalar.
    for (const header of ["|2", ">2-", "|+2", "|0", "|+-", "|10"]) {
      fails(skill(`description: ${header}`, `  ${text}`), BLOCK_SCALAR);
    }
  },

  test_repository_skills_and_template_pass() {
    const plugins = path.join(REPO_ROOT, "plugins");
    const files = fs
      .readdirSync(plugins)
      .flatMap((plugin) => {
        const skills = path.join(plugins, plugin, "skills");
        return fs.existsSync(skills) ? fs.readdirSync(skills).map((name) => path.join(skills, name, "SKILL.md")) : [];
      })
      .filter((file) => fs.existsSync(file))
      .sort();
    check(files.length >= 5, `found ${files.length} SKILL.md files under plugins/, expected the five skills or more`);
    const cases = files.map((file) => [file, frontMatterOf(fs.readFileSync(file, "utf8"))]);

    const guidelines = fs.readFileSync(path.join(REPO_ROOT, "docs", "DESIGN_GUIDELINES.md"), "utf8");
    const parts = guidelines.split("\n### YAML frontmatter\n");
    check(parts.length === 2, 'docs/DESIGN_GUIDELINES.md has no "### YAML frontmatter" section: the template is read from it');
    const section = parts[1].split("\n### ")[0];
    const template = frontMatterOf(section.match(/```yaml\n([\s\S]*?)```/)[1]);
    const directory = template.find((line) => line.startsWith("name: ")).slice("name: ".length);
    cases.push([`plugins/sample/skills/${directory}/SKILL.md`, template]);

    for (const [file, frontMatterLines] of cases) {
      passes(frontMatterLines, file);
      // Control: the same skill fails once its description is a plain value.
      fails(withPlainDescription(frontMatterLines), BLOCK_SCALAR, file);
    }
  },

  test_plain_value_with_colon_space_fails_unless_quoted() {
    const how = /"compatibility" holds ": " or ends with ":".* in quotes, or write "\|"/;
    fails(skill("compatibility: Requires git: any version"), how);
    fails(skill("compatibility: Requires git:"), how);
    passes(skill('compatibility: "Requires git: any version"'));
    passes(skill("compatibility: 'Requires git: any version'"));
    passes(skill("compatibility: |", "  Requires git: any version"));
    // A colon with no space after it is text.
    passes(skill("allowed-tools: Bash(git:*) Read"));
  },

  test_plain_value_with_space_hash_fails() {
    fails(skill("license: MIT # see LICENSE"), /"license" holds " #".* in quotes/);
    fails(skill("metadata:", "  note: build #1 priority"), /"metadata\.note" holds " #".* in quotes/);
    passes(skill("metadata:", '  note: "build #1 priority"'));
    passes(skill("metadata:", "  note: issue#13"));
    passes(skill("license: Apache-2.0"));
  },

  test_plain_value_that_starts_with_an_indicator_fails() {
    for (const value of ["@scope/tool", "*", "{x}", "&anchor text", "!tag", "- item", "? key", ": x", "%x", "`x`", "#x", ",x", "]x", "}x", "| text", "> text"]) {
      fails(skill(`allowed-tools: ${value}`), /"allowed-tools" starts with ".*in quotes/);
    }
    passes(skill("allowed-tools: '@scope/tool'"));
    passes(skill("allowed-tools: Read Glob Grep"));
    passes(skill("license: Apache-2.0"));
  },

  // A parser reads these as a number, a date, a boolean or null: the schema asks for a string.
  test_plain_value_read_as_another_type_fails() {
    const numbers = ["1.0", "2", "1_000", "1,000", "1e3", "0x1F", "0b11", "0o17", "12:30", "+1", ".5"];
    const dates = ["2026-12-08", "2026-1-8", "2026-12-08 10:00:00", "2026-12-08T10:00:00Z", "2026-12-08t10:00:00z"];
    const words = ["true", "false", "yes", "No", "on", "off", "y", "N", "null", "~", "=", "<<", ".inf", "+.inf", ".NaN"];
    for (const value of [...numbers, ...dates, ...words]) {
      fails(skill("metadata:", `  version: ${value}`), /"metadata\.version" is read by a YAML parser as a number, a date, a boolean or null.* in quotes/);
    }
    fails(skill("metadata:", "  on: weekdays"), /metadata key "on"/);
    for (const value of ['"1.0"', "'true'", "1.0.0", "v2", "2 or later", "0BSD", "true or false"]) {
      passes(skill("metadata:", `  version: ${value}`));
    }
  },

  test_quoted_value_must_be_one_string_on_its_line() {
    const how = /"compatibility" opens with a quote but is not one quoted string/;
    fails(skill('compatibility: "Requires git'), how);
    fails(skill("compatibility: 'it's ready'"), how);
    fails(skill("compatibility: 'Requires git' # any version"), how);
    // In double quotes a backslash starts an escape: a parser rejects \U followed by text.
    fails(skill('compatibility: "C:\\Users"'), how);
    passes(skill("compatibility: 'it''s ready'"));
    passes(skill("compatibility: 'C:\\Users'"));
    passes(skill("compatibility: \"say 'hi'\""));
  },

  test_compatibility_length_is_that_of_the_value_a_parser_reads() {
    // 251 quotes, each written '' inside single quotes: 504 characters on the line, 251 read.
    passes(skill(`compatibility: '${"''".repeat(251)}'`));
    passes(skill(`compatibility: "${"x".repeat(500)}"`));
    fails(skill(`compatibility: "${"x".repeat(501)}"`), /1-500 characters when present \(current: 501\)/);
    fails(skill("compatibility: ''"), /1-500 characters when present \(current: 0\)/);
    // A block scalar ends with a line break unless its header has "-".
    passes(skill("compatibility: |-", `  ${"x".repeat(500)}`));
    fails(skill("compatibility: |", `  ${"x".repeat(500)}`), /1-500 characters when present \(current: 501\)/);
  },

  test_value_continues_only_in_a_block_scalar() {
    // A parser folds the second line into the value; the old rule measured the first line alone.
    fails(skill("compatibility: Requires git", "  and docker"), /"compatibility" has indented lines below it.*block scalar/);
    fails(skill("license:"), /"license" has no value/);
    passes(skill("compatibility: >-", "  Requires git", "  and docker"));
  },

  test_line_outside_the_accepted_forms_fails() {
    const unreadable = /Invalid line: .*"key: value" with a space after the colon and no tab/;
    fails(skill("license:MIT"), unreadable);
    fails(skill("license:\tMIT"), unreadable);
    fails(skill("license: MIT\tor Apache-2.0"), unreadable);
    fails(skill("license : MIT"), unreadable);
    fails(skill("this line is no key"), unreadable);
    // An indented line belongs to the entry above it; with none above, a parser has no place for it.
    fails(["---", "  license: MIT", NAME, ...DESCRIPTION, "---"], unreadable);
    // A comment ends the entry above it, block scalar or not.
    fails(skill("license: MIT", "# a comment", "  and more"), unreadable);
    fails(["---", NAME, ...DESCRIPTION, "# a comment", "  More text of the description.", "---"], unreadable);
    // Without the space a parser reads no key at all: the name is missing.
    check(
      JSON.stringify(contexts(skill("name:sample-skill"))) === '["Invalid line","Missing name"]',
      `name:sample-skill reports ${JSON.stringify(contexts(skill("name:sample-skill")))}`
    );
    passes(skill("# a comment", "", "license: MIT", "  ", "# another comment"));
  },

  test_repeated_key_fails() {
    fails(skill("license: MIT", "license: Apache-2.0"), /Repeated property: .*"license" appears more than once/);
    fails(skill("metadata:", "  author: one", "  author: two"), /Repeated property: .*"author" appears more than once/);
    passes(skill("license: MIT", "metadata:", "  license: MIT"));
  },

  test_character_a_parser_rejects_fails() {
    fails(skill("description: |", "  Checks whether the build is green.\u2028Use when asked about the build."), /Invalid character: .*U\+2028/);
    fails(skill("license: MIT\u0007"), /Invalid character: .*U\+0007/);
    passes(skill("license: Caf\u00e9 \u2014 \u65e5\u672c\u8a9e \ud83d\ude00"));
    passes(skill("description: |", "  Checks whether the build is green.\tUse when asked about the build."));
  },

  test_block_scalar_text_must_be_indented_evenly() {
    const uneven = /"description" is a block scalar whose text a YAML parser cannot read/;
    const text = "Checks whether the build is green. Use when asked about the build.";
    fails(skill("description: |", `    ${text}`, "  A second line that starts before the first one."), uneven);
    fails(skill("description: |", `\t${text}`), uneven);
    fails(skill("description: |", `  ${text}`, "  \tA line with a tab in its indentation."), uneven);
    fails(skill("description: |", "      ", `  ${text}`), uneven);
    // A line that holds a tab alone is not blank: a parser stops at the tab.
    fails(skill("description: |", "\t", `  ${text}`), uneven);
    passes(skill("description: |", `  ${text}`, "", "    A deeper line.", "  # not a comment"));
  },

  test_metadata_must_hold_indented_entries() {
    const shape = /Invalid metadata: "metadata" must hold "key: value" entries/;
    fails(skill("metadata: {author: example}"), shape);
    fails(skill("metadata: example"), shape);
    fails(skill("metadata:"), shape);
    fails(skill("metadata:", "  tags:", "    - build"), /"metadata\.tags" has indented lines below it/);
    passes(skill("metadata:", "  author: example-org", '  version: "1.0"', "  notes: |", "    Kept: as written.", "  # a comment"));
  },

  test_name_is_read_as_a_parser_reads_it() {
    // A block scalar adds a line break, keeps a blank line above the name and the spaces after it: parsers read
    // "sample-skill\n", "\nsample-skill" and "sample-skill  ". The name is read on the key line only.
    for (const lines of [["name: |", "  sample-skill"], ["name: |-", "  sample-skill"], ["name: |-", "", "  sample-skill"], ["name: >-", "  sample-skill  "]]) {
      fails(skill(...lines), /Name in a block scalar: Write the name on the key line/);
    }
    passes(skill('name: "sample-skill"'));
    // Only spaces are dropped at the end of a value: a no-break space stays in the name.
    check(
      JSON.stringify(contexts(skill("name: sample-skill\u00a0"))) === '["Invalid name format","Name/directory mismatch"]',
      `a name that ends with a no-break space reports ${JSON.stringify(contexts(skill("name: sample-skill\u00a0")))}`
    );
    passes(skill("name: 'sample-skill'"));
    // The old pattern ran over the line break and took the next line as the name.
    fails(skill("name:"), /"name" has no value/);
  },

  test_name_format_and_length() {
    for (const name of ["Sample-Skill", "sample_skill", "sample--skill", "sample-skill-", "1sample"]) {
      fails(skill(`name: ${name}`), /Invalid name format: /, `plugins/sample/skills/${name}/SKILL.md`);
    }
    const long = "a".repeat(65);
    fails(skill(`name: ${long}`), /Name too long: .*current: 65\)/, `plugins/sample/skills/${long}/SKILL.md`);
    passes(skill(`name: ${long.slice(1)}`), `plugins/sample/skills/${long.slice(1)}/SKILL.md`);
    // Spaces at the end of a value are not part of it.
    passes(skill("name: sample-skill   "));
  },

  test_description_limits_count_one_character_per_line_break() {
    fails(skill("description: |-", `  ${"x".repeat(19)}`), /Description too short: .*current: 19\)/);
    // The minimum counts one character per line break, however deep the next line is indented.
    fails(skill("description: |-", ...Array(10).fill("    x")), /Description too short: .*current: 19\)/);
    passes(skill("description: |-", `  ${"x".repeat(20)}`));
    passes(skill("description: |-", `  ${"x".repeat(1024)}`));
    fails(skill("description: |-", `  ${"x".repeat(1000)}`, `  ${"x".repeat(24)}`), /Description too long: .*current: 1025\)/);
    // Under "|" a parser keeps the blank line and the deeper indentation: 500 + 2 + 522 + 1 and 1018 + 1 + 8 + 1.
    fails(skill("description: |", `  ${"x".repeat(500)}`, "", `  ${"x".repeat(522)}`), /Description too long: .*current: 1025\)/);
    fails(skill("description: |", `  ${"x".repeat(1018)}`, "      xxxx"), /Description too long: .*current: 1028\)/);
    passes(skill("description: >-", `  ${"x".repeat(500)}`, `  ${"x".repeat(523)}`));
    fails(["---", NAME, "description: |", "---"], /Missing description: /);
  },

  test_more_characters_and_metadata_shapes() {
    for (const [char, code] of [["\x7f", "007F"], ["\u0080", "0080"], ["\ufffe", "FFFE"], ["\ud800", "D800"]]) {
      fails(skill(`license: MIT${char}`), new RegExp(`Invalid character: .*<U\\+${code}>`));
    }
    fails(skill("metadata: x", "  author: example"), /Invalid metadata: "metadata" must hold/);
    passes(skill("metadata:", "  a.b: c"));
    passes(skill("description: |", "  Checks whether the build is green.", "      ", "  Use when asked about the build."));
  },

  test_allowed_tools_written_as_a_list_fails() {
    const how = /Tools written as a list: Write "allowed-tools" as one line of tool names separated by spaces/;
    fails(skill("allowed-tools: [Read, Glob, Grep]"), how);
    fails(skill("allowed-tools:", "  - Read", "  - Grep"), how);
    // A list in another key keeps the message of its form.
    fails(skill("license: [MIT]"), /"license" starts with "\[".*in quotes/);
  },

  test_allowed_tools_does_not_pre_approve_the_whole_shell() {
    for (const value of ["Read Bash Glob Grep", "Bash", "Read, Bash, Grep", "Read,Bash", "Read Bash(*)", "Bash(:*) Read", "Bash()", "Bash( * )", '"Read Bash"']) {
      fails(skill(`allowed-tools: ${value}`), /Shell pre-approved: .*Leave Bash out/);
    }
    // A named command is not the whole shell, and a tool whose name only starts with Bash is another tool.
    passes(skill("allowed-tools: Read Glob Grep"));
    passes(skill("allowed-tools: Bash(git:*) Read"));
    passes(skill("allowed-tools: Read BashOutput"));
  },

  // The checks the rule had before still report, each once.
  test_earlier_checks_still_report() {
    fails(skill("argument-hint: [path]"), /Unknown property: Unknown frontmatter property: "argument-hint"/);
    fails(skill("Version: 2"), /Unknown property: Unknown frontmatter property: "Version"/);
    fails(["---", ...DESCRIPTION, "---"], /Missing name: /);
    fails(skill("name: other-skill"), /Name\/directory mismatch: Skill name "other-skill" must match directory "sample-skill"/);
    fails(["---", NAME, "---"], /Missing description: /);
    fails(skill("description: |", "  Too short."), /Description too short: .*current: 11\)/);
    fails(skill("description: |", `  ${"x".repeat(1024)}`), /Description too long: .*current: 1025\)/);
    fails([], /Missing frontmatter: /);
    check(errorsOf(skill("description: plain"), "docs/README.md").length === 0, "the rule reads SKILL.md files only");
  },
};

let failed = 0;
for (const [name, test] of Object.entries(tests)) {
  try {
    test();
    console.log(`PASS ${name}`);
  } catch (error) {
    failed += 1;
    console.log(`FAIL ${name}: ${String(error.message).split("\n")[0]}`);
  }
}
console.log(`\nFrontmatter lint tests: ${Object.keys(tests).length - failed} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
