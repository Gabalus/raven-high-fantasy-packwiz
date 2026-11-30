"""Switch existing Raven Production profiles to the GitHub Pages Packwiz feed."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


OLD = b"https://raven-high-fantasy-update.loca.lt/packwiz/"
NEW = b"https://gabalus.github.io/raven-high-fantasy-packwiz/packwiz/"
OLD_BASELINE = b"94668c31f4efa6daab083a3e1a6d24ecb0cb0d930b4df535b9b0bdf768e901e1"
NEW_BASELINE = b"4860b04ea45fc3f212eb15f3a718eb01081a90ecf311348d7d80e598147c4fe9"
COMMAND = re.compile(rb"(?m)^PreLaunchCommand=[^\r\n]*")


def switch(profile):
    cfg = profile / "instance.cfg"
    original = cfg.read_bytes()
    command = COMMAND.search(original)
    if command is None or OLD not in command.group():
        return False

    line = command.group().replace(OLD, NEW).replace(OLD_BASELINE, NEW_BASELINE)
    if OLD_BASELINE in command.group():
        for directory in ("minecraft", ".minecraft"):
            cache = profile / directory / ".raven-bootstrap"
            prior = cache / (OLD_BASELINE.decode() + ".complete")
            if prior.is_file():
                shutil.copyfile(prior, cache / (NEW_BASELINE.decode() + ".complete"))
    backup = profile / "instance.before-github-pages.cfg"
    if not backup.exists():
        backup.write_bytes(original)
    pending = profile / ".instance.pages.pending"
    pending.write_bytes(original[:command.start()] + line + original[command.end():])
    pending.replace(cfg)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, help="Prism instance folder containing instance.cfg")
    args = parser.parse_args()
    if sys.platform == "win32":
        running = subprocess.check_output(["tasklist.exe", "/FI", "IMAGENAME eq prismlauncher.exe", "/NH"])
        if b"prismlauncher.exe" in running.lower():
            parser.error("Close Prism Launcher and Minecraft before switching the feed.")
    if args.profile:
        profiles = [args.profile.resolve()]
    elif sys.platform == "win32":
        profiles = sorted((Path(os.environ["APPDATA"]) / "PrismLauncher" / "instances").iterdir())
    else:
        parser.error("Pass --profile with the Prism instance folder.")
    updated = []
    for profile in profiles:
        if (profile / "instance.cfg").is_file() and switch(profile):
            updated.append(profile.name)
    print("Switched: " + ", ".join(updated) if updated else "No profiles use the previous Production feed.")


if __name__ == "__main__":
    main()
