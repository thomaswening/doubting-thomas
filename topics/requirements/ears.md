---
title: EARS, the Easy Approach to Requirements Syntax
area: requirements
created: 2026-12-20
updated: 2026-12-20
prerequisites: []
related: [requirements/rfc-2119-keywords]
projects: [skip-the-fluff]
tags: [requirements, ears, requirements-syntax, when, if-then, while, where]
---

# EARS, the Easy Approach to Requirements Syntax

## TL;DR

- **EARS** is a small set of sentence patterns for writing requirements in plain English. Alistair Mavin and colleagues developed it at Rolls-Royce and published it in 2009.

- Every requirement has the same skeleton: *While* a precondition holds, *when* a trigger occurs, *the system shall* respond. The clauses always come in this order.

- Five basic patterns differ by their keyword: **ubiquitous** (no keyword), **state-driven** (WHILE), **event-driven** (WHEN), **optional feature** (WHERE) and **unwanted behaviour** (IF … THEN). **Complex** requirements combine them.

- **WHEN is for everything the product is meant to handle. IF is reserved for undesired situations**, such as a fault the product must survive. So a reader who scans the IF sentences finds the error handling.

- Only the IF pattern has THEN. Thomas's requirements write WHEN … THEN. They also add BEFORE and AFTER. Neither is EARS: both are his own conventions.

## Key claims

- <a id="c1"></a>**C1.** EARS (Easy Approach to Requirements Syntax) was published by Mavin, Wilkinson, Harwood and Novak at the 17th IEEE International Requirements Engineering Conference (RE'09) in 2009. It was developed at Rolls-Royce. It constrains natural-language requirements to a small number of patterns, each marked by a keyword.

- <a id="c2"></a>**C2.** The generic EARS syntax is "While ⟨optional precondition⟩, when ⟨optional trigger⟩, the ⟨system name⟩ shall ⟨system response⟩". The clauses always appear in this order. A requirement has zero or more preconditions, zero or one trigger, exactly one system name and one or more system responses.

- <a id="c3"></a>**C3.** A **ubiquitous** requirement has no keyword and is always active: "The ⟨system name⟩ shall ⟨system response⟩".

- <a id="c4"></a>**C4.** A **state-driven** requirement starts with WHILE and is active for as long as the named state holds: "While ⟨precondition⟩, the ⟨system name⟩ shall ⟨system response⟩".

- <a id="c5"></a>**C5.** An **event-driven** requirement starts with WHEN and says how the system responds to a trigger: "When ⟨trigger⟩, the ⟨system name⟩ shall ⟨system response⟩". The EARS template has no THEN.

- <a id="c6"></a>**C6.** An **unwanted-behaviour** requirement starts with IF and says how the system responds to an undesired situation: "If ⟨trigger⟩, then the ⟨system name⟩ shall ⟨system response⟩". It is the only EARS pattern that uses THEN.

- <a id="c7"></a>**C7.** An **optional-feature** requirement starts with WHERE and applies only to products that include the named feature: "Where ⟨feature is included⟩, the ⟨system name⟩ shall ⟨system response⟩".

- <a id="c8"></a>**C8.** A **complex** requirement combines keywords, such as "While ⟨precondition⟩, when ⟨trigger⟩, the ⟨system name⟩ shall ⟨system response⟩". A complex requirement for unwanted behaviour keeps IF … THEN.

- <a id="c9"></a>**C9.** WHEN introduces every trigger the product is meant to handle, including one that only sometimes occurs. IF introduces only an undesired situation, such as a fault the product must survive. "**When** hiding the screen would lose the reward, …" is right, because the reward screen is a normal case. "**If** the network is lost during a lesson, then the app shall show its offline screen" is right, because a lost network is a fault. "**If** hiding the screen would lose the reward, then …" is wrong.

- <a id="c10"></a>**C10.** BEFORE and AFTER are not EARS keywords, and neither is THEN after WHEN. Thomas's requirements use all three as conventions of his own, on top of EARS.

## Explanation

### Why constrain English at all

Requirements are usually written in free English. Free English is imprecise. One author writes "the system should possibly warn", another "warnings are shown where appropriate". A reader can't tell when the warning appears or whether it is required. Mistakes like these reach the design and the tests below them, where they are expensive to fix.

EARS answers this with a small grammar ([C1](#c1)). Mavin and his colleagues at Rolls-Royce built it while analysing airworthiness regulations for a jet engine's control system. It is not a formal language. A requirement in EARS is still a readable English sentence. It just has a fixed skeleton ([C2](#c2)):

```text
While <precondition>, when <trigger>, the <system name> shall <system response>
```

Each part answers one question. *While*: in which state does this apply? *When*: what sets it off? *The system name*: who is responsible? *Shall*: what must happen? A clause that doesn't apply is left out. The order never changes, so a reader always finds the state first and the response last. A .NET comparison: the skeleton is like a method signature. You may leave out optional parameters, but you can't reorder them.

### The five patterns

Each pattern is the skeleton with some clauses left out and one keyword in front. The examples are for a made-up backup tool.

| Pattern | Keyword | Example |
|---|---|---|
| Ubiquitous ([C3](#c3)) | none | The backup tool shall encrypt every file before upload. |
| State-driven ([C4](#c4)) | WHILE | While a backup is running, the backup tool shall show its progress. |
| Event-driven ([C5](#c5)) | WHEN | When the user presses Start, the backup tool shall begin a backup. |
| Unwanted behaviour ([C6](#c6)) | IF … THEN | If the network is lost during an upload, then the backup tool shall retry the upload. |
| Optional feature ([C7](#c7)) | WHERE | Where the device has a fingerprint sensor, the backup tool shall offer fingerprint unlock. |

Reading it:

- **WHILE versus WHEN.** A state lasts; an event happens at one moment. "While a backup is running" holds for minutes. "When the user presses Start" happens once.
- **WHERE** is about the product, not the moment. It applies to the editions or devices that have the feature, and to none of the others.
- **Ubiquitous** means always. There is no trigger and no state, so the requirement holds at every moment.

A **complex** requirement uses several keywords at once ([C8](#c8)): "While a backup is running, when the user presses Cancel, the backup tool shall stop after the current file." The state comes first, then the trigger, as in the skeleton. If the trigger is unwanted, the requirement keeps IF … THEN: "While a backup is running, if the disk becomes full, then the backup tool shall pause the backup."

### Choosing the keyword

The flowchart asks the questions in the order of the skeleton. Each "yes" adds a clause.

```mermaid
flowchart TD
    A{"Does it apply only to products<br/>with an optional feature?"} -->|yes| W["Add: Where ⟨feature is included⟩"]
    A -->|no| B
    W --> B{"Does it apply only<br/>while a state holds?"}
    B -->|yes| S["Add: While ⟨state⟩"]
    B -->|no| C
    S --> C{"Is it set off by a trigger?"}
    C -->|no| U["The ⟨system⟩ shall ⟨response⟩<br/>(ubiquitous, or state-driven with While)"]
    C -->|yes| D{"Is the trigger an undesired situation,<br/>such as a fault the system must survive?"}
    D -->|yes| I["If ⟨trigger⟩, then the ⟨system⟩ shall ⟨response⟩"]
    D -->|no| E["When ⟨trigger⟩, the ⟨system⟩ shall ⟨response⟩"]
```

### WHEN for what is meant to happen, IF for what isn't

The last question in the flowchart is where most mistakes happen. In everyday English, "when" and "if" are almost interchangeable. In EARS they are not ([C9](#c9)):

- **WHEN** introduces a trigger the product is meant to handle. It doesn't have to happen every time. A trigger that only occurs on some lessons is still a WHEN, as long as it is part of normal use.
- **IF … THEN** introduces an **undesired situation** ([C6](#c6)): something nobody wants to happen, but the product must still respond to. Examples are a failure, a disturbance, or a user doing something unexpected.

A useful test is to ask: would the product's designers prefer that this never happened? If yes, it is IF. If it is simply one of the cases the product handles, it is WHEN.

Two of Thomas's requirements for [Skip the Fluff](https://github.com/thomaswening/skip-the-fluff) show the difference:

- "**When** hiding the screen would lose the reward, the fix shall leave the screen visible." The reward screen is a normal screen. It only appears sometimes, but nothing has gone wrong. So it is WHEN.
- "**If** the network is lost during a lesson, then the app shall show its offline screen." A lost network is a fault. So it is IF.
- Wrong: "**If** hiding the screen would lose the reward, then …". This makes the reward screen look like an error. It also hides a normal case among the fault handling.

Why does it matter? Because the keywords carry meaning only if each has one use. With IF kept for undesired situations, a reviewer can list every IF sentence and ask of each: is there a test for this fault? A WHEN that should have been an IF hides a fault among the normal cases. An IF that should have been a WHEN makes the fault list longer than it is.

### What EARS does not have

EARS has exactly the keywords above ([C10](#c10)). Thomas's requirements, written with his `project-inception` conventions, add three things:

- **THEN after WHEN**: "WHEN the user saves the form, THEN …". EARS writes "When the user saves the form, the editor shall …" with no THEN ([C5](#c5)). The extra THEN does no harm, but it is not EARS.
- **BEFORE** ⟨step⟩: a requirement that must hold before a step starts, such as "BEFORE the first upload, the tool shall ask for the target folder."
- **AFTER** ⟨event⟩: a requirement that holds once an event has happened.

In strict EARS, the last two would be rewritten as a WHEN with a suitable trigger ("When the user starts the first upload, …") or as a WHILE with a state. Thomas keeps them because they read more naturally for steps in a sequence.

## Pitfalls

- **IF for a normal case.** "If the user presses Cancel, then …" is wrong. Pressing Cancel is something the product is built for, so it is WHEN ([C9](#c9)).

- **THEN after WHEN, claimed as EARS.** Only the IF pattern has THEN ([C5](#c5), [C6](#c6)). Writing WHEN … THEN is a local convention, not EARS ([C10](#c10)).

- **Two triggers in one requirement.** "When the user presses Start or the timer fires, …" has two triggers. EARS allows at most one ([C2](#c2)): write two requirements.

- **WHILE for an event.** "While the user presses Start" turns a moment into a state. Use WHEN for something that happens once ([C4](#c4), [C5](#c5)).

- **Clauses out of order.** "The tool shall pause when the disk is full while a backup runs" buries the state and the trigger after the response. EARS puts them first, state before trigger ([C2](#c2)).

## Exercises

1. **Classify.** Name the EARS pattern of each requirement, and fix the one that uses the wrong keyword.
   1. "The app shall store no passwords."
   2. "While the device is offline, the app shall queue new notes."
   3. "If the user opens a note, then the app shall show its last edit date."
   4. "If the stored note file is corrupt, then the app shall restore the last backup."

   <details><summary>Solution</summary>

   1. Ubiquitous: no keyword, always active ([C3](#c3)).
   2. State-driven: being offline lasts ([C4](#c4)).
   3. Wrong keyword. Opening a note is normal use, so it is event-driven: "When the user opens a note, the app shall show its last edit date" ([C5](#c5), [C9](#c9)).
   4. Unwanted behaviour: a corrupt file is a fault the app must survive ([C6](#c6)).

   </details>

2. **Rewrite.** Put this sentence into EARS form: "The tool shall stop after the current file when the user presses Cancel during a running backup."

   <details><summary>Solution</summary>

   "While a backup is running, when the user presses Cancel, the tool shall stop after the current file." It is a complex requirement: the state comes first, then the trigger, then the response ([C2](#c2), [C8](#c8)).

   </details>

3. **Explain.** Why does EARS keep a separate keyword for unwanted behaviour, instead of writing every trigger with WHEN?

   <details><summary>Solution</summary>

   So that the undesired situations stand out. A reviewer can list every IF sentence and check that each fault has a response and a test. If faults were written with WHEN, they would hide among the normal cases ([C6](#c6), [C9](#c9)).

   </details>

## Sources

- Alistair Mavin, Philip Wilkinson, Adrian Harwood and Mark Novak, "Easy Approach to Requirements Syntax (EARS)", *2009 17th IEEE International Requirements Engineering Conference*, pp. 317–322, [doi:10.1109/RE.2009.9](https://doi.org/10.1109/RE.2009.9).
- Alistair Mavin and Philip Wilkinson, "Big Ears (The Return of 'Easy Approach to Requirements Engineering')", *2010 18th IEEE International Requirements Engineering Conference*, pp. 277–282, [doi:10.1109/RE.2010.39](https://doi.org/10.1109/RE.2010.39): experience with EARS after the first paper.
- Alistair Mavin, [EARS](https://alistairmavin.com/ears/): the patterns, the generic syntax and the ruleset, as the author presents them now.
- Where Thomas met it: the review of [Skip the Fluff PR 40](https://github.com/thomaswening/skip-the-fluff/pull/40), 19 and 20 December 2026, where IF was corrected to WHEN. The rule was then written into his `project-inception` skill in [claude-config PR 32](https://github.com/thomaswening-workbench/claude-config/pull/32).
