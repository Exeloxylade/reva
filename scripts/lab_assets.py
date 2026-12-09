#!/usr/bin/env python3
"""Three.js 3D Asset Search, Direct Download, Local Vault & glTF/GLB Inspector for REVA Lab.

Maintains `<lab>/assets/catalog.json` across four asset buckets:
  - models3d/   (.glb / .gltf + .bin + textures)
  - textures/   (PBR sets: diffuse.jpg, nor_gl.jpg, rough.jpg, metal.jpg, ao.jpg, arm.jpg)
  - hdri/       (.hdr / .exr environment lighting maps)
  - characters/ (2.5D / 3D character rigs)

Zero-key providers supported out of the box:
  - local             Local indexed vault (`lab/assets/catalog.json`)
  - polyhaven         CC0 3D models, PBR textures, and HDRIs (api.polyhaven.com)
  - ambientcg         CC0 PBR textures and HDRIs (ambientcg.com/api/v2/full_json)
  - khronos           Khronos glTF-Sample-Assets (.glb)
  - threejs-examples  Three.js official example .glb models (rigged characters, vehicles, scenes)
  - nasa3d            NASA 3D Resources Public Domain .glb models (spacecraft, rovers, rockets)
  - sketchfab         Downloadable 3D model search (direct .glb download with SKETCHFAB_API_TOKEN)

Optional API-key providers:
  - polypizza         Low-poly stylized CC0/CC-BY .glb library (requires POLYPIZZA_API_KEY)
"""
import datetime
import io
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import zipfile

try:
    from . import _common as C
except ImportError:
    import _common as C

_USER_AGENT = "REVA-Assets/1.0 (https://github.com/Exeloxylade/REVA)"
_CACHE_TTL_SEC = 24 * 3600

VALID_KINDS = ("all", "model", "texture", "hdri", "character")
VALID_PROVIDERS = (
    "all",
    "local",
    "polyhaven",
    "ambientcg",
    "khronos",
    "threejs-examples",
    "nasa3d",
    "sketchfab",
    "polypizza",
)

_KIND_SUBDIR = {
    "model": "models3d",
    "texture": "textures",
    "hdri": "hdri",
    "character": "characters",
}

_STOPWORDS = {
    "a", "an", "the", "of", "for", "and", "or", "with", "in", "on", "to", "3d", "model", "asset", "threejs",
}


def _now_iso():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def _slug(text, max_len=64):
    s = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(text or "")).strip("_").lower()
    return (s[:max_len].strip("_")) or "asset"


def _tokens(text):
    return [
        t for t in re.findall(r"[a-z0-9]+", str(text or "").lower())
        if len(t) >= 2 and t not in _STOPWORDS
    ]


def _dedupe_str(seq):
    out = []
    seen = set()
    for item in seq or []:
        s = str(item or "").strip()
        if not s:
            continue
        k = s.lower()
        if k not in seen:
            seen.add(k)
            out.append(s)
    return out


def _read_json(path):
    if path and os.path.isfile(path):
        with open(path, encoding="utf-8-sig") as fp:
            return json.load(fp)
    return None


def _write_json(path, data):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fp:
        json.dump(data, fp, indent=2, ensure_ascii=False)
        fp.write("\n")


def assets_root(lab_root=None):
    """Return `<lab>/assets` directory."""
    return os.path.join(C.lab_dir(lab_root), "assets")


def catalog_path(lab_root=None):
    """Return `<lab>/assets/catalog.json` path."""
    return os.path.join(assets_root(lab_root), "catalog.json")


def cache_dir(lab_root=None):
    """Return `<lab>/assets/.cache` directory."""
    return os.path.join(assets_root(lab_root), ".cache")


def previews_dir(lab_root=None):
    """Return `<lab>/assets/.previews` directory."""
    return os.path.join(assets_root(lab_root), ".previews")


def _http_get_bytes(url, headers=None, timeout=20, max_bytes=120 * 1024 * 1024):
    hdrs = {"User-Agent": _USER_AGENT}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        chunks = []
        total = 0
        while True:
            blk = resp.read(65536)
            if not blk:
                break
            total += len(blk)
            if max_bytes and total > max_bytes:
                raise ValueError(f"download exceeded {max_bytes // (1024 * 1024)} MB limit: {url}")
            chunks.append(blk)
    return b"".join(chunks)


def _http_get_json(url, headers=None, timeout=15):
    raw = _http_get_bytes(url, headers=headers, timeout=timeout, max_bytes=25 * 1024 * 1024)
    return json.loads(raw.decode("utf-8", errors="replace"))


def _cached_json(cache_name, url, *, lab_root=None, ttl=_CACHE_TTL_SEC, headers=None, timeout=15):
    cpath = os.path.join(cache_dir(lab_root), f"{cache_name}.json")
    if os.path.isfile(cpath):
        try:
            age = time.time() - os.path.getmtime(cpath)
            if age < ttl:
                data = _read_json(cpath)
                if data is not None:
                    return data
        except OSError:
            pass
    data = _http_get_json(url, headers=headers, timeout=timeout)
    try:
        _write_json(cpath, data)
    except OSError:
        pass
    return data


def _download_file(url, dst_path, *, headers=None, timeout=45):
    os.makedirs(os.path.dirname(os.path.abspath(dst_path)), exist_ok=True)
    raw = _http_get_bytes(url, headers=headers, timeout=timeout)
    with open(dst_path, "wb") as fp:
        fp.write(raw)
    return len(raw)


def _dir_size_kb(path):
    if os.path.isfile(path):
        return round(os.path.getsize(path) / 1024.0, 1)
    total = 0
    for root, _, files in os.walk(path):
        for fn in files:
            try:
                total += os.path.getsize(os.path.join(root, fn))
            except OSError:
                pass
    return round(total / 1024.0, 1)


# ---------------------------------------------------------------------------
# Pure-Python glTF / GLB Inspector (bounds, polycount, nodes, animations)
# ---------------------------------------------------------------------------

def _mat4_identity():
    return [
        1.0, 0.0, 0.0, 0.0,
        0.0, 1.0, 0.0, 0.0,
        0.0, 0.0, 1.0, 0.0,
        0.0, 0.0, 0.0, 1.0,
    ]


def _mat4_mul(a, b):
    # Column-major 4x4 matrix multiply (glTF convention)
    out = [0.0] * 16
    for col in range(4):
        for row in range(4):
            out[col * 4 + row] = (
                a[0 * 4 + row] * b[col * 4 + 0]
                + a[1 * 4 + row] * b[col * 4 + 1]
                + a[2 * 4 + row] * b[col * 4 + 2]
                + a[3 * 4 + row] * b[col * 4 + 3]
            )
    return out


def _mat4_from_trs(t, q, s):
    tx, ty, tz = t
    qx, qy, qz, qw = q
    sx, sy, sz = s
    x2, y2, z2 = qx + qx, qy + qy, qz + qz
    xx, xy, xz = qx * x2, qx * y2, qx * z2
    yy, yz, zz = qy * y2, qy * z2, qz * z2
    wx, wy, wz = qw * x2, qw * y2, qw * z2
    return [
        (1.0 - (yy + zz)) * sx, (xy + wz) * sx, (xz - wy) * sx, 0.0,
        (xy - wz) * sy, (1.0 - (xx + zz)) * sy, (yz + wx) * sy, 0.0,
        (xz + wy) * sz, (yz - wx) * sz, (1.0 - (xx + yy)) * sz, 0.0,
        tx, ty, tz, 1.0,
    ]


def _node_local_matrix(node):
    if isinstance(node.get("matrix"), list) and len(node["matrix"]) == 16:
        return [float(x) for x in node["matrix"]]
    t = node.get("translation") or [0.0, 0.0, 0.0]
    q = node.get("rotation") or [0.0, 0.0, 0.0, 1.0]
    s = node.get("scale") or [1.0, 1.0, 1.0]
    return _mat4_from_trs(
        [float(x) for x in t[:3]],
        [float(x) for x in q[:4]],
        [float(x) for x in s[:3]],
    )


def _transform_point(m, p):
    x, y, z = p
    return (
        m[0] * x + m[4] * y + m[8] * z + m[12],
        m[1] * x + m[5] * y + m[9] * z + m[13],
        m[2] * x + m[6] * y + m[10] * z + m[14],
    )


def _read_gltf_json(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".gltf":
        with open(path, encoding="utf-8-sig") as fp:
            return json.load(fp)
    if ext == ".glb":
        with open(path, "rb") as fp:
            hdr = fp.read(12)
            if len(hdr) < 12:
                raise ValueError("truncated GLB header")
            magic, version, _length = struct.unpack("<4sII", hdr)
            if magic != b"glTF":
                raise ValueError(f"invalid GLB magic {magic!r}")
            while True:
                chdr = fp.read(8)
                if len(chdr) < 8:
                    break
                clen, ctype = struct.unpack("<II", chdr)
                cdata = fp.read(clen)
                if ctype == 0x4E4F534A:  # JSON
                    return json.loads(cdata.decode("utf-8", errors="replace"))
        raise ValueError("GLB missing JSON chunk")
    raise ValueError(f"unsupported 3D format: {ext}")


def inspect_gltf_file(path):
    """Extract pure-Python geometry, bounds, node, material, and animation metadata from a .glb or .gltf file."""
    doc = _read_gltf_json(path)
    meshes = doc.get("meshes") or []
    nodes = doc.get("nodes") or []
    accessors = doc.get("accessors") or []
    materials = doc.get("materials") or []
    animations = doc.get("animations") or []
    scenes = doc.get("scenes") or []

    # Compute world transforms for all scene nodes
    world_mats = {}
    roots = []
    if scenes:
        sc_idx = int(doc.get("scene", 0) or 0)
        sc = scenes[sc_idx] if 0 <= sc_idx < len(scenes) else scenes[0]
        roots = list(sc.get("nodes") or [])
    if not roots and nodes:
        child_set = {c for n in nodes for c in (n.get("children") or [])}
        roots = [i for i in range(len(nodes)) if i not in child_set]

    def _walk(idx, parent_m):
        if idx in world_mats or not (0 <= idx < len(nodes)):
            return
        nd = nodes[idx]
        wm = _mat4_mul(parent_m, _node_local_matrix(nd))
        world_mats[idx] = wm
        for ch in nd.get("children") or []:
            _walk(ch, wm)

    ident = _mat4_identity()
    for r_idx in roots:
        _walk(r_idx, ident)

    # Bounding box across all mesh instances (or raw meshes if no scene nodes)
    bmin = [math.inf, math.inf, math.inf]
    bmax = [-math.inf, -math.inf, -math.inf]
    vertices = 0
    triangles = 0

    def _accum_mesh(mesh_idx, wm):
        nonlocal vertices, triangles
        if not (0 <= mesh_idx < len(meshes)):
            return
        mesh = meshes[mesh_idx]
        for prim in mesh.get("primitives") or []:
            attrs = prim.get("attributes") or {}
            pos_idx = attrs.get("POSITION")
            mode = int(prim.get("mode", 4))  # 4 = TRIANGLES
            vcount = 0
            if isinstance(pos_idx, int) and 0 <= pos_idx < len(accessors):
                acc = accessors[pos_idx]
                vcount = int(acc.get("count") or 0)
                vertices += vcount
                amin = acc.get("min")
                amax = acc.get("max")
                if isinstance(amin, list) and isinstance(amax, list) and len(amin) >= 3 and len(amax) >= 3:
                    for cx in (float(amin[0]), float(amax[0])):
                        for cy in (float(amin[1]), float(amax[1])):
                            for cz in (float(amin[2]), float(amax[2])):
                                wx, wy, wz = _transform_point(wm, (cx, cy, cz))
                                bmin[0] = min(bmin[0], wx)
                                bmin[1] = min(bmin[1], wy)
                                bmin[2] = min(bmin[2], wz)
                                bmax[0] = max(bmax[0], wx)
                                bmax[1] = max(bmax[1], wy)
                                bmax[2] = max(bmax[2], wz)
            ind_idx = prim.get("indices")
            icount = vcount
            if isinstance(ind_idx, int) and 0 <= ind_idx < len(accessors):
                icount = int(accessors[ind_idx].get("count") or 0)
            if mode == 4:
                triangles += icount // 3
            elif mode in (5, 6) and icount >= 3:
                triangles += icount - 2

    mesh_instanced = False
    for n_idx, wm in world_mats.items():
        m_idx = nodes[n_idx].get("mesh")
        if isinstance(m_idx, int):
            mesh_instanced = True
            _accum_mesh(m_idx, wm)
    if not mesh_instanced:
        for m_idx in range(len(meshes)):
            _accum_mesh(m_idx, ident)

    has_bounds = all(math.isfinite(v) for v in bmin + bmax)
    if has_bounds:
        bounds_min = [round(v, 4) for v in bmin]
        bounds_max = [round(v, 4) for v in bmax]
        size_m = [round(bmax[i] - bmin[i], 4) for i in range(3)]
    else:
        bounds_min = None
        bounds_max = None
        size_m = None

    node_names = _dedupe_str([n.get("name") for n in nodes if n.get("name")])[:40]
    mesh_names = _dedupe_str([m.get("name") for m in meshes if m.get("name")])[:40]
    anim_names = _dedupe_str([a.get("name") or f"clip_{i}" for i, a in enumerate(animations)])
    alpha_modes = _dedupe_str([m.get("alphaMode") for m in materials if m.get("alphaMode") and m.get("alphaMode") != "OPAQUE"])
    extensions = list(doc.get("extensionsUsed") or [])

    return {
        "format": os.path.splitext(path)[1].lower().lstrip("."),
        "generator": (doc.get("asset") or {}).get("generator") or "",
        "vertices": vertices,
        "triangles": triangles,
        "mesh_count": len(meshes),
        "material_count": len(materials),
        "node_names": node_names,
        "mesh_names": mesh_names,
        "animations": anim_names,
        "alpha_modes": alpha_modes,
        "extensions_used": extensions,
        "bounds_min": bounds_min,
        "bounds_max": bounds_max,
        "size_m": size_m,
    }


# ---------------------------------------------------------------------------
# Local Vault Catalog (`lab/assets/catalog.json`)
# ---------------------------------------------------------------------------

def load_catalog(lab_root=None):
    """Load `<lab>/assets/catalog.json` or return an empty catalog structure."""
    data = _read_json(catalog_path(lab_root))
    if isinstance(data, dict) and isinstance(data.get("assets"), list):
        return data
    return {
        "schema": "reva-threejs-assets",
        "version": 1,
        "updated_at": _now_iso(),
        "assets": [],
    }


def save_catalog(cat, lab_root=None):
    cat["schema"] = "reva-threejs-assets"
    cat["version"] = 1
    cat["updated_at"] = _now_iso()
    cat["assets"] = sorted(cat.get("assets") or [], key=lambda x: (x.get("kind", ""), x.get("id", "")))
    _write_json(catalog_path(lab_root), cat)
    return cat


def _rel_asset_path(abs_path, lab_root=None):
    return os.path.relpath(os.path.abspath(abs_path), assets_root(lab_root)).replace("\\", "/")


def _find_pbr_maps(folder_abs, lab_root=None):
    """Map texture files inside a PBR folder to canonical Three.js slots."""
    slots = {}
    try:
        files = sorted(os.listdir(folder_abs))
    except OSError:
        return slots
    for fn in files:
        full = os.path.join(folder_abs, fn)
        if not os.path.isfile(full):
            continue
        ext = os.path.splitext(fn)[1].lower()
        if ext not in (".jpg", ".jpeg", ".png", ".webp", ".exr"):
            continue
        low = fn.lower()
        rel = _rel_asset_path(full, lab_root)
        if any(k in low for k in ("diffuse", "_diff", "_color", "albedo", "basecolor")) and "map" not in slots:
            slots["map"] = rel
        elif any(k in low for k in ("nor_gl", "normalgl", "normal_gl", "normal")) and "nor_dx" not in low and "normaldx" not in low and "normalMap" not in slots:
            slots["normalMap"] = rel
        elif ("rough" in low) and "roughnessMap" not in slots:
            slots["roughnessMap"] = rel
        elif ("metal" in low) and "metalnessMap" not in slots:
            slots["metalnessMap"] = rel
        elif ("_arm" in low or low.startswith("arm.")) and "armMap" not in slots:
            slots["armMap"] = rel
        elif ("ambientocclusion" in low or "_ao" in low or low.startswith("ao.")) and "aoMap" not in slots:
            slots["aoMap"] = rel
        elif ("disp" in low or "height" in low) and "displacementMap" not in slots:
            slots["displacementMap"] = rel
    return slots


def scan_local_assets(lab_root=None, *, save=True):
    """Scan `<lab>/assets/{models3d,textures,hdri,characters}` and sync `<lab>/assets/catalog.json`."""
    aroot = assets_root(lab_root)
    existing = load_catalog(lab_root)
    by_id = {a["id"]: dict(a) for a in existing.get("assets") or [] if a.get("id")}
    discovered = {}

    def _merge(asset_id, base):
        prev = by_id.get(asset_id) or {}
        merged = dict(prev)
        merged.update(base)
        # Preserve rich tags/provenance if previously saved
        tags = _dedupe_str((prev.get("tags") or []) + (base.get("tags") or []))
        merged["tags"] = tags
        for keep in ("provider", "provider_id", "license", "source_url", "author", "preview_url", "preview_local"):
            if prev.get(keep) and not base.get(keep):
                merged[keep] = prev[keep]
        if not merged.get("provider"):
            merged["provider"] = "local"
        if not merged.get("license"):
            merged["license"] = "CC0 / local (verify)"
        # Check if local rendered preview exists
        p_png = os.path.join(previews_dir(lab_root), f"{_slug(asset_id)}.png")
        if os.path.isfile(p_png):
            merged["preview_local"] = _rel_asset_path(p_png, lab_root)
        discovered[asset_id] = merged

    # 1. Models3D (.glb / .gltf)
    m_root = os.path.join(aroot, "models3d")
    if os.path.isdir(m_root):
        for root_dir, dirs, files in os.walk(m_root):
            dirs[:] = [d for d in sorted(dirs) if not d.startswith(".")]
            model_files = [f for f in sorted(files) if os.path.splitext(f)[1].lower() in (".glb", ".gltf")]
            if not model_files:
                continue
            rel_dir = os.path.relpath(root_dir, m_root).replace("\\", "/")
            for mf in model_files:
                abs_f = os.path.join(root_dir, mf)
                stem = os.path.splitext(mf)[0]
                # Clean ID: use folder name when 1 model lives in its own folder (e.g. barrel_01/barrel_01.gltf -> barrel_01)
                if rel_dir != "." and len(model_files) == 1 and _slug(os.path.basename(root_dir)) == _slug(stem):
                    aid = _slug(rel_dir)
                elif rel_dir != "." and len(model_files) == 1:
                    aid = _slug(rel_dir)
                else:
                    aid = _slug(stem if rel_dir == "." else f"{rel_dir}_{stem}")
                try:
                    meta = inspect_gltf_file(abs_f)
                except Exception as exc:
                    meta = {"format": os.path.splitext(mf)[1].lower().lstrip("."), "inspect_error": str(exc)}
                size_target = root_dir if (rel_dir != "." and len(model_files) == 1) else abs_f
                auto_tags = _dedupe_str(
                    _tokens(aid) + _tokens(stem) + _tokens(" ".join(meta.get("node_names") or [])[:120])
                )
                _merge(aid, {
                    "id": aid,
                    "name": stem.replace("_", " ").replace("-", " ").title(),
                    "kind": "model",
                    "path": _rel_asset_path(abs_f, lab_root),
                    "dir": _rel_asset_path(root_dir, lab_root),
                    "file_size_kb": _dir_size_kb(size_target),
                    "tags": auto_tags,
                    "gltf": meta,
                })

    # 2. PBR Textures
    t_root = os.path.join(aroot, "textures")
    if os.path.isdir(t_root):
        for entry in sorted(os.listdir(t_root)):
            if entry.startswith("."):
                continue
            full = os.path.join(t_root, entry)
            if not os.path.isdir(full):
                continue
            maps = _find_pbr_maps(full, lab_root)
            if not maps:
                continue
            aid = f"tex_{_slug(entry)}" if _slug(entry) in discovered else _slug(entry)
            _merge(aid, {
                "id": aid,
                "name": entry.replace("_", " ").replace("-", " ").title(),
                "kind": "texture",
                "path": _rel_asset_path(full, lab_root),
                "maps": maps,
                "file_size_kb": _dir_size_kb(full),
                "tags": _dedupe_str(["pbr", "texture", "material"] + _tokens(entry)),
            })

    # 3. HDRIs
    h_root = os.path.join(aroot, "hdri")
    if os.path.isdir(h_root):
        for fn in sorted(os.listdir(h_root)):
            if fn.startswith("."):
                continue
            ext = os.path.splitext(fn)[1].lower()
            if ext not in (".hdr", ".exr"):
                continue
            abs_f = os.path.join(h_root, fn)
            stem = os.path.splitext(fn)[0]
            aid = _slug(stem)
            if aid in discovered:
                aid = f"hdri_{aid}"
            _merge(aid, {
                "id": aid,
                "name": stem.replace("_", " ").replace("-", " ").title(),
                "kind": "hdri",
                "path": _rel_asset_path(abs_f, lab_root),
                "format": ext.lstrip("."),
                "file_size_kb": _dir_size_kb(abs_f),
                "tags": _dedupe_str(["hdri", "environment", "lighting", "sky"] + _tokens(stem)),
            })

    # 4. Characters
    c_root = os.path.join(aroot, "characters")
    if os.path.isdir(c_root):
        for entry in sorted(os.listdir(c_root)):
            if entry.startswith("."):
                continue
            full = os.path.join(c_root, entry)
            if not os.path.isdir(full):
                continue
            aid = _slug(entry)
            if aid in discovered:
                aid = f"char_{aid}"
            _merge(aid, {
                "id": aid,
                "name": entry.replace("_", " ").replace("-", " ").title(),
                "kind": "character",
                "path": _rel_asset_path(full, lab_root),
                "file_size_kb": _dir_size_kb(full),
                "tags": _dedupe_str(["character", "rig"] + _tokens(entry)),
            })

    cat = {
        "schema": "reva-threejs-assets",
        "version": 1,
        "updated_at": _now_iso(),
        "assets": list(discovered.values()),
    }
    if save:
        save_catalog(cat, lab_root)
    return cat


def upsert_catalog_entry(entry, lab_root=None):
    """Insert or update a single asset entry in `<lab>/assets/catalog.json`."""
    cat = load_catalog(lab_root)
    assets = [a for a in cat.get("assets") or [] if a.get("id") != entry["id"]]
    assets.append(entry)
    cat["assets"] = assets
    return save_catalog(cat, lab_root)


def get_local_asset(asset_id, lab_root=None):
    """Look up a local asset by exact ID or suffix/path match."""
    cat = load_catalog(lab_root)
    if not cat.get("assets") and os.path.isdir(assets_root(lab_root)):
        cat = scan_local_assets(lab_root, save=True)
    key = str(asset_id or "").strip().lower()
    for a in cat.get("assets") or []:
        if (a.get("id") or "").lower() == key:
            return a
    # Fallback: match without tex_/hdri_ prefix or by slug
    skey = _slug(key)
    for a in cat.get("assets") or []:
        if _slug(a.get("id")) == skey or _slug(a.get("provider_id")) == skey:
            return a
    return None


# ---------------------------------------------------------------------------
# Search Scoring Helper
# ---------------------------------------------------------------------------

def _score_match(query_tokens, hay_name, hay_tags=""):
    if not query_tokens:
        return 1.0
    name_low = str(hay_name or "").lower()
    tags_low = str(hay_tags or "").lower()
    combined = f"{name_low} {tags_low}"
    score = 0.0
    for tok in query_tokens:
        if re.search(rf"\b{re.escape(tok)}\b", name_low):
            score += 4.0
        elif tok in name_low:
            score += 2.5
        elif re.search(rf"\b{re.escape(tok)}\b", tags_low):
            score += 2.0
        elif tok in combined:
            score += 1.0
    return score


# ---------------------------------------------------------------------------
# Providers: Local + Poly Haven + ambientCG + Khronos + Three.js + NASA + Sketchfab + Poly Pizza
# ---------------------------------------------------------------------------

def _search_local(query, kind="all", limit=10, lab_root=None):
    cat = load_catalog(lab_root)
    if not cat.get("assets") and os.path.isdir(assets_root(lab_root)):
        cat = scan_local_assets(lab_root, save=True)
    qtoks = _tokens(query)
    hits = []
    for a in cat.get("assets") or []:
        if kind != "all" and a.get("kind") != kind:
            continue
        hay_tags = " ".join(a.get("tags") or []) + " " + " ".join((a.get("gltf") or {}).get("node_names") or [])
        sc = _score_match(qtoks, f"{a.get('id', '')} {a.get('name', '')}", hay_tags)
        if qtoks and sc <= 0:
            continue
        gltf = a.get("gltf") or {}
        dims = gltf.get("size_m")
        dim_txt = f"{dims[0]:.2f}x{dims[1]:.2f}x{dims[2]:.2f}m" if dims else ""
        tris = gltf.get("triangles")
        info_parts = [p for p in (dim_txt, f"{tris} tris" if tris else "", f"{a.get('file_size_kb', '?')} KB") if p]
        hits.append({
            "ref": f"local:{a['id']}",
            "provider": "local",
            "provider_id": a["id"],
            "kind": a.get("kind") or "model",
            "name": a.get("name") or a["id"],
            "license": a.get("license") or "local",
            "downloadable": True,
            "local_path": a.get("path") or "",
            "url": a.get("source_url") or "",
            "thumbnail": a.get("preview_local") or a.get("preview_url") or "",
            "tags": (a.get("tags") or [])[:8],
            "summary": " | ".join(info_parts),
            "_score": sc + 10.0,  # boost local cache hits slightly when merged
        })
    hits.sort(key=lambda x: (-x["_score"], x["name"]))
    return hits[:limit]


def _search_polyhaven(query, kind="all", limit=8, lab_root=None):
    ph_map = {
        "model": ("models", "model"),
        "texture": ("textures", "texture"),
        "hdri": ("hdris", "hdri"),
    }
    types = list(ph_map.values()) if kind == "all" else ([ph_map[kind]] if kind in ph_map else [])
    if not types:
        return []
    qtoks = _tokens(query)
    hits = []
    for ph_t, reva_kind in types:
        try:
            idx = _cached_json(
                f"polyhaven_{ph_t}",
                f"https://api.polyhaven.com/assets?t={ph_t}",
                lab_root=lab_root,
            )
        except Exception:
            continue
        if not isinstance(idx, dict):
            continue
        for asset_id, meta in idx.items():
            if not isinstance(meta, dict):
                continue
            name = meta.get("name") or asset_id
            cats = meta.get("categories") or []
            tags = meta.get("tags") or []
            sc = _score_match(qtoks, f"{asset_id} {name}", " ".join(cats + tags))
            if qtoks and sc <= 0:
                continue
            pop = math.log10(max(10, int(meta.get("download_count") or 10))) * 0.25
            hits.append({
                "ref": f"polyhaven:{reva_kind}:{asset_id}",
                "provider": "polyhaven",
                "provider_id": asset_id,
                "kind": reva_kind,
                "name": name,
                "license": "CC0",
                "downloadable": True,
                "local_path": "",
                "url": f"https://polyhaven.com/a/{asset_id}",
                "thumbnail": f"https://cdn.polyhaven.com/asset_img/thumbs/{asset_id}.png?height=256",
                "tags": _dedupe_str(cats + tags)[:8],
                "summary": f"CC0 Poly Haven {reva_kind} ({', '.join(cats[:3])})",
                "_score": sc + pop,
            })
    hits.sort(key=lambda x: (-x["_score"], x["name"]))
    return hits[:limit]


def _search_ambientcg(query, kind="all", limit=6, lab_root=None):
    if kind not in ("all", "texture", "hdri", "model"):
        return []
    type_filter = {
        "texture": "Material",
        "hdri": "HDRI",
        "model": "3DModel",
    }.get(kind, "")
    params = {
        "q": query or "",
        "include": "downloadData,previewImage",
        "limit": str(min(max(limit, 4), 12)),
        "sort": "Popular",
    }
    if type_filter:
        params["type"] = type_filter
    url = "https://ambientcg.com/api/v2/full_json?" + urllib.parse.urlencode(params)
    try:
        data = _http_get_json(url, timeout=12)
    except Exception:
        return []
    hits = []
    for fa in (data or {}).get("foundAssets") or []:
        aid = fa.get("assetId") or ""
        if not aid:
            continue
        dtype = (fa.get("dataType") or "").lower()
        if "hdri" in dtype:
            rk = "hdri"
        elif "model" in dtype:
            rk = "model"
        else:
            rk = "texture"
        if kind != "all" and rk != kind:
            continue
        prev = fa.get("previewImage") or {}
        thumb = prev.get("256-JPG-FFFFFF") or prev.get("256-PNG") or (next(iter(prev.values()), "") if isinstance(prev, dict) else "")
        hits.append({
            "ref": f"ambientcg:{rk}:{aid}",
            "provider": "ambientcg",
            "provider_id": aid,
            "kind": rk,
            "name": fa.get("displayName") or aid,
            "license": "CC0",
            "downloadable": True,
            "local_path": "",
            "url": fa.get("shortLink") or f"https://ambientcg.com/view?id={aid}",
            "thumbnail": thumb,
            "tags": _dedupe_str((fa.get("tags") or []) + [fa.get("displayCategory") or ""])[:8],
            "summary": f"CC0 ambientCG {fa.get('dataType') or rk} ({fa.get('displayCategory') or ''})",
            "_score": 3.0,
        })
    return hits[:limit]


def _search_khronos(query, kind="all", limit=6, lab_root=None):
    if kind not in ("all", "model"):
        return []
    try:
        idx = _cached_json(
            "khronos_gltf_samples",
            "https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/model-index.json",
            lab_root=lab_root,
        )
    except Exception:
        return []
    if not isinstance(idx, list):
        return []
    qtoks = _tokens(query)
    hits = []
    for item in idx:
        name = item.get("name") or ""
        variants = item.get("variants") or {}
        if not name or ("glTF-Binary" not in variants and "glTF" not in variants):
            continue
        label = item.get("label") or name
        tags = item.get("tags") or []
        sc = _score_match(qtoks, f"{name} {label}", " ".join(tags))
        if qtoks and sc <= 0:
            continue
        shot = item.get("screenshot") or ""
        thumb = f"https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/{urllib.parse.quote(name)}/{shot}" if shot else ""
        hits.append({
            "ref": f"khronos:model:{name}",
            "provider": "khronos",
            "provider_id": name,
            "kind": "model",
            "name": label,
            "license": "CC0 / CC-BY (Khronos glTF-Sample-Assets)",
            "downloadable": True,
            "local_path": "",
            "url": f"https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/{urllib.parse.quote(name)}",
            "thumbnail": thumb,
            "tags": _dedupe_str(["gltf", "sample"] + tags)[:8],
            "summary": f"Khronos verified glTF sample ({', '.join(variants.keys())})",
            "_score": sc + 0.5,
        })
    hits.sort(key=lambda x: (-x["_score"], x["name"]))
    return hits[:limit]


def _search_threejs_examples(query, kind="all", limit=6, lab_root=None):
    if kind not in ("all", "model"):
        return []
    try:
        tree = _cached_json(
            "threejs_examples_gltf",
            "https://api.github.com/repos/mrdoob/three.js/git/trees/dev?recursive=1",
            lab_root=lab_root,
            timeout=20,
        )
    except Exception:
        # Fallback to direct folder listing (smaller response)
        try:
            items = _cached_json(
                "threejs_examples_gltf_dir",
                "https://api.github.com/repos/mrdoob/three.js/contents/examples/models/gltf?ref=dev",
                lab_root=lab_root,
            )
            tree = {"tree": [{"path": f"examples/models/gltf/{it['name']}", "type": "blob"} for it in (items or []) if isinstance(it, dict) and str(it.get("name", "")).lower().endswith(".glb")]}
        except Exception:
            return []
    qtoks = _tokens(query)
    hits = []
    for node in (tree or {}).get("tree") or []:
        p = node.get("path") or ""
        if not p.startswith("examples/models/gltf/") or not p.lower().endswith(".glb"):
            continue
        rel = p[len("examples/models/gltf/"):]
        stem = os.path.splitext(os.path.basename(rel))[0]
        # Split CamelCase for better search matching (e.g. RobotExpressive -> robot expressive)
        spaced = re.sub(r"([a-z])([A-Z])", r"\1 \2", stem)
        sc = _score_match(qtoks, f"{stem} {spaced}", rel.replace("/", " "))
        if qtoks and sc <= 0:
            continue
        hits.append({
            "ref": f"threejs-examples:model:{rel}",
            "provider": "threejs-examples",
            "provider_id": rel,
            "kind": "model",
            "name": spaced,
            "license": "MIT / CC0 (Three.js examples)",
            "downloadable": True,
            "local_path": "",
            "url": f"https://github.com/mrdoob/three.js/blob/dev/{p}",
            "thumbnail": "",
            "tags": _dedupe_str(["threejs", "glb"] + _tokens(spaced))[:8],
            "summary": f"Three.js official example GLB ({rel})",
            "_score": sc + 0.4,
        })
    hits.sort(key=lambda x: (-x["_score"], x["name"]))
    return hits[:limit]


def _search_nasa3d(query, kind="all", limit=6, lab_root=None):
    if kind not in ("all", "model"):
        return []
    try:
        tree = _cached_json(
            "nasa3d_tree",
            "https://api.github.com/repos/nasa/NASA-3D-Resources/git/trees/master?recursive=1",
            lab_root=lab_root,
            timeout=20,
        )
    except Exception:
        return []
    qtoks = _tokens(query)
    hits = []
    for node in (tree or {}).get("tree") or []:
        p = node.get("path") or ""
        if not p.lower().endswith(".glb"):
            continue
        stem = os.path.splitext(os.path.basename(p))[0]
        folder = os.path.basename(os.path.dirname(p))
        sc = _score_match(qtoks, f"{stem} {folder}", p.replace("/", " "))
        if qtoks and sc <= 0:
            continue
        hits.append({
            "ref": f"nasa3d:model:{p}",
            "provider": "nasa3d",
            "provider_id": p,
            "kind": "model",
            "name": stem.replace("_", " ").replace("-", " "),
            "license": "Public Domain (NASA)",
            "downloadable": True,
            "local_path": "",
            "url": f"https://github.com/nasa/NASA-3D-Resources/blob/master/{urllib.parse.quote(p)}",
            "thumbnail": "",
            "tags": _dedupe_str(["nasa", "space", "glb"] + _tokens(f"{stem} {folder}"))[:8],
            "summary": f"NASA Public Domain GLB ({p})",
            "_score": sc + 0.3,
        })
    hits.sort(key=lambda x: (-x["_score"], x["name"]))
    return hits[:limit]


def _search_sketchfab(query, kind="all", limit=6, lab_root=None):
    if kind not in ("all", "model") or not query:
        return []
    has_token = bool((os.environ.get("SKETCHFAB_API_TOKEN") or "").strip())
    u = f"https://api.sketchfab.com/v3/search?type=models&downloadable=true&q={urllib.parse.quote(query)}&count={min(max(limit, 3), 10)}"
    try:
        sf = _http_get_json(u, timeout=12)
    except Exception:
        return []
    hits = []
    for m in (sf or {}).get("results") or []:
        uid = m.get("uid") or ""
        if not uid:
            continue
        lic = (m.get("license") or {}).get("label") or "Sketchfab downloadable"
        thumbs = ((m.get("thumbnails") or {}).get("images") or [])
        thumb = thumbs[0].get("url", "") if thumbs else ""
        tags = [t.get("name") for t in (m.get("tags") or []) if isinstance(t, dict) and t.get("name")]
        verts = m.get("vertexCount", "?")
        faces = m.get("faceCount", "?")
        dl_note = "direct GLB via SKETCHFAB_API_TOKEN" if has_token else "set SKETCHFAB_API_TOKEN for auto-pull"
        hits.append({
            "ref": f"sketchfab:model:{uid}",
            "provider": "sketchfab",
            "provider_id": uid,
            "kind": "model",
            "name": m.get("name") or uid,
            "license": lic,
            "downloadable": has_token,
            "local_path": "",
            "url": m.get("viewerUrl") or f"https://sketchfab.com/3d-models/{uid}",
            "thumbnail": thumb,
            "tags": _dedupe_str(tags)[:8],
            "summary": f"verts={verts} faces={faces} ({dl_note})",
            "_score": 2.0,
        })
    return hits[:limit]


def _search_polypizza(query, kind="all", limit=6, lab_root=None):
    key = (os.environ.get("POLYPIZZA_API_KEY") or "").strip()
    if kind not in ("all", "model") or not key or not query:
        return []
    u = f"https://api.poly.pizza/v1.1/search/{urllib.parse.quote(query)}?Limit={min(max(limit, 4), 12)}"
    try:
        data = _http_get_json(u, headers={"x-auth-token": key}, timeout=12)
    except Exception:
        return []
    hits = []
    for r in (data or {}).get("results") or []:
        aid = r.get("ID") or ""
        if not aid:
            continue
        hits.append({
            "ref": f"polypizza:model:{aid}",
            "provider": "polypizza",
            "provider_id": aid,
            "kind": "model",
            "name": r.get("Title") or aid,
            "license": r.get("Licence") or "CC-BY / CC0 (Poly Pizza)",
            "downloadable": bool(r.get("Download")),
            "download_url": r.get("Download") or "",
            "local_path": "",
            "url": f"https://poly.pizza/m/{aid}",
            "thumbnail": r.get("Thumbnail") or "",
            "tags": _dedupe_str([r.get("Category") or ""] + (r.get("Tags") or []))[:8],
            "summary": f"Low-poly GLB by {r.get('Auth', 'Poly Pizza')} ({r.get('Tri Count', '?')} tris)",
            "_score": 2.8,
        })
    return hits[:limit]


def search_assets(query="", *, kind="all", provider="all", limit=10, lab_root=None):
    """Search local vault first, then open Three.js-ready 3D asset providers."""
    clean_kind = (kind or "all").strip().lower()
    if clean_kind not in VALID_KINDS:
        raise ValueError(f"unsupported kind {kind!r}; choose from {', '.join(VALID_KINDS)}")
    clean_prov = (provider or "all").strip().lower()
    if clean_prov not in VALID_PROVIDERS:
        raise ValueError(f"unsupported provider {provider!r}; choose from {', '.join(VALID_PROVIDERS)}")

    provider_fns = {
        "local": _search_local,
        "polyhaven": _search_polyhaven,
        "ambientcg": _search_ambientcg,
        "khronos": _search_khronos,
        "threejs-examples": _search_threejs_examples,
        "nasa3d": _search_nasa3d,
        "sketchfab": _search_sketchfab,
        "polypizza": _search_polypizza,
    }
    if clean_prov == "all":
        order = ["local", "polyhaven", "ambientcg", "khronos", "threejs-examples", "nasa3d", "polypizza", "sketchfab"]
        per = max(3, min(limit, 6))
    else:
        order = [clean_prov]
        per = limit

    results = []
    errors = []
    for pname in order:
        fn = provider_fns[pname]
        try:
            rows = fn(query, kind=clean_kind, limit=per, lab_root=lab_root)
            results.extend(rows)
        except Exception as exc:
            errors.append(f"{pname}: {exc}")

    # Strip internal score after sorting (keeping local hits at top, then by score)
    results.sort(key=lambda x: (0 if x["provider"] == "local" else 1, -float(x.get("_score") or 0), x.get("name", "")))
    cleaned = []
    for r in results[:limit]:
        item = {k: v for k, v in r.items() if not k.startswith("_")}
        cleaned.append(item)

    return {
        "query": query,
        "kind": clean_kind,
        "provider": clean_prov,
        "count": len(cleaned),
        "results": cleaned,
        "errors": errors,
    }


# ---------------------------------------------------------------------------
# Direct Asset Download & Auto-Indexing (`pull_asset`)
# ---------------------------------------------------------------------------

def _pull_polyhaven(asset_id, kind, *, resolution="1k", lab_root=None):
    files = _http_get_json(f"https://api.polyhaven.com/files/{urllib.parse.quote(asset_id)}", timeout=20)
    info = {}
    try:
        info = _http_get_json(f"https://api.polyhaven.com/info/{urllib.parse.quote(asset_id)}", timeout=15)
    except Exception:
        pass
    aroot = assets_root(lab_root)
    slug = _slug(asset_id)

    # Infer kind if omitted
    if not kind or kind == "all":
        ph_type = info.get("type")
        if ph_type == 0 or "hdri" in files:
            kind = "hdri"
        elif ph_type == 2 or ("gltf" in files and "Diffuse" in files and any(".bin" in k for k in ((files.get("gltf") or {}).get(resolution) or {}).get("gltf", {}).get("include", {}).keys())):
            kind = "model"
        elif ph_type == 1:
            kind = "texture"
        elif "gltf" in files:
            kind = "model"
        else:
            kind = "texture"

    if kind == "hdri":
        hdri_block = files.get("hdri") or {}
        res_key = resolution if resolution in hdri_block else (next(iter(hdri_block.keys()), None))
        if not res_key:
            raise ValueError(f"Poly Haven asset '{asset_id}' has no downloadable HDRI")
        fmt_block = hdri_block[res_key]
        fmt = "hdr" if "hdr" in fmt_block else ("exr" if "exr" in fmt_block else next(iter(fmt_block.keys())))
        url = fmt_block[fmt]["url"]
        dst = os.path.join(aroot, "hdri", f"{slug}_{res_key}.{fmt}")
        _download_file(url, dst)
        entry = {
            "id": f"{slug}_{res_key}",
            "name": info.get("name") or asset_id,
            "kind": "hdri",
            "path": _rel_asset_path(dst, lab_root),
            "format": fmt,
            "file_size_kb": _dir_size_kb(dst),
            "provider": "polyhaven",
            "provider_id": asset_id,
            "license": "CC0",
            "source_url": f"https://polyhaven.com/a/{asset_id}",
            "preview_url": f"https://cdn.polyhaven.com/asset_img/thumbs/{asset_id}.png?height=256",
            "tags": _dedupe_str(["hdri", "environment", "lighting"] + (info.get("categories") or []) + (info.get("tags") or [])),
            "downloaded_at": _now_iso(),
        }
        upsert_catalog_entry(entry, lab_root)
        return entry

    if kind == "texture":
        dst_dir = os.path.join(aroot, "textures", slug)
        os.makedirs(dst_dir, exist_ok=True)
        slot_sources = [
            ("Diffuse", "diffuse"),
            ("nor_gl", "nor_gl"),
            ("Rough", "rough"),
            ("Metal", "metal"),
            ("arm", "arm"),
            ("AO", "ao"),
        ]
        downloaded_any = False
        for ph_key, out_stem in slot_sources:
            block = files.get(ph_key) or {}
            res_key = resolution if resolution in block else ("1k" if "1k" in block else next(iter(block.keys()), None))
            if not res_key:
                continue
            fmt_block = block[res_key]
            fmt = "jpg" if "jpg" in fmt_block else ("png" if "png" in fmt_block else next(iter(fmt_block.keys()), None))
            if not fmt:
                continue
            _download_file(fmt_block[fmt]["url"], os.path.join(dst_dir, f"{out_stem}.{fmt}"))
            downloaded_any = True
        if not downloaded_any:
            raise ValueError(f"Poly Haven texture '{asset_id}' had no downloadable PBR maps")
        maps = _find_pbr_maps(dst_dir, lab_root)
        entry = {
            "id": slug,
            "name": info.get("name") or asset_id,
            "kind": "texture",
            "path": _rel_asset_path(dst_dir, lab_root),
            "maps": maps,
            "file_size_kb": _dir_size_kb(dst_dir),
            "provider": "polyhaven",
            "provider_id": asset_id,
            "license": "CC0",
            "source_url": f"https://polyhaven.com/a/{asset_id}",
            "preview_url": f"https://cdn.polyhaven.com/asset_img/thumbs/{asset_id}.png?height=256",
            "tags": _dedupe_str(["pbr", "texture", "material"] + (info.get("categories") or []) + (info.get("tags") or [])),
            "downloaded_at": _now_iso(),
        }
        upsert_catalog_entry(entry, lab_root)
        return entry

    # Model (.gltf + .bin + textures/)
    gltf_block = files.get("gltf") or {}
    res_key = resolution if resolution in gltf_block else ("1k" if "1k" in gltf_block else next(iter(gltf_block.keys()), None))
    if not res_key or "gltf" not in gltf_block[res_key]:
        raise ValueError(f"Poly Haven model '{asset_id}' has no glTF package at resolution '{resolution}'")
    pkg = gltf_block[res_key]["gltf"]
    dst_dir = os.path.join(aroot, "models3d", slug)
    os.makedirs(dst_dir, exist_ok=True)
    main_url = pkg["url"]
    main_name = os.path.basename(urllib.parse.urlparse(main_url).path) or f"{slug}.gltf"
    # Keep canonical <slug>.gltf filename if original has resolution suffix
    main_dst = os.path.join(dst_dir, f"{slug}.gltf")
    _download_file(main_url, main_dst)
    for rel_inc, inc_info in (pkg.get("include") or {}).items():
        inc_url = inc_info.get("url")
        if not inc_url:
            continue
        safe_rel = os.path.normpath(rel_inc).lstrip("\\/")
        if safe_rel.startswith(".."):
            continue
        _download_file(inc_url, os.path.join(dst_dir, safe_rel))

    meta = inspect_gltf_file(main_dst)
    entry = {
        "id": slug,
        "name": info.get("name") or asset_id,
        "kind": "model",
        "path": _rel_asset_path(main_dst, lab_root),
        "dir": _rel_asset_path(dst_dir, lab_root),
        "file_size_kb": _dir_size_kb(dst_dir),
        "provider": "polyhaven",
        "provider_id": asset_id,
        "license": "CC0",
        "source_url": f"https://polyhaven.com/a/{asset_id}",
        "preview_url": f"https://cdn.polyhaven.com/asset_img/thumbs/{asset_id}.png?height=256",
        "tags": _dedupe_str(["model", "polyhaven"] + (info.get("categories") or []) + (info.get("tags") or []) + _tokens(slug)),
        "gltf": meta,
        "downloaded_at": _now_iso(),
    }
    upsert_catalog_entry(entry, lab_root)
    return entry


def _pull_ambientcg(asset_id, kind, *, resolution="1k", lab_root=None):
    url = "https://ambientcg.com/api/v2/full_json?" + urllib.parse.urlencode({
        "id": asset_id,
        "include": "downloadData,previewImage",
    })
    data = _http_get_json(url, timeout=15)
    found = (data or {}).get("foundAssets") or []
    if not found:
        raise ValueError(f"ambientCG asset '{asset_id}' not found")
    fa = found[0]
    dtype = (fa.get("dataType") or "").lower()
    rk = "hdri" if "hdri" in dtype else ("model" if "model" in dtype else "texture")

    res_up = resolution.upper()
    folders = fa.get("downloadFolders") or {}
    cats = ((folders.get("default") or {}).get("downloadFiletypeCategories") or {})
    chosen_url = ""
    chosen_ext = ""

    # Prefer direct HDR/EXR for HDRIs, or JPG ZIP for materials
    if rk == "hdri":
        for ftype in ("exr", "hdr", "zip"):
            dls = (cats.get(ftype) or {}).get("downloads") or []
            pref = [d for d in dls if res_up in str(d.get("attribute") or "").upper()]
            cand = pref[0] if pref else (dls[0] if dls else None)
            if cand and cand.get("fullDownloadPath"):
                chosen_url = cand["fullDownloadPath"]
                chosen_ext = ftype
                break
    else:
        dls = (cats.get("zip") or {}).get("downloads") or []
        pref = [d for d in dls if f"{res_up}-JPG" in str(d.get("attribute") or "").upper()]
        if not pref:
            pref = [d for d in dls if res_up in str(d.get("attribute") or "").upper()]
        cand = pref[0] if pref else (dls[0] if dls else None)
        if cand and cand.get("fullDownloadPath"):
            chosen_url = cand["fullDownloadPath"]
            chosen_ext = "zip"

    if not chosen_url:
        raise ValueError(f"ambientCG asset '{asset_id}' has no downloadable file")

    aroot = assets_root(lab_root)
    slug = _slug(asset_id)
    raw = _http_get_bytes(chosen_url, timeout=60)
    prev = fa.get("previewImage") or {}
    thumb = prev.get("256-JPG-FFFFFF") or (next(iter(prev.values()), "") if isinstance(prev, dict) else "")

    if rk == "hdri" and chosen_ext in ("hdr", "exr"):
        dst = os.path.join(aroot, "hdri", f"{slug}_{resolution.lower()}.{chosen_ext}")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "wb") as fp:
            fp.write(raw)
        entry = {
            "id": f"{slug}_{resolution.lower()}",
            "name": fa.get("displayName") or asset_id,
            "kind": "hdri",
            "path": _rel_asset_path(dst, lab_root),
            "format": chosen_ext,
            "file_size_kb": _dir_size_kb(dst),
            "provider": "ambientcg",
            "provider_id": asset_id,
            "license": "CC0",
            "source_url": fa.get("shortLink") or f"https://ambientcg.com/view?id={asset_id}",
            "preview_url": thumb,
            "tags": _dedupe_str(["hdri", "ambientcg"] + (fa.get("tags") or [])),
            "downloaded_at": _now_iso(),
        }
        upsert_catalog_entry(entry, lab_root)
        return entry

    # Extract zip and normalize PBR filenames
    dst_dir = os.path.join(aroot, "textures", slug)
    os.makedirs(dst_dir, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        for member in zf.infolist():
            if member.is_dir():
                continue
            bn = os.path.basename(member.filename)
            low = bn.lower()
            ext = os.path.splitext(bn)[1].lower()
            if ext not in (".jpg", ".jpeg", ".png", ".webp"):
                continue
            if "_color" in low:
                out_name = f"diffuse{ext}"
            elif "_normalgl" in low:
                out_name = f"nor_gl{ext}"
            elif "_roughness" in low:
                out_name = f"rough{ext}"
            elif "_metalness" in low:
                out_name = f"metal{ext}"
            elif "_ambientocclusion" in low:
                out_name = f"ao{ext}"
            elif "_displacement" in low:
                out_name = f"disp{ext}"
            else:
                continue
            with open(os.path.join(dst_dir, out_name), "wb") as fp:
                fp.write(zf.read(member))

    maps = _find_pbr_maps(dst_dir, lab_root)
    entry = {
        "id": slug,
        "name": fa.get("displayName") or asset_id,
        "kind": "texture",
        "path": _rel_asset_path(dst_dir, lab_root),
        "maps": maps,
        "file_size_kb": _dir_size_kb(dst_dir),
        "provider": "ambientcg",
        "provider_id": asset_id,
        "license": "CC0",
        "source_url": fa.get("shortLink") or f"https://ambientcg.com/view?id={asset_id}",
        "preview_url": thumb,
        "tags": _dedupe_str(["pbr", "texture", "ambientcg"] + (fa.get("tags") or [])),
        "downloaded_at": _now_iso(),
    }
    upsert_catalog_entry(entry, lab_root)
    return entry


def _pull_glb_direct(asset_id, glb_url, *, provider, provider_id, name, license_txt, source_url, thumbnail="", tags=None, headers=None, lab_root=None):
    aroot = assets_root(lab_root)
    slug = _slug(asset_id)
    dst_dir = os.path.join(aroot, "models3d", slug)
    os.makedirs(dst_dir, exist_ok=True)
    dst_glb = os.path.join(dst_dir, f"{slug}.glb")
    _download_file(glb_url, dst_glb, headers=headers)
    meta = inspect_gltf_file(dst_glb)
    entry = {
        "id": slug,
        "name": name or asset_id,
        "kind": "model",
        "path": _rel_asset_path(dst_glb, lab_root),
        "dir": _rel_asset_path(dst_dir, lab_root),
        "file_size_kb": _dir_size_kb(dst_dir),
        "provider": provider,
        "provider_id": provider_id,
        "license": license_txt,
        "source_url": source_url,
        "preview_url": thumbnail,
        "tags": _dedupe_str(["model", provider] + (tags or []) + _tokens(name or slug)),
        "gltf": meta,
        "downloaded_at": _now_iso(),
    }
    upsert_catalog_entry(entry, lab_root)
    return entry


def _pull_khronos(model_name, *, lab_root=None):
    idx = _cached_json(
        "khronos_gltf_samples",
        "https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/model-index.json",
        lab_root=lab_root,
    )
    match = next((it for it in (idx or []) if (it.get("name") or "").lower() == model_name.lower()), None)
    if not match:
        raise ValueError(f"Khronos glTF sample '{model_name}' not found")
    name = match["name"]
    variants = match.get("variants") or {}
    if "glTF-Binary" not in variants:
        raise ValueError(f"Khronos sample '{name}' has no glTF-Binary (.glb) variant")
    glb_file = variants["glTF-Binary"]
    glb_url = f"https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/{urllib.parse.quote(name)}/glTF-Binary/{urllib.parse.quote(glb_file)}"
    shot = match.get("screenshot") or ""
    thumb = f"https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/{urllib.parse.quote(name)}/{shot}" if shot else ""
    return _pull_glb_direct(
        name,
        glb_url,
        provider="khronos",
        provider_id=name,
        name=match.get("label") or name,
        license_txt="CC0 / CC-BY (Khronos glTF-Sample-Assets)",
        source_url=f"https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/{urllib.parse.quote(name)}",
        thumbnail=thumb,
        tags=match.get("tags") or [],
        lab_root=lab_root,
    )


def _pull_threejs_examples(rel_path, *, lab_root=None):
    clean_rel = rel_path.lstrip("/")
    if not clean_rel.lower().endswith(".glb"):
        # Allow short name like "RobotExpressive" -> search index
        hits = _search_threejs_examples(clean_rel, kind="model", limit=5, lab_root=lab_root)
        if not hits:
            raise ValueError(f"Three.js example model '{rel_path}' not found")
        clean_rel = hits[0]["provider_id"]
    glb_url = f"https://raw.githubusercontent.com/mrdoob/three.js/dev/examples/models/gltf/{urllib.parse.quote(clean_rel)}"
    stem = os.path.splitext(os.path.basename(clean_rel))[0]
    spaced = re.sub(r"([a-z])([A-Z])", r"\1 \2", stem)
    return _pull_glb_direct(
        stem,
        glb_url,
        provider="threejs-examples",
        provider_id=clean_rel,
        name=spaced,
        license_txt="MIT / CC0 (Three.js examples)",
        source_url=f"https://github.com/mrdoob/three.js/blob/dev/examples/models/gltf/{clean_rel}",
        tags=["threejs", "glb"],
        lab_root=lab_root,
    )


def _pull_nasa3d(rel_path, *, lab_root=None):
    clean_rel = rel_path.lstrip("/")
    if not clean_rel.lower().endswith(".glb"):
        hits = _search_nasa3d(clean_rel, kind="model", limit=5, lab_root=lab_root)
        if not hits:
            raise ValueError(f"NASA 3D model '{rel_path}' not found")
        clean_rel = hits[0]["provider_id"]
    glb_url = f"https://raw.githubusercontent.com/nasa/NASA-3D-Resources/master/{urllib.parse.quote(clean_rel)}"
    stem = os.path.splitext(os.path.basename(clean_rel))[0]
    return _pull_glb_direct(
        f"nasa_{stem}",
        glb_url,
        provider="nasa3d",
        provider_id=clean_rel,
        name=stem.replace("_", " ").replace("-", " "),
        license_txt="Public Domain (NASA)",
        source_url=f"https://github.com/nasa/NASA-3D-Resources/blob/master/{urllib.parse.quote(clean_rel)}",
        tags=["nasa", "space"],
        lab_root=lab_root,
    )


def _pull_sketchfab(uid, *, lab_root=None):
    token = (os.environ.get("SKETCHFAB_API_TOKEN") or "").strip()
    if not token:
        raise ValueError(
            f"Sketchfab direct download requires SKETCHFAB_API_TOKEN in environment. "
            f"Model URL: https://sketchfab.com/3d-models/{uid}"
        )
    hdrs = {"Authorization": f"Token {token}"}
    info = _http_get_json(f"https://api.sketchfab.com/v3/models/{urllib.parse.quote(uid)}", headers=hdrs, timeout=15)
    dl = _http_get_json(f"https://api.sketchfab.com/v3/models/{urllib.parse.quote(uid)}/download", headers=hdrs, timeout=15)
    name = info.get("name") or uid
    lic = (info.get("license") or {}).get("label") or "Sketchfab CC"
    thumbs = (info.get("thumbnails") or {}).get("images") or []
    thumb = thumbs[0].get("url", "") if thumbs else ""
    slug = _slug(f"{name}_{uid[:6]}")

    if (dl.get("glb") or {}).get("url"):
        return _pull_glb_direct(
            slug,
            dl["glb"]["url"],
            provider="sketchfab",
            provider_id=uid,
            name=name,
            license_txt=lic,
            source_url=info.get("viewerUrl") or f"https://sketchfab.com/3d-models/{uid}",
            thumbnail=thumb,
            tags=[t.get("name") for t in (info.get("tags") or []) if isinstance(t, dict) and t.get("name")],
            lab_root=lab_root,
        )
    if (dl.get("gltf") or {}).get("url"):
        raw = _http_get_bytes(dl["gltf"]["url"], timeout=90)
        dst_dir = os.path.join(assets_root(lab_root), "models3d", slug)
        os.makedirs(dst_dir, exist_ok=True)
        with zipfile.ZipFile(io.BytesIO(raw)) as zf:
            for member in zf.infolist():
                if member.is_dir():
                    continue
                safe = os.path.normpath(member.filename).lstrip("\\/")
                if safe.startswith(".."):
                    continue
                target = os.path.join(dst_dir, safe)
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with open(target, "wb") as fp:
                    fp.write(zf.read(member))
        gltf_file = None
        for root_d, _, files in os.walk(dst_dir):
            for fn in sorted(files):
                if fn.lower().endswith((".gltf", ".glb")):
                    gltf_file = os.path.join(root_d, fn)
                    break
            if gltf_file:
                break
        if not gltf_file:
            raise ValueError("Sketchfab glTF archive contained no .gltf/.glb file")
        meta = inspect_gltf_file(gltf_file)
        entry = {
            "id": slug,
            "name": name,
            "kind": "model",
            "path": _rel_asset_path(gltf_file, lab_root),
            "dir": _rel_asset_path(dst_dir, lab_root),
            "file_size_kb": _dir_size_kb(dst_dir),
            "provider": "sketchfab",
            "provider_id": uid,
            "license": lic,
            "source_url": info.get("viewerUrl") or f"https://sketchfab.com/3d-models/{uid}",
            "preview_url": thumb,
            "tags": _dedupe_str(["model", "sketchfab"] + _tokens(name)),
            "gltf": meta,
            "downloaded_at": _now_iso(),
        }
        upsert_catalog_entry(entry, lab_root)
        return entry
    raise ValueError(f"Sketchfab model '{uid}' has neither GLB nor glTF download available")


def _pull_polypizza(model_id, *, lab_root=None):
    key = (os.environ.get("POLYPIZZA_API_KEY") or "").strip()
    if not key:
        raise ValueError("Poly Pizza requires POLYPIZZA_API_KEY in environment")
    info = _http_get_json(f"https://api.poly.pizza/v1.1/model/{urllib.parse.quote(model_id)}", headers={"x-auth-token": key}, timeout=15)
    dl_url = info.get("Download") or ""
    if not dl_url:
        raise ValueError(f"Poly Pizza model '{model_id}' has no direct Download URL")
    return _pull_glb_direct(
        f"{info.get('Title') or model_id}_{model_id[:5]}",
        dl_url,
        provider="polypizza",
        provider_id=model_id,
        name=info.get("Title") or model_id,
        license_txt=info.get("Licence") or "CC-BY / CC0 (Poly Pizza)",
        source_url=f"https://poly.pizza/m/{model_id}",
        thumbnail=info.get("Thumbnail") or "",
        tags=[info.get("Category") or ""] + (info.get("Tags") or []),
        lab_root=lab_root,
    )


def pull_asset(ref, *, kind="", resolution="1k", lab_root=None):
    """Download a Three.js asset by ref (`provider:[kind:]id` or direct URL) into `<lab>/assets/` and index it."""
    raw = str(ref or "").strip()
    if not raw:
        raise ValueError("pull requires a non-empty asset ref or URL")

    # Direct URL support (.glb / .hdr / .exr)
    if raw.startswith(("http://", "https://")):
        parsed = urllib.parse.urlparse(raw)
        bn = os.path.basename(urllib.parse.unquote(parsed.path or "")) or "downloaded_asset.glb"
        stem, ext = os.path.splitext(bn)
        ext = ext.lower()
        if ext in (".hdr", ".exr"):
            dst = os.path.join(assets_root(lab_root), "hdri", f"{_slug(stem)}{ext}")
            _download_file(raw, dst)
            entry = {
                "id": _slug(stem),
                "name": stem.replace("_", " ").title(),
                "kind": "hdri",
                "path": _rel_asset_path(dst, lab_root),
                "format": ext.lstrip("."),
                "file_size_kb": _dir_size_kb(dst),
                "provider": "url",
                "provider_id": bn,
                "license": "external URL (verify)",
                "source_url": raw,
                "tags": _dedupe_str(["hdri", "url"] + _tokens(stem)),
                "downloaded_at": _now_iso(),
            }
            upsert_catalog_entry(entry, lab_root)
            return entry
        return _pull_glb_direct(
            stem,
            raw,
            provider="url",
            provider_id=bn,
            name=stem.replace("_", " ").title(),
            license_txt="external URL (verify)",
            source_url=raw,
            lab_root=lab_root,
        )

    parts = raw.split(":")
    prov = parts[0].strip().lower()
    if prov == "local":
        aid = ":".join(parts[1:])
        hit = get_local_asset(aid, lab_root)
        if not hit:
            raise ValueError(f"local asset '{aid}' not found in catalog")
        return hit

    if len(parts) >= 3 and parts[1].strip().lower() in ("model", "texture", "hdri", "character"):
        parsed_kind = parts[1].strip().lower()
        pid = ":".join(parts[2:]).strip()
    elif len(parts) >= 2:
        parsed_kind = (kind or "").strip().lower()
        pid = ":".join(parts[1:]).strip()
    else:
        raise ValueError(
            f"invalid asset ref {ref!r}; use '<provider>:<id>', '<provider>:<kind>:<id>', or an https:// URL"
        )

    eff_kind = (kind or parsed_kind or "").strip().lower()
    if prov == "polyhaven":
        return _pull_polyhaven(pid, eff_kind, resolution=resolution, lab_root=lab_root)
    if prov == "ambientcg":
        return _pull_ambientcg(pid, eff_kind, resolution=resolution, lab_root=lab_root)
    if prov == "khronos":
        return _pull_khronos(pid, lab_root=lab_root)
    if prov == "threejs-examples":
        return _pull_threejs_examples(pid, lab_root=lab_root)
    if prov == "nasa3d":
        return _pull_nasa3d(pid, lab_root=lab_root)
    if prov == "sketchfab":
        return _pull_sketchfab(pid, lab_root=lab_root)
    if prov == "polypizza":
        return _pull_polypizza(pid, lab_root=lab_root)
    raise ValueError(f"unsupported provider {prov!r}")


def pull_best_match(query, *, kind="model", provider="all", resolution="1k", lab_root=None):
    """Search and auto-pull the top downloadable match (or return existing local hit)."""
    res = search_assets(query, kind=kind, provider=provider, limit=10, lab_root=lab_root)
    for item in res["results"]:
        if item["provider"] == "local":
            return {"reused_local": True, "asset": get_local_asset(item["provider_id"], lab_root), "hit": item}
        if item.get("downloadable"):
            asset = pull_asset(item["ref"], kind=item.get("kind") or kind, resolution=resolution, lab_root=lab_root)
            return {"reused_local": False, "asset": asset, "hit": item}
    raise ValueError(f"no downloadable {kind} asset found for query {query!r}")


def stage_asset(asset_id, target_dir, *, lab_root=None):
    """Copy a local asset from `<lab>/assets/` into a standalone scene folder's `assets/` directory."""
    asset = get_local_asset(asset_id, lab_root)
    if not asset:
        raise ValueError(f"local asset '{asset_id}' not found; run `reva assets list` or `reva assets scan`")
    aroot = assets_root(lab_root)
    rel_src = asset.get("dir") if asset.get("kind") == "model" and asset.get("dir") else asset.get("path")
    src = os.path.join(aroot, rel_src.replace("/", os.sep))
    dst = os.path.join(os.path.abspath(target_dir), rel_src.replace("/", os.sep))
    if os.path.isdir(src):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copytree(src, dst, dirs_exist_ok=True)
    elif os.path.isfile(src):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
    else:
        raise FileNotFoundError(f"asset source missing on disk: {src}")
    return {"id": asset["id"], "kind": asset["kind"], "staged_to": dst, "rel_path": asset["path"]}


def render_asset_preview(asset_id, *, out_path=None, size="960x540", gl="auto", lab_root=None):
    """Render a 3-angle studio preview PNG for a local model/texture/HDRI via lab/kit/reva_render.py."""
    asset = get_local_asset(asset_id, lab_root)
    if not asset:
        raise ValueError(f"local asset '{asset_id}' not found")
    kit_d = os.path.join(C.REPO_ROOT, "lab", "kit")
    renderer = os.path.join(kit_d, "reva_render.py")
    preview_html = os.path.join(kit_d, "asset_preview.html")
    if not os.path.isfile(renderer) or not os.path.isfile(preview_html):
        raise FileNotFoundError("lab/kit/reva_render.py or lab/kit/asset_preview.html not found")

    # Create a tiny wrapper HTML in previews dir that passes the target asset ID to asset_preview.html
    pdir = previews_dir(lab_root)
    os.makedirs(pdir, exist_ok=True)
    dst_png = os.path.abspath(out_path) if out_path else os.path.join(pdir, f"{_slug(asset['id'])}.png")
    os.makedirs(os.path.dirname(dst_png), exist_ok=True)
    wrapper_html = os.path.join(pdir, f"_preview_{_slug(asset['id'])}.html")
    tmp_out_dir = os.path.join(pdir, f"_tmp_{_slug(asset['id'])}")
    shutil.rmtree(tmp_out_dir, ignore_errors=True)
    os.makedirs(tmp_out_dir, exist_ok=True)
    with open(preview_html, encoding="utf-8") as fp:
        html_src = fp.read()
    inject = f"<script>window.__REVA_PREVIEW_ASSET__ = {json.dumps(asset)};</script>\n"
    html_src = html_src.replace("<!--REVA_ASSET_CONFIG-->", inject)
    with open(wrapper_html, "w", encoding="utf-8") as fp:
        fp.write(html_src)

    try:
        cmd = [
            sys.executable, renderer, "still", wrapper_html,
            "--at", "0",
            "--size", size,
            "--fmt", "png",
            "--gl", gl,
            "--out", tmp_out_dir,
        ]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
        if r.returncode != 0:
            raise RuntimeError(f"reva_render preview failed: {(r.stderr or r.stdout)[-400:]}")
        gen_pngs = sorted(f for f in os.listdir(tmp_out_dir) if f.lower().endswith(".png"))
        if not gen_pngs:
            raise RuntimeError("reva_render produced no PNG output")
        shutil.move(os.path.join(tmp_out_dir, gen_pngs[0]), dst_png)
    finally:
        if os.path.isfile(wrapper_html):
            try:
                os.remove(wrapper_html)
            except OSError:
                pass
        shutil.rmtree(tmp_out_dir, ignore_errors=True)

    if os.path.isfile(dst_png):
        asset["preview_local"] = _rel_asset_path(dst_png, lab_root)
        upsert_catalog_entry(asset, lab_root)
    return dst_png


def threejs_snippet(asset):
    """Return a ready-to-paste Three.js snippet using `RevaAssets` (`/@kit/threejs_assets.js`)."""
    aid = asset["id"]
    kind = asset.get("kind")
    if kind == "model":
        anims = (asset.get("gltf") or {}).get("animations") or []
        anim_line = f"\n  assets.playClip(obj, {json.dumps(anims[0])});" if anims else ""
        return (
            f"const obj = await assets.loadModel({json.dumps(aid)}, {{ height: 2.0, groundY: 0, centerXZ: true }});\n"
            f"scene.add(obj);{anim_line}"
        )
    if kind == "texture":
        return (
            f"const mat = await assets.loadPBR({json.dumps(aid)}, {{ repeat: [4, 4] }});\n"
            f"mesh.material = mat;"
        )
    if kind == "hdri":
        return f"await assets.loadHDRI({json.dumps(aid)}, {{ intensity: 0.65, background: false }});"
    return f"// Local asset path: /@assets/{asset.get('path', '')}"
