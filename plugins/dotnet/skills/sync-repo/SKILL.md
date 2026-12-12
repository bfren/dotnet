---
name: sync-repo
description: Switch to main and tidy merged branches
when_to_use: Bring a bfren .NET checkout back in line with GitHub - if the checked-out branch's PR has merged and the branch was deleted on GitHub, switch back to main and pull, and delete local branches whose PRs have merged. Acts on the current repository, or with `all` in bfren/dotnet on every repository in its workspace. Use for "sync the repo", "reset and pull", "tidy up branches", /sync-repo.
argument-hint: "[all]"
context: fork
model: haiku
effort: low
background: false
---

# Sync a checkout with GitHub

This skill runs as a forked subagent: it can't see the conversation that started it and can't ask the user anything. Everything it needs is here: the argument below and the repository it starts in (the current directory). Its final message is the report (see "Report"), which the main conversation passes on to the user, so end with the report and nothing after it.

The argument (empty if none was given): $ARGUMENTS

## Which repositories

- **No argument**: the current repository only, bfren/dotnet included.
- **`all`, in bfren/dotnet** (its root holds `dotnet.code-workspace`): every folder in `dotnet.code-workspace`, bfren/dotnet included.
- **`all` in any other repository, or any other argument**: change nothing: report that the argument isn't recognised (`all` works only in bfren/dotnet), and stop.

Running this skill is the user's request, for each of those repositories, to switch from a merged branch back to its base, pull, and delete local branches whose PRs have merged, after the checks below. Nothing else: never commit, push, stash, reset or delete a remote branch.

## For each repository

For the current repository, run the commands as they are. For the other folders with `all`, run every command in the repository's folder, so `git` and `gh` act on the right repository: the shell goes back to the starting folder after each command, so a `cd` on its own doesn't last: start every command with `cd <folder> &&`, e.g. `cd ../wrap && git fetch --prune`.

```bash
git status --porcelain     # uncommitted work: anything printed blocks a switch
git fetch --prune          # forgets remote branches deleted on GitHub
git branch -vv             # "[origin/<branch>: gone]" marks a branch deleted on GitHub
```

A **merged branch** is a local branch that is `gone` and has a merged PR whose head is the local tip:

```bash
gh pr list --head <branch> --state merged --json number,baseRefName,headRefOid
git rev-parse <branch>     # must equal the headRefOid of one of the PRs listed, or the branch has commits no PR had
```

The list holds more than one PR when a branch name was used again, each with its own `headRefOid` and `baseRefName`. The branch's PR is the one whose `headRefOid` equals the tip: its `baseRefName` is the base used below.

Squash and rebase merges leave the branch looking unmerged to git, which is why the check goes through the PR.

`git branch -D` deletes commits that exist nowhere else, so never run it on a branch until both commands above have run for it and `git rev-parse <branch>` has printed exactly the `headRefOid` of one of the listed PRs. If either command wasn't run, or the tip differs in any character from every listed `headRefOid`, the branch is not a merged branch: leave it.

### The checked-out branch

If `git pull --ff-only` fails here (the local branch and GitHub have diverged), stop for that repository: run nothing more in it, delete no branch, and report the divergence.

- **`main` or a maintenance branch (`v<major>`, such as `v1`)**: `git pull --ff-only`.
- **A merged branch**: if `git status --porcelain` printed nothing, switch to its PR's `baseRefName` if it is `main` or `v<major>`, otherwise to `main` (its base was a stacked branch that has merged too), then pull and delete it:

  ```bash
  git switch <base>
  git pull --ff-only         # if this fails, stop: see above
  git branch -D <branch>     # -D: see above
  ```

  If there is uncommitted work, leave the branch checked out and report it.
- **Anything else** (an open PR, no PR, `gone` with no merged PR, or a tip that differs from every merged PR's head): leave it. Another session may be working on it.

### Other local branches

Delete each merged branch with `git branch -D <branch>`. Leave every other branch, including branches with no upstream, and list them in the report.

## Report

One line per repository: the branch it is on now, what was pulled (`<old>..<new>`, or up to date), branches deleted, and branches left with the reason for each. Then the open decisions in each repository synced (`gh issue list --label decision --state open --json number,title,url`, which prints `[]` if the repository has no `decision` label), under a heading naming the repository, one line each with the issue number as a link to its `url`, then its title. Then list anything that needs the user: uncommitted work, diverged branches, `gone` branches with no merged PR.
