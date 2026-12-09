"""Searchable GitHub 2D & 3D video-making skills & techniques radar for REVA."""
import json
import os

VALID_DIMS = ("2d", "3d", "hybrid")
VALID_PRIORITIES = ("adopt-now", "study-and-port", "reference")


def default_catalog_path(lab_root=None):
    if lab_root:
        return os.path.join(lab_root, "github_video_skills.json")
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(here, "lab", "github_video_skills.json")


def load_catalog(lab_root=None):
    path = default_catalog_path(lab_root)
    if not os.path.isfile(path):
        raise FileNotFoundError(f"GitHub video skills catalog not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def search_radar(query="", dim=None, domain=None, priority=None, lab_root=None):
    cat = load_catalog(lab_root)
    repos = list(cat.get("repos", []))
    if dim:
        d = dim.lower().strip()
        repos = [r for r in repos if (r.get("dimension") or "").lower() == d]
    if domain:
        dm = domain.lower().strip()
        repos = [r for r in repos if dm in (r.get("domain") or "").lower()]
    if priority:
        pr = priority.lower().strip()
        repos = [r for r in repos if (r.get("priority") or "").lower() == pr]

    q = (query or "").strip().lower()
    prio_rank = {"adopt-now": 0, "study-and-port": 1, "reference": 2}
    if q:
        norm = lambda s: (s or "").lower().replace("-", "").replace("_", "")
        tokens = [norm(t) for t in q.replace(",", " ").split() if t]
        scored = []
        for r in repos:
            id_repo = norm(r.get("id", "") + " " + r.get("repo", ""))
            summary = norm(r.get("summary", ""))
            solves = norm(r.get("solves", ""))
            when = norm(r.get("when_to_use", ""))
            techs = norm(" ".join(r.get("techniques", [])))
            meta_hay = norm(r.get("dimension", "") + " " + r.get("domain", ""))
            score = 0
            for tok in tokens:
                if tok in id_repo:
                    score += 8
                if tok in summary:
                    score += 4
                if tok in solves:
                    score += 4
                if tok in when:
                    score += 4
                if tok in techs:
                    score += 3
                if tok in meta_hay:
                    score += 1
            if score > 0:
                scored.append((score, -prio_rank.get(r.get("priority"), 9), r.get("stars") or 0, r))
        scored.sort(key=lambda x: (-x[0], -x[1], -x[2], x[3]["id"]))
        repos = [x[3] for x in scored]
    else:
        repos.sort(
            key=lambda r: (
                prio_rank.get(r.get("priority"), 9),
                -(r.get("stars") or 0),
                r["id"],
            )
        )
    return repos


def get_repo(repo_id, lab_root=None):
    cat = load_catalog(lab_root)
    key = (repo_id or "").strip().lower()
    for r in cat.get("repos", []):
        if r.get("id", "").lower() == key or r.get("repo", "").lower() == key:
            return r
    return None


def get_laws(lab_root=None):
    cat = load_catalog(lab_root)
    return cat.get("craft_principles", {})
