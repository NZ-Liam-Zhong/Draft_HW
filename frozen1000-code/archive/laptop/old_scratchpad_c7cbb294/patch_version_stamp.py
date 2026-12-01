"""Version stamps (user-approved 2026-11-06): every export records what made it, so a scene can be traced and re-exported
when Isaac / PhysX change. manifest.json gets "versions" (exporter fingerprint + the version-sensitive workarounds
applied); isaac_check.json gets "versions" (the Isaac, Kit and PhysX versions it actually ran on + physics settings)."""
import sys, shutil
exp, chk = sys.argv[1], sys.argv[2]
t = open(exp).read(); shutil.copy(exp, exp + ".bak_versions")
a = '''            "options": dataclasses.asdict(self.opts),
        }
        (self.out / "manifest.json").write_text(json.dumps(manifest, indent=2))'''
assert t.count(a) == 1
t = t.replace(a, '''            "options": dataclasses.asdict(self.opts),
            "versions": _version_stamp(self.counts),
        }
        (self.out / "manifest.json").write_text(json.dumps(manifest, indent=2))''')
helper = '''

def _version_stamp(counts) -> dict:
    """What produced this export, and which version-specific workarounds it applied (2026-11-06). The workarounds are
    tuned to the Isaac/PhysX the delivery gates run (6.2, GPU dynamics, TGS); a different version must re-check them."""
    import os
    here = Path(__file__).resolve().parent
    fp = {}
    for f in ("usd_export.py", "isaac_check.py", "grain_check.py", "roundtrip.py", "validate.py"):
        try:
            fp[f] = hashlib.sha256((here / f).read_bytes()).hexdigest()[:16]
        except OSError:
            pass
    return {
        "exporter_sha256_16": fp,
        "gates_target": {"isaac_sim": "6.2.0", "physx_pipeline": "GPU", "solver": "TGS"},
        "workarounds": {
            "articulation_link_break_limits": {
                "applied_to_joints": int(counts.get("articulation_link_break_limits_scaled", 0)),
                "why": "PhysX (Isaac 6.2, GPU, TGS) sums a maximal joint's force over position iterations when a body "
                       "is an articulation link; breakForce/breakTorque scaled by that count, physical limit in "
                       "customData rss:break_force_n / rss:break_torque_nm",
            },
            "screw_host_filter": {"applied_to_screws": int(counts.get("screw_host_filtered", 0))},
            "soft_rest_cap_m": os.environ.get("RSS_SOFT_REST_CAP_M", "default"),
        },
    }
'''
t = t.rstrip("\n") + "\n" + helper
open(exp, "w").write(t)

c = open(chk).read(); shutil.copy(chk, chk + ".bak_versions")
b = '''    except Exception as exc:  # noqa: BLE001 - the report is the product
        report.update(ok=False, error=f"{type(exc).__name__}: {exc}")
    (out_dir / "isaac_check.json").write_text(json.dumps(report, indent=2))'''
assert c.count(b) == 1
c = c.replace(b, '''    except Exception as exc:  # noqa: BLE001 - the report is the product
        report.update(ok=False, error=f"{type(exc).__name__}: {exc}")
    try:  # what this check actually ran on (2026-11-06): traceable across Isaac / PhysX versions
        import importlib.metadata as _md
        import omni.kit.app as _kit
        _app = _kit.get_app(); _em = _app.get_extension_manager()
        def _ext(n):
            try:
                return (_em.get_extension_dict(_em.get_enabled_extension_id(n)) or {}).get("package", {}).get("version")
            except Exception:  # noqa: BLE001
                return None
        report["versions"] = {"isaacsim": _md.version("isaacsim"), "kit": _app.get_build_version(),
                              "omni.physx": _ext("omni.physx"), "manifest_solver": manifest.get("solver"),
                              "gpu": a.gpu is not None if hasattr(a, "gpu") else None}
    except Exception as exc:  # noqa: BLE001
        report["versions"] = {"error": f"{type(exc).__name__}: {exc}"}
    (out_dir / "isaac_check.json").write_text(json.dumps(report, indent=2))''')
open(chk, "w").write(c)
print("patched both")
