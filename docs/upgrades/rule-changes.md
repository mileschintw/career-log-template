# Rule changes by release

What each release changed in how the agent writes entries and outputs, and in what it does on its own. The upgrade mode's `plan` prints the lines of every release after the Log's own as `rule:` lines, and the agent compares them with the user's own rules ([upgrade.md](../../skills/career-log/modes/upgrade.md), step 4). The list starts at 0.4.2.

One section per release, newest first; one line of the file per change: what it covers, in bold, then what the Engine does from that release on, and what it did before.

## 0.4.2

- **Small pull requests in an entry:** a pull request, release or phase that brought no decision, number or story keeps one item in a `Small merges:` line, and no other detail. Before, it could have its own line with its details.
- **Logging a small merge:** it gets no line of its own; each log on a project lists what the user merged there since the last one, puts the small ones in one line, and offers to log an older one that is not small. Before, each logged milestone got a line, and no log looked for others.
- **Likely questions in an entry:** each holds the question, a one-sentence answer and the name of the section with the facts, which move there when only the answer had them. Before, it held a draft answer.
- **Statements that time changes in an entry** ("not started", "still open", a growing count): consolidate looks each one up again and writes what is true now. Before, it rewrote one only when a new fact showed the change.
- **Deleting a detail as held elsewhere:** consolidate opens the source in the same run and shows a few words copied from it; a detail no durable source holds stays, and is listed. Before, it left the source's link without having to open it.
- **A planned test in an entry** with no result found becomes a `GAP:`. Before, it could stay as a plan.
- **The template's comments in an entry:** a filled section loses them at consolidate. Before, they stayed.
- **Starter code on a resume:** a gain over a course's starter code or a naive version stays off the page and is kept for interviews; the technique itself stays. Before, only a gain over the author's own earlier version did.
- **Bullets per feature on a resume:** one feature takes one or two, however much its entry holds. Before, a feature had no limit of its own.
- **Status on a resume:** a linked pull request is not called merged, and is called open while it is. Before, no rule said so.
- **Public profiles** (LinkedIn, a portfolio page): shorter than the resume, with one lead topic and one line per other project. Before, they had no rule of their own.
- **Updating a saved resume:** each entry that changed since the last save is used, or named as left out, with why. Before, the draft did not account for them.
- **A corrected fact:** the agent looks for the old value in saved resumes and reports and lists the files that still print it; it changes them only when asked. Before, it did not look in every mode.
- **A resume behind its entries:** the reminder comes back once a week. Before, it came once.
- **A rule of yours for every run:** the agent writes it to `direction.md › Rules for the agent`, even when its own memory keeps it. Before, it had no place in the Log.
- **Audit:** it offers to clean up entries that hold more than outputs use. Before, it did not.
