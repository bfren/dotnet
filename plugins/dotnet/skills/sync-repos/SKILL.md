---
name: sync-repos
description: Bring bfren .NET checkouts back in line with GitHub - if the checked-out branch's PR has merged and the branch was deleted on GitHub, switch back to main and pull, and delete local branches whose PRs have merged. Run in a repository for that repository, or in bfren/dotnet with `all` or a repository's name. Use for "sync the repos", "reset and pull", "tidy up branches", /sync-repos.
argument-hint: "[all | <repo> ...]"
context: fork
model: haiku
effort: low
background: false
---

# Sync checkouts with GitHub

This skill runs as a forked subagent: it can't see the conversation that started it and can't ask the user anything. Everything it needs is here: the argument below and the repository it starts in (the current directory). Its final message is the report (see "Report"), which the main conversation passes on to the user, so end with the report and nothing after it.

The argument (empty if none was given): $ARGUMENTS

## Which repositories

- **In bfren/dotnet** (its root holds `dotnet.code-workspace`): the argument picks the repositories. `all` is every folder in `dotnet.code-workspace`, bfren/dotnet included. Otherwise match each name, ignoring case, against a folder's `name` or the last part of its `path` (`wrap` is `../wrap`, `jeebs` is `../jeebs/v10`). With no argument, or a name that matches nothing, change nothing: report that a repository is needed, list the folder names in `dotnet.code-workspace`, and stop.
- **In any other repository**: act on that repository only. If an argument was given, say in the report that it was ignored.

Running this skill is the user's request, for each of those repositories, to switch from a merged branch back to its base, pull, delete local branches whose PRs have merged, after the checks below, and add the `decision` label where it is missing. Nothing else: never commit, push, stash, reset or delete a remote branch.

## For each repository

Run every command in the repository's folder, so `git` and `gh` act on the right repository. The shell goes back to the starting folder after each command, so a `cd` on its own doesn't last: start every command with `cd <folder> &&`, e.g. `cd ../wrap && git fetch --prune`.

```bash
git status --porcelain     # uncommitted work: anything printed blocks a switch
git fetch --prune          # forgets remote branches deleted on GitHub
git branch -vv             # "[origin/<branch>: gone]" marks a branch deleted on GitHub
```

A **merged branch** is a local branch that is `gone` and has a merged PR whose head is the local tip:

```bash
gh pr list --head <branch> --state merged --json number,baseRefName,headRefOid
git rev-parse <branch>     # must equal headRefOid, or the branch has commits the PR never had
```

Squash and rebase merges leave the branch looking unmerged to git, which is why the check goes through the PR.

`git branch -D` deletes commits that exist nowhere else, so never run it on a branch until both commands above have run for it and `git rev-parse <branch>` has printed exactly the PR's `headRefOid`. If either command wasn't run, or the two SHAs differ in any character, the branch is not a merged branch: leave it.

### The checked-out branch

- **`main` or a maintenance branch (`v<major>`, such as `v1`)**: `git pull --ff-only`.
- **A merged branch**: if `git status --porcelain` printed nothing, switch to the PR's `baseRefName` if it is `main` or `v<major>`, otherwise to `main` (its base was a stacked branch that has merged too), then pull and delete it:

  ```bash
  git switch <base>
  git pull --ff-only
  git branch -D <branch>     # -D: see above
  ```

  If there is uncommitted work, leave the branch checked out and report it.
- **Anything else** (an open PR, no PR, `gone` with no merged PR, or a tip that differs from the PR's head): leave it. Another session may be working on it.

### The decision label

Decisions are tracked as issues labelled `decision` (`rules.md` - "Issues, branches and stacked PRs"), so every repository needs the label. If `gh label list --search decision` doesn't list it, create it as bfren/dotnet has it:

```bash
gh label create decision --color 5319e7 --description "An open choice: settle it, then write the outcome into the docs"
```

### Other local branches

Delete each merged branch with `git branch -D <branch>`. Leave every other branch, including branches with no upstream, and list them in the report.

If `git pull --ff-only` fails (the local branch and GitHub have diverged), stop for that repository and report it.

## Report

One line per repository: the branch it is on now, what was pulled (`<old>..<new>`, or up to date), branches deleted, and branches left with the reason for each. Then the open decisions across every repository (`gh search issues --owner bfren --label decision --state open`), one line each with the repository and issue. Then list anything that needs the user: uncommitted work, diverged branches, `gone` branches with no merged PR.
