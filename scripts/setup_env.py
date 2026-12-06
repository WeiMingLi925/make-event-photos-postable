#!/usr/bin/env python3
"""Install or download the project's pinned Python wheels."""

import argparse
import os
from pathlib import Path
import platform
import subprocess
import sys
import venv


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
    command = [str(executable), "-I", "-m", "pip", "--isolated", "--no-input",
               "--no-cache-dir", "--disable-pip-version-check"]
    if args.download_wheels is not None:
        command.extend(("download", "--dest", str(args.download_wheels.resolve())))
    else:
        command.extend(("install", "--force-reinstall"))
    command.extend(("--only-binary=:all:", "--require-hashes", "-r", str(project / "requirements.txt")))
    if args.wheelhouse is not None:
        command.extend(("--no-index", "--find-links", str(args.wheelhouse.resolve())))
    else:
        command.extend(("--index-url", "https://pypi.org/simple"))

    env = os.environ.copy()
    env["PIP_CONFIG_FILE"] = os.devnull
    try:
        subprocess.run(command, env=env, check=True)
    except (OSError, subprocess.CalledProcessError) as error:
        target = f"{platform.system()} {platform.machine()}, CPython {platform.python_version()}"
        parser.exit(1, f"Setup failed on {target}. See the README for platform and offline options.\n{error}\n")

    if args.download_wheels is None:
        print(f"Ready. Run the photo tool with {executable}")


if __name__ == "__main__":
    main()
