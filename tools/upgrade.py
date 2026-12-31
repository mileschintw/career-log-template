#!/usr/bin/env python3
"""The upgrade mode's tool (skills/career-log/modes/upgrade.md): move a Log to a newer Template.

  python3 -I <tool> plan <root> [--to <version>] [--url <url>]    (Windows: py -3 -I <tool> ...)
  python3 -I <tool> engine <root> <version>
  python3 -I <tool> reapply <root> (<path>... | --all)
  python3 -I <tool> clean <root>

<tool> is the target version's copy, which the mode puts at <root>/.build/upgrade/tools/upgrade.py, so
the newest rules run whatever Engine the Log has. <root> is the Log's root. See docs/adr/0011.

plan: needs a clean working tree. Reads the Log's version from tools/TEMPLATE_VERSION, fetches the
Template's release tags into refs/career-log-upgrade/, and writes the plan to
<root>/.build/upgrade/state.json. A version is a release's (0.4.0) or a Dev build's (0.4.1-dev.3,
ordered after 0.4.0 and before 0.4.1; ADR 0015). The target is the newest release, or --to's
version; a Dev build is one only by --to. When the Log's version or --to's is a Dev build, it also
fetches the Dev builds' tags from the Engine repo; --url names the one place every tag comes from
instead. It prints `from:`, `to:`, `start:` (the commit to go back to), one `step: <version>` line
per Engine replacement in order (a release in between whose upgrade guide the target has, then the
target), and the Engine files this Log changed since its version: `edited:` (changed), `added:` (the Log's own file, kept), `removed:` (deleted),
`overwritten:` (the Log's own file at a path a step's release has: replaced), and `dropped:` (an
Engine file the target no longer has, which a step deletes). Last, one `rule: <version>: <text>`
line per line the target's docs/upgrades/rule-changes.md has under a release after the Log's version,
the oldest release first: what changed in how the agent writes and works. A Log before 0.2.0, the support floor
(a stamp below it, a commit, or no stamp), gets `stop:` naming v0.3.2, the last release whose tool
upgrades such a Log. A target older than the Log is refused when it is a Dev build; a stamp of
`next` is refused, and `next` is no target.
engine: replaces the Engine paths with <version>'s (the next step of the plan): checks out its
files, deletes the Engine files it no longer has unless the Log added them, and puts this Log's
own .gitignore lines back under `# This Log's own lines`. A front page (README.md, README.zh-TW.md)
has two parts the Template writes, each checked on its own: the text above its entries heading, and
the sections after its entries section; the entries section itself stays. A part still the old
Template's, unedited, gets <version>'s text (the sections after the entries section also when they
are an earlier release's, which an older tool left there), and prints
`done: <page> above `## <heading>`: the Template's page, unedited, now <version>'s` or
`done: <page> after its `## <heading>` section: the Template's text, unedited, now <version>'s`.
Sections after the entries section that the Log changed, where <version> changes the Template's,
stay as the Log has them, and it prints `review: <page> after its `## <heading>` section: this Log's
own text; <version> changes the Template's there, from <old> to <new>`, <old> and <new> being
.build/upgrade/pages/old/<page> and new/<page>, the Template's text there. It copies that version's
guide and script to .build/upgrade/ (a Dev build's: upgrade-next.*, the next release's guide as it
stood) and prints `guide: <file>`, or `guide: none`.
reapply: after the last step, merges the `edited:` files given (or all of them, --all) back into the
new Engine: `git merge-file` with the Log's version at `start:`, the old Template's as the base,
and the new one. Prints `merged:`, `conflict: <path>: <n>` (markers left in the file) or
`review:` (the new version has no such file).
clean: deletes refs/career-log-upgrade/ and .build/upgrade/.

Exit 0 on success, 1 on a `stop:` or a conflict, 2 on a bad argument or a git error. Standard
library only, Python 3.11+.
"""
import json, os, re, shutil, subprocess, sys, tempfile

URL = "https://github.com/mileschintw/career-log-template.git"
# The second address: the Engine repo, whose builds branch holds the Dev builds' tags (ADR 0015)
DEV_URL = "https://github.com/mileschintw/career-log-engine.git"
REFS = "refs/career-log-upgrade/"
DEV_REFS = REFS + "engine/"   # where the Engine repo's tags land before its Dev builds join REFS
BUILD = os.path.join(".build", "upgrade")
EXPORT = "tools/export-template.sh"
STAMP = "tools/TEMPLATE_VERSION"
GITIGNORE = ".gitignore"
OWN_LINES = "# This Log's own lines"
SKELETON_ENGINE = [".github"]   # Engine paths the export takes from tools/template/, not ALLOW
# The support floor: the oldest release this tool upgrades from (the first with the upgrade mode). An
# older Log upgrades to BRIDGE first, whose tool still reads the stamps of 0.1.0 and before (ADR 0011)
FLOOR = "0.2.0"
BRIDGE = "0.3.2"
# The forms of a version, the one definition (#22): maintainer/devbuild.py and tools/check.py take them
# from here, and tools/export-template.sh's --version check writes the same in sh; one table of samples
# in tests/test_upgrade.py runs against both. ASCII digits only and \Z, not $: Python's \d takes any
# script's digits and its $ a final newline, as the export's check does not
SEMVER = re.compile(r"^([0-9]+)\.([0-9]+)\.([0-9]+)\Z")   # a release
# A release or a Dev build, `<next version>-dev.<n>` from 1
VERSION = re.compile(r"^([0-9]+)\.([0-9]+)\.([0-9]+)(?:-dev\.([1-9][0-9]*))?\Z")
GUIDE = "docs/upgrades/upgrade-%s.%s"
RULES = "docs/upgrades/rule-changes.md"   # one `## <release>` section each, a `- ` line per change
NEXT_GUIDE = "next"   # a Dev build's guide: upgrade-next.*, the next release's guide as it stood
# The front pages, with the heading of their entries section (tools/config.py reads above it)
PAGES = {"README.md": "Entries", "README.zh-TW.md": "條目"}
# logfiles.heading_re's pattern, copied: the mode runs this file alone from .build/upgrade/tools/,
# with no logfiles.py beside it (tests/test_upgrade.py holds the two the same)
HEADING = r"^##[ \t]+%s[ \t]*\r?$"
SECTION = re.compile(r"^##[ \t]")   # a section's heading line, outside a code fence
FENCE = re.compile(r"[ \t]*(`{3,}|~{3,})")   # logfiles.FENCE and its outside_code rule, copied
# The Template's old and new text after the entries section, where the Log changed its own (review:)
TEMPLATE_TEXT = os.path.join(BUILD, "pages")
BOM = b"\xef\xbb\xbf"


class UpgradeError(Exception):
    pass


def git(root, *args, check=True, binary=False, input=None):
    r = subprocess.run(["git", "-C", root, *args], capture_output=True, input=input)
    if check and r.returncode != 0:
        raise UpgradeError("git %s: %s" % (" ".join(args), r.stderr.decode("utf-8", "replace").strip()))
    return r.stdout if binary else r.stdout.decode("utf-8", "replace")


def key(version):
    """The order of versions: each Dev build of x.y.z after the release before it, before x.y.z."""
    major, minor, patch, dev = VERSION.match(version).groups()
    return (int(major), int(minor), int(patch), 0 if dev else 1, int(dev or 0))


def is_dev(version):
    return bool(version) and VERSION.match(version) is not None and SEMVER.match(version) is None


def guide_name(version):
    """The name a version's guide has in its tree: a Dev build ships the next guide."""
    return NEXT_GUIDE if is_dev(version) else version


def ref(version):
    return REFS + "v" + version


def show(root, rev, path):
    """A file's bytes at rev, or None when rev has no such file."""
    r = subprocess.run(["git", "-C", root, "show", "%s:%s" % (rev, path)], capture_output=True)
    return r.stdout if r.returncode == 0 else None


def engine_paths(root, rev):
    """The Engine paths of the tree at rev: its export's ALLOW list, plus the skeleton's."""
    text = show(root, rev, EXPORT)
    m = re.search(rb'^ALLOW="([^"]*)"', text or b"", re.M)
    if not m:
        raise UpgradeError("no ALLOW=\"...\" line in %s at %s" % (EXPORT, rev))
    return m.group(1).decode().split() + SKELETON_ENGINE


def files(root, rev, paths):
    return set(git(root, "ls-tree", "-r", "--name-only", rev, "--", *paths).splitlines())


def stamped(root):
    """The Log's version from tools/TEMPLATE_VERSION: a release's or a Dev build's, `next`, or None (no
    version: a stamp of 0.1.0 or before, which held a commit, or no stamp)."""
    path = os.path.join(root, *STAMP.split("/"))
    try:
        with open(path, encoding="utf-8-sig") as f:   # -sig: a stamp saved with a BOM
            first = (f.readline().strip() or "")
    except OSError:
        return None, "no " + STAMP
    if VERSION.match(first) or first == "next":
        return first, first
    return None, first or "an empty " + STAMP


def gitignore_lines(text):
    return [l for l in text.decode("utf-8", "replace").splitlines()]


def own_gitignore(root, base):
    """This Log's .gitignore lines that the Template at base did not have, in order."""
    ours = show(root, "HEAD", GITIGNORE) or b""
    theirs = set(l.strip() for l in gitignore_lines(show(root, base, GITIGNORE) or b""))
    return [l for l in gitignore_lines(ours) if l.strip() and l.strip() not in theirs and l.strip() != OWN_LINES]


def split_page(data, heading):
    """A front page's text as (above `## <heading>`, the rest), LF line ends; None when the page or
    the heading is missing."""
    if data is None:
        return None
    text = data.decode("utf-8", "replace").lstrip("\ufeff").replace("\r\n", "\n")
    m = re.search(HEADING % re.escape(heading), text, re.M)
    return (text[:m.start()], text[m.start():]) if m else None


def page_parts(data, heading):
    """A front page's text as (above `## <heading>`, its entries section, the sections after it), LF
    line ends; None when the page or the heading is missing. The entries section ends at the next
    `## ` heading outside a code fence."""
    page = split_page(data, heading)
    if not page:
        return None
    above, rest = page
    lines = rest.splitlines(keepends=True)
    at, pos, fence = len(rest), len(lines[0]), None
    for line in lines[1:]:
        m = FENCE.match(line)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not line.strip(" \t`~\r\n"):
                fence = None
        elif m:
            fence = m.group(1)
        elif SECTION.match(line):
            at = pos
            break
        pos += len(line)
    return above, rest[:at], rest[at:]


def pages_at_head(root, version):
    """{front page: (its parts, the old Template's, the Template's texts after its entries section)}
    at HEAD, for each page both have with the entries heading. The texts are the old Template's and
    each fetched version's before version: an older tool left a Log's sections after its entries
    section as they were, so they can be an earlier release's, unedited."""
    earlier = [v for v in (r[len(REFS) + 1:] for r in git(root, "for-each-ref", "--format=%(refname)", REFS).splitlines())
               if VERSION.match(v) and key(v) < key(version)]
    out = {}
    for rel, heading in PAGES.items():
        mine = page_parts(show(root, "HEAD", rel), heading)
        theirs = page_parts(show(root, "HEAD", "tools/template/" + rel), heading)
        if mine and theirs:
            texts = {theirs[2]}
            for v in earlier:
                parts = page_parts(show(root, ref(v), "tools/template/" + rel), heading)
                if parts:
                    texts.add(parts[2])
            out[rel] = (mine, theirs, texts)
    return out


def write_template_text(root, side, rel, text):
    """Write the Template's text after a page's entries section to TEMPLATE_TEXT/<side>/<page>; return
    that path from root, with / separators."""
    path = os.path.join(TEMPLATE_TEXT, side, rel)
    os.makedirs(os.path.join(root, os.path.dirname(path)), exist_ok=True)
    with open(os.path.join(root, path), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return path.replace(os.sep, "/")


def update_pages(root, pages, version):
    """Give each front page version's text above its entries heading, and after its entries section,
    where that part is still the old Template's (after the entries section: any Template's of
    pages_at_head); keep its entries section, and the working tree's line ends and byte order mark.
    Sections after the entries section that the Log changed, where version changes the Template's,
    stay, with a `review:` line naming the Template's old and new text there (TEMPLATE_TEXT)."""
    lines = []
    for rel, (mine, old, texts) in pages.items():
        new = page_parts(show(root, ref(version), "tools/template/" + rel), PAGES[rel])
        if not new:
            continue
        above, entries, after = mine
        if mine[0] == old[0] != new[0]:
            above = new[0]
            lines.append("done: %s above `## %s`: the Template's page, unedited, now %s's" % (rel, PAGES[rel], version))
        where = "%s after its `## %s` section" % (rel, PAGES[rel])
        if new[2] != mine[2]:
            if mine[2] in texts:
                after = new[2]
                lines.append("done: %s: the Template's text, unedited, now %s's" % (where, version))
            elif old[2] != new[2]:
                lines.append("review: %s: this Log's own text; %s changes the Template's there, from %s to %s" % (
                    where, version, write_template_text(root, "old", rel, old[2]),
                    write_template_text(root, "new", rel, new[2])))
        if (above, after) == (mine[0], mine[2]):
            continue
        dest = os.path.join(root, *rel.split("/"))
        with open(dest, "rb") as f:
            data = f.read()
        out = (above + entries + after).encode("utf-8")
        out = out.replace(b"\n", b"\r\n") if b"\r\n" in data else out
        with open(dest, "wb") as f:
            f.write(BOM + out if data.startswith(BOM) else out)
    return lines


def state_path(root):
    return os.path.join(root, BUILD, "state.json")


def load(root):
    try:
        with open(state_path(root), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        raise UpgradeError("no plan in %s: run plan first" % state_path(root))


def save(root, state):
    os.makedirs(os.path.join(root, BUILD), exist_ok=True)
    with open(state_path(root), "w", encoding="utf-8") as f:
        json.dump(state, f, indent=1)


def copy_guide(root, target, version):
    """Copy <version>'s guide and script, as the target release has them, into .build/upgrade/."""
    out = []
    for ext in ("md", "py"):
        data = show(root, ref(target), GUIDE % (guide_name(version), ext))
        if data is not None:   # named as in the tree: the guide names its script by that name
            dest = os.path.join(root, BUILD, "upgrade-%s.%s" % (guide_name(version), ext))
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, "wb") as f:
                f.write(data)
            out.append(dest)
    return out


def rule_changes(text, version):
    """[(release, line)] of the RULES file's text for each release after version, the oldest first."""
    out, release = [], None
    for line in text.splitlines():
        if SECTION.match(line):
            name = line[2:].strip()
            release = name if SEMVER.match(name) else None
        elif release and line.startswith("- ") and key(release) > key(version):
            out.append((release, line[2:].strip()))
    return sorted(out, key=lambda r: key(r[0]))   # stable: a release's lines keep the file's order


def fetch_tags(root, url, dev_url):
    """Fetch the version tags into REFS, emptied first (a Dev build left by an earlier plan is no
    release): url's, then, when dev_url is given, the Dev builds' tags at dev_url (its releases' tags
    stay out: releases come from url)."""
    old = "".join("delete %s\n" % r for r in git(root, "for-each-ref", "--format=%(refname)", REFS).splitlines())
    git(root, "update-ref", "--stdin", input=old.encode())
    git(root, "fetch", "--no-tags", "--quiet", url, "+refs/tags/v*:%sv*" % REFS)
    if dev_url:
        git(root, "fetch", "--no-tags", "--quiet", dev_url, "+refs/tags/v*:%sv*" % DEV_REFS)
        moves = []
        for line in git(root, "for-each-ref", "--format=%(objectname) %(refname)", DEV_REFS).splitlines():
            sha, name = line.split(" ", 1)
            if is_dev(name[len(DEV_REFS) + 1:]):
                moves.append("update %s%s %s\n" % (REFS, name[len(DEV_REFS):], sha))
            moves.append("delete %s\n" % name)
        git(root, "update-ref", "--stdin", input="".join(moves).encode())
    names = (r[len(REFS) + 1:] for r in git(root, "for-each-ref", "--format=%(refname)", REFS).splitlines())
    return sorted((v for v in names if VERSION.match(v)), key=key)


def plan(root, to=None, url=None):
    """url None: releases from URL, and Dev builds from DEV_URL when the Log's version or `to` is one.
    A url given is the one place every tag comes from."""
    lines = []
    dirty = git(root, "status", "--porcelain").splitlines()
    if dirty:
        return 1, ["stop: uncommitted changes; commit or discard them first:"] + ["  " + l for l in dirty]
    version, seen = stamped(root)
    if version == "next":
        return 1, ["stop: %s says next, an unreleased build: there is no release to upgrade from" % STAMP]
    if version is None or key(version) < key(FLOOR):
        return 1, ["stop: this Log is from before %s (%s), the oldest release this one upgrades from: upgrade to v%s "
                   "first, with v%s's tool and mode, then run this mode again" % (FLOOR, seen, BRIDGE, BRIDGE)]
    dev_url = DEV_URL if url is None and (is_dev(version) or is_dev(to)) else None
    url = url or URL
    tags = fetch_tags(root, url, dev_url)
    releases = [v for v in tags if not is_dev(v)]
    builds = [v for v in tags if is_dev(v)]
    if not releases:
        return 1, ["stop: no release tags at %s" % url]
    target = to or releases[-1]   # a Dev build only when named
    if target not in tags:
        if is_dev(target):
            return 1, ["stop: no Dev build v%s at %s; Dev builds: %s" % (target, dev_url or url, ", ".join(builds) or "none")]
        return 1, ["stop: no release v%s at %s; releases: %s" % (target, url, ", ".join(releases))]
    if version not in tags:
        if is_dev(version):
            return 1, ["stop: this Log's version %s has no Dev build tag at %s" % (version, dev_url or url)]
        return 1, ["stop: this Log's version %s has no release tag at %s" % (version, url)]
    if key(target) < key(version) and is_dev(target):
        return 1, ["stop: the target %s is older than this Log's version %s: an upgrade goes only forward"
                   % (target, version)]
    if key(target) <= key(version):
        tail = "; a later Dev build is a target only by name (--to)" if is_dev(version) else ""
        return 0, ["OK: this Log is at %s, the target is %s: nothing to upgrade%s" % (version, target, tail)]
    # the steps: each release in between whose guide the target has, then the target
    between = [v for v in releases if key(version) < key(v) < key(target)]
    steps = [v for v in between if show(root, ref(target), GUIDE % (v, "md")) is not None] + [target]
    base = ref(version)
    # the Engine paths of both ends: a path can join the Engine, or move out of its ALLOW list
    paths = sorted(set(engine_paths(root, base)) | set(engine_paths(root, ref(target))))
    changed = {"edited": [], "added": [], "removed": [], "overwritten": [], "dropped": []}
    # --raw names both blobs: a file whose content is the release's (only its mode changed, as a
    # Windows clone can do) is not an edit
    for line in git(root, "diff", "--raw", "--no-renames", "--abbrev=40", base, "HEAD", "--", *paths).splitlines():
        meta, path = line.split("\t", 1)
        _, _, old, new, status = meta.split()
        if path in (GITIGNORE, STAMP) or old == new:
            continue
        kind = {"M": "edited", "A": "added", "D": "removed"}.get(status[0], "edited")
        if kind == "added" and any(show(root, ref(v), path) is not None for v in steps):
            kind = "overwritten"   # the Log's own file at a path a step's release has
        changed[kind].append(path)
    # the Engine files the target no longer has, which the steps delete (an edited one too)
    target_files = files(root, ref(target), paths)
    changed["dropped"] = sorted(p for p in files(root, base, paths) & files(root, "HEAD", paths)
                                if p not in target_files)
    start = git(root, "rev-parse", "HEAD").strip()
    save(root, {"url": url, "from": version, "to": target, "start": start, "steps": steps, "done": [],
                "gitignore": own_gitignore(root, base), **changed})
    lines += ["from: " + version, "to: " + target, "start: " + start]
    lines += ["step: " + v for v in steps]
    for kind in ("edited", "added", "removed", "overwritten", "dropped"):
        lines += ["%s: %s" % (kind, p) for p in changed[kind]]
    rules = (show(root, ref(target), RULES) or b"").decode("utf-8", "replace")
    lines += ["rule: %s: %s" % r for r in rule_changes(rules, version)]
    return 0, lines


def engine(root, version):
    state = load(root)
    left = [v for v in state["steps"] if v not in state["done"]]
    if not left or left[0] != version:
        return 1, ["stop: the next step of the plan is %s, not %s" % (left[0] if left else "none", version)]
    dirty = git(root, "status", "--porcelain").splitlines()
    if dirty:
        return 1, ["stop: uncommitted changes; commit the step before this one, or settle them as for plan: %s"
                   % ", ".join(l[3:] for l in dirty)]
    new = ref(version)
    paths_new = engine_paths(root, new)
    paths = sorted(set(paths_new) | set(engine_paths(root, "HEAD")))
    keep = set(state["added"])
    have = files(root, new, paths)
    gone = sorted(p for p in files(root, "HEAD", paths) if p not in have and p not in keep)
    lines = []
    if gone:
        git(root, "rm", "-q", "--ignore-unmatch", "--", *gone)
        lines += ["done: deleted %s (not in %s)" % (p, version) for p in gone]
    present = [p for p in paths_new if files(root, new, [p])]
    pages = pages_at_head(root, version)
    git(root, "checkout", new, "--", *present)
    lines.append("done: Engine paths from %s" % version)
    lines += update_pages(root, pages, version)
    own = state["gitignore"]
    if own and os.path.exists(os.path.join(root, GITIGNORE)):
        path = os.path.join(root, GITIGNORE)
        with open(path, encoding="utf-8", newline="") as f:
            text = f.read()
        there = set(l.strip() for l in text.splitlines())
        add = [l for l in own if l.strip() not in there]
        if add:
            nl = "\r\n" if "\r\n" in text else "\n"
            head = [] if OWN_LINES in there else ["", OWN_LINES]
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(text.rstrip("\r\n") + nl + nl.join(head + add) + nl)
            lines.append("done: %d of this Log's own lines back in .gitignore" % len(add))
    copied = [c for c in copy_guide(root, state["to"], version) if c.endswith(".md")]
    lines.append("guide: " + (copied[0].replace(os.sep, "/") if copied else "none"))
    state["done"].append(version)
    save(root, state)
    return 0, lines


def reapply(root, only=()):
    state = load(root)
    if [v for v in state["steps"] if v not in state["done"]]:
        return 1, ["stop: run every step first: %s" % ", ".join(v for v in state["steps"] if v not in state["done"])]
    todo = state["edited"] if only == ["--all"] else list(only)
    unknown = [p for p in todo if p not in state["edited"]]
    if unknown:
        return 2, ["usage: not an edited file of the plan: %s" % ", ".join(unknown)]
    lines, rc = [], 0
    with tempfile.TemporaryDirectory() as tmp:
        for path in todo:
            dest = os.path.join(root, *path.split("/"))
            if not os.path.exists(dest):
                lines.append("review: %s: %s has no such file; this Log's version is `git show %s:%s`"
                             % (path, state["to"], state["start"][:12], path))
                continue
            # all three from git, so all have the repo's line ends; the result gets the working tree's
            parts = []
            for name, data in (("ours", show(root, state["start"], path)), ("base", show(root, ref(state["from"]), path) or b""),
                               ("theirs", show(root, "HEAD", path) or b"")):
                p = os.path.join(tmp, name)
                with open(p, "wb") as f:
                    f.write(data)
                parts.append(p)
            r = subprocess.run(["git", "merge-file", "-p", "-L", "this Log", "-L", state["from"], "-L", state["to"],
                                *parts], capture_output=True)
            if r.returncode < 0 or r.returncode > 127:
                raise UpgradeError("git merge-file %s: %s" % (path, r.stderr.decode("utf-8", "replace").strip()))
            with open(dest, "rb") as f:
                crlf = b"\r\n" in f.read()
            out = r.stdout.replace(b"\r\n", b"\n")
            with open(dest, "wb") as f:
                f.write(out.replace(b"\n", b"\r\n") if crlf else out)
            if r.returncode:
                lines.append("conflict: %s: %d" % (path, r.returncode))
                rc = 1
            else:
                lines.append("merged: " + path)
    return rc, lines


def clean(root):
    for r in git(root, "for-each-ref", "--format=%(refname)", REFS).splitlines():
        git(root, "update-ref", "-d", r)
    shutil.rmtree(os.path.join(root, BUILD), ignore_errors=True)
    return 0, ["done: removed %s and %s" % (REFS, BUILD.replace(os.sep, "/"))]


def flag_errors(cmd, root, opts):
    """One `error:` line per plan flag given to engine, reapply or clean: plan alone fetches and sets
    the target; the rest read its state.json, whose url and target the line names when there is one."""
    try:
        state = load(git(root, "rev-parse", "--show-toplevel").strip())
    except UpgradeError:
        state = {}
    uses = ("deletes them", "deletes the plan") if cmd == "clean" else ("reads them from there", "reads it from the plan")
    lines = []
    if "--to" in opts:
        lines.append("error: %s takes no --to: plan %s, and %s %s" % (
            cmd, "set the target (%s)" % state["to"] if "to" in state else "sets the target", cmd, uses[1]))
    if "--url" in opts:
        lines.append("error: %s takes no --url: plan %s, and %s %s" % (
            cmd, "fetched the releases (from %s)" % state["url"] if "url" in state else "fetches the releases", cmd, uses[0]))
    return lines


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):   # a front page's heading (`## 條目`), whatever the code page
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    args, opts = [], {}
    it = iter(argv)
    for a in it:
        if a in ("--to", "--url"):
            opts[a] = next(it, None)
            if opts[a] is None:
                args = []
                break
        else:
            args.append(a)
    usage = __doc__.split("\n\n")[1]
    if len(args) < 2 or args[0] not in ("plan", "engine", "reapply", "clean"):
        print(usage)
        return 2
    cmd, root, rest = args[0], args[1], args[2:]
    if opts and cmd != "plan":
        print("\n".join(flag_errors(cmd, root, opts)))
        return 2
    if (cmd == "engine" and len(rest) != 1) or (cmd in ("plan", "clean") and rest) \
            or (cmd == "reapply" and (not rest or ("--all" in rest and len(rest) > 1))):
        print(usage)
        return 2
    if "--to" in opts and not VERSION.match(opts["--to"].lstrip("v")):
        print("usage: --to takes a release's version such as 0.2.0, or a Dev build's such as 0.2.1-dev.3")
        return 2
    try:
        root = git(root, "rev-parse", "--show-toplevel").strip()
        if cmd == "plan":
            rc, lines = plan(root, (opts.get("--to") or "").lstrip("v") or None, opts.get("--url"))
        elif cmd == "engine":
            rc, lines = engine(root, rest[0].lstrip("v"))
        elif cmd == "reapply":
            rc, lines = reapply(root, [p.replace("\\", "/") for p in rest])
        else:
            rc, lines = clean(root)
    except UpgradeError as e:
        print("error: %s" % e)
        return 2
    print("\n".join(lines))
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
