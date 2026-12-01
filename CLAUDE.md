# CLAUDE.md

The full project guide (learning rules, workflow, stack, structure, conventions,
security rules, roadmap) lives in AGENTS.md so that every AI tool shares one source:

@AGENTS.md

## Claude Code specifics

- The shell is Windows PowerShell 5.1: no `&&`, use `;` or `if ($?) { ... }`.
  Run project Python as `.\venv\Scripts\python.exe` (works without activating the venv).
- When the owner approves a step, do only that step, then stop and wait.
- When AGENTS.md's roadmap or endpoint table changes (a feature or phase is finished,
  a decision is made), update AGENTS.md in the same task and mention it.
