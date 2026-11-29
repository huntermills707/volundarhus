+++
author = 'Hunter Mills'
categories = ['Software Engineering']
date = '2026-11-28'
description = 'How I use specs, coding agents, independent review, and CI without turning every change into a manual diff-reading exercise.'
draft = false
tags = ['agentic-ai', 'software-engineering', 'code-review', 'openspec']
title = 'My Solo Agentic Stack: Spend Your Attention on Judgment, Not Diffs'
+++

## The bottleneck moved to me

Coding agents made implementation fast; they didn't make review fast. On my solo projects, the slow part is deciding what should be built and finding what every confident agent missed. At my professional job, PRs are also larger and arrive faster. A team can share review, but it also has more code in flight and more coordination around every merge.

That matches the broader data. Addy Osmani's read of 2026 is roughly four times the code for a tenth more delivered value, with review eating the gap. In GitLab's 2026 survey, 85% of respondents said the bottleneck had shifted from writing code to reviewing it.

I don't need more code. I need to avoid two jobs:

- **Message bus.** Copying output between models, re-explaining context, and relaying arguments. This is often referred as being the meat proxy.
- **Diff reader.** Reading 1,000 lines to approve a change whose intent was never written down.

My setup has a simple division of labor: I review intent before code exists, machines review code afterward, and tests settle disagreements. Code generation is only one part of that system.

## What I'm using

The model names will age; the division of labor is the useful part. I avoid letting a model review its own work or a same-lab model's work.

| Role | Tool | What it does for me | Cost |
| --- | --- | --- | --- |
| Source of truth | [OpenSpec](https://github.com/Fission-AI/OpenSpec) | Persistent behavior spec; one proposal folder per change | Free, open source |
| Designer | Claude in Claude Code | Proposals, designs, and task lists; later checks code against the spec | Existing Claude plan |
| Coder | Kimi K2.8 via Kimi Code | Implements tasks.md, runs tests, and fixes findings | Kimi Allegretto / Pro, $39/mo |
| Design challenger | Kimi K3.1 Pro | Argues against risky proposals and breaks design ties | Same Kimi plan; heavy on quota |
| Second coder and consult | GLM Coding Plan Lite | Well-scoped implementations and an independent third opinion | Existing Lite plan; worth keeping |
| Neutral bug pass | [CodeRabbit CLI](https://docs.coderabbit.ai/cli) | Pre-commit and PR reviews without spec or chat history | My paid subscription; free CLI tier available |
| Hard gates | CI: types, lint, tests, and mutation tests | Checks that don't care how persuasive an agent sounds | Free / existing CI |
| Backlog | BACKLOG.md, GitHub Issues, or beads | What's next and why, readable by agents | Free; Linear optional |
| Parallelism | Claude Code `--worktree`; Orca or Agent Orchestrator | Isolated branches per agent | Free; capped at 2–3 agents |

## How a change moves through it

I touch each change twice: approving the proposal and merging on evidence. Every handoff is a file in the repo.

{{< mermaid >}}
%%{init: {
  "theme": "base",
  "htmlLabels": true,
  "themeVariables": {
    "fontFamily": "-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif",
    "fontSize": "16px",
    "primaryColor": "#182840",
    "primaryTextColor": "#e6edf3",
    "primaryBorderColor": "#8bb8e8",
    "lineColor": "#8bb8e8",
    "edgeLabelBackground": "#1e2d47"
  },
  "flowchart": {
    "curve": "linear",
    "htmlLabels": true,
    "nodeSpacing": 45,
    "rankSpacing": 50,
    "wrappingWidth": 340
  }
}}%%
flowchart TD
    A("<b>1. Pick an item</b><br/>BACKLOG.md, GitHub Issues, or beads")
    subgraph proposalRow[" "]
        direction LR
        B("<b>2. Claude proposes (OpenSpec)</b><br/>proposal.md, delta spec, design.md, tasks.md")
        K("<b>K3.1 Pro argues against it</b><br/>High-risk proposals only")
    end
    C("<b>3. You approve the proposal</b><br/>One page: should this exist? Is the shape right?")
    D("<b>4. Kimi K2.8 applies</b><br/>Implements tasks.md in a worktree; runs tests<br/>GLM optional for well-scoped tasks")
    E("<b>Claude conformance</b><br/>Fresh session: spec + diff only<br/>Check behavior against scenarios")
    F("<b>CodeRabbit CLI</b><br/>No spec or chat history<br/>Races, security, and logic bugs")
    G("<b>CI gates</b><br/>Types, lint, tests, mutation<br/>Trip on skipped or deleted tests")
    H("<b>5. You merge on the evidence packet</b><br/>Purpose, test output, decision log; test diff first")
    I("<b>6. Archive</b><br/>Merge the delta into specs/ to keep it current")

    A --> B
    B -->|"high-risk"| K
    B --> C
    K -->|"objections fold in"| C
    C -->|"approved"| D
    D --> E
    D --> F
    D --> G
    E --> H
    F --> H
    G --> H
    G -->|"findings: fix and re-run"| D
    H --> I

    classDef human fill:#234d75,stroke:#79c0ff,stroke-width:3px,color:#f0f6fc;
    classDef review fill:#142237,stroke:#4b6785,stroke-width:1.5px,color:#e6edf3;
    class C,H human;
    class E,F,G review;
    style proposalRow fill:transparent,stroke:transparent
{{< /mermaid >}}

K3.1 Pro's objections go back into the proposal before I read it. Review findings go back to Kimi until Claude, CodeRabbit, and CI are clean.

GLM started as a spare consult and has earned a larger role. It can take a well-scoped task from the same spec as Kimi, with Claude and CodeRabbit reviewing the result. I also ask for its opinion when Claude and Kimi agree for reasons that don't hold up.

## Who checks whom

No single pass is enough. One study comparing four AI review tools found they rarely flagged the same lines, so I want different blind spots rather than more approvals.

| Checker | Independent of | What it catches | Blind spot | Covered by |
| --- | --- | --- | --- | --- |
| Me, approving the proposal | Every model | The wrong thing; missing requirements | Implementation bugs | Everything downstream |
| K3.1 Pro, challenging the design | Claude | Design flaws Claude anchored on | Same lab as the main coder | Tests and CodeRabbit |
| Claude, checking conformance | The coder | Spec drift, scope creep, uncovered behavior | Flaws in its own spec | Me and K3.1 Pro |
| GLM, consulting or implementing | Claude and Kimi | Missed alternatives and suspicious consensus | Needs a clear spec; not deterministic | Me, tests, and CodeRabbit |
| CodeRabbit | The spec and conversations | Races, security holes, logic bugs | Doesn't know intent; can be noisy | Claude's conformance check |
| CI gates | The agents' explanations | Regressions, type errors, broken contracts | Only as good as the tests | Test-diff review; red-flag checks |

Two rules matter:

- **A fresh session is not a different model.** It reduces conversational anchoring, not the model's habits or a lab's shared blind spots.
- **When agents disagree about code, write a test.** The suspicious side demonstrates the problem. A failure gets fixed; a pass ends the concern. This beats watching models argue.

## How much I actually read

I base scrutiny on the cost of getting it wrong, not the model or diff size.

| Risk tier | Examples | What I do | What the machines do |
| --- | --- | --- | --- |
| Low | Config, copy, styling, dependency bumps | Nothing per change; weekly spot-checks | Green CI + clean CodeRabbit |
| Medium | Features off the critical path | Approve the proposal; read the decision log and test diff | Conformance + CodeRabbit + CI |
| High | Auth, payments, migrations, deletes, user data | Review after K3.1 Pro's challenge; read the risky files | Everything above + mutation tests |

At merge, the evidence packet contains:

1. Purpose and satisfied spec scenarios
2. Test output proving the tests ran
3. A short decision log
4. The test diff, read first in case assertions were rewritten to fit broken behavior
5. Review findings and fixes

For a medium-risk change, that's a page or two before I open the implementation where it matters. No packet means no review.

## What changes on a team

At work, a large PR interrupts several people. Reviewers reconstruct intent, check interactions with other teams' code, and decide how much generated implementation they can verify. Meanwhile, the next PR is already being generated, adding conflicting work and painful merges. More reviewers don't fix that; more coding agents often worsen it.

I wouldn't copy my exact stack into a professional repository, but four parts carry over:

- **Write intent first.** A ticket, design note, or spec should define the goal and scope.
- **Put evidence in the PR.** Include test results, design decisions, and known limitations.
- **Limit PR size and work in flight.** Agents make giant changes easy to generate, not easy to review.
- **Keep human ownership.** Someone must understand the change well enough to answer for it after merge.

Otherwise, agents just move effort into review, coordination, and incident response.

## Ways I can still make this go wrong

- **Pasting between models.** Handoffs belong in files, not my clipboard.
- **Running too many agents.** Each one adds review work; 2–3 is my cap.
- **Letting specs sprawl.** Keep proposals short and archive merged changes.
- **Writing criteria that can't fail.** "Handles errors gracefully" is not a testable outcome.
- **Using a same-lab tiebreaker.** That often repeats the same judgment.
- **Putting subscription keys in headless CI.** GLM restricts plans to supported tools; Alibaba bans non-interactive scripts. Unattended jobs need per-token API access.
- **Copying specs into tickets.** Linear should point to OpenSpec, not become a second source of truth.

## Where I'd start

I wouldn't install everything on day one. Start with four pieces; free tiers are enough to try them.

1. **OpenSpec.** Claude proposes, Kimi applies, and I archive.
2. **CI tripwires.** Fail on deleted or skipped tests, disabled lint, or lower coverage.
3. **CodeRabbit CLI.** Run before commits; my subscription adds PR review.
4. **An evidence-packet rule.** Put it in AGENTS.md or CLAUDE.md.

Add the rest when it solves a real problem:

- **K3.1 Pro** for high-risk design challenges
- **GLM** for well-scoped tasks or an independent opinion
- **Mutation testing** where a wrong line costs money or data
- **Worktrees** for 2–3 agents once routine merges are reliable
- **beads** when tasks.md can't hold cross-session dependencies
- **Linear** when ideas or repos get hard to track

I'll revisit the tools as models improve, as Thoughtworks recommends for spec tooling. The durable part is simpler: write down what I meant, make the result prove itself, and save my attention for expensive mistakes.

## Sources

- Addy Osmani, [Agentic Code Review](https://addyosmani.com/blog/agentic-code-review/) (June 2026): review tiers, heterogeneous reviewers, and evidence before review
- The New Stack, [85% say code review is the new bottleneck](https://thenewstack.io/?p=22829738) (July 2026): GitLab survey figure
- Thoughtworks Technology Radar, [OpenSpec](https://www.thoughtworks.com/radar/tools/openspec) (Trial, November 2026)
- [OpenSpec on GitHub](https://github.com/Fission-AI/OpenSpec) and its [workflow docs](https://openspec.dev/docs/the-workflow)
- [CodeRabbit CLI docs](https://docs.coderabbit.ai/cli) and [plans](https://docs.coderabbit.ai/management/plans)
- [Kimi Code models and tiers](https://kimi.com/code/docs/en/)
- Z.ai, [GLM Coding Plan FAQ](https://docs.z.ai/devpack/faq): supported-tools restriction
- Alibaba Cloud, [Coding Plan overview](https://help.aliyun.com/en/model-studio/coding-plan): ban on non-interactive use
