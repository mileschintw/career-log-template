---
title:
type: work | internship | project | research | course | leadership | award | other
period: YYYY-MM – YYYY-MM   # or "YYYY-MM – ongoing"; a day may follow the month
org:                        # company, school, lab, or "personal"
my_role:                    # title, plus the role actually played
collaborators:              # name — what they owned
tags: []                    # technologies and competencies
visibility: GAP             # public | private | nda
links: []                   # repo roots and main sites only; a PR, issue or commit is cited in the body
series:                     # a part of a split experience only: the earliest part's slug
last_updated: YYYY-MM-DD
status: stub                # stub | imported | consolidated; a short note in parentheses may follow
---

# <title>
<!-- What goes in: what a resume line, an interview answer or the first follow-up on either uses; anything else is a link to where it lives (skills/career-log/modes/consolidate.md). The user's words are paraphrased in the record language and cite their excerpt in sources/ (skills/career-log/excerpts.md). -->

## One line
<!-- If you could say one sentence about this, what would it be? -->

## Context
<!-- Why did this exist? The situation, constraints, stakeholders, stakes. -->

## My contribution
<!-- Attribution. Fill all three, writing "none" where it applies. -->
- **I did:**
- **I led, with help from:**
- **Others did; I can explain it:**

## How it works
<!-- The current architecture, key design, tools, and why: the material for a technical deep dive. How it got here goes in Decisions, not here. -->

## Decisions and trade-offs
| Decision | Options | Chosen | Why | In hindsight |
|---|---|---|---|---|

## Dead ends and mistakes
<!-- Wrong assumptions, how they were discovered, what changed because of it. -->

## Results and evidence
| Metric | Value | How measured | Caveat | Source |
|---|---|---|---|---|
<!-- Non-numeric results too: adoption, praise, what it unblocked. -->

## People
<!-- Feedback received, disagreements, persuading or being persuaded, who you helped. -->

## Lessons
<!-- What you learned; what you would do differently. -->

## Likely questions
<!-- What an interviewer is most likely to ask: the question, a one-sentence answer and the section that holds the facts, as in `- *Why a fixed TTL?* No rate-change event existed (Decisions and trade-offs).` -->

## Past phrasings
<!-- Reusable wordings, verbatim, at most two per claim per angle. A claim is one accomplishment or result; a wording that states two counts toward each. The angle is the resume target a wording suits: a target name from outputs/resumes/, or for a posting, the target closest to its role, or `general` for a wording that suits no single target (a neutral version, or an imported bullet that fits no target). One wording per line: the angle as a `**<angle>:**` label, the wording verbatim in straight double quotes, then where it appeared, cited once, as in `- **backend:** "Cut quote API p95 latency from 820 ms to 210 ms with a Redis rate cache" (outputs/resumes/backend.tex, 2026-03-02)`. The angle is the `**<angle>:**` label right after `- `; bold inside the quotes belongs to the wording, as in `- **general:** "**Distributed Transactions:** Built two-phase commit over strict two-phase locking" (sources/resumes/2024-draft.tex)`. A wording stays verbatim once written. Lines are removed only by write step 10, write › Save levels › To Archived (skills/career-log/modes/write.md) and consolidate steps 2 and 4 (skills/career-log/modes/consolidate.md). No record of where each was used. -->

## Conflicts
<!-- Open: a line starting `Open:`, each side quoted with its source. Settled: one line, with the right value also written in its section:
`Settled: use "<right>", not "<wrong>"[ or "<wrong2>"] (<why>). (<source>)`
`Settled: both "<A>" and "<B>" are right (<why>). (<source>)`
`Settled: use "<A>" for <context>, "<B>" for <context> (<why>). (<source>)`
`Settled: do not use "<claim>" (<why it is unsupported>). (<source>)`: "<claim>" is the false claim ("X beat Y"), not a topic ([writing.md › Principles](../skills/career-log/writing.md) 3).
An older conflict line without either marker gets one at the next consolidate. -->

## Pending
<!-- Facts not yet placed in the sections above, deleted once placed. One line per milestone, at most two sentences plus links. entries.py pending-add writes each line's date, the day recorded (an event date goes inside "what"): - YYYY-MM-DD: what. links -->
