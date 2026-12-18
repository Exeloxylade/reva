# REVA 2.0 workspace

Read [REVA.md](REVA.md) first for the shared workflow, then [SKILL.md](SKILL.md) for routing.
Run `python reva.py studio resume <slug> --json` before working on an existing episode.
Use `python reva.py skills find "<task>"` to load the relevant guide.

For narrated episodes read [SCRIPTING.md](studio/SCRIPTING.md) and run `python reva.py brief projects/<slug>`
before outlining. Run `python reva.py gate projects/<slug> --stage script` before narration.

## Style Isolation

Respect the pinned style, finished-project freeze and manual preview approval.
Fork approved styles into the sandbox for experiments. Suno access is prohibited.
Only use paid or account-linked services when the user explicitly requests them.
