# REVA Style Sandbox (`studio/styles/sandbox/`)

**Learning Firewall:** Every newly learned style (`reva styles init <slug> --sandbox --from-study <study>`) and every experimental fork of an approved style (`reva styles fork <approved-slug> <new-slug>`) lives **here** — completely isolated from `studio/styles/2d/`, `studio/styles/3d/`, `lab/kit/`, `GEMINI.md`, and finished projects in `projects/`.

## Safe Workflow
1. Learn a new video style into `studies/<study>/` and `studio/styles/sandbox/<candidate>/`.
2. Build a 30–45s pilot and verify it in Live Browser Preview (`python reva.py preview projects/<pilot>`).
3. Save `3 Pictures + 1 Video` via `python reva.py styles showcase <candidate> --video <mp4>`.
4. Only when explicitly ready, promote it cleanly into `2d/` or `3d/`:
   ```powershell
   python reva.py styles promote <candidate> --dim 2d
   python reva.py styles approve <candidate> --note "Verified and locked"
   ```
5. Never mutate an already `APPROVED` style in-place — always fork a new versioned slug (e.g., `weird-protocol-v2`) into this sandbox first.
