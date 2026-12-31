# Mode: upgrade

Move this Log to a newer Template release: replace the Engine with the release's, run the upgrade guide of each release in between, put back this Log's own Engine edits, and commit on the user's yes. Why it works this way: [ADR 0011](../../../docs/adr/0011-template-versions-and-upgrades.md).

This mode has no *Trigger check*: the check is part of the Engine it replaces, and an old one can stop on what the upgrade fixes. Its step 1 pulls the Log itself.

Placeholders: `<root>` is the Log's root, `<py>` is `python3` (`py -3` on Windows, [SKILL.md › Platforms](../SKILL.md#platforms)), `<url>` is the Template's repo, https://github.com/mileschintw/career-log-template.git, unless the user names another (a fork they made their Log from), `<tool>` is `<root>/.build/upgrade/tools/upgrade.py`, and `<from>`, `<to>` and `<start>` are the values step 2's `plan` prints as `from:`, `to:` and `start:`. Commit with the Log's local git identity (`git -C <root> config --local user.email`; when it is unset, stop and ask the user: the global one may belong to someone else).

## 1. Start, from the target release

1. `git -C <root> status --short` prints nothing. When it lists files, show them to the user and ask: commit them or discard them first. The upgrade starts only from a clean tree, so the commit before it is the whole backup. Then `git -C <root> pull --ff-only`.
2. Fetch the releases and pick the target: the newest, or the version the user named. The first line drops the refs an earlier upgrade left (a Dev build among them would sort as the newest):
   ```
   git -C <root> for-each-ref "--format=delete %(refname)" refs/career-log-upgrade/ | git -C <root> update-ref --stdin
   git -C <root> fetch --no-tags <url> "+refs/tags/v*:refs/career-log-upgrade/v*"
   git -C <root> for-each-ref --sort=-v:refname --count=1 "--format=%(refname)" refs/career-log-upgrade/
   ```
   The last line prints the newest release's ref (`refs/career-log-upgrade/v<version>`); for a version the user named, the ref is `refs/career-log-upgrade/v<that version>`.

   **A Dev build** is a target only when the user names one, by its version (`0.4.1-dev.3`: a build of the Engine repo between releases, on its way to `0.4.1`). The Dev builds' tags are at the Engine repo, not the Template; to list them, or to fetch the named one:
   ```
   git -C <root> ls-remote --tags https://github.com/mileschintw/career-log-engine.git "v*-dev.*"
   git -C <root> fetch --no-tags https://github.com/mileschintw/career-log-engine.git "+refs/tags/v*:refs/career-log-upgrade/engine/v*"
   ```
   The ref is then `refs/career-log-upgrade/engine/v<that version>`. When `<url>` is not the default, it holds every tag: list and fetch from `<url>` instead, and the ref is `refs/career-log-upgrade/v<that version>`. A **local Dev build** (the user names a Dev build and a folder on this machine, a build of a change not yet merged) is such a `<url>`: the folder's path, which holds the release tags too.

   **A Log on a later Dev build:** when the user named no version and the Log's version (the first line of `tools/TEMPLATE_VERSION`) is a Dev build `<x>-dev.<n>` whose `<x>` is after the newest release under `refs/career-log-upgrade/` (a ref with no `-dev.`; `0.4.2-dev.1`, the newest release `0.4.1`), the Log is ahead of every release: the target is the Log's own version and the ref is `HEAD`, so item 3 takes the Log's own tool and this file, and step 2's `plan` answers `OK:`.
3. Take the target's tool and this mode's file as the target has them, into `<root>/.build/upgrade/` (`.gitignore` leaves `.build/` out); this writes those two files there and leaves the Log's index and working tree as they are:
   ```
   mkdir -p <root>/.build/upgrade
   git -C <root> --work-tree=<root>/.build/upgrade restore --source=<ref> --worktree -- tools/upgrade.py skills/career-log/modes/upgrade.md
   ```
   In Windows PowerShell, the first line is `New-Item -ItemType Directory -Force <root>/.build/upgrade | Out-Null`.
4. Read `<root>/.build/upgrade/skills/career-log/modes/upgrade.md`. When its text differs from this file's, it is the target's mode: follow it from its step 2, in place of this file.

Done when `<tool>` exists and you are following the target's text of this mode.

## 2. Plan

With no *Trigger check* here, no `own rule:` line is printed: read `direction.md › Rules for the agent` yourself, when the Log has it, and follow it from here on.

`<py> -I <tool> plan <root>`, with `--to <version>` when the user named one (a Dev build too) and `--url <url>` when `<url>` is not the default. It prints:
- **`OK:`** the Log is at the target already: tell the user, run `<py> -I <tool> clean <root>`, and end the mode. On a Log at a Dev build, the line says the newest release is not after it: tell the user they can name a later Dev build.
- **`stop: the target <x> is older than this Log's version`:** a Dev build before the Log's own. Show the line, and ask for a later version or end the mode with `clean`.
- **`stop: no Dev build v<x>`:** show the user the Dev builds the line lists, and run `plan` again with the one they pick.
- **`stop:` with `before 0.2.0`:** the Log is older than the oldest release this one upgrades from. Tell the user it upgrades in two passes: first to v0.3.2, whose tool and guides still handle such a Log, then to the release they asked for. Run `clean`, then go back to step 1 with `0.3.2` as the version the user named, and follow v0.3.2's text of this mode to its end. v0.3.2's text does not know about the second pass: once its step 5 is done, start this mode again from step 1 with the user's own target.
- **`stop: uncommitted changes`:** settle them as step 1 item 1 does, then run `plan` again.
- **`stop: this Log's version <x> has no release tag` (or `no Dev build tag`), or `stop: … says next`:** the Log's own release is unknown. Show the line to the user and ask which release the Log came from. With an answer, write that version as the first line of `tools/TEMPLATE_VERSION`, commit it as `upgrade: name the Log's Template release`, and run `plan` again; with none, run `clean` and end the mode.
- **`stop: no release v<x> at <url>`:** show the user the releases the line lists, and run `plan` again with `--to` set to the one they pick.
- **`stop: no release tags at <url>`:** `<url>` holds no release: check it with the user, as for a failed fetch below.
- **`error:`** (a git call failed, exit 2): show it to the user. A failed fetch is the network or `<url>`: fix it with them and run `plan` again; for any other, run `clean` and end the mode.
- **The plan:** `from:`, `to:`, `start:`, one `step:` line per release in order, the Engine files this Log changed since `from:`, and a `rule:` line per change to how you write and work. Keep `start:`: it is the commit the upgrade can go back to. When `to:` is not the version of step 1's ref, go back to step 1 with `to:`'s version, so that the tool and this text are that release's.

Tell the user, in one message: the versions from and to, each step, and what happens to the Engine files the Log changed, then ask whether to go on:
- `edited:` files are replaced by the new release's; their version stays in git history, and step 4 offers to merge their edits into the new Engine.
- `added:` files are the Log's own, and stay.
- `overwritten:` files are the Log's own too, at a path a release on the way uses for its own file: the release's replaces it, and the Log's version stays in git history (`git -C <root> show <start>:<path>`); offer to move its content to another path after step 3.
- `removed:` files come back, as the release has them.
- `dropped:` files are Engine files the new release no longer has: a step deletes them (an edited one shows again in step 4).
- The Log's own `.gitignore` lines are put back after each step, with no question.
- `rule:` lines are what these releases change in how entries and outputs are written and in what you do on your own. Say in one or two sentences what they come to, and that step 4 asks the user about each one that differs from a rule of their own.

When `to:` is a Dev build (`<version>-dev.<n>`), the same message also says that no Dev build is promised stable and that the newest release stays the default. The user hears this once in the upgrade: here, or in a message you already sent them in this upgrade (a 0.4.1 Log's own step 1 says it). Every later message, step 5's summary included, covers what the upgrade did and leaves the warning out.

End your turn on the plan's question. The user's request came before the plan, so it is no yes to it, even when it names the target or says they know a Dev build is not promised stable.

Done when the user has replied yes to the plan message, or the mode has ended at `OK:` or a `stop:` the user chose not to settle now.

## 3. One release at a time

For each `step: <version>`, in order:
1. `<py> -I <tool> engine <root> <version>`. Its `done:` lines are what it changed. On `stop: the next step of the plan is <v>`, run `engine` with `<v>`; on `stop: uncommitted changes`, do item 3 for the step before, or, on the first step, settle them as step 1 item 1 does. Its front-page lines:
   - **`done: <page> above …` or `done: <page> after its … section`:** Template text there that the user never changed now reads as the release's. Name each in step 5's summary, so the user knows their front page's wording changed.
   - **`review: <page> after … from <old> to <new>`:** the user changed the sections after their front page's entries section, and this release changes the Template's text there. Show them the release's change (`git -C <root> diff --no-index -- <old> <new>`) beside their own text after that section, and ask: take the release's text, keep theirs, or a mix. Write their choice into `<page>` after its entries section, leaving the entries section as it is, before item 3's commit: the next step's `engine` replaces those two files.
2. **`guide: <file>`:** follow that guide with the user, all of it. It may start another mode, such as setup; that mode runs its *Trigger check*, as every mode does, and takes the key it prints (this mode takes none); it commits as usual, with `--no-push` right after `commit` in each `sync.py commit` and `sync.py settle commit`: every push waits for step 5. **`guide: none`:** the release changed no Log format; go on.
3. Commit everything the step changed:
   ```
   git -C <root> add -A
   git -C <root> commit -m "upgrade: Template <version>" -m "The upgrade to the released Template <version> (the upgrade mode), not an Engine change to review."
   ```
   The body keeps [engine-changes.md › Exceptions](../engine-changes.md#exceptions)' rule for an Engine commit on the default branch from being applied to it later.

Done when `git -C <root> log --oneline <start>..HEAD` lists an `upgrade: Template <version>` commit for every `step:` line, each step's `review:` lines have the user's answer in that step's commit, and `git -C <root> status --short` prints nothing.

## 4. The user's own rules and Engine edits

Only when the plan printed `rule:` or `edited:` lines. The user's rules come first, because an answer about one settles the edit that holds it.

**Compare the rules**, when there are `rule:` lines:
1. List the user's own rules for how entries and outputs are written and how you work in this Log. Read each place they can stand:
   - `direction.md`, whole;
   - what the Log changed in Engine files: each `added:` and `overwritten:` file at `<start>`, and, when there are `edited:` paths, `git -C <root> diff refs/career-log-upgrade/v<from> <start> -- <path>...` with them;
   - instruction files the Log holds beside the Engine (`CLAUDE.local.md`, `GEMINI.md`, `.claude/`, `.cursor/`);
   - your own memory and the instructions loaded in this session, for what they say about this Log, its entries or its outputs.
2. Hold each `rule:` line against that list. Two rules differ when some entry, output or run would come out differently under each, whatever files they stand in: git merges two such rules without a conflict. A rule whose source in `direction.md` says `kept over <v>` was answered for release `<v>`: leave out its pairs with `rule:` lines of `<v>` or before, a copy of the rule in another place included.

**Ask once**, in one numbered message, when a pair differs or there are `edited:` files:
- Each pair that differs: the user's rule and where it stands, the release's rule, and what would change, shown on one of their own entries or outputs. The answers: keep theirs, take the release's, or a mix you word for them. Preselected: keep theirs. Say that a rule they keep goes into `direction.md`, which no upgrade replaces, and leaves the other files of the Log that hold it.
- Each edited file, for what in it is no rule of such a pair: merge their edits into the new Engine, or keep the release's version. Preselected: merge. A file whose every edit is a rule of such a pair is settled by that answer: say so instead of asking.

With no pair that differs, ask nothing about rules.

**Write each answer about a rule:**
- **Theirs, or a mix:** one `- ` line in `direction.md`, with its source: `(user, YYYY-MM-DD; kept over <v>)`, the date the rule's own source gives, else today's, and `<v>` the release of the `rule:` line. A rule for the text of applications stays in the section of `direction.md` that holds it, or goes under `## Writing preferences for applications` when none does; any other goes under `## Rules for the agent`, a heading you add at the end of the file when it is missing. That line is the rule's one home: take its older wording out of every other place in the Log that held it, and leave the release's text in an Engine file.
- **The release's:** take the user's rule out of every place in the Log that held it, and leave the release's text in an Engine file.
- **A place git does not track** (a file `git -C <root> ls-files -- <path>` prints nothing for, your memory, a global instructions file): an undo in step 5 cannot bring it back, so leave it as it is for now, and list it in step 5's summary as a change that waits for the user's yes there.

**Merge the Engine edits**, when there are `edited:` lines: `<py> -I <tool> reapply <root> <path>...` with the paths to merge (`--all` for every edited file); when the user keeps the release's version of every file, skip `reapply`. For each line it prints:
- **`merged: <path>`:** show the user `git -C <root> diff -- <path>`, one hunk at a time: what they had changed, and where it now sits in the new text. A hunk they no longer want goes back to the release's text.
- **`conflict: <path>: <n>`:** the file holds `<n>` conflicts between `<<<<<<< this Log` and `>>>>>>> <to>`. Show each to the user with both sides, write the text they choose, and remove the markers. A conflict that holds only a rule they already answered takes the release's text, with no second question; the same goes for a merged hunk.
- **`review: <path>`:** the new release has no such file. Show the user their version (`git -C <root> show <start>:<path>`) and ask whether to keep it as their own file, written back at that path, or let it go.

Then, when there were `edited:` files or an answer changed a file, `git -C <root> add -A` and commit, with `--allow-empty` (every file may keep the release's version), as `upgrade: this Log's rules and Engine edits on Template <to>`, with the body `The upgrade to the released Template <to> (the upgrade mode), not an Engine change to review.`, and the files kept at the release's version listed in it (`Kept the release's version: <paths>`), so a later session can merge them from `git -C <root> show <start>:<path>`.

Done when every `rule:` line has been compared with every place item 1 names, every pair that differs and every edited file has the user's answer, each rule they kept is a line of `direction.md`, `git -C <root> grep -n "^<<<<<<< this Log"` finds nothing, and `git -C <root> status --short` prints nothing.

## 5. The user's yes

Show the user `git -C <root> log --oneline <start>..HEAD`, `git -C <root> diff --stat <start>..HEAD` and a short summary of what each step changed in the Log: per `step:`, its Engine files, the front-page text step 3 item 1 names and what its guide changed; then step 4's result: how many of the user's rules you compared, each one kept, mixed or given up, or that none differed, and the Engine edits merged or kept. The list of rule changes starts at 0.4.2, so for a Log from before 0.4.1 add that what the releases up to 0.4.1 changed was not compared, and that the Template's Releases page names it. That is the whole summary: the plan message already told the user the rest. Ask them to read the full diff in their editor. Then:
- **Yes:** `git -C <root> push`, then make the changes step 4 left for this yes.
- **A change:** make it, commit it as `upgrade: <what changed>`, and show the log and stat again.
- **Undo the whole upgrade:** on their explicit yes to dropping every commit since `start:`, `git -C <root> reset --hard <start>`; nothing else is lost, since the tree was clean at `start:`.

Then `<py> -I <tool> clean <root>`.

Done when the user has said yes and `git -C <root> rev-list --count '@{upstream}..HEAD'` prints `0`, or the Log is back at `<start>`; and `<root>/.build/upgrade/` is gone.

## 6. Other machines and clones

Tell the user what every other clone needs: `git -C <root> pull --ff-only`, then each machine step a guide of step 3 named (a guide says when one of its steps runs on every machine).

When the plan printed `rule:` lines, say too that you compared only the rules you can read: another agent, or an agent on another machine, may hold rules for this Log in its own memory. The user can ask it to write them to `direction.md › Rules for the agent`, where every agent follows them.
