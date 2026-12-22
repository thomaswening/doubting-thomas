---
title: RFC 2119 requirement keywords, and why MAY is untestable
area: requirements
created: 2026-12-20
updated: 2026-12-20
prerequisites: []
related: [requirements/ears]
projects: [skip-the-fluff]
tags: [requirements, rfc-2119, rfc-8174, shall, should, may, moscow, testability]
---

# RFC 2119 requirement keywords, and why MAY is untestable

## TL;DR

- **RFC 2119** (1997) defines the words specifications use for obligations: **MUST** or **SHALL** (absolute requirement), **MUST NOT** or **SHALL NOT** (absolute prohibition), **SHOULD** (recommended, with exceptions allowed for good reason) and **MAY** (truly optional).

- **RFC 8174** (2017) adds one rule: the words carry this meaning only in CAPITALS. In lower case they mean what they mean in ordinary English.

- In a protocol, MAY makes sense: whichever way one side chooses, the other side must cope. In a product's requirements there is no other side. **A MAY sentence is true whether or not the product does the thing, so no test can fail it.**

- MAY also says nothing about the cases where the thing must not happen. That is where the risk is. **The fix is a SHALL with a WHEN condition, plus a SHALL NOT for every other case.**

- **COULD** comes from MoSCoW prioritisation, not from RFC 2119. Thomas uses it to mark a whole capability as optional or future work: a planning decision, not a permission inside the product's behaviour.

## Key claims

- <a id="c1"></a>**C1.** RFC 2119 (Scott Bradner, March 1997, part of BCP 14) defines the key words MUST, MUST NOT, REQUIRED, SHALL, SHALL NOT, SHOULD, SHOULD NOT, RECOMMENDED, MAY and OPTIONAL for use in specifications.

- <a id="c2"></a>**C2.** In RFC 2119, MUST, REQUIRED and SHALL are synonyms that mark an absolute requirement. MUST NOT and SHALL NOT are synonyms that mark an absolute prohibition.

- <a id="c3"></a>**C3.** SHOULD (or RECOMMENDED) means that valid reasons may exist in particular circumstances to ignore the item, but the full implications must be understood and weighed before choosing a different course. SHOULD NOT (or NOT RECOMMENDED) is the same for a behaviour that is discouraged.

- <a id="c4"></a>**C4.** MAY (or OPTIONAL) means that an item is truly optional. In a protocol, an implementation without the option must still interoperate with one that has it, and the other way round. The testable obligation lands on the other party, not on the one that uses the MAY.

- <a id="c5"></a>**C5.** RFC 8174 (Barry Leiba, May 2017) updates RFC 2119: the key words have their defined meaning only when written in all capitals. In lower case they have their ordinary English meaning.

- <a id="c6"></a>**C6.** RFC 2119 asks for its imperatives to be used with care and sparingly: only where they are needed for interoperation or to limit behaviour that could cause harm, and not to impose a particular method on implementers.

- <a id="c7"></a>**C7.** In a product's requirements, a sentence "the product MAY do X" is satisfied whether the product does X or not. So no test can fail it. It is not a verifiable requirement.

- <a id="c8"></a>**C8.** A MAY sentence also leaves open every case outside its permission: it doesn't say when the product must not do X.

- <a id="c9"></a>**C9.** A permission is written verifiably as a SHALL with a WHEN condition, plus a SHALL NOT for every other case: "WHEN hiding would leave the lesson stuck, THEN it SHALL press the screen's own continue control. It SHALL NOT press a control in any other case." Each sentence can then fail a test.

- <a id="c10"></a>**C10.** COULD is not an RFC 2119 key word. It comes from MoSCoW prioritisation (Must have, Should have, Could have, Won't have this time), which Dai Clegg developed in 1994. A COULD requirement is desirable but not necessary, and is built if time and resources permit.

## Explanation

### Where the words come from

Internet protocols are written by one group and implemented by many. An email server written in Finland has to talk to one written in Brazil. Both teams read the same document. So the documents must say clearly what every implementation has to do. RFC 2119 fixed a small vocabulary for this ([C1](#c1)). Many later RFCs start with a sentence pointing to it.

| Word | Synonyms | Meaning |
|---|---|---|
| MUST | SHALL, REQUIRED | absolute requirement ([C2](#c2)) |
| MUST NOT | SHALL NOT | absolute prohibition ([C2](#c2)) |
| SHOULD | RECOMMENDED | do it, unless a good reason in a particular case outweighs it ([C3](#c3)) |
| SHOULD NOT | NOT RECOMMENDED | don't, unless a good reason in a particular case outweighs it ([C3](#c3)) |
| MAY | OPTIONAL | truly optional ([C4](#c4)) |

MUST and SHALL mean the same thing. Requirements documents often use SHALL. Protocol RFCs mostly use MUST.

Twenty years later, RFC 8174 settled a question RFC 2119 had left open: does "must" in lower case count? It doesn't ([C5](#c5)). Only the capitals carry the defined meaning. A .NET comparison: the capitalised word is like a keyword such as `readonly`, which the compiler enforces, while the lower-case word is like the same word in a comment, which nobody enforces. That is why Thomas's requirements write the key words in capitals.

RFC 2119 also warns against its own words ([C6](#c6)): use them only where an implementation really must behave a certain way, for instance to interoperate or to avoid harm. A specification full of MUSTs about how to build something, rather than what it must do, constrains implementers for nothing.

### What MAY means in a protocol

In a protocol, MAY is not empty. Suppose a protocol says: "A server MAY compress its responses." Then:

- One server compresses, another doesn't. Both are correct.
- **Every client must handle both**: compressed and uncompressed responses. RFC 2119 says so explicitly ([C4](#c4)): implementations with and without an option must interoperate.

So the MAY is a promise to the *other* party: "you can't rely on this either way." That promise can be tested. You test the client against a server that compresses and against one that doesn't.

### Why MAY is untestable in a product's requirements

A product's requirements document has no other party. It describes one product. The tests check that one product. Take the sentence:

> The app MAY press the screen's own continue control.

Write a test for it. The app presses the control: the requirement holds. The app doesn't press it: the requirement still holds ([C7](#c7)). There is no outcome that fails the test, so the sentence specifies nothing. It reads like a requirement and gets a REQ number, but it constrains nothing.

Worse, it is silent about the cases that matter ([C8](#c8)). Pressing a button inside someone else's page is risky. The interesting question is when the app must *not* press it: on a purchase screen, on a dialog that asks for confirmation. A MAY sentence doesn't answer that, so neither the developer nor the tests ever have to.

### The fix: SHALL with WHEN, plus SHALL NOT

A permission becomes verifiable when it is split into two sentences ([C9](#c9)):

> **WHEN** hiding would leave the lesson stuck, **THEN** it **SHALL** press the screen's own continue control.
> It **SHALL NOT** press a control in any other case.

Now there are two tests. Each of them can fail:

1. Put the app on a screen where hiding would leave the lesson stuck. Check that it presses the continue control. If it doesn't, the first sentence fails.
2. Put the app on any other screen. Check that it presses nothing. If it presses something, the second sentence fails.

The WHEN condition names exactly when the behaviour is required. The SHALL NOT closes off everything else. Together they cover every case, so a reader knows what the product does everywhere. WHEN is the event-driven keyword of [EARS](ears.md).

The flowchart shows which level a statement gets in Thomas's requirements.

```mermaid
flowchart TD
    A{"Is the capability part of<br/>the stated release?"} -->|no, excluded| O["OUT OF SCOPE"]
    A -->|"only if time allows,<br/>or later"| C["COULD"]
    A -->|yes| B{"Must it always hold,<br/>without exception?"}
    B -->|yes| S["SHALL / SHALL NOT"]
    B -->|"preferred, but a documented<br/>exception is acceptable"| H["SHOULD / SHOULD NOT"]
    B -->|"allowed only in<br/>some cases"| P["SHALL with WHEN,<br/>plus SHALL NOT for every other case"]
```

### COULD is a priority, not a permission

Thomas's requirements use the levels SHALL, SHALL NOT, SHOULD, COULD and OUT OF SCOPE. COULD is the odd one out: it is not in RFC 2119 at all ([C10](#c10)). It comes from **MoSCoW**, a way of ranking requirements developed by Dai Clegg in 1994 and later made part of the DSDM agile framework. The letters stand for Must have, Should have, Could have and Won't have (this time). A Could have is desirable but not necessary, and is included if time and resources permit.

COULD and MAY look alike, but they answer different questions:

- **MAY** speaks about the product's behaviour at run time: "the app is allowed to do X." That is what can't be tested.
- **COULD** speaks about the plan: "this capability is optional for the release, or future work." It decides whether a capability is built, not what the product does once it is built. A test isn't expected to check a COULD until it is planned. Its behaviour is then stated with SHALL and SHALL NOT like any other.

OUT OF SCOPE plays the part of MoSCoW's Won't have: a capability that is explicitly not required for the first release.

## Pitfalls

- **"MAY is just a softer SHOULD."** It isn't. SHOULD is an obligation with room for justified exceptions ([C3](#c3)). MAY puts no obligation on the product at all ([C4](#c4), [C7](#c7)).

- **A SHALL with WHEN and no SHALL NOT.** "WHEN hiding would leave the lesson stuck, THEN it SHALL press continue" says what must happen in one case. It still doesn't forbid pressing continue anywhere else. The SHALL NOT is what closes the other cases ([C8](#c8), [C9](#c9)).

- **Lower-case "must" read as a key word.** Under RFC 8174, "must" in lower case is ordinary English ([C5](#c5)). A requirement that means it writes SHALL or MUST in capitals.

- **COULD credited to RFC 2119.** RFC 2119 has no COULD. It comes from MoSCoW ([C10](#c10)).

- **MUST and SHALL treated as different strengths.** In RFC 2119 they are synonyms ([C2](#c2)). A document should still pick one and use it throughout.

## Exercises

1. **Spot it.** Which of these sentences can fail a test? Rewrite the one that can't.
   1. "The app SHALL NOT store passwords."
   2. "The app MAY cache pages for offline reading."
   3. "The app SHOULD load the start page within two seconds."

   <details><summary>Solution</summary>

   1. Can fail: a test that finds a stored password fails it ([C2](#c2)).
   2. Can't fail: caching and not caching both satisfy it ([C7](#c7)). Rewrite: "WHEN the user marks a page for offline reading, THEN the app SHALL cache it. It SHALL NOT cache any other page." ([C9](#c9))
   3. Can fail: a slow load fails it, unless a documented exception covers the case ([C3](#c3)).

   </details>

2. **Explain.** Why does MAY work in a protocol RFC but not in a product's requirements?

   <details><summary>Solution</summary>

   In a protocol, MAY obliges the other party: implementations with and without the option must interoperate. That can be tested ([C4](#c4)). A product's requirements describe one product with no other party, so the MAY obliges nobody. The sentence is true either way. No test can fail it ([C7](#c7)).

   </details>

## Sources

- S. Bradner, [RFC 2119: Key words for use in RFCs to Indicate Requirement Levels](https://www.rfc-editor.org/rfc/rfc2119), BCP 14, March 1997. Sections 1 to 5 define the words; section 6 asks for them to be used sparingly.
- B. Leiba, [RFC 8174: Ambiguity of Uppercase vs Lowercase in RFC 2119 Key Words](https://www.rfc-editor.org/rfc/rfc8174), BCP 14, May 2017.
- [MoSCoW method](https://en.wikipedia.org/wiki/MoSCoW_method), Wikipedia: the four categories, the origin with Dai Clegg in 1994 and the use in DSDM. It cites Dai Clegg and Richard Barker, *Case Method Fast-Track: A RAD Approach*, Addison-Wesley, 1994.
- Where Thomas met it: the review of [Skip the Fluff PR 40](https://github.com/thomaswening/skip-the-fluff/pull/40), 19 and 20 December 2026, where MAY was corrected to SHALL. The rule was then written into his `project-inception` skill in [claude-config PR 32](https://github.com/thomaswening-workbench/claude-config/pull/32).
