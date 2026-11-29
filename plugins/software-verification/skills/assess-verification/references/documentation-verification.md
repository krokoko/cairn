# Documentation Verification

Assessing whether documentation stays synchronized with code through automated checks. Stale docs are a fabrication vector: agents trust documentation for context and will generate code against outdated APIs, removed features, or incorrect schemas.

## Assessment dimensions

| Dimension | What to look for | Strong signal | Weak signal |
|-----------|-----------------|---------------|-------------|
| Auto-generation | Docs derived from code annotations | OpenAPI generated from decorators, TypeDoc/rustdoc in CI | Manually maintained API docs separate from code |
| Doc build in CI | Build step that fails on broken docs | CI job running `mkdocs build --strict`, broken-link failure | Docs build exists but warnings are ignored |
| Link validation | Dead link detection | Internal links fail the PR without network access (strict docs build, or lychee `--offline`); anchors count only where anchor checking is switched on (lychee `--include-fragments`, MkDocs `anchors: warn` under `validation:` in a strict build, Docusaurus `onBrokenAnchors: 'throw'`); external URLs checked on a schedule that opens an issue (lychee, linkinator) | External-link check as a blocking PR gate (flakes on the network), or manual checks |
| Example and procedure testing | Code samples and setup steps are executed, not only read | Doc examples run in the test suite: `doctest`, `cargo test` doc examples, Go `Example` functions, Markdown blocks via Sybil or `pytest --markdown-docs`, TypeScript samples compiled by Twoslash; CI runs the README quickstart or runbook commands in a clean environment | Examples copied from code but never validated; setup instructions verified only when a newcomer or agent trips over them |
| Schema-doc sync | API schema validated against implementation | OpenAPI spec tested against running server, generated clients; or spec generated from TypeSpec/Smithy source with a CI regenerate-and-diff check | Spec exists but not validated against impl |
| Deterministic drift checks | Generated docs are regenerated and diffed; doc comments match signatures | Regenerate, then `git diff --exit-code`, or the generator's check flag (`terraform-docs --output-check`, `cog --check`, `cargo rdme --check`); doc-comment lint (`eslint-plugin-jsdoc`, TypeDoc `validation.notDocumented` with `treatValidationWarningsAsErrors`, `pydoclint`, `#![deny(missing_docs)]`) | Generated docs committed once and never re-checked; docstrings describe parameters that no longer exist |
| Doc freshness | Co-change rule where no deterministic check applies | PR check requiring doc changes when API, CLI or config files change (Danger rule, CI path filter) | Last-modified dates but no enforcement |
| ADR/changelog enforcement | Architectural decisions captured as code evolves | ADR template required for certain file paths; changelog entry per PR | ADRs exist but not enforced |
| Agent instruction files | `AGENTS.md`, `CLAUDE.md`, rule and skill files checked against the repo they describe | A linter or CI step fails when a file names a path or command that no longer exists; CI runs the documented setup and test commands; other agent files import or point to one source of truth; the files sit inside the Markdown lint and link-check globs | Never validated; diverging per-agent copies; rules for removed tooling |

## Maturity levels

| Level | Description | Risk to agents |
|-------|-------------|----------------|
| 0 | Docs manually maintained, no validation | High — agents will treat stale docs as truth |
| 1 | Some auto-generation but no CI validation | Medium — generated docs accurate, prose docs may drift |
| 2 | CI validates doc build + links + some examples | Low-Medium — structural accuracy, content may lag |
| 3 | Full sync: derived from code, drift checked deterministically (regenerate-and-diff, doc-comment lint), examples tested, instruction files validated against the repo | Low — docs are verifiable source of truth |

## Tools by ecosystem

| Language | Auto-gen | Link check | Example test | Schema sync |
|----------|----------|------------|--------------|-------------|
| TypeScript | TypeDoc, typedoc-plugin-markdown | lychee; Docusaurus `onBrokenLinks` / `onBrokenAnchors: 'throw'` | Twoslash (samples must compile); `@eslint/markdown` processor (lints fenced code) | openapi-typescript or @hey-api/openapi-ts (generated types and clients) |
| Python | Sphinx autodoc, mkdocstrings | Sphinx `linkcheck`, lychee | `pytest --doctest-modules`; Markdown/MyST blocks: Sybil, `pytest --markdown-docs` | schemathesis |
| Rust | rustdoc | `#![deny(rustdoc::broken_intra_doc_links)]` | `cargo test` runs doc examples | — |
| Go | pkgsite / `go doc`, swag (Swagger) | lychee | `Example` functions with `// Output:` in `_test.go` | — |
| Java | Javadoc, SpringDoc | lychee | Spring REST Docs (tested snippets) | springdoc-openapi validation |

## Key indicators to search for

| Look for | Signals |
|----------|---------|
| Auto-generation configs | `typedoc.json`, `mkdocs.yml`, `.readthedocs.yaml` (or `.yml`), `docs/conf.py`, `[package.metadata.docs.rs]` in `Cargo.toml`; `swag init`, springdoc, `@ApiProperty`, `@swagger` |
| CI doc jobs | Steps named `*doc*` in CI configs; `mkdocs build --strict`, `sphinx-build -W`, `typedoc`, `cargo doc`; `onBrokenLinks` / `onBrokenAnchors: 'throw'` in `docusaurus.config.*` |
| Link checking | `lychee`, `markdown-link-check`, `linkinator`, `htmltest` in CI |
| Example testing | `--doctest-modules` / `--doctest-glob` in pytest config, `--markdown-docs`, `sybil` in `conftest.py`; `twoslash` in the docs config, `markdown.configs.processor` or `processor: "markdown/markdown"` (`@eslint/markdown`) in `eslint.config.*`; `cargo test` (doc examples), `Example*` functions in `*_test.go` |
| Drift checks | `git diff --exit-code` after a docs generation step, `terraform-docs --output-check`, `cog --check`; `eslint-plugin-jsdoc` in the ESLint config, `validation.notDocumented` in `typedoc.json`, `pydoclint`, `#![deny(missing_docs)]` |
| Freshness enforcement | CODEOWNERS on `docs/`, PR checks for doc-alongside-code, Danger rules |
| Agent instruction files | An instruction-file linter in CI or pre-commit; a CI job that runs the commands the file documents; diverging copies (`AGENTS.md`, `CLAUDE.md`, `.github/copilot-instructions.md`, `.cursor/rules/`) with no import or pointer |

## Instruction-file self-check

Run this even when no linter is configured. Report the output as candidates (a path may be
relative to a subdirectory):

```bash
for f in AGENTS.md CLAUDE.md .github/copilot-instructions.md; do [ -f "$f" ] || continue
  grep -oE '`[A-Za-z0-9_./-]+/[A-Za-z0-9_./-]*`' "$f" | tr -d '`' | sort -u |
    while read -r p; do [ -e "$p" ] || echo "$f: missing $p"; done; done
# commands named in inline code or code blocks: compare with the declared scripts and targets
grep -ohE '(^[$ ]*|`|&& )((npm|pnpm|yarn) run|make|just|mise run) [A-Za-z0-9:_-]+' AGENTS.md CLAUDE.md .github/copilot-instructions.md 2>/dev/null | sed -E 's/^[`&$ ]*//' | sort -u
```

## Why this matters for autonomy

At L3+ autonomy, agents use docs as primary context for task planning. If docs describe a removed API endpoint, the agent will:
1. Write code calling that endpoint (Plausible Fabrication)
2. Write mocks matching the stale docs (closed plausibility loop)
3. Pass all tests while producing broken code

Verified documentation breaks this cycle by ensuring what agents read matches what actually exists.
Instruction files are the sharpest case: they load into every session and reach the model as
instructions, while code arrives as tool output, so agents tend to follow a stale instruction even
when the code disagrees. A pass shows the docs are well formed and their examples run, not that
they are complete or true.
