#!/usr/bin/env python3
"""Build the Samurai Cloud site from the files contributors add to this repository.

    python3 tools/build_site.py            # writes dist/
    python3 tools/build_site.py --out /tmp/site

It reads CONTRIBUTING.md, profiles/, scripts/ and cloud/, fills in
site/index.html and copies the static assets next to it. Everything that
comes from a contributor is HTML-escaped, and only http(s) links are kept,
so a pull request can't inject markup or javascript: URLs into the page.

Standard library only, Python 3.9 or newer.
"""

from __future__ import annotations

import argparse
import html
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_REPO_URL = "https://github.com/SimardeepSingh-zsh/SAMURAI-CLOUD"
STATIC_FILES = ("styles.css", "app.js", "favicon.svg")
STATIC_DIRS = ("fonts",)
MAX_SCRIPT_LINES = 40
MAX_SCRIPT_CHARS = 4000

LANGUAGES = {
    ".c": "C",
    ".cpp": "C++",
    ".cs": "C#",
    ".dart": "Dart",
    ".ex": "Elixir",
    ".go": "Go",
    ".hs": "Haskell",
    ".java": "Java",
    ".js": "JavaScript",
    ".kt": "Kotlin",
    ".lua": "Lua",
    ".php": "PHP",
    ".pl": "Perl",
    ".ps1": "PowerShell",
    ".py": "Python",
    ".r": "R",
    ".rb": "Ruby",
    ".rs": "Rust",
    ".scala": "Scala",
    ".sh": "Bash",
    ".sql": "SQL",
    ".swift": "Swift",
    ".ts": "TypeScript",
}

PLACEHOLDER = re.compile(r"{{\s*([a-z_]+)\s*}}")
FIELD = re.compile(r"^\s*[-*]\s*([A-Za-z][A-Za-z ]*?)\s*:\s*(.*?)\s*$")


# ---------------------------------------------------------------- data


@dataclass
class Contributor:
    name: str
    url: Optional[str] = None
    location: str = ""
    linkedin_url: Optional[str] = None
    answer: str = ""


@dataclass
class Profile:
    name: str
    url: Optional[str]
    path: str


@dataclass
class Script:
    path: str
    language: str
    author: str
    code: str


@dataclass
class CloudProject:
    path: str
    title: str
    summary: str


# ---------------------------------------------------------------- parsing


def safe_url(value: Optional[str]) -> Optional[str]:
    """Return value if it's a plain http(s) URL, otherwise None."""
    if not value:
        return None
    url = value.strip().strip("<>")
    if not re.match(r"^https?://[^\s\"'<>`]+$", url, re.IGNORECASE):
        return None
    return url


def split_name_and_url(value: str) -> Tuple[str, Optional[str]]:
    """Split '[Name](url)', 'Name (url)' or plain 'Name'."""
    value = value.strip()
    match = re.match(r"^\[([^\]]+)\]\(([^)]*)\)", value)
    if match:
        return match.group(1).strip(), safe_url(match.group(2))
    match = re.match(r"^(.*?)\s*\(\s*(https?://[^)\s]+)\s*\)", value)
    if match:
        return match.group(1).strip(), safe_url(match.group(2))
    return value, None


def first_url(value: str) -> Optional[str]:
    match = re.search(r"https?://[^\s)\]>]+", value)
    return safe_url(match.group(0)) if match else None


def parse_contributors(text: str) -> List[Contributor]:
    """Read the entries listed under the 'Contributors' heading.

    Only lines after that heading count, so the format example near the top
    of CONTRIBUTING.md isn't shown as a person.
    """
    lines = text.splitlines()
    start = 0
    for index, line in enumerate(lines):
        if re.match(r"^#{1,6}\s*contributors\s*$", line.strip(), re.IGNORECASE):
            start = index + 1

    people: List[Contributor] = []
    current: Optional[Contributor] = None
    for line in lines[start:]:
        match = FIELD.match(line)
        if not match:
            continue
        key, value = match.group(1).strip().lower(), match.group(2)
        if key == "name":
            name, url = split_name_and_url(value)
            current = Contributor(name=name, url=url) if name else None
            if current:
                people.append(current)
        elif current is None:
            continue
        elif key == "location":
            current.location = value
        elif key == "github":
            current.url = current.url or first_url(value)
        elif key == "linkedin":
            current.linkedin_url = first_url(value)
        elif key.startswith("what i want to do"):
            current.answer = value
    return people


def first_text_line(path: Path) -> str:
    for line in read_text(path).splitlines():
        line = line.strip().lstrip("#").strip()
        line = re.sub(r"^[-*]\s+", "", line)
        if line:
            return line
    return ""


def parse_profiles(folder: Path) -> List[Profile]:
    profiles: List[Profile] = []
    if not folder.is_dir():
        return profiles
    for path in sorted(folder.iterdir(), key=lambda p: p.name.lower()):
        if not path.is_file() or path.name.startswith("."):
            continue
        name, url = split_name_and_url(first_text_line(path))
        profiles.append(Profile(name=name or path.stem, url=url, path=f"{folder.name}/{path.name}"))
    return profiles


def parse_scripts(folder: Path) -> List[Script]:
    scripts: List[Script] = []
    if not folder.is_dir():
        return scripts
    for path in sorted(folder.iterdir(), key=lambda p: p.name.lower()):
        if not path.is_file() or path.name.startswith("."):
            continue
        language = LANGUAGES.get(path.suffix.lower(), path.suffix.lstrip(".").upper() or "Plain text")
        match = re.match(r"^hello[_-]?world[_-]?(.+)$", path.stem, re.IGNORECASE)
        author = match.group(1) if match else path.stem
        lines = read_text(path).splitlines()
        code = "\n".join(lines[:MAX_SCRIPT_LINES])[:MAX_SCRIPT_CHARS]
        if len(lines) > MAX_SCRIPT_LINES:
            code += "\n…"
        scripts.append(Script(path=f"{folder.name}/{path.name}", language=language, author=author, code=code))
    return scripts


def strip_markdown(text: str) -> str:
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[*_`]{1,3}([^*_`]+)[*_`]{1,3}", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()


def parse_cloud_projects(folder: Path) -> List[CloudProject]:
    projects: List[CloudProject] = []
    if not folder.is_dir():
        return projects
    for path in sorted(folder.iterdir(), key=lambda p: p.name.lower()):
        if not path.is_dir() or path.name.startswith("."):
            continue
        readme = next((p for p in path.iterdir() if p.name.lower() == "readme.md"), None)
        title, summary = path.name, ""
        if readme:
            paragraph: List[str] = []
            for line in read_text(readme).splitlines():
                stripped = line.strip()
                if stripped.startswith("# ") and title == path.name:
                    title = stripped[2:].strip()
                elif not stripped:
                    if paragraph:
                        break
                elif stripped.startswith(("#", "```", "-", "*", ">", "|", "<")) or re.match(r"^\d+\.", stripped):
                    if paragraph:
                        break
                else:
                    paragraph.append(stripped)
            summary = strip_markdown(" ".join(paragraph))
        projects.append(CloudProject(path=f"{folder.name}/{path.name}", title=strip_markdown(title), summary=summary))
    return projects


# ---------------------------------------------------------------- rendering


def esc(value: str) -> str:
    return html.escape(value, quote=True)


def link(text: str, url: Optional[str], css_class: str = "") -> str:
    if not url:
        return esc(text)
    class_attr = f' class="{css_class}"' if css_class else ""
    return f'<a href="{esc(url)}"{class_attr}>{esc(text)}</a>'


def plural(count: int, one: str, many: str) -> str:
    return f"{count} {one if count == 1 else many}"


def quoted(text: str) -> str:
    text = text.strip().strip('"\u201c\u201d').strip()
    return f"\u201c{text}\u201d" if text else ""


def render_contributors(people: List[Contributor]) -> str:
    if not people:
        return (
            '<p class="empty">Nobody has added their name yet. Add an entry under '
            "Contributors in <code>CONTRIBUTING.md</code> to be the first.</p>"
        )
    items = []
    for person in people:
        parts = [f'<p class="person-name">{link(person.name, person.url)}</p>']
        if person.location:
            parts.append(f'<p class="person-place">{esc(person.location)}</p>')
        if person.answer:
            parts.append(f'<p class="person-answer">{esc(quoted(person.answer))}</p>')
        links = []
        if person.linkedin_url:
            links.append(f"<li>{link('LinkedIn', person.linkedin_url)}</li>")
        if links:
            parts.append(f'<ul class="person-links" aria-label="Links for {esc(person.name)}">{"".join(links)}</ul>')
        items.append(f'<li class="person">{"".join(parts)}</li>')
    return f'<ul class="people">{"".join(items)}</ul>'


def render_profiles(profiles: List[Profile], repo_url: str) -> str:
    if not profiles:
        return (
            '<p class="empty">No profile pages yet. Add <code>profiles/your-github-name.md</code> '
            "to make the first one.</p>"
        )
    items = []
    for profile in profiles:
        file_link = link("profile page", f"{repo_url}/blob/main/{profile.path}", "quiet-link")
        items.append(f"<li>{link(profile.name, profile.url)}, {file_link}</li>")
    return f'<ul class="plain-list">{"".join(items)}</ul>'


def render_scripts(scripts: List[Script], repo_url: str) -> str:
    if not scripts:
        return (
            '<p class="empty">No scripts yet. Add <code>scripts/hello_world_your-github-name</code> '
            "in any language to write the first one.</p>"
        )
    blocks = []
    for script in scripts:
        blocks.append(
            '<article class="snippet">'
            f'<p class="snippet-meta">{esc(script.language)}, added by {esc(script.author)}</p>'
            f"<pre tabindex=\"0\"><code>{esc(script.code)}</code></pre>"
            f'<p class="snippet-file">{link(script.path, f"{repo_url}/blob/main/{script.path}")}</p>'
            "</article>"
        )
    return "".join(blocks)


def render_cloud(projects: List[CloudProject], repo_url: str) -> str:
    if not projects:
        return (
            '<p class="empty">No cloud projects yet. Add a folder in <code>cloud/</code> '
            "with a <code>README.md</code> to share the first one.</p>"
        )
    blocks = []
    for project in projects:
        summary = f'<p class="project-summary">{esc(project.summary)}</p>' if project.summary else ""
        blocks.append(
            '<article class="project">'
            f'<p class="project-title">{link(project.title, f"{repo_url}/tree/main/{project.path}")}</p>'
            f"{summary}</article>"
        )
    return "".join(blocks)


def fill(template: str, values: Dict[str, str]) -> str:
    missing = sorted({name for name in PLACEHOLDER.findall(template) if name not in values})
    if missing:
        raise KeyError(f"No value for placeholder(s): {', '.join(missing)}")
    return PLACEHOLDER.sub(lambda match: values[match.group(1)], template)


NOT_FOUND_PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Page not found | Samurai Cloud</title>
  <link rel="icon" href="{base}favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="{base}styles.css">
</head>
<body>
  <main class="band not-found">
    <div class="wrap">
      <h1>There’s no page at this address.</h1>
      <p class="section-intro">Check the link, or go back to the Samurai Cloud home page.</p>
      <p class="actions"><a class="button" href="{base}">Go to the home page</a></p>
    </div>
  </main>
</body>
</html>
"""


# ---------------------------------------------------------------- build


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def git(*args: str) -> str:
    try:
        result = subprocess.run(
            ["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=10, check=True
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return result.stdout.strip()


def repo_url_from_actions() -> str:
    repository = os.environ.get("GITHUB_REPOSITORY", "")
    server = os.environ.get("GITHUB_SERVER_URL", "https://github.com")
    return f"{server}/{repository}" if re.fullmatch(r"[\w.-]+/[\w.-]+", repository) else ""


def build(
    root: Path, out_dir: Path, repo_url: str, commit: str, built_on: str, base_path: str = "/"
) -> Dict[Tuple[str, str], int]:
    people = parse_contributors(read_text(root / "CONTRIBUTING.md")) if (root / "CONTRIBUTING.md").exists() else []
    profiles = parse_profiles(root / "profiles")
    scripts = parse_scripts(root / "scripts")
    projects = parse_cloud_projects(root / "cloud")

    commit_url = f"{repo_url}/commit/{commit}" if re.fullmatch(r"[0-9a-f]{7,40}", commit) else repo_url
    values = {
        "repo_url": esc(repo_url),
        "repo_dir": esc(repo_url.rstrip("/").rsplit("/", 1)[-1]),
        "commit": esc(commit[:7] if re.fullmatch(r"[0-9a-f]{7,40}", commit) else commit),
        "commit_url": esc(commit_url),
        "build_date": esc(built_on),
        "contributor_heading": esc(plural(len(people), "contributor", "contributors")),
        "contributors": render_contributors(people),
        "profiles_heading": esc(plural(len(profiles), "profile page", "profile pages")),
        "profiles": render_profiles(profiles, repo_url),
        "scripts_heading": esc(plural(len(scripts), "hello-world script", "hello-world scripts")),
        "scripts": render_scripts(scripts, repo_url),
        "cloud_heading": esc(plural(len(projects), "cloud project", "cloud projects")),
        "cloud": render_cloud(projects, repo_url),
    }

    site = root / "site"
    page = fill(read_text(site / "index.html"), values)

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    (out_dir / "index.html").write_text(page, encoding="utf-8")
    (out_dir / "404.html").write_text(NOT_FOUND_PAGE.replace("{base}", esc(base_path)), encoding="utf-8")
    (out_dir / "healthz").write_text("ok\n", encoding="utf-8")
    for name in STATIC_FILES:
        shutil.copy2(site / name, out_dir / name)
    for name in STATIC_DIRS:
        shutil.copytree(site / name, out_dir / name)

    return {
        ("contributor", "contributors"): len(people),
        ("profile page", "profile pages"): len(profiles),
        ("hello-world script", "hello-world scripts"): len(scripts),
        ("cloud project", "cloud projects"): len(projects),
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--out", default=str(ROOT / "dist"), help="output folder (default: dist/)")
    parser.add_argument(
        "--base-path",
        default="/",
        help="URL path the site is served from, used by the 404 page (default: /). "
        "For a GitHub Pages project site use /REPO-NAME/.",
    )
    args = parser.parse_args(argv)
    base_path = "/" + args.base_path.strip("/") + "/" if args.base_path.strip("/") else "/"
    if not re.fullmatch(r"/[\w./-]*", base_path):
        parser.error("--base-path may only contain letters, digits, '.', '_', '-' and '/'")

    repo_url = safe_url(os.environ.get("SITE_REPO_URL")) or repo_url_from_actions() or DEFAULT_REPO_URL
    commit = os.environ.get("SITE_COMMIT") or os.environ.get("GITHUB_SHA") or git("rev-parse", "HEAD") or "local"
    commit = re.sub(r"[^\w.-]", "", commit)[:40] or "local"
    now = datetime.now(timezone.utc)
    built_on = f"{now:%B} {now.day}, {now.year}"

    counts = build(ROOT, Path(args.out).resolve(), repo_url.rstrip("/"), commit, built_on, base_path)
    summary = ", ".join(plural(count, one, many) for (one, many), count in counts.items())
    print(f"Built {Path(args.out)} from {summary}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
