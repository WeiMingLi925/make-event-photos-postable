#!/usr/bin/env python3
"""Install or download the project's pinned Python wheels."""

import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
import venv


def install_wheels(pip, requirements, source, env):
    installed = subprocess.run([*pip, "list", "--local", "--format=json"], env=env,
                               capture_output=True, text=True, check=True)
    conflicts = {"opencv-python-headless", "opencv-python", "opencv-contrib-python"}
    old_opencv = sorted(item["name"] for item in json.loads(installed.stdout)
                        if item["name"].lower() in conflicts)
    install = [*pip, "install", "--force-reinstall", *requirements]
    if not old_opencv:
        subprocess.run([*install, *source], env=env, check=True)
        return

    # All OpenCV wheels write to cv2. Verify replacements before removing the old files.
    with TemporaryDirectory(prefix="event-photo-wheels-") as wheels:
        subprocess.run([*pip, "download", "--dest", wheels, *requirements, *source],
                       env=env, check=True)
        subprocess.run([*pip, "uninstall", "--yes", *old_opencv], env=env, check=True)
        subprocess.run([*install, "--no-index", "--find-links", wheels], env=env, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--wheelhouse", type=Path, help="install offline from this wheel directory")
    source.add_argument("--download-wheels", type=Path,
                        help="download wheels for this Python and platform to this directory")
    args = parser.parse_args()

    if sys.implementation.name != "cpython" or sys.version_info < (3, 11):
        parser.error("use CPython 3.11 or newer with venv support")
    if args.wheelhouse is not None and not args.wheelhouse.is_dir():
        parser.error(f"wheel directory does not exist: {args.wheelhouse}")

    project = Path(__file__).resolve().parents[1]
    environment = project / ".venv"
    if environment.is_symlink() or (environment.exists() and not environment.is_dir()):
        parser.error("the project .venv path must be a regular directory")
    if environment.exists() and not (environment / "pyvenv.cfg").is_file():
        parser.error("the project .venv directory already exists and is not a Python environment")

    try:
        venv.EnvBuilder(with_pip=True, symlinks=os.name != "nt").create(environment)
    except (OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Could not prepare {environment}. Check folder permissions and venv support.\n{error}\n")

    executable = environment / "bin" / "python"
    if os.name == "nt":
        executable = environment / "Scripts" / "python.exe"
    pip = [str(executable), "-I", "-m", "pip", "--isolated", "--no-input",
           "--no-cache-dir", "--disable-pip-version-check"]
    requirements = ["--only-binary=:all:", "--require-hashes", "-r", str(project / "requirements.txt")]
    if args.wheelhouse is not None:
        source = ["--no-index", "--find-links", str(args.wheelhouse.resolve())]
    else:
        source = ["--index-url", "https://pypi.org/simple"]

    env = os.environ.copy()
    env["PIP_CONFIG_FILE"] = os.devnull
    try:
        if args.download_wheels is not None:
            command = [*pip, "download", "--dest", str(args.download_wheels.resolve()),
                       *requirements, *source]
            subprocess.run(command, env=env, check=True)
        else:
            install_wheels(pip, requirements, source, env)
    except (OSError, subprocess.CalledProcessError, json.JSONDecodeError) as error:
        target = f"{platform.system()} {platform.machine()}, CPython {platform.python_version()}"
        parser.exit(1, f"Setup failed on {target}. See the README for platform and offline options.\n{error}\n")

    if args.download_wheels is None:
        print(f"Ready. Run the photo tool with {executable}")


if __name__ == "__main__":
    main()
