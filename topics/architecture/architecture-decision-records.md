---
title: Architecture decision records and what belongs in one
area: architecture
created: 2026-12-04
updated: 2026-12-04
prerequisites: []
related: [architecture/quality-goals]
projects: []
tags: [adr, arc42, documentation, decisions]
---

# Architecture decision records and what belongs in one

## TL;DR

- An **architecture decision record** (ADR) is a short document that records one architecturally significant decision: its context, the decision itself, its status and its consequences.

- A decision is **architecturally significant** when it affects the structure, the quality characteristics, the dependencies, the interfaces or the construction techniques of a system.

- That definition is also the test for what goes into an ADR. A point that changes none of these things is behaviour or implementation detail. It belongs in a concept document, a work item or the code, not in the record.

- A point that is out of scope is left out entirely. A sentence saying what the decision does *not* cover decides nothing and makes the record longer.

- Once accepted, an ADR is not rewritten when the decision changes. A new ADR supersedes it, and the old one is marked as superseded.

## Key claims

- <a id="c1"></a>**C1.** An ADR records a single architecturally significant decision. Nygard defines those as decisions that affect structure, non-functional characteristics, dependencies, interfaces or construction techniques.

- <a id="c2"></a>**C2.** Nygard's format has five parts: Title, Context, Decision, Status and Consequences. The whole record is meant to be one or two pages long.

- <a id="c3"></a>**C3.** The Context section describes the forces at play (technical, political, social, project-specific) in value-neutral language. The Decision section states the response in the active voice: "We will …".

- <a id="c4"></a>**C4.** arc42 section 9 asks for the important, expensive, large-scale or risky decisions with their rationale. One of its tips: document only architecturally relevant decisions.

- <a id="c5"></a>**C5.** In arc42, a decision means choosing one of several alternatives against given criteria. So an ADR names the alternatives that were considered, and why the chosen one won.

- <a id="c6"></a>**C6.** An ADR's status is proposed (not yet agreed) or accepted. Later it may become deprecated, or superseded by a newer ADR that it then references. An accepted ADR is not edited to reflect a new decision. The old record is kept and marked.

- <a id="c7"></a>**C7.** A point belongs in an ADR only if it is part of the decision, a force behind it or a consequence of it, as C1 defines significance. A point that could change without touching structure, quality characteristics, dependencies, interfaces or construction techniques is behaviour or implementation detail. It is recorded elsewhere.

## Explanation

### Why record decisions at all

A codebase shows *what* was built. It rarely shows *why*, or which alternatives were rejected. Someone who meets an odd design years later can't tell whether it was deliberate. So they either follow it blindly or change it blindly. An ADR keeps the reason next to the code, in the repository, like a commit message for a design decision ([C1](#c1)).

The decision log of a project is the sequence of its ADRs, numbered and never renumbered. When a decision changes, a new record supersedes the old one, which stays readable ([C6](#c6)). The log then shows how the architecture got to where it is, not just where it is now. This is the same reason a .NET team keeps `[Obsolete]` on an old API instead of deleting it at once: readers of old code still need to know what it meant.

### The parts of the record

The five parts each have one job ([C2](#c2)):

| Part | Its job |
|---|---|
| Title | A short noun phrase naming the decision |
| Context | The forces that make a decision necessary, stated as facts ([C3](#c3)) |
| Decision | What we will do, in the active voice |
| Status | Proposed, accepted, deprecated or superseded ([C6](#c6)) |
| Consequences | What becomes easier and harder because of the decision, good and bad alike |

Many teams add a list of the options considered, often inside the Context section. arc42 treats a decision as a choice among alternatives ([C5](#c5)). A record that names only the winner hides the trade that was made.

A proposed ADR often also carries a list of open points: questions the authors could not settle alone. Review settles them before the record is accepted.

### The test for what belongs

The definition of significance in [C1](#c1) is more than a gate for writing an ADR at all. It is also the test for each sentence inside one ([C7](#c7)). Ask of each point: does it change the structure, a quality characteristic, a dependency, an interface or a construction technique?

```mermaid
flowchart TD
    P[A point raised for the ADR] --> S{Is it in the scope of this decision?}
    S -- no --> D[Leave it out entirely]
    S -- yes --> A{Does it affect structure, quality, dependencies, interfaces or construction techniques?}
    A -- yes --> K[Keep it: Context, Decision or Consequences]
    A -- no --> E[Behaviour or implementation detail: concept document, work item or code]
```

Two kinds of point fail the test, for different reasons:

- **Behaviour and implementation detail.** "Which folder is searched first for default files" or "how many times a save is retried" can change in a later release without anyone revisiting the architecture. Writing it into the ADR freezes it in a record that is not supposed to be edited ([C6](#c6)). It also buries the decision under detail, against the one-or-two-page budget ([C2](#c2)).

- **Points outside the decision.** If a reviewer answers an open point with "that is not how it works, there is no connection between these two things", the point simply goes away. Turning it into a statement ("the X is not connected to the Y") records a non-decision. Every such sentence makes the reader wonder why it is there.

The test does not mean such points are unimportant. It means they have a better home: a concept document for behaviour, a work item for "don't forget this later", the code and its tests for the details.

## Examples

A team proposes an ADR: "User preferences are stored as one versioned JSON file per user". Its open points, and where review sends them:

| Open point | Verdict | Why |
|---|---|---|
| Is a file with an unknown newer version deleted or kept? | Decide in the ADR | It affects compatibility between releases, a quality characteristic |
| Do exported reports carry a copy of the preferences? | Drop it | Reviewer: reports never reference preferences. The question doesn't arise |
| Are shipped defaults looked up in the user folder before the install folder? | Move to the work item for defaults | Lookup order is behaviour. It can change without touching the structure |

After review, the "open points" section is empty and can be removed. The record is shorter than before, and every sentence left in it is part of the decision.

## Pitfalls

- **Answering an open point by adding a sentence.** When a question turns out not to arise, delete the question. A sentence stating the obvious ("A does not reference B") adds text without deciding anything ([C7](#c7)).

- **Writing behaviour into the record.** Lookup orders, retry counts, file names of temporary files and test lists change over time. An ADR that contains them is either edited against [C6](#c6) or goes stale.

- **Editing an accepted ADR when the decision changes.** The history is lost. Write a new ADR that supersedes it ([C6](#c6)). Editing a *proposed* ADR during review is normal.

- **Recording only the winner.** Without the alternatives and the criteria, a later reader can't tell whether the trade still holds ([C5](#c5)).

## Exercises

1. **Classify.** A proposed ADR on choosing a message queue lists the open point "Should failed messages be retried three or five times?". Keep, move or drop?

   <details><summary>Solution</summary>

   Move it. The retry count is behaviour: it can change without touching the structure, the dependencies or the interfaces ([C7](#c7)). It belongs in the configuration or a work item. If the question were "do we retry at all, or route failures to a dead-letter queue?", that would affect the structure and would belong in the ADR.

   </details>

2. **Explain.** A decision recorded in an accepted ADR two years ago turns out to be wrong. What do you do with the record, and why?

   <details><summary>Solution</summary>

   Write a new ADR with the new decision, which references the old one. Mark the old one as superseded ([C6](#c6)). The old record stays, so the log still shows why the system once looked different.

   </details>

## Sources

- Michael Nygard, [Documenting Architecture Decisions](https://www.cognitect.com/blog/2011/11/15/documenting-architecture-decisions), 15 November 2011: the original ADR format, the definition of architecturally significant, and superseding instead of editing.
- arc42, [Section 9: Architecture Decisions](https://docs.arc42.org/section-9/): which decisions to record, and tip 9-1 on documenting only architecturally relevant ones.
- [adr.github.io](https://adr.github.io/): definitions of architectural decision, architecturally significant requirement and decision log.
- Claude session at work, 2026-12-04: answering review comments on a proposed ADR.
