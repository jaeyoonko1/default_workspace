"""Install two standalone design skills locally, no network or overwrite by default."""
from pathlib import Path
import argparse
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
NAMES = ("design-premium", "design-simple")


def files(folder):
    if not folder.is_dir() or folder.is_symlink():
        return None
    found = {}
    for p in folder.rglob("*"):
        if p.is_symlink():
            return None
        if p.is_file():
            found[p.relative_to(folder).as_posix()] = p.read_bytes()
    return found


def install(home, agents, apply=False, source=ROOT / "skills"):
    roots = {"claude": home / ".claude" / "skills", "codex": home / ".agents" / "skills"}
    plans = []
    for agent in agents:
        for name in NAMES:
            src, dst = source / name, roots[agent] / name
            expected = files(src)
            if not expected or "SKILL.md" not in expected:
                raise ValueError(f"Invalid skill source: {src}")
            # Avoid following unexpected symlink directories.
            if any(p.is_symlink() for p in (dst, dst.parent, dst.parent.parent)):
                raise ValueError(f"Symlink destination refused: {dst}")
            exists = dst.exists()
            action = ("unchanged" if files(dst) == expected else "conflict") if exists else "install"
            plans.append((src, dst, action))
    for _, dst, action in plans:
        print(f"{action:10s} {dst}")
    if any(action == "conflict" for _, _, action in plans):
        print("Existing modified skill preserved. Review differences or move it aside before retrying.")
        return 2
    if apply:
        for src, dst, action in plans:
            if action == "install":
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(src, dst)
    else:
        print("Dry run only. Use --apply to copy.")
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--agent", choices=("claude", "codex", "both"), default="both")
    p.add_argument("--apply", action="store_true")
    args = p.parse_args()
    try:
        return install(Path.home(), ("claude", "codex") if args.agent == "both" else (args.agent,), args.apply)
    except (ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
