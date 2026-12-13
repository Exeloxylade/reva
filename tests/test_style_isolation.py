"""Regression tests for REVA Style Isolation, Immutability Locks, Sandbox Forking,
Boundary Linting, PreToolUse Guard Hook, and Workspace-to-Plugin Skill Sync."""
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
KIT = ROOT / "lab" / "kit"
for p in (str(SCRIPTS), str(KIT)):
    if p not in sys.path:
        sys.path.insert(0, p)

import channel_memory  # noqa: E402
import focus_ops  # noqa: E402
import plugin_sync  # noqa: E402
import reva_flow  # noqa: E402
import reva_gate  # noqa: E402
import reva_style_lint  # noqa: E402
from scripts import sfx_learning  # noqa: E402
import skill_finder  # noqa: E402
import studio_styles  # noqa: E402
import style_registry as SR  # noqa: E402
import wp_backup  # noqa: E402
from PIL import Image  # noqa: E402


def _load_guard_module():
    spec = importlib.util.spec_from_file_location(
        "guard_locked_styles",
        ROOT / ".agents" / "scripts" / "guard_locked_styles.py",
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestStyleIsolationArchitecture(unittest.TestCase):
    def test_umbrella_format_routing_separates_long_and_short_profiles(self):
        long_p = SR.load_style_profile("weird-protocol-finance-channel", fmt="long")
        short_p = SR.load_style_profile("weird-protocol-finance-channel", fmt="short")
        stick_p = SR.load_style_profile("stickman-finance-2d")
        three_p = SR.load_style_profile("blender-webgpu-25d")

        self.assertEqual(long_p["id"], "weird-protocol")
        self.assertTrue(long_p["audio"]["allow_music"])
        self.assertFalse(long_p["audio"]["ducking"])
        self.assertEqual(long_p["audio"]["sfx_rel_db"], -7.0)
        self.assertEqual(long_p["video"]["size"], "1920x1080")

        self.assertEqual(short_p["id"], "weird-protocol-shorts")
        self.assertFalse(short_p["audio"]["allow_music"])
        self.assertEqual(short_p["audio"]["sfx_rel_db"], -9.5)
        self.assertEqual(short_p["video"]["size"], "1080x1920")

        self.assertFalse(stick_p["audio"]["allow_meme_sfx"])
        self.assertTrue(stick_p["audio"]["ducking"])
        self.assertEqual(stick_p["video"]["palette"]["primary_bg"], "#F3EDE1")

        self.assertFalse(three_p["audio"]["allow_meme_sfx"])
        self.assertEqual(three_p["audio"]["lufs_target"], -14.0)

    def test_repo_approved_styles_all_pass_sha256_lock_verification(self):
        results = studio_styles.verify_styles()
        approved = [r for r in results if r["status"] != "UNLOCKED"]
        self.assertGreaterEqual(len(approved), 5)
        for r in approved:
            self.assertTrue(r["ok"], f"Approved style lock failed: {r}")
            self.assertEqual(r["status"], "LOCKED_OK")

    def test_approved_style_immutability_fork_and_promote_in_isolated_studio(self):
        with tempfile.TemporaryDirectory() as td:
            tmp_studio = Path(td) / "studio"
            shutil.copytree(ROOT / "studio", tmp_studio, ignore=shutil.ignore_patterns("showcase", "assets", "youtube"))

            # 1) Refuses to overwrite an approved style even with force=True
            with self.assertRaises(PermissionError):
                studio_styles.init_style("weird-protocol", dimension="2d", studio_root=str(tmp_studio), force=True)

            # 2) Fork clones safely into sandbox/ as an unlocked candidate
            fk = studio_styles.fork_style("weird-protocol", "weird-protocol-v2", note="pilot test", studio_root=str(tmp_studio))
            fork_dir = Path(fk["dir"])
            self.assertEqual(fork_dir.parent.name, "sandbox")
            fork_prof = json.loads((fork_dir / "style.json").read_text(encoding="utf-8"))
            self.assertFalse(fork_prof["locked"])
            self.assertEqual(fork_prof["status"], "candidate")
            self.assertEqual(fork_prof["forked_from"]["style_id"], "weird-protocol")

            # Original approved style remains completely intact
            orig_chk = SR.verify_style_lock(tmp_studio / "styles" / "2d" / "weird-protocol")
            self.assertEqual(orig_chk["status"], "LOCKED_OK")

            # 3) Tampering with approved style is immediately detected as DRIFTED
            md = tmp_studio / "styles" / "2d" / "weird-protocol" / "STYLE.md"
            md.write_text(md.read_text(encoding="utf-8") + "\n<!-- unauthorized edit -->\n", encoding="utf-8")
            drifted = SR.verify_style_lock(tmp_studio / "styles" / "2d" / "weird-protocol")
            self.assertFalse(drifted["ok"])
            self.assertEqual(drifted["status"], "DRIFTED")
            self.assertIn("STYLE.md", drifted["drifted_files"])

            # 4) Promote moves sandbox style cleanly into 2d/
            pr = studio_styles.promote_style("weird-protocol-v2", dimension="2d", studio_root=str(tmp_studio))
            self.assertTrue((tmp_studio / "styles" / "2d" / "weird-protocol-v2" / "style.json").is_file())
            self.assertFalse(fork_dir.exists())
            self.assertEqual(pr["dimension"], "2d")

    def test_style_boundary_lint_catches_cross_style_contamination(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)

            # A) Clean Long weird-protocol project -> PASS
            clean_long = base / "ep-clean"
            (clean_long / "shared").mkdir(parents=True)
            (clean_long / "shared" / "fusion_style.css").write_text("body{}", encoding="utf-8")
            (clean_long / "shared" / "weird_protocol_kit.js").write_text("window.WP={};", encoding="utf-8")
            (clean_long / "ch1.html").write_text(
                '<link rel="stylesheet" href="shared/fusion_style.css">'
                '<script src="shared/weird_protocol_kit.js"></script><script>WP.registerFusionPage(60);</script>',
                encoding="utf-8",
            )
            SR.write_project_lock(clean_long, "weird-protocol", fmt="long")
            rep_ok = reva_style_lint.analyze_project_style(clean_long)
            self.assertEqual(rep_ok["status"], "PASS", rep_ok["issues"])

            # B) Long weird-protocol contaminated with Short canvas SCEE.create -> FAIL
            bad_long = base / "ep-bad-canvas"
            (bad_long / "shared").mkdir(parents=True)
            (bad_long / "shared" / "scee_draw.js").write_text("", encoding="utf-8")
            (bad_long / "ch1.html").write_text(
                '<script src="shared/scee_draw.js"></script><script>const c = SCEE.create(cv);</script>',
                encoding="utf-8",
            )
            SR.write_project_lock(bad_long, "weird-protocol", fmt="long")
            rep_bl = reva_style_lint.analyze_project_style(bad_long)
            self.assertEqual(rep_bl["status"], "FAIL")
            codes_bl = {i["code"] for i in rep_bl["issues"]}
            self.assertTrue({"FORBIDDEN_ENGINE_PATTERN", "WRONG_PRIMARY_ENGINE"} <= codes_bl)

            # C) Short weird-protocol-shorts contaminated with music -> FAIL
            bad_short = base / "short-with-music"
            (bad_short / "shared").mkdir(parents=True)
            (bad_short / "audio").mkdir(parents=True)
            (bad_short / "shared" / "scee_draw.js").write_text("", encoding="utf-8")
            (bad_short / "audio" / "master_music_cues.json").write_text('{"cues":[]}', encoding="utf-8")
            SR.write_project_lock(bad_short, "weird-protocol-shorts", fmt="short")
            rep_bs = reva_style_lint.analyze_project_style(bad_short)
            self.assertEqual(rep_bs["status"], "FAIL")
            self.assertIn("MUSIC_FORBIDDEN_IN_STYLE", {i["code"] for i in rep_bs["issues"]})

            # D) stickman-finance-2d contaminated with Little Weirdo sprite, fusion CSS, and meme SFX -> FAIL
            bad_stick = base / "doc-contaminated"
            (bad_stick / "shared" / "sprites").mkdir(parents=True)
            (bad_stick / "audio").mkdir(parents=True)
            (bad_stick / "shared" / "fusion_style.css").write_text("", encoding="utf-8")
            (bad_stick / "shared" / "sprites" / "weirdo_happy.png").write_bytes(b"png")
            (bad_stick / "audio" / "master_events.json").write_text(
                json.dumps({"dur": 30, "ev": [{"t": 2.0, "sample": "vine_boom"}, {"t": 5.0, "sample": "fart_meme"}]}),
                encoding="utf-8",
            )
            SR.write_project_lock(bad_stick, "stickman-finance-2d", fmt="documentary")
            rep_st = reva_style_lint.analyze_project_style(bad_stick)
            self.assertEqual(rep_st["status"], "FAIL")
            codes_st = {i["code"] for i in rep_st["issues"]}
            self.assertTrue(
                {"FORBIDDEN_SHARED_FILE", "FORBIDDEN_STYLE_ASSET", "MEME_SFX_FORBIDDEN_IN_STYLE"} <= codes_st,
                codes_st,
            )

    def test_gate_reads_project_lockfile_over_folder_name_heuristics(self):
        with tempfile.TemporaryDirectory() as td:
            # Folder name has "short" in it, but project.json pins documentary style
            p = Path(td) / "short-named-but-doc"
            p.mkdir()
            SR.write_project_lock(p, "stickman-finance-2d", fmt="documentary")
            self.assertEqual(reva_gate._infer_format(p, "auto"), "documentary")

    def test_pretooluse_guard_hook_protects_approved_styles_finished_projects_and_plugin_skills(self):
        guard = _load_guard_module()
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td) / "ws"
            pl_skills = Path(td) / "plugin" / "skills"
            (ws / "studio" / "styles" / "2d" / "weird-protocol").mkdir(parents=True)
            (ws / "studio" / "styles" / "2d" / "weird-protocol" / "style.json").write_text(
                json.dumps({"id": "weird-protocol", "status": "approved", "locked": True}),
                encoding="utf-8",
            )
            (ws / "studio" / "styles" / "sandbox" / "exp-v2").mkdir(parents=True)
            (ws / "projects" / "done-ep" / "qc").mkdir(parents=True)
            (ws / "projects" / "done-ep" / "project.json").write_text(
                json.dumps({"style_id": "weird-protocol", "status": "finished"}),
                encoding="utf-8",
            )
            (ws / "projects" / "wip-ep").mkdir(parents=True)
            (ws / "projects" / "wip-ep" / "project.json").write_text(
                json.dumps({"style_id": "weird-protocol", "status": "active"}),
                encoding="utf-8",
            )
            pl_skills.mkdir(parents=True)

            # Deny approved style edit
            r1 = guard.evaluate_path(str(ws / "studio" / "styles" / "2d" / "weird-protocol" / "STYLE.md"), workspace_root=ws, plugin_skills_dir=pl_skills)
            self.assertEqual(r1["decision"], "deny")

            # Allow sandbox edit
            r2 = guard.evaluate_path(str(ws / "studio" / "styles" / "sandbox" / "exp-v2" / "STYLE.md"), workspace_root=ws, plugin_skills_dir=pl_skills)
            self.assertEqual(r2["decision"], "allow")

            # Deny finished project source edit
            r3 = guard.evaluate_path(str(ws / "projects" / "done-ep" / "ch1.html"), workspace_root=ws, plugin_skills_dir=pl_skills)
            self.assertEqual(r3["decision"], "deny")

            # Allow finished project qc/ review board refresh
            r4 = guard.evaluate_path(str(ws / "projects" / "done-ep" / "qc" / "review_board.html"), workspace_root=ws, plugin_skills_dir=pl_skills)
            self.assertEqual(r4["decision"], "allow")

            # Allow active project source edit
            r5 = guard.evaluate_path(str(ws / "projects" / "wip-ep" / "ch1.html"), workspace_root=ws, plugin_skills_dir=pl_skills)
            self.assertEqual(r5["decision"], "allow")

            # Deny direct plugin skill edit
            r6 = guard.evaluate_path(str(pl_skills / "reva-qa" / "SKILL.md"), workspace_root=ws, plugin_skills_dir=pl_skills)
            self.assertEqual(r6["decision"], "deny")

            # Also test CLI stdin/stdout JSON contract end-to-end
            proc = subprocess.run(
                [sys.executable, str(ROOT / ".agents" / "scripts" / "guard_locked_styles.py")],
                input=json.dumps({"toolCall": {"name": "edit_file", "args": {"Path": str(ROOT / "studio" / "styles" / "2d" / "weird-protocol" / "STYLE.md")}}}),
                capture_output=True, text=True, check=True,
            )
            out = json.loads(proc.stdout)
            self.assertEqual(out["decision"], "deny")

    def test_gemini_md_is_style_agnostic_and_plugin_skills_are_in_sync(self):
        gemini_txt = (ROOT / "GEMINI.md").read_text(encoding="utf-8")
        for leaked_taste in ("wp_master_mix.py", "fart_meme", "Little Weirdo", "-7.0 dB", "spongebob_fail"):
            self.assertNotIn(leaked_taste, gemini_txt, f"Channel-specific rule leaked into global GEMINI.md: {leaked_taste}")
        self.assertIn("Style Isolation", gemini_txt)

        if plugin_sync.DEFAULT_PLUGIN_DIR.is_dir():
            drift = plugin_sync.check_drift()
            self.assertTrue(drift["ok"], f"Workspace vs plugin skills drifted: {drift}")

    def test_locked_runtime_kit_files_are_guarded_and_hashed(self):
        guard = _load_guard_module()
        # Global lab/kit runtime files owned by approved weird-protocol MUST be denied
        for rel in ("lab/kit/fusion_style.css", "lab/kit/weird_protocol.css", "lab/kit/weird_protocol_kit.js"):
            r = guard.evaluate_path(str(ROOT / rel))
            self.assertEqual(r["decision"], "deny", f"Expected deny for locked runtime kit file {rel}")

        # Local per-video refinement inside an active project MUST remain allowed
        r_local = guard.evaluate_path(str(ROOT / "projects" / "fed-nvidia-same-week" / "shared" / "fusion_style.css"))
        self.assertEqual(r_local["decision"], "allow")

        # Tampering a locked_kit_files file in an isolated workspace triggers DRIFTED
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td) / "ws"
            sdir = ws / "studio" / "styles" / "2d" / "demo-style"
            kfile = ws / "lab" / "kit" / "demo_kit.js"
            sdir.mkdir(parents=True)
            kfile.parent.mkdir(parents=True)
            kfile.write_text("window.DEMO = 1;\n", encoding="utf-8")
            (sdir / "STYLE.md").write_text("# Demo\n", encoding="utf-8")
            (sdir / "style.json").write_text(
                json.dumps({
                    "id": "demo-style",
                    "status": "approved",
                    "locked": True,
                    "locked_kit_files": ["lab/kit/demo_kit.js"],
                }),
                encoding="utf-8",
            )
            SR.lock_style(sdir, workspace_root=ws)
            self.assertEqual(SR.verify_style_lock(sdir, workspace_root=ws)["status"], "LOCKED_OK")
            kfile.write_text("window.DEMO = 999; // tampered\n", encoding="utf-8")
            chk = SR.verify_style_lock(sdir, workspace_root=ws)
            self.assertEqual(chk["status"], "DRIFTED")
            self.assertIn("@root/lab/kit/demo_kit.js", chk["drifted_files"])

    def test_channel_memory_and_sfx_learning_isolate_by_style_family(self):
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            mem_file = tdp / "mem.json"
            sample_text = (
                "Federal Reserve policymakers raised interest rates to four point two five percent on Tuesday. "
                "Speculative datacenter developers borrowed heavily against empty concrete warehouse shells across Texas. "
                "Credit spreads widened rapidly while equity analysts revised forward revenue multiples lower."
            )
            tokens = channel_memory.tokenize(sample_text)
            shingles = channel_memory.make_shingles(tokens, 4)
            import hashlib
            sh_hashes = sorted({hashlib.md5(s.encode("utf-8")).hexdigest()[:12] for s in shingles})
            mem = {
                "version": "2.0.0",
                "updated_at": "",
                "projects": {
                    "ep-weird-1": {
                        "slug": "ep-weird-1",
                        "title": "Weird Ep 1",
                        "format": "long",
                        "style_id": "weird-protocol",
                        "style_family": "weird-protocol",
                        "word_count": len(tokens),
                        "keywords": channel_memory.top_keywords(tokens),
                        "shingle_hashes": sh_hashes,
                        "sentences": channel_memory.split_sentences(sample_text),
                        "visual_dhashes": [],
                    }
                },
            }
            channel_memory.save_memory(mem, mem_file)

            # Different style family (stickman-finance-2d) does NOT falsely collide with weird-protocol
            res_diff = channel_memory.check_against_memory(
                "ep-stick-1", sample_text, mem_path=mem_file, style_id="stickman-finance-2d"
            )
            self.assertEqual(res_diff["status"], "PASS")
            self.assertEqual(res_diff["matches"], [])

            # Same style family (weird-protocol) DOES catch overlap
            res_same = channel_memory.check_against_memory(
                "ep-weird-2", sample_text, mem_path=mem_file, style_id="weird-protocol"
            )
            self.assertEqual(res_same["status"], "FAIL")

            # sfx_learning.brief() skips stickman-finance-2d even if TREATMENT mentions "Weird Protocol"
            stick_proj = tdp / "stick-proj"
            stick_proj.mkdir()
            (stick_proj / "TREATMENT.md").write_text("Compared to Weird Protocol this is warmer.", encoding="utf-8")
            SR.write_project_lock(stick_proj, "stickman-finance-2d", fmt="documentary")
            sfx_learning.brief(stick_proj, tdp / "studies")
            self.assertFalse((stick_proj / "qc" / "sfx_direction.json").exists())

    def test_visual_parity_sheet_and_canvas_drift_detection(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            # 1) Dark episode sheet inside pure-white weird-protocol-shorts -> generates parity sheet & warns
            p_short = base / "short-dark-drift"
            (p_short / "shared").mkdir(parents=True)
            (p_short / "qc").mkdir(parents=True)
            (p_short / "shared" / "scee_draw.js").write_text("", encoding="utf-8")
            Image.new("RGB", (640, 360), (15, 16, 19)).save(p_short / "qc" / "qc_sheet.jpg")
            SR.write_project_lock(p_short, "weird-protocol-shorts", fmt="short")
            rep_s = reva_style_lint.analyze_project_style(p_short)
            self.assertTrue((p_short / "qc" / "style_parity_sheet.jpg").is_file())
            self.assertEqual(rep_s["visual_parity"]["status"], "CHECKED")
            self.assertIn("VISUAL_DRIFT_NON_WHITE_CANVAS", {i["code"] for i in rep_s["issues"]})

            # 2) Stark pure-white sheet inside warm-parchment stickman-finance-2d -> warns
            p_stick = base / "stick-white-drift"
            (p_stick / "qc").mkdir(parents=True)
            Image.new("RGB", (640, 360), (255, 255, 255)).save(p_stick / "qc" / "qc_sheet.jpg")
            SR.write_project_lock(p_stick, "stickman-finance-2d", fmt="documentary")
            rep_k = reva_style_lint.analyze_project_style(p_stick)
            self.assertTrue((p_stick / "qc" / "style_parity_sheet.jpg").is_file())
            self.assertIn("VISUAL_DRIFT_STARK_WHITE", {i["code"] for i in rep_k["issues"]})

    def test_wp_backup_governance_layer_captures_rules_hooks_and_skills(self):
        gov = {p.resolve().relative_to(ROOT.resolve()).as_posix() for _layer, p in wp_backup.collect_governance_files()}
        for expected in (
            "GEMINI.md",
            ".agents/hooks.json",
            ".agents/scripts/guard_locked_styles.py",
            "scripts/style_registry.py",
            "scripts/skill_finder.py",
            "skills/weird-protocol-finance-channel/SKILL.md",
        ):
            self.assertIn(expected, gov)

    def test_flow2api_transparent_png_cutout_trim_and_style_art_direction(self):
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            # 1) Create a synthetic 200x200 pure-white image with a centered 40x40 red square
            src = tdp / "raw.png"
            im = Image.new("RGB", (200, 200), (255, 255, 255))
            for y in range(80, 120):
                for x in range(80, 120):
                    im.putpixel((x, y), (220, 38, 38))
            im.save(src)

            out_png = tdp / "cutout.png"
            path, size_bytes, w, h = reva_flow.raster_to_transparent_png(src, out_png, bg_tol=20, trim=True, pad=6)
            self.assertEqual(Path(path), out_png)
            self.assertGreater(size_bytes, 0)
            res = Image.open(out_png)
            self.assertEqual(res.mode, "RGBA")
            # Trimmed closely around the 40x40 square + 6px pad on each side -> 52x52
            self.assertEqual((w, h), (52, 52))
            self.assertEqual(res.getpixel((0, 0))[3], 0)
            self.assertEqual(res.getpixel((26, 26))[3], 255)

            # 2) Style-locked prompt injection for weird-protocol PNG vs stickman-finance-2d room plate
            wp_prompt, _refs, wp_sid = reva_flow.apply_style_art_direction("wooden gavel", kind="png", style="weird-protocol")
            self.assertEqual(wp_sid, "weird-protocol")
            self.assertIn("#111827", wp_prompt)
            self.assertIn("#FFFFFF", wp_prompt)

            st_prompt, _refs2, st_sid = reva_flow.apply_style_art_direction("trading floor", kind="image", style="stickman-finance-2d")
            self.assertEqual(st_sid, "stickman-finance-2d")
            self.assertIn("Crayon Capital", st_prompt)
            self.assertIn("ZERO people", st_prompt)

            # 3) --project resolves project.json automatically
            proj = tdp / "ep-flow"
            proj.mkdir()
            SR.write_project_lock(proj, "weird-protocol-shorts", fmt="short")
            sh_prompt, _refs3, sh_sid = reva_flow.apply_style_art_direction("money printer", kind="png", project=str(proj))
            self.assertEqual(sh_sid, "weird-protocol-shorts")
            self.assertIn("whiteboard", sh_prompt.lower())

    def test_migrated_map_and_chart_skills_are_self_contained_and_discoverable(self):
        required_skills = ("map-video", "vector-world-map", "animated-map", "editorial-datacenter-map", "finance-charts")
        for sk in required_skills:
            md = ROOT / "skills" / sk / "SKILL.md"
            self.assertTrue(md.is_file(), f"Missing canonical skill {md}")
            txt = md.read_text(encoding="utf-8")
            self.assertNotIn(".kiro\\crew", txt)
            self.assertNotIn("KIROCREW_SCRATCH", txt)

        map_hits = {r["slug"] for r in skill_finder.find_skills("map")}
        self.assertTrue({"map-video", "vector-world-map", "animated-map", "editorial-datacenter-map"} <= map_hits, map_hits)
        chart_hits = {r["slug"] for r in skill_finder.find_skills("finance chart")}
        self.assertIn("finance-charts", chart_hits)

        # Reusable offline vector map kit files exist in lab/kit/
        for rel in (
            "lab/kit/reva_world_map.js",
            "lab/kit/geo/d3.min.js",
            "lab/kit/geo/topojson-client.min.js",
            "lab/kit/geo/countries-50m.json",
            "skills/map-video/scripts/bake-map.mjs",
            "skills/map-video/templates/route-short/make_shots.py",
        ):
            self.assertTrue((ROOT / rel).is_file(), f"Missing reusable kit asset: {rel}")

    def test_flow2api_single_session_batch_runs_one_bridge_call_and_postprocesses_pngs(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            proj = tdp / "ep-batch"
            proj.mkdir()
            SR.write_project_lock(proj, "weird-protocol", fmt="long")

            # Existing file for --skip-existing verification
            existing = tdp / "already_done.png"
            existing.write_bytes(b"x" * 200)

            bridge_calls = []

            def fake_bridge(payload, **kwargs):
                bridge_calls.append(payload)
                results = []
                for idx, j in enumerate(payload["jobs"]):
                    im = Image.new("RGB", (120, 120), (255, 255, 255))
                    for y in range(40, 80):
                        for x in range(40, 80):
                            im.putpixel((x, y), (220, 38, 38))
                    im.save(j["outFile"])
                    results.append({
                        "index": idx,
                        "id": j["id"],
                        "ok": True,
                        "kind": j["kind"],
                        "model": j["model"],
                        "out_file": j["outFile"],
                        "bytes": Path(j["outFile"]).stat().st_size,
                    })
                return {"ok": True, "results": results, "logs": []}

            manifest = tdp / "batch.json"
            manifest.write_text(json.dumps({
                "kind": "png",
                "aspect": "1:1",
                "shots": [
                    {"id": "skip_me", "prompt": "skip prop", "out": "already_done.png"},
                    {"id": "gavel", "prompt": "wooden gavel", "out": "gavel.png"},
                    {"id": "vault", "prompt": "cracked steel vault", "out": "vault.png", "refs": ["gavel.png"]},
                ],
            }), encoding="utf-8")

            jobs, defaults, mdir = reva_flow.load_batch_manifest(str(manifest))
            with patch.object(reva_flow, "_should_use_http", return_value=False), \
                 patch.object(reva_flow, "_run_alf_bridge", side_effect=fake_bridge):
                res = reva_flow.generate_batch(
                    jobs,
                    base_dir=mdir,
                    out_dir=mdir,
                    defaults=defaults,
                    project=str(proj),
                    skip_existing=True,
                )

            # Exactly ONE persistent bridge session for all remaining items
            self.assertEqual(len(bridge_calls), 1)
            self.assertEqual(bridge_calls[0]["action"], "batch")
            self.assertEqual(len(bridge_calls[0]["jobs"]), 2)
            # Weird Protocol flow_art automatically injected into every job's prompt
            self.assertIn("#111827", bridge_calls[0]["jobs"][0]["prompt"])
            self.assertTrue(res["ok"])
            self.assertEqual((res["generated"], res["skipped"], res["failed"]), (2, 1, 0))
            # Outputs were post-processed to transparent trimmed RGBA PNGs
            for name in ("gavel.png", "vault.png"):
                im = Image.open(tdp / name)
                self.assertEqual(im.mode, "RGBA")
                self.assertEqual(im.getpixel((0, 0))[3], 0)
                self.assertFalse((tdp / f"{Path(name).stem}_raw.png").exists())

    def test_active_focus_read_guard_and_isolated_style_inspect(self):
        # 1) Isolated single-style inspect returns ONLY weird-protocol family projects (zero stickman/crayon/3d)
        info = studio_styles.inspect_style("weird-protocol")
        self.assertEqual(info["slug"], "weird-protocol")
        proj_slugs = {p["slug"] for p in info["projects"]}
        self.assertIn("fed-hike-nvidia-crash", proj_slugs)
        self.assertNotIn("stickman-finance-2d-showcase", proj_slugs)
        self.assertNotIn("crayon-capital-showcase", proj_slugs)

        # 2) Active focus read-scope guard blocks reading OTHER styles, skills, MY-STYLES.md, and foreign projects
        guard = _load_guard_module()
        with tempfile.TemporaryDirectory() as td:
            fp = Path(td) / "focus.json"
            focus_ops.set_focus("weird-protocol", focus_path=fp)

            # Allowed reads under weird-protocol focus
            for allowed in (
                ROOT / "studio" / "styles" / "2d" / "weird-protocol" / "STYLE.md",
                ROOT / "studio" / "styles" / "2d" / "weird-protocol-shorts" / "STYLE.md",
                ROOT / "projects" / "fed-hike-nvidia-crash" / "TREATMENT.md",
                ROOT / "skills" / "weird-protocol-finance-channel" / "SKILL.md",
                ROOT / "skills" / "map-video" / "SKILL.md",
                ROOT / "skills" / "vector-world-map" / "SKILL.md",
            ):
                r = guard.evaluate_path(str(allowed), tool_name="read_file", focus_path=fp)
                self.assertEqual(r["decision"], "allow", f"Expected allow for {allowed}: {r}")

            # Denied reads under weird-protocol focus (other styles, exclusive skills, foreign projects, MY-STYLES.md)
            for denied in (
                ROOT / "studio" / "MY-STYLES.md",
                ROOT / "studio" / "styles" / "2d" / "stickman-finance-2d" / "STYLE.md",
                ROOT / "studio" / "styles" / "3d" / "blender-webgpu-25d" / "STYLE.md",
                ROOT / "skills" / "stickman-finance-2d" / "SKILL.md",
                ROOT / "skills" / "blender-threejs-25d" / "SKILL.md",
                ROOT / "projects" / "stickman-finance-2d-showcase" / "TREATMENT.md",
            ):
                r = guard.evaluate_path(str(denied), tool_name="read_file", focus_path=fp)
                self.assertEqual(r["decision"], "deny", f"Expected deny for {denied}: {r}")

            # Clearing focus restores normal read access immediately
            focus_ops.clear_focus(focus_path=fp)
            r_after = guard.evaluate_path(
                str(ROOT / "studio" / "styles" / "2d" / "stickman-finance-2d" / "STYLE.md"),
                tool_name="read_file",
                focus_path=fp,
            )
            self.assertEqual(r_after["decision"], "allow")


if __name__ == "__main__":
    unittest.main()
