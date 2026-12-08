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
| Install-script policy | Dependency scripts run only from a reviewed allowlist: `allowScripts` in `package.json` (npm 12+), `allowBuilds` in `pnpm-workspace.yaml` (pnpm 10.26+; `onlyBuiltDependencies` before), `trustedDependencies` (Bun), `enableScripts` left `false` (Yarn 4.14+; `dependenciesMeta` re-enables a package); `ignore-scripts=true` in `.npmrc` on npm 11 and earlier; `no-build = true` under `[tool.uv]` where every dependency ships a wheel | A new or compromised package that runs code during install, with the agent's or the job's credentials, before any scan or test |

**Install runs code first:** lifecycle scripts (`preinstall`, `install`, `postinstall`) and source
builds execute during install, ahead of every other gate. npm 12, pnpm 10+ and Yarn 4.14+ block
dependency scripts by default, and Bun runs them only for its trusted list; older npm and Yarn run
them unless `ignore-scripts=true` or `enableScripts: false` is set. Read the manager and its version
from `packageManager` in `package.json` or from the CI setup step. A bypass
(`dangerouslyAllowAllBuilds: true`, `dangerously-allow-all-scripts`, `enableScripts: true`) is a
finding, and an allowlist entry added in the same change as its dependency needs an owner's review.

```bash
grep -nE '"(allowScripts|trustedDependencies)"' package.json 2>/dev/null; grep -nE 'allowBuilds|onlyBuiltDependencies|dangerouslyAllowAllBuilds' pnpm-workspace.yaml package.json 2>/dev/null
grep -rnE 'ignore-scripts|dangerously-allow-all-(scripts|builds)' .npmrc .github 2>/dev/null; grep -n 'enableScripts' .yarnrc.yml 2>/dev/null; grep -nE '^[[:space:]]*no-build[[:space:]]*=' pyproject.toml uv.toml 2>/dev/null
```

## Update path, actions and agent tools (AI008)

| Gate type | Tools | What it catches |
|-----------|-------|-----------------|
| Release-age cooldown | Dependabot `cooldown` (3-day default for version updates), pnpm `minimumReleaseAge` (1-day default from pnpm 11), Yarn `npmMinimalAgeGate` (1-day default from Yarn 4.15); set explicitly: `minimumReleaseAge` (Renovate, also through a `security:minimumReleaseAge*` preset or `config:best-practices`, which covers npm packages only; Bun), npm `min-release-age`, uv `exclude-newer` as a duration, Cargo `registry.global-min-publish-age` (1.100+), Poetry `solver.min-release-age` (2.4+), pip `--uploaded-prior-to P<n>D`; zizmor `dependabot-cooldown` | Releases published hours ago adopted by an update bot or an agent's install |
| GitHub Action and pre-commit pinning | zizmor (`unpinned-uses`), `pinact run --check`, repository policy requiring SHA pins or a workflow lockfile; `pin-github-action` to rewrite; a committed `.github/workflows/actions.lock`, checked in CI by the `github/gh-actions-lock` verify action or `gh actions-lock --verify`: in each workflow it lists, tag references and the actions those actions call run at locked commits | Actions and pre-commit `rev:` referenced by tag or branch with neither a full commit SHA nor, for actions, a workflow lockfile entry; a SHA pin on an action that itself calls others by tag; reusable workflow calls and container images are not locked and still need a SHA or digest |
| Workflow security lint | zizmor (`dangerous-triggers`, `excessive-permissions`, `template-injection`); actionlint checks syntax and expression types and flags untrusted inputs in inline scripts, but not dangerous triggers, over-broad permissions or pins | `pull_request_target` misuse, write-all tokens, script injection |
| Tool and installer pinning in CI | zizmor `adhoc-packages` and `unpinned-tools`; grep for piped installers and versionless tool runners (below) | `curl … \| sh` installers and downloaded binaries run with no checksum; `npx`, `uvx` or `pipx run` tools with no version that are not installed from the project's lockfile; `npm install <pkg>` in a `run:` step. Each resolves to new code between runs, with CI secrets in reach |
| Agent tool pinning | Config check on `.mcp.json`, `.cursor/mcp.json`, `.kiro/settings/mcp.json`, `.vscode/mcp.json`, `.codex/config.toml` (`[mcp_servers.*]`), `.gemini/settings.json`: every `args` package carries an exact version, every image a digest | MCP servers launched as `npx -y pkg`, `uvx pkg` or `pkg@latest`: the code running beside the agent, with its permissions, can change between sessions with no diff in the repository |

**Pinning principle:** check the pin, an update mechanism AND a release-age cooldown: an updater or
install with no cooldown delivers a compromised release as fast as a fix. Dependabot, pnpm 11+ and
Yarn 4.15+ apply one by default (a value of 0 disables it, and Yarn writes `npmMinimalAgeGate: 0` when
it migrates an older project); Renovate, npm, uv, pip, Cargo, Poetry, Bun and Yarn before 4.15 need
the setting. Keep security updates exempt (Dependabot and Renovate do so by default).

**Verifiers are a supply-chain target:** a tag on a scanner or linter action can be re-pointed to
code that runs before the scan; a commit-SHA pin does not move with the tag. Pin scanners, linters
and their actions like any other dependency, and give verification jobs least-privilege tokens.

```bash
grep -n 'cooldown' .github/dependabot.yml; grep -rn 'minimumReleaseAge' pnpm-workspace.yaml bunfig.toml 2>/dev/null
# Renovate reads any of these; config:best-practices carries a 3-day npm cooldown (security:minimumReleaseAgeNpm)
grep -rnE 'minimumReleaseAge|config:best-practices' renovate.json renovate.jsonc renovate.json5 .renovaterc .renovaterc.json \
  .renovaterc.jsonc .renovaterc.json5 .github/renovate.json .github/renovate.jsonc .github/renovate.json5 \
  .gitlab/renovate.json .gitlab/renovate.jsonc .gitlab/renovate.json5 package.json 2>/dev/null
grep -nE 'min(imum)?-release-age' .npmrc; grep -n 'exclude-newer' pyproject.toml uv.toml; grep -n 'npmMinimalAgeGate' .yarnrc.yml
grep -rnE 'uploaded-prior-to|UPLOADED_PRIOR_TO' .github 2>/dev/null; grep -Hn 'min-publish-age' .cargo/config.toml 2>/dev/null; grep -Hn 'min-release-age' poetry.toml 2>/dev/null
# no hit is not a gap where a default applies: Dependabot (3 days), pnpm 11+ and Yarn 4.15+ (1 day; read the version from `packageManager` in package.json)
# installers run straight from a download; inspect each hit. Run the four lines from p= as one command: alone, the two
# searches have no pattern and print every line. First line of p: curl or wget piped to an interpreter, with sudo,
# flags or VAR=value in between. Second line: a shell or eval that runs what curl or wget prints (command or process
# substitution). Not matched: an installer whose pipe is on the next line. The git ls-files line reads the Dockerfiles git lists
# (tracked files, and untracked ones that are not ignored): where git prints "not a git repository", record them as "not checked"
p='(curl|wget)[^|]*\|[[:space:]]*((sudo|-[^[:space:]]*|[[:alnum:]_]+=[^[:space:]]*)[[:space:]]+)*((ba|z|da|pw)?sh|python[0-9.]*|node|ruby|perl)([[:space:]]|$)'
p="$p"'|(^|[^[:alnum:]_.-])((ba|z|da|pw)?sh([[:space:]]+-[[:alpha:]]+)?|eval)[[:space:]]+"?[$<]\((curl|wget)'
grep -rnE "$p" .github 2>/dev/null
git ls-files -z -co --exclude-standard | LC_ALL=C tr '\0' '\n' | grep -E '(^|/)Dockerfile[^/]*$' | grep -vE '^\.github/|(^|/)(node_modules|vendor|\.claude/worktrees)/' | tr '\n' '\0' | xargs -0 -r grep -HnE "$p" --
# tool runners with no version; inspect each hit (a tool installed from the lockfile is pinned)
grep -rnE '\b(npx|uvx|bunx|pnpx|pipx run|pnpm dlx|yarn dlx)[[:space:]]' .github 2>/dev/null | grep -vE '@[0-9]|==[0-9]'
# unpinned agent tool servers: -o prints only the launcher or the package spec, never the rest of the
# line (args, env and headers in these files can hold tokens). An exact @version or a digest is a pin.
grep -noE '"(npx|uvx|bunx|pnpx)[" ]|[^" ]*[:@]latest([" ]|$)' .mcp.json .cursor/mcp.json .kiro/settings/mcp.json .vscode/mcp.json .codex/config.toml .gemini/settings.json 2>/dev/null
```

When a hit needs its surrounding entry, read only the `command` and the package argument. Report the
server name and package spec; never copy `env`, `headers`, tokens or connection strings into the report.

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
