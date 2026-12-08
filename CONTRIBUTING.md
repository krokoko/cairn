# Contributing

Thank you for helping make codebases more autonomy-ready.

## Getting started

1. Fork and clone the repository.
2. Install [mise](https://mise.jdx.dev/) and run `mise install`.
3. Run checks before opening a PR: `mise run build`

Optional: `mise run pre-commit` runs the pre-commit hook bundle once over all files; run `pre-commit install` to enable it on every commit.

## What to contribute

- New or improved plugin skills and reference documents
- Validation scripts, schemas, and CI improvements
- Documentation fixes and examples

## Authoring rules

Follow [design guidelines](./docs/DESIGN_GUIDELINES.md) and the [development guide](./docs/DEVELOPMENT_GUIDE.md).

Key constraints:

- `SKILL.md`: max 400 lines, YAML frontmatter with `name` and `description` (the description as a block scalar, `description: |`)
- Reference docs: max 150 lines each, one topic per file; link from `SKILL.md` (an unlinked reference fails the build)
- Name one or two canonical tools per method and ecosystem; no external URLs in skills or references
- Plugin names: kebab-case; each plugin is self-contained
- Register in **all** marketplaces: `.claude-plugin/marketplace.json`, `.agents/plugins/marketplace.json`, `.cursor-plugin/marketplace.json`
- Ship a root `plugin.json` ([Agent Plugins](https://agent-plugins.org/) manifest) next to the Claude and Codex manifests

## Pull request checklist

- [ ] `mise run build` passes locally
- [ ] New skills documented in plugin `README.md` and root `README.md` if user-facing
- [ ] Report-producing skills have hook validation and a report template reference
- [ ] A shell command added to a reference, or changed there, that decides a score, a cap or a count has a test that runs it (`tests/validators/test_*_commands.py`)
- [ ] New tools and factual claims list a primary-source URL in the PR description
- [ ] Versions match across marketplace entries and `plugin.json` / `.claude-plugin/plugin.json` / `.codex-plugin/plugin.json`
- [ ] A version bump says in the PR description what users will notice. At merge, those lines open the GitHub release, tagged with the merge date and titled with each plugin's version: `gh release create <YYYY-MM-DD> --title "codebase-ai-readiness <version>, software-verification <version>" --generate-notes --notes "<those lines>"`

## License

By contributing, you agree that your contributions are licensed under the [Apache-2.0 License](./LICENSE).
