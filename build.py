#!/usr/bin/env python3
"""
One-shot builder for the Middle Click Pan Geode mod (Windows).

Usage:
    python build.py                 # build, print where the .geode is
    python build.py --install       # also copy it into your Geometry Dash mods folder
    python build.py --gd "D:\\Games\\Geometry Dash"   # use a specific GD folder for --install

Needs, installed by you beforehand:
    - Python 3.8+
    - Git            https://git-scm.com
    - CMake 3.21+    https://cmake.org  (tick "add to PATH")
    - Visual Studio 2022 with the "Desktop development with C++" workload

The script downloads the Geode CLI and SDK itself if it can't find them.
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(ROOT, ".tools")
DEFAULT_SDK = os.path.join(TOOLS, "geode-sdk")
CLI_DIR = os.path.join(TOOLS, "geode-cli")


def log(msg):
    print(f"\n==> {msg}", flush=True)


def die(msg):
    print(f"\nERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def run(cmd, **kw):
    print("   $", " ".join(cmd), flush=True)
    return subprocess.run(cmd, check=True, **kw)


def check_prereqs():
    log("Checking prerequisites")
    for tool in ("git", "cmake"):
        if not shutil.which(tool):
            die(f"'{tool}' not found in PATH. Install it and reopen your terminal.")
    if os.name != "nt":
        print("   (Not Windows: this script only targets Windows builds; continuing anyway.)")
        return
    vswhere = os.path.join(
        os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
        "Microsoft Visual Studio", "Installer", "vswhere.exe",
    )
    if os.path.exists(vswhere):
        out = subprocess.run(
            [vswhere, "-latest", "-products", "*",
             "-requires", "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
             "-property", "installationPath"],
            capture_output=True, text=True,
        ).stdout.strip()
        if not out:
            die("Visual Studio found but the 'Desktop development with C++' workload is missing.")
        print(f"   Visual Studio: {out}")
    else:
        die("Visual Studio 2022 not found. Install it with the 'Desktop development with C++' workload.")


def get_cli():
    exe = shutil.which("geode")
    if exe:
        return exe
    local = glob.glob(os.path.join(CLI_DIR, "**", "geode.exe"), recursive=True)
    if local:
        return local[0]
    log("Downloading Geode CLI")
    req = urllib.request.Request(
        "https://api.github.com/repos/geode-sdk/cli/releases/latest",
        headers={"User-Agent": "middleclickpan-build"},
    )
    with urllib.request.urlopen(req) as r:
        release = json.load(r)
    asset = next(
        (a for a in release["assets"] if "win" in a["name"].lower() and a["name"].endswith(".zip")),
        None,
    )
    if not asset:
        die("Couldn't find a Windows CLI download. Get it from github.com/geode-sdk/cli/releases and add it to PATH.")
    os.makedirs(CLI_DIR, exist_ok=True)
    zpath = os.path.join(CLI_DIR, asset["name"])
    urllib.request.urlretrieve(asset["browser_download_url"], zpath)
    with zipfile.ZipFile(zpath) as z:
        z.extractall(CLI_DIR)
    local = glob.glob(os.path.join(CLI_DIR, "**", "geode.exe"), recursive=True)
    if not local:
        die("Downloaded the CLI but couldn't find geode.exe in it.")
    return local[0]


def ensure_sdk(cli):
    sdk = os.environ.get("GEODE_SDK")
    if sdk and os.path.isdir(sdk):
        log(f"Using existing Geode SDK: {sdk}")
        return sdk
    sdk = DEFAULT_SDK
    if not os.path.isdir(os.path.join(sdk, "loader")):
        log(f"Installing Geode SDK to {sdk}")
        os.makedirs(TOOLS, exist_ok=True)
        run([cli, "sdk", "install", sdk])
    os.environ["GEODE_SDK"] = sdk  # CLI sets it for future shells, not this process
    log("Installing Geode prebuilt binaries")
    try:
        run([cli, "sdk", "install-binaries"], env=os.environ)
    except subprocess.CalledProcessError:
        print("   install-binaries failed; continuing (CMake may fetch them itself).")
    return sdk


def build():
    log("Configuring with CMake")
    run(["cmake", "-B", "build", "-A", "x64"], cwd=ROOT, env=os.environ)
    log("Compiling (first build can take several minutes)")
    run(["cmake", "--build", "build", "--config", "RelWithDebInfo"], cwd=ROOT, env=os.environ)
    found = sorted(
        glob.glob(os.path.join(ROOT, "build", "**", "*.geode"), recursive=True),
        key=os.path.getmtime, reverse=True,
    )
    if not found:
        die("Build finished but no .geode file was produced.")
    out = os.path.join(ROOT, os.path.basename(found[0]))
    shutil.copy2(found[0], out)
    return out


def find_gd(explicit):
    if explicit:
        return explicit
    candidates = [
        r"C:\Program Files (x86)\Steam\steamapps\common\Geometry Dash",
        r"C:\Program Files\Steam\steamapps\common\Geometry Dash",
        r"D:\SteamLibrary\steamapps\common\Geometry Dash",
    ]
    return next((c for c in candidates if os.path.isdir(c)), None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--install", action="store_true", help="copy the .geode into GD's geode/mods folder")
    ap.add_argument("--gd", help="path to your Geometry Dash folder")
    args = ap.parse_args()

    check_prereqs()
    cli = get_cli()
    ensure_sdk(cli)
    out = build()

    log(f"Done! Your mod is here:\n   {out}")
    if args.install:
        gd = find_gd(args.gd)
        if not gd:
            die("Couldn't find Geometry Dash. Re-run with --gd \"path\\to\\Geometry Dash\".")
        mods = os.path.join(gd, "geode", "mods")
        os.makedirs(mods, exist_ok=True)
        shutil.copy2(out, mods)
        print(f"   Installed to {mods}")


if __name__ == "__main__":
    main()
