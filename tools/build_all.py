"""Full standalone build and verification pipeline for GreasyCratez Voltz.

    python tools/build_all.py [--wav]

Order: parameter contract -> leveled factory bank -> DSP probe -> native build (params.json) ->
live skin over baked 3D plates -> logo check -> Sounds mode tile & Track Edit icon ->
full SDK build (native + arm32 + arm64 + validator) -> host_sim -> preset_report_check ->
preview_ui -> package zip.
"""
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
os.chdir(root)
sdk = Path(os.environ.get("MPC_SDK", root.parents[1])).resolve()
hand = Path(os.environ.get("GC_HANDBOOK", sdk / "plugins/GreasyCratez-Handbook"))
py = sys.executable


def run(*args, log=None, env=None):
    print(">", *args, flush=True)
    r = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
    text = r.stdout.decode(errors="replace")
    print(text, flush=True)
    if log:
        Path("build/" + log).write_text(text, encoding="utf-8")
    r.check_returncode()
    return text


def main():
    ext = ".exe" if os.name == "nt" else ""
    dll = "build/native/voltz." + ("dll" if ext else "dylib" if sys.platform == "darwin" else "so")
    sim = sdk / ".sdk-tools" / ("host_sim" + ext)
    report = sdk / ".sdk-tools" / ("preset_report_check" + ext)
    Path("build").mkdir(exist_ok=True)

    run(py, "tools/panel.py")
    run(py, "tools/bank.py", *(["--level"] if Path("tools/bank_levels.json").exists() else []))

    sys.path.insert(0, str(sdk / "tools"))
    from build import find_zig
    compiler = find_zig() + ["c++"]
    probe = root / "build" / ("probe" + ext)
    run(*compiler, "-std=c++17", "-O2", "-I" + str(sdk / "framework"), "-o", str(probe), "tests/probe.cpp")
    Path("build/demo").mkdir(exist_ok=True)
    run(str(probe), *(["--wav"] if "--wav" in sys.argv else []), log="probe.log")

    shutil.rmtree("skins", ignore_errors=True)
    run(py, str(sdk / "tools/build.py"), str(root), "--target", "native", log="native.log")
    run(py, "tools/make_skin.py", "build/params.json", "skins", "--preview", "docs/skin-preview", log="skin.log")

    if (hand / "tools/logo_check.py").exists():
        run(py, str(hand / "tools/logo_check.py"), str(root))

    run(py, str(sdk / "tools/make_tile.py"), str(root),
        "--background", "build/tile_art.png", "--dim", "0.14", "--blur", "0",
        "--accent", "#e86e30", "--preview", "build/grid.png")

    run(py, str(sdk / "tools/build.py"), str(root), log="sdk.log")
    run(str(sim), dll, "test", "--wav", "build/test.wav", log="host.log")
    if report.exists():
        run(str(report), dll, log="preset.log")
    else:
        print("Preset reporting checker unavailable. Run before release.")

    run(py, str(sdk / "tools/preview_ui.py"), str(root), log="preview.log")
    dest = root / "docs/skin-preview/sdk"
    dest.mkdir(exist_ok=True, parents=True)
    for path in Path("build/preview").glob("TUI*.png"):
        shutil.copy(path, dest)

    # Copy Page 1 clean preview as catalog screenshot
    p1 = root / "docs/skin-preview/1-VOLTZ.png"
    if p1.exists():
        shutil.copy(p1, root / "docs/screenshots/voltz.png")

    run(py, str(sdk / "tools/package.py"), str(root))
    ver = json.loads(Path("plugin.json").read_text(encoding="utf-8"))["version"]
    with zipfile.ZipFile("dist/voltz-%s-mpc.zip" % ver) as z:
        assert z.testzip() is None
        for arch in ("arm32", "arm64"):
            assert any(n.endswith("VST/voltz-%s.so" % arch) for n in z.namelist())
    print("Voltz standalone build and tests complete.")


if __name__ == "__main__":
    main()
