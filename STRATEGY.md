# STRATEGY.md — Git workflow

Companion to `CLAUDE.md` (architecture) and `WORKFLOW.md` (app behavior). This file is about how *changes to the repo* move, not how the app works.

## Branching model: trunk-based, not git-flow

`main` is the single long-lived branch and is always meant to be in a working state — the thing you'd deploy or demo at any point in time.

There is deliberately **no `dev` branch**. Git-flow's `dev`/`release`/`hotfix` branches solve coordination problems — multiple contributors stepping on each other, or a staging environment that needs to sit ahead of what's live. Neither applies here: this is a solo project with no separate staging deploy yet. Adding that ceremony now would be overhead with nothing to protect against.

**Revisit this** if either changes — a collaborator joins, or Railway/Netlify staging environments get set up that need to track something other than `main` directly.

## Day-to-day flow

1. Before starting a chunk of work, cut a short-lived branch off `main`: `feature/<short-name>` (e.g. `feature/escalate-endpoint`, `feature/frontend-scaffold`).
2. Commit as you go on that branch. Commit messages: a one-line summary of *why*, not a changelog of every file touched — see the initial commit for the tone to match.
3. When the chunk is validated (endpoint tested, feature working — same bar as the Phase 1 `/api/query` validation), merge back into `main` and delete the branch.
4. For a solo project, a direct merge is fine — a PR isn't required, but opening one is a reasonable way to leave a written record of *why* a chunk of work happened, if that's ever useful later (e.g. before showing the repo to someone else).

## What NOT to do

- Don't work directly on `main` for anything beyond a trivial fix (a typo, a one-line config change). Anything that takes more than one sitting gets a branch.
- Don't let feature branches live long enough to drift far from `main` — merge and delete promptly rather than accumulating several in-flight branches.
- Don't commit generated/secret content: `backend/.env`, `backend/venv/`, `backend/chroma_data/`, `frontend/node_modules/`, `frontend/.next/` are all gitignored — keep it that way rather than force-adding around it.
- Before any `git add` that isn't scoped to specific files, review `git status`/`git diff` for anything that looks unrelated to the current branch's purpose (see: the unrelated PDF caught and excluded before the first commit) or that might carry a secret.

## Commit attribution

No `Co-Authored-By: Claude` line on commits — this repo's standing instruction, not the default.

## Remote

`origin` → `https://github.com/Pinkish-Warrior/lore-it` (private). Flip to public later once the KB articles have real `verified` status and/or the frontend is usable — there's no fixed milestone for that, it's a "when it's not embarrassing to look under the hood" call.
