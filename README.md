<div align="center">
  <img alt="Cairn" width="250" src="docs/imgs/cairn.png" />

  <br />
  <br />

  <strong>
    From AI-assisted to autonomous: make your codebase ready for AI coding agents
  </strong>
  <br />
  <br />

  <a href="./LICENSE"><img alt="License: Apache-2.0" src="https://img.shields.io/badge/License-Apache_2.0-blue.svg" /></a>
  <img alt="Works with Claude Code, Codex, Cursor, GitHub Copilot, Kiro, and any Agent Plugins or Agent Skills client" src="https://img.shields.io/badge/works%20with-Claude%20Code%20%7C%20Codex%20%7C%20Cursor%20%7C%20Copilot%20%7C%20Kiro%20%7C%20Agent%20Plugins-8A2BE2" />
  <a href="https://agent-plugins.org/"><img alt="Agent Plugins 1.0.0" src="https://img.shields.io/badge/Agent%20Plugins-1.0.0-0D9488.svg" /></a>
</div>

**Cairn** is an open-source toolkit of AI agent plugins that measure and improve how ready your codebase is for autonomous AI coding agents — charting a path from AI-assisted coding to verified, end-to-end autonomy.

> A *cairn* is a stack of stones that marks the trail on a climb — each one confirming how far you've come and pointing the way to the next. This project does the same for your codebase's journey to autonomy: marking where you stand today and the path to the next level.

## Why

AI coding agents can now generate code faster than humans can review it. The bottleneck has shifted from writing code to **trusting it**: can an agent change this codebase safely, without a human reading every line? Most codebases were built for human workflows (implicit knowledge, inconsistent tests, fragile CI, unclear ownership, and little machine-readable intent) and agents amplify those weaknesses at machine speed. The data behind this shift is collected, with sources, in [The Software Verification Landscape](https://krokoko.github.io/verification-landscape/#why).

Cairn treats autonomy as something you **measure and earn**, not switch on. Install the plugins in Claude Code, Codex, Cursor, GitHub Copilot, Kiro, or any other client that supports [Agent Plugins](https://agent-plugins.org/) or [Agent Skills](https://agentskills.io/), run a skill, and get back concrete, committable reports.

## What you get

- 📊 **AI readiness score & autonomy maturity map** — where your codebase sits on a 0–5 autonomy scale, a category breakdown, and the blockers holding you at your current level.
- 🗺️ **Prioritized improvement roadmap** — specific, effort-ranked actions to reach the next level.
- 🔬 **Verification strategy** — per-component oracles, missing tests, and what to verify to unlock safe autonomous iteration.
- 🚦 **AI-smell detection gates** — whether your CI catches the failure patterns AI-generated code tends to introduce.
- 🔗 **Requirement traceability** — proof that every change traces back to an intent, so agents don't silently drift from what was asked.

**Who it's for:** engineering teams adopting AI coding agents who want a measurable, incremental path to autonomy — not a leap of faith.

## Getting started

### Installation

Install **both plugins** in your agent; expand yours below. Claude Code, Codex and Cursor have native manifests, and each plugin also ships a vendor-neutral [Agent Plugins](https://agent-plugins.org/) `plugin.json`, so other clients load it unchanged. Agents that only support [Agent Skills](https://agentskills.io/) get the five skills through a skills installer.

The report-validation hooks are written for and tested in Claude Code only. In other clients the skills and references work the same, but don't count on automatic report checks.

<details>
<summary><strong>Claude Code</strong> (recommended: includes the report-validation hooks)</summary>

In a Claude Code session, run these one at a time. Each `/plugin install` opens the plugin's details, where you choose a scope to finish:

```text
/plugin marketplace add krokoko/cairn
/plugin install codebase-ai-readiness@cairn
/plugin install software-verification@cairn
```

Or from a shell:

```bash
claude plugin marketplace add krokoko/cairn
claude plugin install codebase-ai-readiness@cairn
claude plugin install software-verification@cairn
```

Run `/reload-plugins` in an open session. Skills are namespaced by plugin, for example `/codebase-ai-readiness:assess-readiness`. Update with `claude plugin update codebase-ai-readiness@cairn`.

<details>
<summary>Share with your team</summary>

Commit this to the repository's `.claude/settings.json`. When teammates trust the folder, Claude Code registers the marketplace and turns both plugins on:

```json
{
  "extraKnownMarketplaces": {
    "cairn": { "source": { "source": "github", "repo": "krokoko/cairn" } }
  },
  "enabledPlugins": {
    "codebase-ai-readiness@cairn": true,
    "software-verification@cairn": true
  }
}
```

Each teammate then installs them once per clone:

```bash
claude plugin install codebase-ai-readiness@cairn --scope project
claude plugin install software-verification@cairn --scope project
```

</details>

<details>
<summary>VS Code extension, desktop app and claude.ai</summary>

- **VS Code extension:** type `/plugins`, add `krokoko/cairn` on the **Marketplaces** tab, then install both plugins from the **Plugins** tab.
- **Desktop app:** with the Claude Code CLI installed, add the marketplace from a shell as above, then click **+** next to the prompt box and choose **Add plugins**. Without the CLI, use **Customize > Plugins** as in the next bullet.
- **Cloud sessions and claude.ai:** open [claude.ai/customize/plugins](https://claude.ai/customize/plugins), choose **Add > Add marketplace**, enter `krokoko/cairn` and add both plugins.

</details>

</details>

<details>
<summary><strong>OpenAI Codex</strong> (CLI and ChatGPT desktop app)</summary>

```bash
codex plugin marketplace add krokoko/cairn
codex plugin add codebase-ai-readiness@cairn
codex plugin add software-verification@cairn
```

Or, inside Codex, run `/plugins`, add `krokoko/cairn` on the **Add Marketplace** tab, then open the **Cairn** tab and install both plugins. Start a new session. Refresh later with `codex plugin marketplace upgrade cairn`.

Run a skill by asking in natural language, for example "Assess the AI readiness of this repository". Codex loads only the first 8,000 bytes of a plugin skill you pick with `$`, and Cairn's skills are longer.

**ChatGPT desktop app:** add the marketplace from a terminal as above (or open a clone of this repository as your project), restart the app, open **Plugins**, choose **Cairn** and install both plugins.

**Codex IDE extension:** it doesn't support plugins; install the skills instead with `npx skills add krokoko/cairn --skill '*' -a codex`.

</details>

<details>
<summary><strong>Cursor</strong></summary>

1. Open **Customize** in the Cursor sidebar.
2. Add a plugin source with **From GitHub Repository** and enter `https://github.com/krokoko/cairn`.
3. Install `codebase-ai-readiness` and `software-verification`, at project or user scope.
4. In Agent chat, type `/` and pick a skill such as `assess-readiness`.

**Teams and Enterprise:** an admin opens **Dashboard > Plugins & MCPs > Team Marketplaces > Add Marketplace**, chooses **Import from Repo** with the same URL, and sets each plugin to Default Off, Default On or Required.

**Offline:** copy `plugins/codebase-ai-readiness` and `plugins/software-verification` from a clone into `~/.cursor/plugins/local/`, then run **Developer: Reload Window**. On Enterprise plans an admin must first enable **Allow Local Plugin Imports**.

</details>

<details>
<summary><strong>GitHub Copilot</strong> (CLI, VS Code, cloud agent)</summary>

**Copilot CLI:**

```bash
copilot plugin marketplace add krokoko/cairn
copilot plugin install codebase-ai-readiness@cairn
copilot plugin install software-verification@cairn
```

**VS Code:** run **Chat: Manage Plugin Marketplaces** from the Command Palette, choose **Add Marketplace...** and enter `krokoko/cairn`. Then run **Chat: Open Customizations**, open **Browse** (or **Plugins > Browse Marketplace**), pick the Cairn marketplace in the source menu and install both plugins. Plugins installed with Copilot CLI are picked up automatically.

**Copilot cloud agent (and repository defaults for the CLI and VS Code):** commit `.github/copilot/settings.json`:

```json
{
  "extraKnownMarketplaces": {
    "cairn": { "source": { "source": "github", "repo": "krokoko/cairn" } }
  },
  "enabledPlugins": {
    "codebase-ai-readiness@cairn": true,
    "software-verification@cairn": true
  }
}
```

</details>

<details>
<summary><strong>Kiro</strong> (IDE and CLI)</summary>

Kiro installs each plugin as a [power](https://kiro.dev/docs/powers/installation/) (Kiro IDE 1.0.288 or later).

**Kiro IDE:** open **Powers** (under **Kiro Settings** since Kiro IDE 1.5), choose **Add Custom Power > Import power from a repository URL**, and enter each plugin's URL:

```text
https://github.com/krokoko/cairn/tree/main/plugins/codebase-ai-readiness
https://github.com/krokoko/cairn/tree/main/plugins/software-verification
```

From a clone, use **Import power from a folder** and select the same two folders instead.

**Kiro CLI:** the CLI installs from a local path, so clone first, then start a new chat session to load the powers:

```bash
git clone https://github.com/krokoko/cairn.git
kiro-cli powers install ./cairn/plugins/codebase-ai-readiness
kiro-cli powers install ./cairn/plugins/software-verification
```

Powers activate from keywords in your prompt, or type `/` and pick a skill such as `/assess-readiness`.

<details>
<summary>Troubleshooting</summary>

- **The agent can't find a skill's `references/` files:** Kiro loads power skills without their folder ([kirodotdev/Kiro#12536](https://github.com/kirodotdev/Kiro/issues/12536)). Tell the agent they are under `~/.kiro/powers/installed/<plugin>/skills/<skill>/`.
- **Skills missing from a Kiro CLI chat:** add the installed powers to a custom agent. Save this as `~/.kiro/agents/cairn.json` and run `kiro-cli chat --agent cairn`:

  ```json
  {
    "name": "cairn",
    "tools": ["*"],
    "resources": ["skill://~/.kiro/powers/installed/*/skills/*/SKILL.md"]
  }
  ```

- **`Invalid installed.json schema` in the IDE after a CLI install:** older IDE versions and the CLI write `~/.kiro/powers/installed.json` in different formats (Kiro IDE 1.4.26 and later list CLI-installed powers). Update the IDE, or add `"version": "1.0.0"` at the top level of that file and `"registryId": "user-added"` to each entry.

</details>

</details>

<details>
<summary><strong>Devin</strong> (Devin CLI and Devin Desktop, formerly Windsurf)</summary>

With the Devin CLI signed in (`devin auth login`):

```bash
devin plugins install krokoko/cairn#plugins/codebase-ai-readiness
devin plugins install krokoko/cairn#plugins/software-verification
```

Without the CLI, add each plugin at [app.devin.ai](https://app.devin.ai) under **Customize > Plugins > Add plugin > From repository**: repository `krokoko/cairn`, subdirectory `plugins/codebase-ai-readiness`, then `plugins/software-verification`.

Skills appear as `/codebase-ai-readiness:assess-readiness` and so on, in Devin CLI, Devin Desktop and Devin cloud sessions. Update with `devin plugins update`.

</details>

<details>
<summary><strong>Factory Droid</strong></summary>

```bash
droid plugin marketplace add krokoko/cairn
droid plugin install codebase-ai-readiness@cairn --scope user
droid plugin install software-verification@cairn --scope user
```

Use `--scope project` instead to record both plugins in the repository's `.factory/settings.json`; each teammate still adds the marketplace once with `droid plugin marketplace add krokoko/cairn`. Run a skill with `/assess-readiness`.

</details>

<details>
<summary><strong>JetBrains Junie</strong></summary>

In Junie CLI:

```text
/extensions marketplace add krokoko/cairn
/extensions install codebase-ai-readiness
/extensions install software-verification
```

Choose project scope to record the install in `.junie/extensions.json`, which you can commit. For Junie inside a JetBrains IDE, install the skills: `npx skills add krokoko/cairn --skill '*' -a junie`.

</details>

<details>
<summary><strong>Gemini CLI</strong></summary>

Gemini CLI extensions need their own manifest, so install the skills into your project:

```bash
gemini skills install https://github.com/krokoko/cairn.git --path plugins/codebase-ai-readiness/skills --scope workspace
gemini skills install https://github.com/krokoko/cairn.git --path plugins/software-verification/skills --scope workspace
```

Workspace scope matters: each skill reads references from its sibling skills, and Gemini CLI blocks reads outside the workspace. Gemini CLI activates a skill when your request matches it. Individual Google accounts moved to Antigravity CLI in June 2026; see **Google Antigravity**.

</details>

<details>
<summary><strong>Google Antigravity</strong></summary>

Install each plugin from a clone:

```bash
git clone https://github.com/krokoko/cairn.git
agy plugin install ./cairn/plugins/codebase-ai-readiness
agy plugin install ./cairn/plugins/software-verification
```

Or install the skills only: `npx skills add krokoko/cairn --skill '*' -a antigravity-cli`.

</details>

<details>
<summary><strong>Any other agent</strong> (OpenCode, Amp, Cline, Goose, Zed and other Agent Skills clients)</summary>

Install all five skills with one of these installers. With the [skills CLI](https://github.com/vercel-labs/skills) (needs Node.js 22.20 or later and git), set `-a` to your agent, for example `opencode`, `amp`, `cline`, `goose` or `zed`:

```bash
npx skills add krokoko/cairn --skill '*' -a opencode
```

Or with GitHub CLI 2.94.0 or later (`gh skill install --help` lists the agent names):

```bash
gh skill install krokoko/cairn --all --agent opencode
```

Add `-g` (skills CLI) or `--scope user` (GitHub CLI) to install for your user instead of the current project. Install every skill of a plugin together, because skills read references from their sibling skills.

Other [Agent Plugins clients](https://agent-plugins.org/compatible-clients) can load `plugins/codebase-ai-readiness` and `plugins/software-verification` as they are; follow the client's setup instructions.

</details>

### Usage

Run a skill from your agent, or just ask in natural language:

```text
/assess-readiness              # Assess codebase AI readiness
/generate-roadmap              # Generate improvement roadmap
/assess-verification           # Assess verification maturity
/design-strategy               # Design verification strategy
/detect-ai-smells              # Assess AI smell detection gates
```

Invocation varies by client: Claude Code and Devin namespace plugin skills (`/codebase-ai-readiness:assess-readiness`), and in Codex you ask in natural language (see the Codex notes above).

### Recommended workflow

For a full autonomy readiness pass on a codebase:

1. `/assess-readiness` → `readiness-report.md`
2. `/generate-roadmap` → `readiness-roadmap.md`
3. `/assess-verification` → `verification-report.md`
4. `/design-strategy` → `verification-strategy.md`
5. `/detect-ai-smells` → `ai-smells-gates-report.md`

Run `/assess-readiness` and then `/generate-roadmap` again after `/assess-verification` when the autonomy level should reflect oracle findings and qualification gaps: the readiness report then cites verification debt IDs (`VD-n`) in its blockers, and the roadmap in the actions that close them.

Or use natural language triggers:

- "How AI-friendly is this codebase?"
- "What should I improve for AI readiness?"
- "What verification do I need?"
- "Design a verification strategy for this module"
- "Do my gates catch AI slop?"

## Levels of autonomy

We consider the following levels of autonomy:

| Level | Meaning |
| ----- | ------- |
| L0 | **Human only.** AI can explain code but should not modify it. |
| L1 | **Assisted.** Humans own design and implementation; AI suggests or drafts fragments. Changes are verified mainly by the author; little machine-readable intent or agent-safe structure. |
| L2 | **Reviewed.** Agents may touch the codebase in limited ways, but meaningful changes expect explicit human review before merge. CI exists but may be flaky or incomplete relative to risk. |
| L3 | **Bounded iteration.** Agents can iterate inside clear guardrails (e.g. scoped tasks, green tests, typed boundaries) with selective human review on higher-risk surfaces. Verification is stronger but not exhaustive. |
| L4 | **Verified autonomy.** Automated checks (tests, types, lint, policy, environments) are the primary gate; humans focus on intent, architecture, and exceptions. Most routine changes can ship when the verification stack passes. |
| L5 | **End-to-end autonomous.** Machine-readable requirements and strong oracles cover the system so agents can plan, implement, and validate work across the stack with confidence comparable to a mature human team on routine evolution—humans set goals and govern edge cases. |

## Available plugins

| Plugin | Skill | Question it answers | Output |
| ------ | ----- | ------------------- | ------ |
| [codebase-ai-readiness](./plugins/codebase-ai-readiness/) | `assess-readiness` | How AI-friendly is this codebase, and which autonomy level does it support? | `readiness-report.md` |
| | `generate-roadmap` | What do I change to reach the next level? | `readiness-roadmap.md` |
| [software-verification](./plugins/software-verification/) | `assess-verification` | Which verification exists, is it live, is there evidence that it works, and where are the oracles missing? | `verification-report.md` |
| | `design-strategy` | Which verification strategy unlocks more autonomy for these components? | `verification-strategy.md` |
| | `detect-ai-smells` | Do my gates catch AI slop? | `ai-smells-gates-report.md` |

### Layer 1: diagnose

These plugins assess current readiness and provide recommendations to move to the next level of autonomy

#### Codebase AI readiness plugin

This plugin helps to answer the following question: "how AI friendly is my codebase, and what can I do to unlock more autonomy ?"

Most companies are not ready for autonomous coding. Their codebases often lack clear structure, consistent docs, testable boundaries, reliable CI, strong typing, deterministic environments and deployment, and explicit architecture decisions.

This plugin reviews an existing codebase and produces an autonomy maturity map.

The output includes a numeric score, a category breakdown of the findings, a recommended autonomy level, and the list of blockers for moving towards the next level of autonomy along with a roadmap of recommended actions.

#### Software verification plugin

This plugin helps to answer the following question: "given this codebase, these components, and these risks, what is the verification strategy that would unlock more autonomy ?".

The output is a maturity of the current verification strategy, breakdown of components in the codebase with a recommended verification path for each one of them, missing oracles, insights on where exact correctness is possible, where only statistical/empirical validation is realistic, recommendations on which components require human review, which parts are candidate for autonomous agent iteration, and for each critical check whether retained evidence shows that it works.

## Additional resources

Cairn assesses and recommends; these projects map the field or implement complementary ideas in concrete form.

- **[The Software Verification Landscape](https://krokoko.github.io/verification-landscape/)** — companion map of verification and validation across the SDLC: 35 layers in five groups, eight SDLC stages, hundreds of tools with dated maturity ratings, a [testing-types table](https://krokoko.github.io/verification-landscape/#taxonomy) and the [evidence formats](https://krokoko.github.io/verification-landscape/#formats) that travel between gates. Cairn names one or two canonical tools per method; use the landscape for the full, dated list and to check a tool's current status before adopting it ([source](https://github.com/krokoko/verification-landscape)).
- **[deterministic-harness](https://github.com/spugachev/deterministic-harness) (`dhx`)** — Rust scaffolder and CLI for harness-first verification: bug-surface routing, tiered gates (check / verify-quick / verify-full), meta-gates (presence ⇒ mandatory, anti-vacuity), and spec-first artifacts. Informed concepts in the [software-verification](./plugins/software-verification/) plugin; use it as a reference stack for Rust services, not as a Cairn dependency.

## Contributing

Big shout out to our awesome contributors! Thank you for making this project better!

Contributions of all kinds are welcome! See [CONTRIBUTING.md](./CONTRIBUTING.md).

## Developer guide

If you want to add a new plugin to the library, check out our [design guidelines](./docs/DESIGN_GUIDELINES.md) and [development guide](./docs/DEVELOPMENT_GUIDE.md).

## License

This project is licensed under the [Apache-2.0 License](./LICENSE).
