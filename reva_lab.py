#!/usr/bin/env python3
"""reva-lab - REVA Engineering Lab (Engine Registry, Starter Harnesses, Recommendations & Reusable Pattern Library)."""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(HERE, "scripts")
if S not in sys.path:
    sys.path.insert(0, S)

import _common as C
import lab_assets
import lab_engine
import lab_library
import lab_radar
import study_ops as O
import studio_styles
import style_kit


def _split_csv(raw):
    if not raw:
        return []
    return [x.strip() for x in str(raw).split(",") if x.strip()]


def cmd_engines(a, root):
    inv = lab_engine.probe_all(lab_root=a.lab_dir)
    engines = inv["engines"]
    if a.kind:
        engines = [e for e in engines if (e.get("kind") or "").lower() == a.kind.lower()]
    if a.ready_only:
        engines = [e for e in engines if e["status"] == "ready"]

    if a.json:
        print(json.dumps({**inv, "engines": engines}, indent=2))
        return

    print("=== REVA ENGINEERING LAB: ENGINE REGISTRY ===")
    print(f"  lab dir      {inv['lab_dir']}")
    if inv["branch1_roots"]:
        print(f"  branch1      {', '.join(inv['branch1_roots'])}")
    else:
        print("  branch1      (none auto-detected; set REVA_BRANCH1 or clone sibling video-making-skills)")
    print("")
    for e in engines:
        tag = f"[{e['status'].upper():7}]"
        opt_note = " [OPT-IN ONLY]" if e.get("opt_in_only") else ""
        harness_note = " | harness:yes" if e["harness_exists"] else ""
        print(f"  {tag} {e['id']:22} ({e['kind']}) — {e['name']}{opt_note}{harness_note}")
        print(f"            strengths: {', '.join(e['strengths'])}")
        if e["resolved_skills"]:
            print(f"            skills:    {', '.join(sorted(e['resolved_skills'].keys()))}")
        if e["app_dir"]:
            print(f"            app:       {e['app_dir']}")
        if e["status"] != "ready" and e["install_hint"]:
            print(f"            install:   {e['install_hint']}")


def cmd_register(a, root):
    strengths = _split_csv(a.strengths)
    if not strengths:
        raise SystemExit("pass at least one strength via --strengths \"tag1,tag2\"")
    probes = {}
    if a.bin:
        probes["bin"] = _split_csv(a.bin)
    if a.python_module:
        probes["python_module"] = a.python_module
    if a.skill_names:
        probes["skill_names"] = _split_csv(a.skill_names)
    if a.env_var:
        probes["env_var"] = a.env_var

    entry = {
        "id": a.id,
        "name": a.name or a.id,
        "kind": a.kind,
        "callable_via": a.callable_via or "",
        "probes": probes,
        "strengths": strengths,
        "limitations": _split_csv(a.limitations) if a.limitations else [],
        "opt_in_only": bool(a.opt_in_only),
        "harness": a.harness or "",
        "install_hint": a.install_hint or "",
    }
    rec, created = lab_engine.register_engine(entry, lab_root=a.lab_dir)
    probed = lab_engine.probe_engine(rec, lab_root=a.lab_dir)
    verb = "registered" if created else "updated"
    print(f"{verb} engine '{rec['id']}' [{probed['status'].upper()}] -> {lab_engine.engines_path(a.lab_dir)}")


def cmd_harnesses(a, root):
    inv = lab_engine.probe_all(lab_root=a.lab_dir)
    print("=== REVA ENGINEERING LAB: STARTER HARNESSES ===")
    shown = 0
    for e in inv["engines"]:
        if not e.get("harness"):
            continue
        shown += 1
        state = "OK" if e["harness_exists"] else "MISSING"
        print(f"  {e['id']:22} [{e['status']:7}] {state:7} {e['harness']}")
        if e["harness_dir"]:
            files = sorted(f for f in os.listdir(e["harness_dir"]) if os.path.isfile(os.path.join(e["harness_dir"], f)))
            print(f"                         files: {', '.join(files)}")
    if not shown:
        print("  (no harnesses configured)")


def cmd_recommend(a, root):
    O.load_study(root, a.study)
    rec = lab_engine.recommend_for_study(
        O.sdir(root, a.study),
        tags=a.tags,
        lab_root=a.lab_dir,
        include_opt_in=bool(getattr(a, "include_opt_in", False)),
    )
    if a.json:
        print(json.dumps(rec, indent=2))
        return

    print(f"=== LAB RECOMMENDATIONS FOR '{rec['study']}' ===")
    print(f"  signals: {', '.join(rec['signals']) or '(none)'}")

    print("\n-- Matching Reusable Patterns (check before building from scratch) --")
    if rec["matching_patterns"]:
        for p in rec["matching_patterns"]:
            print(f"  * {p['id']:30} engine={p['winning_engine']} | skill={p.get('target_skill') or '-'} | used_in={','.join(p.get('used_in') or [])}")
            print(f"    {p.get('summary')}")
    else:
        print("  (no exact pattern matches yet)")

    print("\n-- Candidate Ready Engines for Test Bench --")
    for e in rec["ready_candidates"]:
        why = "; ".join(e["_reasons"]) if e["_reasons"] else "general ready engine"
        print(f"  + {e['id']:22} ({e['kind']}) — {why}")

    if rec["upgrade_candidates"]:
        print("\n-- Optional Upgrade Engines (not installed/ready) --")
        for e in rec["upgrade_candidates"]:
            hint = f" | install: {e['install_hint']}" if e.get("install_hint") else ""
            print(f"  ? {e['id']:22} [{e['status']}] — {'; '.join(e['_reasons'])}{hint}")


def cmd_library(a, root):
    if a.lib_cmd == "list":
        rows = lab_library.search_patterns(category=a.category, engine=a.engine, lab_root=a.lab_dir)
        print(f"=== REUSABLE PATTERN LIBRARY ({len(rows)}) ===")
        for p in rows:
            cfiles = p.get("code_files") or []
            cbadge = f" | code:{len(cfiles)} files" if cfiles else ""
            print(f"  * {p['id']:32} [{p['category']}] engine={p['winning_engine']} | used_in={len(p.get('used_in') or [])}{cbadge}")
            print(f"    {p.get('summary')}")
        return

    if a.lib_cmd == "search":
        rows = lab_library.search_patterns(
            query=a.query, tags=a.tags, category=a.category, engine=a.engine, lab_root=a.lab_dir
        )
        print(f"=== PATTERN SEARCH ({len(rows)} match(es)) ===")
        for p in rows:
            cfiles = p.get("code_files") or []
            cbadge = f" | code:{len(cfiles)} files" if cfiles else ""
            print(f"  * {p['id']:32} score={p['_score']} engine={p['winning_engine']} | target={p.get('target_skill') or '-'}{cbadge}")
            print(f"    {p.get('summary')}")
        return

    if a.lib_cmd == "show":
        pat = lab_library.get_pattern(a.pattern_id, lab_root=a.lab_dir)
        if not pat:
            raise SystemExit(f"pattern not found: {a.pattern_id!r}")
        print(json.dumps(pat, indent=2))
        return

    if a.lib_cmd == "code":
        pat = lab_library.get_pattern(a.pattern_id, lab_root=a.lab_dir)
        if not pat:
            raise SystemExit(f"pattern not found: {a.pattern_id!r}")
        cdir_raw = pat.get("code_dir") or ""
        if not cdir_raw:
            raise SystemExit(f"pattern {pat['id']!r} has no saved code snapshot yet")
        cdir = cdir_raw if os.path.isabs(cdir_raw) else os.path.join(C.lab_dir(a.lab_dir), cdir_raw)
        struct = lab_library.analyze_code_structure(cdir)
        print(f"=== PATTERN CODE: {pat['id']} ({pat.get('winning_engine')}) ===")
        print(f"  code_dir   {cdir}")
        print(f"  files      {', '.join(struct['files']) or '(none)'}")
        print(f"  libraries  {', '.join(struct['libraries']) or '(none)'}")
        print(f"  symbols    {', '.join(struct['symbols']) or '(none)'}")
        print(f"  lines      {struct['total_lines']}")
        return


def cmd_kit(a, root):
    kdir = lab_library.kit_dir(lab_root=a.lab_dir)
    struct = lab_library.analyze_code_structure(kdir)
    print(f"=== REVA SHARED CODE KIT ({kdir}) ===")
    if not struct["files"]:
        print("  (empty)")
        return
    for fname in struct["files"]:
        fpath = os.path.join(kdir, fname)
        fstruct = lab_library.analyze_code_structure(kdir)
        lines = sum(1 for _ in open(fpath, encoding="utf-8", errors="replace"))
        print(f"  * {fname:28} ({lines} lines)")
    if struct["symbols"]:
        print(f"  exported symbols: {', '.join(struct['symbols'][:18])}")


def cmd_promote(a, root):
    st = O.load_study(root, a.study)
    sdir = O.sdir(root, a.study)
    entry, created = lab_library.promote_technique(
        sdir,
        st,
        a.technique,
        pattern_id=a.pattern_id,
        category=a.category,
        tags=_split_csv(a.tags),
        target_skill=a.target_skill,
        template=a.template,
        summary=a.summary,
        force=a.force,
        lab_root=a.lab_dir,
    )
    O.save_study(root, a.study, st)
    O.refresh_dossier(root, a.study, st, focus="code")
    verb = "added" if created else "updated"
    print(f"{verb} pattern '{entry['id']}' in {lab_library.library_path(a.lab_dir)}")
    print(f"  winning_engine: {entry['winning_engine']} | used_in: {', '.join(entry['used_in'])}")


def cmd_promote_style(a, root):
    st = O.load_study(root, a.study)
    sdir = O.sdir(root, a.study)
    style_file = style_kit.resolve_style_file(sdir, a.style)
    chk = style_kit.check_style_local(style_file, app_dir=None)
    if chk["placeholders"]:
        raise SystemExit(f"{chk['style_id']}.style.json still has {len(chk['placeholders'])} unresolved placeholder(s)")
    entry, created = lab_library.promote_style(
        sdir,
        st,
        style_file,
        pattern_id=a.pattern_id,
        tags=_split_csv(a.tags),
        summary=a.summary,
        lab_root=a.lab_dir,
    )
    verb = "added" if created else "updated"
    print(f"{verb} style pattern '{entry['id']}' in {lab_library.library_path(a.lab_dir)}")


def cmd_sync_app(a, root):
    res = lab_library.sync_app_styles(app_dir=a.app, lab_root=a.lab_dir)
    if a.json:
        print(json.dumps(res, indent=2))
        return
    print(f"=== SYNCED AUTOMATED-LUNCH-FREE STYLES ({len(res['synced'])}) ===")
    print(f"  app dir: {res['app_dir']}")
    for row in res["synced"]:
        tag = "added" if row["created"] else "updated"
        print(f"  [{tag:7}] {row['id']}")
    if res["skipped"]:
        print(f"  skipped ({len(res['skipped'])}): " + ", ".join(f"{x['id']} ({x['reason']})" for x in res["skipped"]))


def cmd_styles(a, root):
    if a.styles_cmd == "list":
        rows = studio_styles.list_styles(
            studio_root=a.studio_dir,
            dimension=getattr(a, "dim", None),
            status=getattr(a, "status", None),
        )
        if a.json:
            print(json.dumps({"studio_dir": C.studio_dir(a.studio_dir), "styles": rows}, indent=2))
            return
        approved_n = sum(1 for r in rows if r["status"] == "approved")
        sandbox_rows = [r for r in rows if r.get("sandbox")]
        prod_rows = [r for r in rows if not r.get("sandbox")]
        print(f"=== REVA STUDIO STYLES ({len(rows)} total | {approved_n} approved | {len(sandbox_rows)} sandbox) ===")
        for dim in ("2d", "3d"):
            grp = [r for r in prod_rows if r["dimension"] == dim]
            if getattr(a, "dim", None) and a.dim != dim:
                continue
            print(f"\n  [{dim.upper()} STYLES — {len(grp)}]")
            if not grp:
                print("    (none)")
            for r in grp:
                st_tag = r["status"].upper()
                lock_tag = " LOCKED" if r.get("lock_status") == "LOCKED_OK" else (" DRIFT!" if r.get("lock_status") == "DRIFTED" else "")
                sh = r["showcase"]
                sh_txt = f"{len(sh['pictures'])} pics + {'1 video' if sh['video'] else '0 videos'}"
                print(f"  * [{st_tag:9}] {r['slug']:28} — {r['title']} ({sh_txt}){lock_tag}")
                if r["essence"]:
                    print(f"                {r['essence'][:110]}")
                if r["status_note"]:
                    print(f"                note: {r['status_note'][:110]}")
        if sandbox_rows:
            print(f"\n  [SANDBOX CANDIDATES (ISOLATED) — {len(sandbox_rows)}]")
            for r in sandbox_rows:
                print(f"  * [{r['status'].upper():9}] {r['slug']:28} ({r['dimension'].upper()}) — {r['title']}")
                if r["status_note"]:
                    print(f"                note: {r['status_note'][:110]}")
        return

    if a.styles_cmd == "show":
        try:
            print(studio_styles.read_style(a.slug, studio_root=a.studio_dir))
        except FileNotFoundError as exc:
            raise SystemExit(str(exc))
        return

    if a.styles_cmd == "inspect":
        try:
            info = studio_styles.inspect_style(a.slug, studio_root=a.studio_dir)
        except FileNotFoundError as exc:
            raise SystemExit(str(exc))
        if a.json:
            print(json.dumps(info, indent=2))
            return
        v = info["video"]
        au = info["audio"]
        sh = info["showcase"]
        print(f"=== STYLE INSPECT (ISOLATED): {info['slug']} ===")
        print(f"  name:      {info['display_name']}")
        print(f"  status:    {info['status'].upper()} ({info['lock_status']}) | dim={info['dimension'].upper()} | fmt={info['format']}")
        print(f"  files:     {info['style_md']} | {info['style_json']}")
        print(f"  video:     {v.get('size', '?')} @ {v.get('fps', '?')}fps | engine={v.get('engine', '?')} | kit={v.get('primary_kit', [])}")
        print(f"  palette:   primary_bg={(v.get('palette') or {}).get('primary_bg', '?')} | stages={(v.get('palette') or {}).get('allowed_stages', [])}")
        print(f"  audio:     voice={au.get('voice_id') or '-'} | wpm={au.get('planning_wpm')} | music={'ON (' + str(au.get('music_rel_db')) + ' dB)' if au.get('allow_music') else 'OFF'} | sfx={au.get('sfx_rel_db')} dB | ducking={'ON' if au.get('ducking') else 'OFF'} | meme_sfx={'ALLOW' if au.get('allow_meme_sfx') else 'FORBID'} | lufs={au.get('lufs_target')}")
        if info["showcase"]["pictures"] or info["showcase"]["video"]:
            print(f"  showcase:  pics={sh['pictures']} | video={sh['video'] or '-'}")
        if info["reference_masters"]:
            print(f"  masters:   {', '.join(info['reference_masters'])}")
        if info["tool_adapters"]:
            print(f"  adapters:  {json.dumps(info['tool_adapters'])}")
        if info["projects"]:
            print(f"  projects ({len(info['projects'])} in this style family ONLY):")
            for p in info["projects"]:
                print(f"    * [{p['status']:8}] {p['slug']:36} ({p['style_id']} · {p['format']})")
        return

    if a.styles_cmd == "init":
        study_dir = None
        if a.from_study:
            O.load_study(root, a.from_study)
            study_dir = O.sdir(root, a.from_study)
        try:
            meta = studio_styles.init_style(
                a.slug,
                dimension=getattr(a, "dim", "") or "",
                engine=a.engine,
                from_study=a.from_study,
                study_dir=study_dir,
                studio_root=a.studio_dir,
                force=a.force,
                sandbox=bool(getattr(a, "sandbox", False)),
            )
        except (ValueError, FileExistsError, PermissionError) as exc:
            raise SystemExit(str(exc))
        bucket_tag = "SANDBOX " if meta.get("sandbox") else ""
        print(f"initialized {bucket_tag}{meta['dimension'].upper()} studio style '{meta['slug']}' [{meta['status'].upper()}] -> {meta['path']}")
        return

    if a.styles_cmd == "fork":
        try:
            res = studio_styles.fork_style(
                a.src_slug,
                a.new_slug,
                note=a.note or "",
                studio_root=a.studio_dir,
                force=a.force,
            )
        except Exception as exc:
            raise SystemExit(str(exc))
        print(f"forked style '{res['forked_from']}' -> sandbox candidate '{res['slug']}' ({res['dir']})")
        return

    if a.styles_cmd == "promote":
        try:
            res = studio_styles.promote_style(
                a.slug,
                dimension=a.dim or "",
                studio_root=a.studio_dir,
                force=a.force,
            )
        except Exception as exc:
            raise SystemExit(str(exc))
        print(f"promoted sandbox style '{res['slug']}' -> {res['dimension'].upper()} ({res['dir']}) [still CANDIDATE until `reva styles approve`]")
        return

    if a.styles_cmd == "verify":
        try:
            results = studio_styles.verify_styles(slug=a.slug, studio_root=a.studio_dir)
        except Exception as exc:
            raise SystemExit(str(exc))
        if a.json:
            print(json.dumps({"results": results}, indent=2))
        else:
            print(f"=== REVA STYLE LOCK VERIFICATION ({len(results)}) ===")
            for r in results:
                extra = f" | drifted: {', '.join(r['drifted_files'])}" if r.get("drifted_files") else ""
                print(f"  [{r['status']:15}] {r['slug']:32}{extra}")
        if any(not r["ok"] for r in results):
            raise SystemExit(2)
        return

    if a.styles_cmd == "showcase":
        at_times = [float(x.strip()) for x in a.at.split(",") if x.strip()] if a.at else None
        pics = [x.strip() for x in a.pics.split(",") if x.strip()] if a.pics else None
        try:
            res = studio_styles.save_showcase(
                a.slug,
                a.video,
                at_times=at_times,
                pictures=pics,
                studio_root=a.studio_dir,
            )
        except Exception as exc:
            raise SystemExit(f"showcase failed: {exc}")
        print(f"saved showcase for '{res['slug']}' -> {res['showcase_dir']}")
        print(f"  video:    {res['video']}")
        for p in res["pictures"]:
            print(f"  picture:  {p}")
        return

    if a.styles_cmd in ("approve", "reject"):
        new_status = "approved" if a.styles_cmd == "approve" else "rejected"
        try:
            meta = studio_styles.set_style_status(
                a.slug,
                new_status,
                note=a.note or "",
                studio_root=a.studio_dir,
            )
        except Exception as exc:
            raise SystemExit(str(exc))
        print(f"marked style '{meta['slug']}' ({meta['dimension'].upper()}) -> [{meta['status'].upper()}]")
        if meta["status_note"]:
            print(f"  note: {meta['status_note']}")
        return


def cmd_assets(a, root):
    acmd = a.assets_cmd
    if acmd == "scan":
        cat = lab_assets.scan_local_assets(lab_root=a.lab_dir, save=True)
        if a.json:
            print(json.dumps(cat, indent=2))
            return
        counts = {}
        for item in cat["assets"]:
            counts[item["kind"]] = counts.get(item["kind"], 0) + 1
        summary = ", ".join(f"{k}={v}" for k, v in sorted(counts.items())) or "empty"
        print(f"=== SCANNED LOCAL 3D ASSET VAULT ({len(cat['assets'])} assets: {summary}) ===")
        print(f"  catalog: {lab_assets.catalog_path(a.lab_dir)}")
        return

    if acmd == "list":
        cat = lab_assets.load_catalog(lab_root=a.lab_dir)
        if not cat.get("assets") and os.path.isdir(lab_assets.assets_root(a.lab_dir)):
            cat = lab_assets.scan_local_assets(lab_root=a.lab_dir, save=True)
        items = cat.get("assets") or []
        if a.kind and a.kind != "all":
            items = [x for x in items if x.get("kind") == a.kind]
        if a.json:
            print(json.dumps({"catalog": lab_assets.catalog_path(a.lab_dir), "count": len(items), "assets": items}, indent=2))
            return
        print(f"=== LOCAL THREE.JS ASSET VAULT ({len(items)}) ===")
        for item in items:
            gltf = item.get("gltf") or {}
            dims = gltf.get("size_m")
            dim_s = f" | {dims[0]:.2f}x{dims[1]:.2f}x{dims[2]:.2f}m" if dims else ""
            tri_s = f" | {gltf['triangles']} tris" if gltf.get("triangles") else ""
            anim_s = f" | anims:{len(gltf['animations'])}" if gltf.get("animations") else ""
            print(f"  [{item.get('kind', '?'):9}] {item['id']:28} ({item.get('provider', 'local')}, {item.get('file_size_kb', '?')} KB){dim_s}{tri_s}{anim_s}")
            print(f"              path: /@assets/{item.get('path', '')}")
        return

    if acmd == "search":
        try:
            res = lab_assets.search_assets(
                a.query or "",
                kind=a.kind,
                provider=a.provider,
                limit=a.limit,
                lab_root=a.lab_dir,
            )
        except ValueError as exc:
            raise SystemExit(str(exc))
        if a.json:
            print(json.dumps(res, indent=2))
            return
        print(f"=== THREE.JS ASSET SEARCH: {res['query']!r} (kind={res['kind']}, provider={res['provider']}, hits={res['count']}) ===")
        for r in res["results"]:
            dl = "READY" if r["provider"] == "local" else ("PULL" if r.get("downloadable") else "VIEW")
            print(f"  [{dl:5}] [{r['kind']:7}] {r['ref']}")
            print(f"          {r['name']} | {r.get('license', '')} | {r.get('summary', '')}")
            if r.get("local_path"):
                print(f"          local: /@assets/{r['local_path']}")
            elif r.get("url"):
                print(f"          url:   {r['url']}")
        if res["errors"]:
            print("  warnings: " + "; ".join(res["errors"]))
        return

    if acmd == "pull":
        try:
            if a.query:
                out = lab_assets.pull_best_match(
                    a.query,
                    kind=a.kind or "model",
                    provider=a.provider or "all",
                    resolution=a.res,
                    lab_root=a.lab_dir,
                )
                asset = out["asset"]
                reused = out["reused_local"]
            elif a.ref:
                asset = lab_assets.pull_asset(
                    a.ref,
                    kind=a.kind or "",
                    resolution=a.res,
                    lab_root=a.lab_dir,
                )
                reused = False
            else:
                raise ValueError("pass either an asset ref (e.g. polyhaven:model:wooden_crate_01) or --query \"...\"")
        except Exception as exc:
            raise SystemExit(f"asset pull failed: {exc}")

        preview_png = ""
        if a.preview and asset.get("kind") in ("model", "texture", "hdri"):
            try:
                preview_png = lab_assets.render_asset_preview(asset["id"], lab_root=a.lab_dir)
            except Exception as exc:
                print(f"warning: preview render failed: {exc}", file=sys.stderr)

        if a.json:
            print(json.dumps({"reused_local": reused, "asset": asset, "preview_png": preview_png}, indent=2))
            return
        tag = "REUSED LOCAL" if reused else "PULLED"
        print(f"[{tag}] {asset['id']} ({asset['kind']}) -> /@assets/{asset['path']}")
        print(f"  provider: {asset.get('provider')} | license: {asset.get('license')} | size: {asset.get('file_size_kb')} KB")
        gltf = asset.get("gltf") or {}
        if gltf.get("size_m"):
            s = gltf["size_m"]
            print(f"  bounds:   {s[0]:.2f} x {s[1]:.2f} x {s[2]:.2f} m | {gltf.get('triangles', 0)} tris | nodes: {len(gltf.get('node_names') or [])} | anims: {', '.join(gltf.get('animations') or []) or 'none'}")
        if preview_png:
            print(f"  preview:  {preview_png}")
        print("\n-- Three.js Drop-In Snippet --")
        print(lab_assets.threejs_snippet(asset))
        return

    if acmd == "inspect":
        asset = lab_assets.get_local_asset(a.asset_id, lab_root=a.lab_dir)
        if not asset:
            raise SystemExit(f"local asset '{a.asset_id}' not found; run `reva assets list` or `reva assets scan`")
        if a.json:
            print(json.dumps(asset, indent=2))
            return
        print(f"=== ASSET INSPECT: {asset['id']} ({asset.get('kind')}) ===")
        print(f"  name:     {asset.get('name')}")
        print(f"  path:     /@assets/{asset.get('path')}")
        print(f"  provider: {asset.get('provider')} ({asset.get('provider_id', '-')}) | license: {asset.get('license')}")
        print(f"  size:     {asset.get('file_size_kb')} KB | tags: {', '.join(asset.get('tags') or [])}")
        if asset.get("maps"):
            print("  PBR maps:")
            for slot, rel in asset["maps"].items():
                print(f"    {slot:16} /@assets/{rel}")
        gltf = asset.get("gltf") or {}
        if gltf:
            if gltf.get("size_m"):
                s = gltf["size_m"]
                print(f"  size (m): W={s[0]:.3f}, H={s[1]:.3f}, D={s[2]:.3f}")
                print(f"  bounds:   min={gltf.get('bounds_min')} max={gltf.get('bounds_max')}")
            print(f"  geometry: {gltf.get('vertices', 0)} verts, {gltf.get('triangles', 0)} tris, {gltf.get('mesh_count', 0)} meshes, {gltf.get('material_count', 0)} materials")
            if gltf.get("node_names"):
                print(f"  nodes:    {', '.join(gltf['node_names'][:20])}")
            if gltf.get("animations"):
                print(f"  anims:    {', '.join(gltf['animations'])}")
            if gltf.get("alpha_modes"):
                print(f"  alpha:    {', '.join(gltf['alpha_modes'])}")
        print("\n-- Three.js Drop-In Snippet --")
        print(lab_assets.threejs_snippet(asset))
        return

    if acmd == "preview":
        try:
            out_png = lab_assets.render_asset_preview(
                a.asset_id,
                out_path=a.out,
                size=a.size,
                gl=a.gl,
                lab_root=a.lab_dir,
            )
        except Exception as exc:
            raise SystemExit(f"preview failed: {exc}")
        print(f"rendered preview -> {out_png}")
        return

    if acmd == "stage":
        try:
            res = lab_assets.stage_asset(a.asset_id, a.to, lab_root=a.lab_dir)
        except Exception as exc:
            raise SystemExit(f"stage failed: {exc}")
        print(f"staged '{res['id']}' ({res['kind']}) -> {res['staged_to']}")
        return


def cmd_radar(a, root):
    if a.laws:
        laws = lab_radar.get_laws(lab_root=a.lab_dir)
        if a.json:
            print(json.dumps(laws, indent=2))
            return
        print("=== REVA GITHUB SKILLS RADAR: DISTILLED ANTI-SLOP CRAFT LAWS ===")
        for sec, rules in laws.items():
            print(f"\n[{sec.upper()}]")
            for idx, rule in enumerate(rules, 1):
                print(f"  {idx}. {rule}")
        return

    if a.show:
        rec = lab_radar.get_repo(a.show, lab_root=a.lab_dir)
        if not rec:
            raise SystemExit(f"radar entry '{a.show}' not found; run `reva lab radar` to list entries")
        if a.json:
            print(json.dumps(rec, indent=2))
            return
        stars = f"{rec['stars']:,}★" if rec.get("stars") else "verified"
        print(f"=== RADAR REPO: {rec['id']} ({rec['repo']} | {stars}) ===")
        print(f"  url:       {rec['url']}")
        print(f"  dimension: {rec['dimension'].upper()} | domain: {rec['domain']} | priority: {rec['priority']}")
        print(f"  summary:   {rec['summary']}")
        print(f"  solves:    {rec['solves']}")
        print(f"  when:      {rec['when_to_use']}")
        print(f"  install:   {rec['install_or_cdn']}")
        print("  techniques:")
        for t in rec.get("techniques", []):
            print(f"    - {t}")
        return

    items = lab_radar.search_radar(
        query=a.query,
        dim=a.dim,
        domain=a.domain,
        priority=a.priority,
        lab_root=a.lab_dir,
    )
    if a.json:
        print(json.dumps(items, indent=2))
        return

    print(f"=== REVA GITHUB VIDEO SKILLS RADAR ({len(items)} repos) ===")
    if not items:
        print("  (no matching GitHub skills/repos found)")
        return
    order = ("2d", "3d", "hybrid")
    grouped = {d: [x for x in items if x.get("dimension") == d] for d in order}
    for d in order:
        bucket = grouped[d]
        if not bucket:
            continue
        print(f"\n--- {d.upper()} ({len(bucket)}) ---")
        for r in bucket:
            stars = f"{r['stars']:>7,d}★" if r.get("stars") else "verified"
            prio = r.get("priority", "").upper()
            print(f"  [{prio:14s}] {r['id']:30s} | {stars:>8s} | {r['repo']}")
            print(f"                   {r['summary'][:110]}")


def build_parser():
    ap = argparse.ArgumentParser(prog="reva-lab", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", help="override workspace root (default: ./studies or REVA_WORKSPACE)")
    ap.add_argument("--lab-dir", help="override lab directory (default: ./lab or REVA_LAB_DIR)")
    ap.add_argument("--studio-dir", help="override studio directory (default: ./studio or REVA_STUDIO_DIR)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("engines", help="probe all registered engines and Branch 1 skills on this machine")
    s.add_argument("--kind")
    s.add_argument("--ready-only", action="store_true")
    s.add_argument("--json", action="store_true")

    s = sub.add_parser("register", help="register or update an engine in lab/engines.json")
    s.add_argument("id")
    s.add_argument("--name")
    s.add_argument("--kind", default="custom")
    s.add_argument("--strengths", required=True, help="comma-separated capability tags")
    s.add_argument("--callable-via", default="")
    s.add_argument("--bin", help="comma-separated CLI executables to probe")
    s.add_argument("--python-module")
    s.add_argument("--skill-names", help="comma-separated Branch 1 skill folder names")
    s.add_argument("--env-var")
    s.add_argument("--limitations")
    s.add_argument("--opt-in-only", action="store_true", help="require explicit user request; exclude from auto-recommendations")
    s.add_argument("--harness")
    s.add_argument("--install-hint")

    sub.add_parser("harnesses", help="list starter test-bench harnesses in lab/harnesses/")

    s = sub.add_parser("recommend", help="recommend matching library patterns and candidate engines for a study")
    s.add_argument("study")
    s.add_argument("--tags", help="comma-separated technique/style tags (e.g. animated-map,route)")
    s.add_argument("--include-opt-in", action="store_true", help="include explicit opt-in engines such as colab-gpu")
    s.add_argument("--json", action="store_true")

    lib = sub.add_parser("library", help="browse, search, or inspect reusable cross-study patterns")
    lsub = lib.add_subparsers(dest="lib_cmd", required=True)
    ls = lsub.add_parser("list", help="list all patterns in lab/library.json")
    ls.add_argument("--category")
    ls.add_argument("--engine")
    ls = lsub.add_parser("search", help="search patterns by keyword or tags")
    ls.add_argument("query", nargs="?")
    ls.add_argument("--tags")
    ls.add_argument("--category")
    ls.add_argument("--engine")
    ls = lsub.add_parser("show", help="show full JSON for one pattern")
    ls.add_argument("pattern_id")
    ls = lsub.add_parser("code", help="inspect saved source code structure, symbols, and libraries for a pattern")
    ls.add_argument("pattern_id")

    sub.add_parser("kit", help="list shared reusable CAD/diagram code primitives in lab/kit/")

    s = sub.add_parser("promote", help="promote a verified coding technique into lab/library.json")
    s.add_argument("study")
    s.add_argument("technique")
    s.add_argument("--id", "--pattern-id", dest="pattern_id")
    s.add_argument("--category")
    s.add_argument("--tags")
    s.add_argument("--target-skill")
    s.add_argument("--template")
    s.add_argument("--summary")
    s.add_argument("--force", action="store_true")

    s = sub.add_parser("promote-style", help="promote a completed prompt style into lab/library.json")
    s.add_argument("study")
    s.add_argument("--style")
    s.add_argument("--id", "--pattern-id", dest="pattern_id")
    s.add_argument("--tags")
    s.add_argument("--summary")

    s = sub.add_parser("sync-app", help="scan Automated-Lunch-Free/styles/* and sync valid styles into lab/library.json")
    s.add_argument("--app")
    s.add_argument("--json", action="store_true")

    st_p = sub.add_parser("styles", help="list, inspect, showcase (3 pics + 1 video), approve/reject, or scaffold 2D/3D studio styles")
    st_sub = st_p.add_subparsers(dest="styles_cmd", required=True)
    sl = st_sub.add_parser("list", help="list all REVA Studio visual styles grouped by 2D and 3D")
    sl.add_argument("--dim", choices=("2d", "3d"), help="filter by 2d or 3d")
    sl.add_argument("--status", choices=("approved", "candidate", "rejected"))
    sl.add_argument("--json", action="store_true")
    ss = st_sub.add_parser("show", help="print full 11-section STYLE.md for a studio style")
    ss.add_argument("slug")
    sinsp = st_sub.add_parser("inspect", help="inspect ONE style in complete isolation (profile, showcase, and matching projects ONLY)")
    sinsp.add_argument("slug")
    sinsp.add_argument("--json", action="store_true")
    si = st_sub.add_parser("init", help="scaffold a new 11-section STYLE.md + style.json under studio/styles/[sandbox|2d|3d/]<slug>/")
    si.add_argument("slug")
    si.add_argument("--dim", choices=("2d", "3d"), default="", help="organize under 2d/ or 3d/")
    si.add_argument("--sandbox", action="store_true", help="create inside isolated studio/styles/sandbox/<slug>/ (recommended when learning a new style)")
    si.add_argument("--engine", default="threejs-r187-webgpu")
    si.add_argument("--from-study", help="measured REVA study slug to extract palette, WPM, aspect, and cuts")
    si.add_argument("--force", action="store_true")
    sf = st_sub.add_parser("fork", help="clone an approved or candidate style safely into studio/styles/sandbox/<new-slug>/")
    sf.add_argument("src_slug")
    sf.add_argument("new_slug")
    sf.add_argument("--note", default="", help="why this fork exists")
    sf.add_argument("--force", action="store_true")
    sp = st_sub.add_parser("promote", help="promote a verified sandbox style into studio/styles/<2d|3d>/<slug>/")
    sp.add_argument("slug")
    sp.add_argument("--dim", choices=("2d", "3d"), default="", help="target dimension folder (2d or 3d)")
    sp.add_argument("--force", action="store_true")
    sv = st_sub.add_parser("verify", help="verify SHA-256 immutability lock hashes on approved studio styles")
    sv.add_argument("slug", nargs="?", default=None)
    sv.add_argument("--json", action="store_true")
    sh = st_sub.add_parser("showcase", help="save 3 hero pictures + 1 demo video into <style>/showcase/")
    sh.add_argument("slug")
    sh.add_argument("--video", required=True, help="best rendered MP4 video for this style")
    sh.add_argument("--at", help="3 comma-separated timestamps in seconds (e.g. 2.5,18.5,48.0)")
    sh.add_argument("--pics", help="optional 3 comma-separated existing image paths instead of extracting from video")
    sa = st_sub.add_parser("approve", help="mark a style as an official APPROVED key channel style")
    sa.add_argument("slug")
    sa.add_argument("--note", default="", help="why this style cleared the channel quality bar")
    sr = st_sub.add_parser("reject", help="mark a style as REJECTED so agents do not use it by default")
    sr.add_argument("slug")
    sr.add_argument("--note", default="", help="why this style was rejected")

    as_p = sub.add_parser("assets", help="search, download, inspect, and preview Three.js 3D models, PBR textures, and HDRIs")
    as_sub = as_p.add_subparsers(dest="assets_cmd", required=True)
    as_sc = as_sub.add_parser("scan", help="scan lab/assets/ and sync lab/assets/catalog.json with glTF metadata")
    as_sc.add_argument("--json", action="store_true")
    as_ls = as_sub.add_parser("list", help="list all local cataloged Three.js assets")
    as_ls.add_argument("--kind", default="all", choices=lab_assets.VALID_KINDS)
    as_ls.add_argument("--json", action="store_true")
    as_sr = as_sub.add_parser("search", help="search local vault + open 3D APIs (Poly Haven, ambientCG, Khronos, Three.js, NASA 3D, Sketchfab)")
    as_sr.add_argument("query", nargs="?", default="")
    as_sr.add_argument("--kind", default="all", choices=lab_assets.VALID_KINDS)
    as_sr.add_argument("--provider", default="all", choices=lab_assets.VALID_PROVIDERS)
    as_sr.add_argument("--limit", type=int, default=12)
    as_sr.add_argument("--json", action="store_true")
    as_pl = as_sub.add_parser("pull", help="download a Three.js asset by ref (provider:[kind:]id or URL) or --query into lab/assets/")
    as_pl.add_argument("ref", nargs="?", default="")
    as_pl.add_argument("--query", help="search and auto-pull the top downloadable match")
    as_pl.add_argument("--kind", default="", help="optional asset kind: model | texture | hdri")
    as_pl.add_argument("--provider", default="all", choices=lab_assets.VALID_PROVIDERS)
    as_pl.add_argument("--res", default="1k", help="preferred texture/HDRI resolution (1k or 2k)")
    as_pl.add_argument("--preview", action="store_true", help="render a 3-angle PNG preview right after pulling")
    as_pl.add_argument("--json", action="store_true")
    as_in = as_sub.add_parser("inspect", help="inspect bounds, polycount, nodes, animations, and Three.js snippet for a local asset")
    as_in.add_argument("asset_id")
    as_in.add_argument("--json", action="store_true")
    as_pv = as_sub.add_parser("preview", help="render a studio PNG preview for a local model, PBR texture, or HDRI")
    as_pv.add_argument("asset_id")
    as_pv.add_argument("--out", help="output PNG path (default: lab/assets/.previews/<id>.png)")
    as_pv.add_argument("--size", default="960x540")
    as_pv.add_argument("--gl", default="auto", choices=("auto", "gpu", "swiftshader"))
    as_st = as_sub.add_parser("stage", help="copy a local asset into a standalone scene folder")
    as_st.add_argument("asset_id")
    as_st.add_argument("--to", required=True, help="target scene assets directory")

    rd = sub.add_parser("radar", help="search verified GitHub 2D & 3D video skills, shaders/VFX, and anti-slop laws")
    rd.add_argument("query", nargs="?", default="", help="optional technique/problem query (e.g. cutaway, particles, lipsync, clouds)")
    rd.add_argument("--dim", choices=lab_radar.VALID_DIMS, help="filter by 2d, 3d, or hybrid")
    rd.add_argument("--domain", help="filter by domain substring (e.g. 2d_engines, vfx, blender, agent_skill)")
    rd.add_argument("--priority", choices=lab_radar.VALID_PRIORITIES, help="filter by REVA adoption priority")
    rd.add_argument("--show", help="print full techniques, solves, and install/CDN for one repo id")
    rd.add_argument("--laws", action="store_true", help="print distilled Universal, Anti-Slop 2D, and Anti-Slop 3D craft laws")
    rd.add_argument("--json", action="store_true")

    return ap


def main(argv=None):
    ap = build_parser()
    a = ap.parse_args(argv)
    root = C.workspace_root(a.root)
    handlers = {
        "engines": cmd_engines,
        "register": cmd_register,
        "harnesses": cmd_harnesses,
        "recommend": cmd_recommend,
        "library": cmd_library,
        "kit": cmd_kit,
        "promote": cmd_promote,
        "promote-style": cmd_promote_style,
        "sync-app": cmd_sync_app,
        "styles": cmd_styles,
        "assets": cmd_assets,
        "radar": cmd_radar,
    }
    handlers[a.cmd](a, root)


if __name__ == "__main__":
    main()
