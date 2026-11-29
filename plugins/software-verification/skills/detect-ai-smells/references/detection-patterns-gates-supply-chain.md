# Detection Patterns (Supply Chain and Security Gates)

Continues `detection-patterns-gates.md`. Dependency, pinning and agent-tool gates for AI001 and
AI008, and the security gates that sit beside the eleven smell categories.

## New dependencies (AI001)

A lockfile proves a package resolves, not that it is the package the agent meant: hallucinated names
recur, attackers register them, and `npm ci` then installs the attacker's code.

| Gate type | Tools | What it catches |
|-----------|-------|-----------------|
| New-dependency review | `actions/dependency-review-action`, CODEOWNERS on manifests and lockfiles | New dependencies that are vulnerable, denied by policy, or merged without an owner's review |
| Malicious-package check | Socket Firewall (`sfw`) or Aikido Safe Chain at install; OSV-Scanner in CI (`MAL-` advisories) | Hallucinated names an attacker has registered; known-malicious versions |

## Update path, actions and agent tools (AI008)

| Gate type | Tools | What it catches |
|-----------|-------|-----------------|
| Release-age cooldown | Dependabot `cooldown` (3-day default for version updates), pnpm `minimumReleaseAge` (1-day default from pnpm 11); set explicitly: `minimumReleaseAge` (Renovate, Bun), npm `min-release-age`, uv `exclude-newer` as a duration, Yarn `npmMinimalAgeGate`; zizmor `dependabot-cooldown` | Releases published hours ago adopted by an update bot or an agent's install |
| GitHub Action and pre-commit pinning | zizmor (`unpinned-uses`), `pinact run --check`, repository policy requiring SHA pins; `pin-github-action` to rewrite | Actions and pre-commit `rev:` referenced by tag or branch instead of a full commit SHA |
| Workflow security lint | zizmor (`dangerous-triggers`, `excessive-permissions`, `template-injection`); actionlint for syntax only | `pull_request_target` misuse, write-all tokens, script injection |
| Agent tool pinning | Config check on `.mcp.json`, `.cursor/mcp.json`, `.kiro/settings/mcp.json`, `.vscode/mcp.json`: every `args` package carries an exact version, every image a digest | MCP servers launched as `npx -y pkg`, `uvx pkg` or `pkg@latest`: the code running beside the agent, with its permissions, can change between sessions with no diff in the repository |

**Pinning principle:** check the pin, an update mechanism AND a release-age cooldown: an updater or
install with no cooldown delivers a compromised release as fast as a fix. Dependabot and pnpm 11+
apply one by default (a value of 0 disables it); Renovate, npm, uv, Yarn and Bun need the setting.
Keep security updates exempt (Dependabot and Renovate do so by default).

**Verifiers are a supply-chain target:** a tag on a scanner or linter action can be re-pointed to
code that runs before the scan; a commit-SHA pin does not move with the tag. Pin scanners, linters
and their actions like any other dependency, and give verification jobs least-privilege tokens.

```bash
grep -n 'cooldown' .github/dependabot.yml; grep -rn 'minimumReleaseAge' renovate.json pnpm-workspace.yaml bunfig.toml 2>/dev/null
grep -n 'min-release-age' .npmrc; grep -n 'exclude-newer' pyproject.toml uv.toml; grep -n 'npmMinimalAgeGate' .yarnrc.yml
# unpinned agent tool servers: inspect each hit, an exact @version or a digest is a pin
grep -nE '"(npx|uvx|bunx|pnpx)"|[:@]latest' .mcp.json .cursor/mcp.json .kiro/settings/mcp.json .vscode/mcp.json 2>/dev/null
```

## Security gates (not a smell category)

Green functional tests are not security evidence: the agent implements what was asked, and the
security property nobody asked for is what goes missing (string-built SQL or shell commands, a new
endpoint with no authorization check, disabled certificate verification, permissive CORS, secrets
in source). Report these gates beside the smell coverage, under Gap Analysis.

| Gate type | Tools | What it catches |
|-----------|-------|-----------------|
| SAST with security rules | Semgrep, CodeQL; `bandit`, `gosec`, `eslint-plugin-security` | Injection sinks, unsafe deserialization, disabled certificate checks |
| Secret scanning | `gitleaks` or Betterleaks, `detect-secrets` (non-empty ruleset) | Keys and tokens committed with the change |
| Dependency scanning | `osv-scanner`, `npm audit`, `pip-audit`, `govulncheck` | Vulnerable packages pulled in by the change |
| Negative authorization tests | Per endpoint: unauthenticated, wrong role, wrong tenant | New routes shipped without an access check |
| Exploit / abuse-case tests | DAST scan or scripted exploit against a running instance | Flaws that only show at runtime |

SAST alone is partial coverage. Full coverage needs blocking SAST, secret and dependency scanning,
and negative authorization tests on changed endpoints. Confirm each scanner step can fail the job
(`detection-patterns-gates-formal.md`).
