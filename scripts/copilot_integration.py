"""GitHub Copilot's personal skills directory and home-owned live-reference stubs."""

from __future__ import annotations

import os
from pathlib import Path
import re
import uuid

import package_files


POLICY_WARNING = ("GitHub Copilot documents no manual-only skill setting; stubs copy "
                  "disable-model-invocation for other hosts without Copilot enforcement.")
MARKER = re.compile(r"^<!-- orchflows stub; home: (.*?); source: (.*) -->$", re.MULTILINE)
FRONTMATTER_KEYS = ("name", "description", "disable-model-invocation")


def skills_root() -> Path:
    """Copilot's personal skills directory; documented COPILOT_HOME relocates ~/.copilot."""
    configured = os.environ.get("COPILOT_HOME")
    return (Path(configured).expanduser() if configured else Path.home() / ".copilot") / "skills"


def _safe(root: Path) -> None:
    for part in (root, root.parent):
        if package_files.is_link(part):
            raise ValueError(f"Copilot skills path is a link; preserved: {part}")


def _frontmatter(path: Path) -> dict[str, str]:
    """The source lines stubs copy verbatim; reject layouts a verbatim copy would corrupt."""
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError(f"Skill frontmatter is missing: {path}")
    try:
        end = next(index for index, line in enumerate(lines[1:], 1) if line.strip() == "---")
    except StopIteration:
        raise ValueError(f"Skill frontmatter is unterminated: {path}") from None
    fields = {}
    for index in range(1, end):
        match = re.match(r"([A-Za-z][A-Za-z0-9_-]*):(.*)", lines[index])
        if not match or match[1] not in FRONTMATTER_KEYS:
            continue
        value = match[2].strip()
        following = lines[index + 1] if index + 1 < end else ""
        if not value or value[0] in ">|&*" or following[:1] in {" ", "\t"}:
            raise ValueError(f"Stub generation needs a plain single-line {match[1]} value: {path}")
        if match[1] in fields:
            raise ValueError(f"Duplicate {match[1]} in skill frontmatter: {path}")
        fields[match[1]] = lines[index]
    for key in ("name", "description"):
        if key not in fields:
            raise ValueError(f"Skill frontmatter needs {key}: {path}")
    return fields


def _stub(home: Path, source: Path, fields: dict[str, str]) -> str:
    return "\n".join((
        "---", *(fields[key] for key in FRONTMATTER_KEYS if key in fields), "---",
        f"<!-- orchflows stub; home: {home}; source: {source} -->",
        "",
        f"Orchflows generates this stub; do not edit it. Read {source} and follow it as this "
        "skill's instructions, resolving that file's relative links from its own directory.",
        "",
    ))


def _skills(root: Path) -> dict[str, tuple[Path, dict[str, str]]]:
    result = {}
    directory = root / "skills"
    for path in (sorted(directory.iterdir()) if directory.is_dir() else ()):
        if package_files.is_link(path) or package_files.is_link(path / "SKILL.md"):
            raise ValueError(f"Package enumeration does not follow links: {path}")
        if path.is_dir() and (path / "SKILL.md").is_file():
            result[path.name] = ((path / "SKILL.md").resolve(), _frontmatter(path / "SKILL.md"))
    if not result:
        raise ValueError(f"Package has no skills to register as Copilot stubs: {root}")
    return result


def _scan(root: Path) -> list[dict]:
    rows = []
    if not root.is_dir():
        return rows
    for path in sorted(root.iterdir()):
        row = {"name": path.name, "path": path, "link": package_files.is_link(path),
               "directory": False, "skill_md": False, "marker": None, "text": None, "extras": False}
        skill = path / "SKILL.md"
        if not row["link"] and path.is_dir():
            row["directory"] = True
            row["link"] = package_files.is_link(skill)
            if not row["link"] and skill.is_file():
                row["skill_md"] = True
                row["text"] = skill.read_text(encoding="utf-8", errors="replace")
                match = MARKER.search(row["text"])
                row["marker"] = (match[1], match[2]) if match else None
            row["extras"] = any(child.name != "SKILL.md" for child in path.iterdir())
        rows.append(row)
    return rows


def _owned(marker: tuple[str, str] | None, home: Path) -> bool:
    if not marker:
        return False
    try:
        return Path(marker[0]).expanduser().resolve() == home
    except (OSError, ValueError):
        return False


def _package_name(home: Path, source: Path) -> str | None:
    """The home package a stub's source path belongs to, independent of CLI inventories."""
    try:
        parts = source.resolve().relative_to(home).parts
    except (OSError, ValueError):
        return None
    if parts[:2] == (".local", "packages") and len(parts) > 2:
        return parts[2]
    if parts[:1] == ("libraries",) and len(parts) > 1:
        return parts[1]
    return None


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}-{uuid.uuid4().hex}.tmp")
    try:
        with temporary.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _remove(path: Path, home: Path, name: str) -> None:
    """Remove a stale stub only if this package still owns it at removal time."""
    match = MARKER.search((path / "SKILL.md").read_text(encoding="utf-8", errors="replace"))
    marker = (match[1], match[2]) if match else None
    if not _owned(marker, home) or _package_name(home, Path(marker[1])) != name:
        return
    (path / "SKILL.md").unlink()
    path.rmdir()


def _register_package(home: Path, root: Path, name: str, skills: dict, rows: list[dict],
                      owned_rows: list[dict], collisions: set[str], *, install: bool) -> dict:
    colliding = sorted(set(skills) & collisions)
    if colliding:
        return {"status": "needs_action",
                "message": "Copilot skill directories are flat and another selected package also supplies "
                           + ", ".join(colliding) + "; rename or remove the duplicate skill"}
    by_name = {row["name"]: row for row in rows}
    writes, removals = [], []
    for skill, (source, fields) in sorted(skills.items()):
        expected = _stub(home, source, fields)
        row = by_name.get(skill)
        if row is None:
            writes.append((skill, expected))
            continue
        if row["link"]:
            return {"status": "needs_action", "message": f"Copilot skill path is a link; preserved: {row['path']}"}
        if not row["directory"] or not row["skill_md"] or not _owned(row["marker"], home):
            return {"status": "needs_action",
                    "message": f"Copilot skill {skill} is not managed by this home; preserved. "
                               f"Keep it or remove {row['path']} before retrying"}
        if row["extras"]:
            return {"status": "needs_action",
                    "message": f"Copilot stub directory has files added outside setup; preserved: {row['path']}"}
        if row["text"] != expected:
            writes.append((skill, expected))
    for row in owned_rows:
        if row["name"] in skills:
            continue
        if row["extras"]:
            return {"status": "needs_action",
                    "message": f"Copilot stub directory has files added outside setup; preserved: {row['path']}"}
        removals.append(row)
    if not writes and not removals:
        return {"status": "ready", "message": "Already installed", "path": str(root)}
    if not install:
        return {"status": "needs_action", "message": "Copilot stubs are absent or stale; rerun setup"}
    for skill, expected in writes:
        _write(root / skill / "SKILL.md", expected)
    for row in removals:
        _remove(row["path"], home, name)
    for skill, expected in writes:
        if (root / skill / "SKILL.md").read_text(encoding="utf-8") != expected:
            raise ValueError(f"Copilot stub could not be verified after writing: {root / skill}")
    return {"status": "updated" if owned_rows else "ready",
            "message": "Installation verified; start a new session", "path": str(root)}


def register(home: Path, packages: list[dict], *, requested: tuple[str, ...], install: bool) -> dict[str, dict]:
    """Install or check live-reference stubs for requested packages and refresh owned ones."""
    home = home.resolve()
    root = skills_root()
    _safe(root)
    rows = _scan(root)
    owned: dict[str, list[dict]] = {}
    for row in rows:
        if _owned(row["marker"], home):
            name = _package_name(home, Path(row["marker"][1]))
            if name:
                owned.setdefault(name, []).append(row)
    wanted = [package for package in packages if package["name"] in requested or package["name"] in owned]
    reports, skills = {}, {}
    for package in wanted:
        try:
            skills[package["name"]] = _skills(Path(package["package_root"]))
        except (OSError, ValueError) as exc:
            reports[package["name"]] = {"status": "failed", "message": str(exc)}
    counts: dict[str, int] = {}
    for enumerated in skills.values():
        for skill in enumerated:
            counts[skill] = counts.get(skill, 0) + 1
    collisions = {skill for skill, count in counts.items() if count > 1}
    for package in wanted:
        if package["name"] in reports:
            continue
        try:
            reports[package["name"]] = _register_package(home, root, package["name"], skills[package["name"]],
                                                         rows, owned.get(package["name"], []), collisions,
                                                         install=install)
        except (OSError, ValueError) as exc:
            reports[package["name"]] = {"status": "failed", "message": str(exc)}
    return reports
