"""Install standalone design skills locally; opt-in updates with recoverable backups."""
from pathlib import Path
import argparse
from datetime import datetime, timezone
import os
import shutil
import stat
import sys
import tempfile
import uuid

ROOT = Path(__file__).resolve().parents[1]
NAMES = ("design-premium", "design-simple")


def exists(path):
    return os.path.lexists(path)


def is_redirect(path):
    """Refuse symlinks and Windows reparse points, including junctions."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def files(folder):
    if is_redirect(folder) or not folder.is_dir():
        return None
    found = {}
    for p in folder.rglob("*"):
        if is_redirect(p):
            return None
        if p.is_file():
            found[p.relative_to(folder).as_posix()] = p.read_bytes()
        elif not p.is_dir():
            return None
    return found


def validate_target(home, path):
    """Check every component below the supplied home; never follow redirects."""
    relative = path.relative_to(home)
    current = home
    if is_redirect(current):
        raise ValueError(f"Redirected home refused: {current}")
    for part in relative.parts:
        current /= part
        if is_redirect(current):
            raise ValueError(f"Redirected destination refused: {current}")
        if exists(current) and not current.is_dir():
            raise ValueError(f"Not a directory: {current}")


def replace_one(home, src, dst, expected, previous, backup_root):
    """Stage complete copy outside discovery tree, then swap, restoring on failure."""
    validate_target(home, dst)
    validate_target(home, backup_root)
    dst.parent.mkdir(parents=True, exist_ok=True)
    # Staging and backups are siblings of the discovery directory, not skills.
    with tempfile.TemporaryDirectory(prefix=".design-install-", dir=dst.parent.parent) as tmp:
        staged = Path(tmp) / "staged"
        shutil.copytree(src, staged)
        if files(staged) != expected:
            raise RuntimeError("Staged skill differs from planned source.")
        validate_target(home, dst)
        current = files(dst) if exists(dst) else None
        if current != previous or (exists(dst) and current is None):
            raise RuntimeError(f"Destination changed after planning: {dst}")
        backup = None
        if previous is not None:
            backup_root.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            backup = backup_root / f"{dst.name}.backup-{stamp}-{uuid.uuid4().hex[:8]}"
            dst.rename(backup)
        try:
            if exists(dst):
                raise RuntimeError(f"Destination reappeared: {dst}")
            staged.rename(dst)
        except (OSError, RuntimeError):
            if backup is not None:
                if not exists(dst):
                    try:
                        backup.rename(dst)
                    except OSError as restore_error:
                        raise RuntimeError(f"Restore failed; original preserved at {backup}") from restore_error
                else:
                    raise RuntimeError(f"Destination occupied; original preserved at {backup}")
            raise
        if backup:
            print(f"backup     {backup}")


def install(home, agents, apply=False, source=ROOT / "skills", update=False):
    roots = {"claude": home / ".claude" / "skills", "codex": home / ".agents" / "skills"}
    plans = []
    for agent in agents:
        for name in NAMES:
            src, dst = source / name, roots[agent] / name
            backup_root = roots[agent].parent / "design-skill-backups"
            expected = files(src)
            if not expected or "SKILL.md" not in expected:
                raise ValueError(f"Invalid skill source: {src}")
            validate_target(home, dst)
            validate_target(home, backup_root)
            previous = files(dst) if exists(dst) else None
            if exists(dst) and previous is None:
                raise ValueError(f"Unsafe or unreadable skill destination: {dst}")
            if previous is None:
                action = "install"
            elif previous == expected:
                action = "unchanged"
            else:
                action = "update" if update else "conflict"
            plans.append((src, dst, expected, previous, backup_root, action))
    for _, dst, _, _, backup_root, action in plans:
        print(f"{action:10s} {dst}")
        if action == "update":
            print(f"           original will be backed up under {backup_root}")
    if any(p[-1] == "conflict" for p in plans):
        print("Existing skill preserved. Review changes, then use --update for backup and replacement.")
        return 2
    if not apply:
        print("Dry run only. Use --apply to copy.")
        return 0
    # Every destination is checked before changes. Each replacement is recoverable.
    # If a later skill fails, earlier successful installs remain; report their paths.
    completed = []
    try:
        for src, dst, expected, previous, backup_root, action in plans:
            if action in ("install", "update"):
                replace_one(home, src, dst, expected, previous, backup_root)
                completed.append(dst)
                print(f"completed  {dst}")
    except (OSError, RuntimeError, ValueError):
        if completed:
            print("Partial install: these earlier skills completed:")
            for path in completed:
                print(path)
        raise
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--agent", choices=("claude", "codex", "both"), default="both")
    p.add_argument("--apply", action="store_true", help="Actually copy files; otherwise dry run.")
    p.add_argument("--update", action="store_true", help="Back up changed installed skills, then replace.")
    args = p.parse_args()
    try:
        return install(Path.home(), ("claude", "codex") if args.agent == "both" else (args.agent,),
                       apply=args.apply, update=args.update)
    except (ValueError, OSError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
