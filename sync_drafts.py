#!/usr/bin/env python3
"""Keep open `content-draft` pull requests mergeable.

Every draft PR is cut from the default branch before the others are merged, so each one appends its own rows to the end of
content.csv and they conflict as soon as a sibling lands. This merges the default branch into each open draft branch and, when
the only conflicts are in content.csv (resolved by taking the default branch's file and appending the rows that branch added)
and/or content-plan.csv (resolved row by row: each draft only changes the status of its own idea), it commits the result.
Anything else is left alone: the merge is aborted and a comment says so (once).

Run by optional-workflows/sync-drafts.yml (copied to .github/workflows/) after every push to the default branch; needs git and the gh CLI."""
import csv
import io
import os
import subprocess
import sys

BASE = os.environ.get("DEFAULT_BRANCH", "master")  # set by main() from the repository's real default branch


def append_only_merge(base, mine, theirs):
    """3-way merge for an append-only file: the default branch's bytes plus whatever `mine` added after `base`.
    Returns bytes, or None when `mine` changed existing content (then a human has to look)."""
    if not mine.startswith(base):
        return None
    added = mine[len(base):]
    if theirs and not theirs.endswith(b"\n") and added:
        theirs += b"\r\n" if b"\r\n" in theirs else b"\n"
    return theirs + added


def plan_merge(base, mine, theirs):
    """3-way merge of content-plan.csv by idea id: the default branch's rows, with the rows `mine` changed applied.
    Returns bytes, or None when both sides changed the same row differently or `mine` added/removed rows."""
    def rows(b):
        r = csv.DictReader(io.StringIO(b.decode("utf-8-sig"), newline=""))
        return r.fieldnames, {x["idea"]: x for x in r}
    (_, b), (_, m), (fields, t) = rows(base), rows(mine), rows(theirs)
    if b.keys() != m.keys():
        return None
    for k, row in m.items():
        if row == b[k]:
            continue
        if k not in t or t[k] not in (b[k], row):
            return None
        t[k] = row
    out = io.StringIO(newline="")
    w = csv.DictWriter(out, fieldnames=fields, lineterminator="\n")
    w.writeheader()
    w.writerows(t.values())
    return out.getvalue().encode("utf-8")


def run(*cmd, check=True, **kw):
    r = subprocess.run(cmd, capture_output=True, **kw)
    if check and r.returncode:
        raise RuntimeError(f"{' '.join(cmd)}: {r.stderr.decode(errors='replace').strip()}")
    return r


def git_show(rev_path):
    return run("git", "show", rev_path).stdout


def sync_branch(branch):
    """Returns 'current', 'merged', 'resolved' or 'blocked: <why>'."""
    run("git", "fetch", "-q", "origin", branch)
    run("git", "checkout", "-q", "-B", branch, f"origin/{branch}")
    if run("git", "merge-base", "--is-ancestor", f"origin/{BASE}", "HEAD", check=False).returncode == 0:
        return "current"
    m = run("git", "merge", "--no-edit", f"origin/{BASE}", check=False)
    if m.returncode == 0:
        run("git", "push", "-q", "origin", f"HEAD:{branch}")
        return "merged"
    conflicted = run("git", "diff", "--name-only", "--diff-filter=U").stdout.decode().split()
    mergers = {"content.csv": append_only_merge, "content-plan.csv": plan_merge}
    if not conflicted or not set(conflicted) <= set(mergers):
        run("git", "merge", "--abort", check=False)
        return f"blocked: conflicts in {', '.join(conflicted) or 'unknown files'}"
    ancestor = run('git', 'merge-base', f'origin/{BASE}', 'HEAD').stdout.decode().strip()
    for f in conflicted:
        merged = mergers[f](git_show(f"{ancestor}:{f}"), git_show(f"HEAD:{f}"), git_show(f"origin/{BASE}:{f}"))
        if merged is None:
            run("git", "merge", "--abort", check=False)
            return f"blocked: rows in {f} were edited on both sides"
        with open(f, "wb") as out:
            out.write(merged)
        run("git", "add", f)
    run("git", "commit", "-q", "-m", f"Merge {BASE} into the draft branch (keep both drafts' rows)")
    run("git", "push", "-q", "origin", f"HEAD:{branch}")
    return "resolved"


def main():
    global BASE
    if "DEFAULT_BRANCH" not in os.environ:
        BASE = run("gh", "repo", "view", "--json", "defaultBranchRef", "--jq", ".defaultBranchRef.name").stdout.decode().strip()
    run("git", "config", "user.name", "github-actions[bot]")
    run("git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com")
    prs = run("gh", "pr", "list", "--label", "content-draft", "--state", "open", "--json", "number,headRefName",
              "--jq", '.[] | "\\(.number) \\(.headRefName)"').stdout.decode().split("\n")
    bad = 0
    for line in filter(None, prs):
        number, branch = line.split(" ", 1)
        try:
            result = sync_branch(branch)
        except RuntimeError as e:
            result = f"blocked: {e}"
        print(f"PR #{number} ({branch}): {result}")
        if result.startswith("blocked"):
            bad += 1
            c = run("gh", "pr", "view", number, "--json", "comments", "--jq",
                    '[.comments[].body | select(startswith("Could not update this branch"))] | length').stdout.decode().strip()
            if c == "0":
                run("gh", "pr", "comment", number, "--body",
                    f"Could not update this branch with {BASE} automatically ({result}). "
                    f"Comment `/regenerate` to redraft it from {BASE}, or resolve the conflict by hand.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
