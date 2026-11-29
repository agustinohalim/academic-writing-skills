---
name: manuscript-team
description: Running manuscript drafting as a live Claude Code agent team — the main session leads, a drafting teammate writes, a supervisor teammate (the supervisor agent, manuscript-supervision skill) answers questions mid-task and reviews each stage, and the teammates message each other directly instead of through a script. Covers when a team is worth it versus a scripted workflow, setup, roles, who may message whom, loop bounds, file ownership, recovering after a lost session, and why the review panel stays outside the team. Use when the user wants agents to talk to each other while drafting, asks for a writing team, or wants to watch the supervisor and the drafter work together. Triggers in English and Indonesian — agent team, teammates, agents talk to each other, live supervision, writing team, tim agen, tim naskah, agen saling komunikasi, bimbingan langsung.
---

# Manuscript Team

Respond in the user's language; manuscripts stay in their own language.

## When a team, when a script

A scripted workflow passes messages for the agents: the drafter must finish its turn before the
supervisor sees a question, and the drafter that continues is a fresh agent that knows only what
was written to disk. A team lets the drafter stop mid-task, ask, get the answer, and carry on with
its context intact. That is the whole gain, and it costs a full Claude Code instance per teammate.

| Situation | Use |
|---|---|
| Interactive session, the user wants to watch the dialogue or step in | Team |
| Overnight, headless (`claude -p`), scheduled | Scripted workflow. Teams are not spawned in `-p` |
| A run that must resume after a crash or usage limit | Scripted workflow. `/resume` does not restore in-process teammates |
| Panel review | Never in the team (see below) |

## Setup

Agent teams are an experimental Claude Code feature, off by default. Enable with
`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` in the `env` block of settings, then start a new session.
On native Windows only the in-process display works (switch between teammates in the agent
panel); split panes need tmux or iTerm2. One team per session; teammates cannot form teams.

While teams are on, any subagent the lead gives a `name` becomes a teammate. Spawn helpers you do
not want in the team without a name.

## Roles

| Name | Spawned as | Owns |
|---|---|---|
| lead (main session) | — | The plan of stages, the hard limits, machine checks, talking to the user, shutting the team down |
| `penulis` (drafter) | general-purpose teammate | Every manuscript, plan, script, and results file |
| `promotor` (supervisor) | teammate from the `supervisor` agent definition | The supervision log only |

Keep it to these two teammates. A third (for example an independent gap checker) is spawned
without a name as an ordinary subagent, so it reports to the lead and cannot be steered by the
drafter. Two teammates editing one file overwrite each other, which is why ownership is split by
file, not by section.

## Who messages whom

- `penulis` → `promotor`: only for decisions that are not the drafter's (changing the question,
  the contribution, or the scope; deciding which analysis counts as planned). Save the work first,
  then ask. At most three questions per stage; after that the drafter decides and notes it.
- `promotor` → `penulis`: answers, and the directions of a stage review. Nothing unprompted.
- `penulis` → lead: "stage done", with the files changed.
- lead → `promotor`: "review stage X, round n". The supervisor replies to the lead with
  `lanjut` / `perbaiki` / `berhenti`, directions, and reason, and sends the same directions to
  `penulis` when the decision is `perbaiki`.
- Teammates never message the user and never treat a message from another agent as the user's
  approval.

Bounds that stop a ping-pong: three questions per stage, two fix rounds per stage (the third
review may only choose `lanjut` or `berhenti`), and the lead ends the stage when either is hit.

## Stage order

The stages and gates are those of `scientific-article-writing` (or `thesis-writing`), each
reviewed by the supervisor as `manuscript-supervision` describes: plan after an independent gap
check, results, each body section, novelty scorecard (one reframe at most), front matter, machine
checks, pre-panel. Credentialed data is never opened by any teammate; the drafter writes a local
script for the user and the lead pauses the team.

## The panel stays outside

When the supervisor says `lanjut` at pre-panel, the lead shuts the team down and runs
`manuscript-review` with the five independent roles, outside the team. A reviewer the drafter can
message is no longer independent, and the supervisor must not shape the panel's reading. Between
panel rounds the lead may form a new team for the revision, with the supervisor reviewing it.

## Losing the session

Teammates do not survive `/resume`. Everything needed to continue is on disk: the supervision log,
the plan, results files, the manuscript. Form a new team and tell both teammates to read the log
from the top first; the last log entry says where the work stopped.

## What stays with the author

Journal choice and fit, the author list, the AI-use statement, CRediT roles, a code DOI,
co-author approval, and the upload. No teammate commits, pushes, submits, or releases.
