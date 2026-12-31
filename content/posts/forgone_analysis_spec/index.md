+++
author = 'Hunter Mills'
categories = ['Data Science', 'Software Engineering']
date = '2026-12-31'
description = 'Taking spec-driven design from coding agents into statistical analysis, where validation means judging model assumptions as well as checking that the code works.'
draft = false
tags = ['agentic-ai', 'statistics', 'spec-driven-design', 'claude-code', 'openspec']
title = 'Forgone Conclusions: Spec-Driven Design for Statistical Analysis'
+++

I have been using [OpenSpec](https://github.com/Fission-AI/OpenSpec) in my software projects, including the setup in [My Solo Agentic Stack]({{< relref "solo_agentic_stack" >}}), and liking it. Agreeing on a spec before writing code gives the agent a clear target and gives me something useful to review.

I could see an analog in statistical analysis: the analysis plan is the spec, the model's assumptions are its acceptance criteria, and validation judges whether the fitted model satisfies them. That looked like a niche of its own for an agentic skill.

So I built [**forgone**](https://github.com/huntermills707/forgone), whose `analysis-spec` skill gives an agent a workflow for planning, executing, validating, and reporting an analysis. The name is the joke and the warning. A **forgone conclusion** is what you get when the answer drives the analysis instead of the other way around.

## Retooling the software workflow

For statistical analysis, the unit of design extends beyond the code. A software spec describes intended behavior; an analysis plan also has to pin down the question, estimand, study design, adjustment variables, exclusions, model, assumptions, and fallbacks. Amendments feed back into that plan whenever execution or validation reveals a problem.

The plan is therefore the spec. `analysis-spec` asks for it to be reviewed, approved, and committed before the outcome is related to any predictor. The implementation still gets ordinary software checks, including running it on fake data with a known effect. Those checks catch flipped event coding, bad joins, wrong scales, and forgotten offsets. They cannot establish that the model answers the scientific question.

The OpenSpec connection is concrete. The skill works with a standalone `plan.md`; in a repository that already uses OpenSpec, its optional schema represents each amendment as a change with its own tasks. That gives model changes the same change-control trail as software changes, while `validation.md` and the diagnostic figures supply the statistical evidence.

The skill leaves a small trail of files: `plan.md`, analysis code, `results.csv`, diagnostic figures, `validation.md`, and the report. Its references cover 19 model classes and 20 diagnostic plots, loaded as needed rather than stuffed into every prompt.

It is packaged as a Claude skill, and other agents and harnesses can follow the same instructions and artifacts. The workflow is also language-agnostic by design: R, Stata, SAS, Python, Julia, or another language can implement the plan, with the agent consulting current documentation for the installed tools. Most testing thus far has been in Python; the statistical ideas and validation rules are the portable part.

## The analysis loop

{{< mermaid >}}
flowchart LR
    idea([Idea]) --> plan[Plan]
    plan --> execute[Execute]
    execute --> validate{Validate}
    validate -->|holds| report([Report])
    validate -->|fails| amend[Amend]
    amend --> plan
{{< /mermaid >}}

The idea phase turns a vague question into something testable and asks whether the data can answer it. Planning defines each model assumption as a check with a plot, numerical summaries, a `Fails if` threshold, and a planned response. Execution implements exactly that plan and records every fit, including unplanned ones.

Validation produces a verdict for every check. A serious failure triggers the planned fallback or an amendment; the revised model then goes through execution and validation again. Reporting comes last, with estimates and intervals first, followed by the evidence that the models deserve belief.

## Validation is a different problem

Software validation and statistical validation overlap, but they answer different questions:

| | Software engineering | Statistical analysis |
|---|---|---|
| Main question | Does the implementation behave as specified? | Can this model support the claimed answer? |
| Typical evidence | Unit and integration tests, types, lint, review | Design arguments, simulations, diagnostic plots, numerical checks |
| A failure means | A bug, regression, or broken contract | A wrong implementation, failed assumption, unexpected data, or unanswerable question |
| A pass means | The specified cases behave correctly | The checks found no disqualifying problem; design assumptions still need judgment |

The statistical workflow has four validation layers:

1. **Attack the plan before running it.** Check timing, selection, rival explanations, circularity, precision, and whether the reported number answers the question. No residual plot can detect unmeasured confounding.
2. **Verify the implementation.** Prepare data in code, count rows through joins and exclusions, test on fake data with known effects, and use simulation when small samples or complex intervals warrant it.
3. **Read each diagnostic plot, then its numbers.** The plot shows the kind and location of a problem; the numbers show whether the departure exceeds noise and whether its size matters. A test's p-value alone cannot make that judgment.
4. **Record and act on a verdict.** Each assumption is marked `holds`, `mild`, `serious`, or `can't tell` in `validation.md`. Serious failures invoke the fallback chosen in advance or amend the plan. Every replacement model is validated too.

The ordering matters. A repair is chosen from the diagnostics before seeing what it does to the effect. Otherwise, model checking can quietly become a search for a preferred estimate.

## Amendments need a memory

Changing a statistical plan after seeing results creates a problem that a normal software change log does not fully capture. Flexibility is sometimes necessary, but it can also manufacture a conclusion.

Each amendment therefore records what changed, what prompted it, **what had already been seen**, the numerical reason, and whether the result remains as planned or is repaired, corrected, or exploratory. The amendment is committed before refitting. Results belong to a particular plan, dataset, and code commit; dependent results become stale when one of those changes.

I tested the skill on four simulated datasets with a hidden flaw, using three Claude models across 48 total runs. With the skill, agents found and addressed the flaw in 21 of 24 runs, compared with 8 of 24 without it. The skill used substantially more tokens, while interval coverage was about the same. The gain was in model checking and reporting, not magically more accurate estimates. The [evaluation](https://github.com/huntermills707/forgone/tree/main/evaluation) includes the protocol and limitations.

The current scope is inference: estimating effects and testing hypotheses. The durable idea is the same one I wanted for software, with a stronger meaning of validation. The agent can write the analysis quickly; the plan, diagnostics, and amendment history are what make its answer worth reading.
