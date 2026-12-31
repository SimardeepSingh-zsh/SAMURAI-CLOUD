"""Tests for tools/build_site.py. Run with: python3 -m pytest"""

import importlib.util
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build_site", ROOT / "tools" / "build_site.py")
build_site = importlib.util.module_from_spec(spec)
sys.modules["build_site"] = build_site
spec.loader.exec_module(build_site)

CONTRIBUTING = """# Contributors to Hacktoberfest 2023

## How to Add Your Name

- Name: [Your Name](GitHub Link)
- Location: City, State, Country
- What I want to do before I die: Share something about your dreams and aspirations.

### Contributors

- Name: Ada Lovelace (https://github.com/ada)
- Location: London, UK
- Github: ada (https://github.com/ada)
- LinkedIn: https://www.linkedin.com/in/ada/
- What I want to do before I die: Run the first program.

- Name: [Grace Hopper](https://github.com/grace)
- Location: New York, USA
- GitHub: grace (https://github.com/grace)
- What I want to do before I die: Find another bug.
"""


def test_reads_only_entries_under_the_contributors_heading():
    people = build_site.parse_contributors(CONTRIBUTING)
    assert [p.name for p in people] == ["Ada Lovelace", "Grace Hopper"]


def test_reads_every_field():
    ada, grace = build_site.parse_contributors(CONTRIBUTING)
    assert ada.url == "https://github.com/ada"
    assert ada.location == "London, UK"
    assert ada.linkedin_url == "https://www.linkedin.com/in/ada/"
    assert ada.answer == "Run the first program."
    assert grace.url == "https://github.com/grace"
    assert grace.linkedin_url is None


def test_uses_the_github_line_when_the_name_has_no_link():
    text = "### Contributors\n- Name: Lin\n- GitHub: lin (https://github.com/lin)\n"
    (person,) = build_site.parse_contributors(text)
    assert person.url == "https://github.com/lin"


@pytest.mark.parametrize(
    "value",
    ["javascript:alert(1)", "data:text/html,hi", "https://ex.com/\"onmouseover=\"x", "ftp://ex.com", ""],
)
def test_rejects_unsafe_urls(value):
    assert build_site.safe_url(value) is None


def test_escapes_contributor_text_and_drops_unsafe_links():
    text = (
        "### Contributors\n"
        "- Name: <script>alert(1)</script> (javascript:alert(1))\n"
        "- Location: <img src=x onerror=alert(1)>\n"
        "- What I want to do before I die: \"><b>bold</b>\n"
    )
    page = build_site.render_contributors(build_site.parse_contributors(text))
    assert "<script>" not in page
    assert "<img" not in page
    assert "<b>" not in page
    assert 'href="javascript' not in page
    assert "&lt;script&gt;" in page


def test_profiles_accept_markdown_links_and_plain_names(tmp_path):
    folder = tmp_path / "profiles"
    folder.mkdir()
    (folder / "ritik.md").write_text("- [Ritik Shrestha](https://github.com/shresritik)\n")
    (folder / "kunmi.md").write_text("Solakunmi Oyedele (https://github.com/Jatamer)\n")
    (folder / "empty.md").write_text("\n")
    profiles = build_site.parse_profiles(folder)
    assert [(p.name, p.url, p.path) for p in profiles] == [
        ("empty", None, "profiles/empty.md"),
        ("Solakunmi Oyedele", "https://github.com/Jatamer", "profiles/kunmi.md"),
        ("Ritik Shrestha", "https://github.com/shresritik", "profiles/ritik.md"),
    ]


def test_scripts_get_language_and_author_from_the_file_name(tmp_path):
    folder = tmp_path / "scripts"
    folder.mkdir()
    (folder / "hello_world_aaronegeorge.py").write_text('print("Hello, World!")')
    (folder / "hello-world-sam.go").write_text("package main")
    (folder / "greeting").write_text("echo hi")
    scripts = {s.path: s for s in build_site.parse_scripts(folder)}
    assert scripts["scripts/hello_world_aaronegeorge.py"].language == "Python"
    assert scripts["scripts/hello_world_aaronegeorge.py"].author == "aaronegeorge"
    assert scripts["scripts/hello-world-sam.go"].language == "Go"
    assert scripts["scripts/hello-world-sam.go"].author == "sam"
    assert scripts["scripts/greeting"].language == "Plain text"


def test_long_scripts_are_cut_short(tmp_path):
    folder = tmp_path / "scripts"
    folder.mkdir()
    (folder / "hello_world_long.py").write_text("\n".join(f"print({n})" for n in range(100)))
    (script,) = build_site.parse_scripts(folder)
    assert script.code.count("\n") == build_site.MAX_SCRIPT_LINES
    assert script.code.endswith("…")


def test_cloud_projects_use_the_readme_heading_and_first_paragraph(tmp_path):
    project = tmp_path / "cloud" / "static-site"
    project.mkdir(parents=True)
    (project / "README.md").write_text(
        "# Static site on **S3**\n\nHost a [static](https://x.y) page.\nWith CloudFront.\n\n## Steps\n1. Do it\n"
    )
    (tmp_path / "cloud" / "README.md").write_text("# Not a project\n")
    (project_without_readme := tmp_path / "cloud" / "bare").mkdir()
    projects = build_site.parse_cloud_projects(tmp_path / "cloud")
    assert [(p.path, p.title, p.summary) for p in projects] == [
        ("cloud/bare", "bare", ""),
        ("cloud/static-site", "Static site on S3", "Host a static page. With CloudFront."),
    ]
    assert project_without_readme.exists()


def test_fill_refuses_unknown_placeholders():
    with pytest.raises(KeyError):
        build_site.fill("<p>{{ missing }}</p>", {})


def test_fill_does_not_expand_placeholders_inside_values():
    assert build_site.fill("{{a}}", {"a": "{{b}}", "b": "x"}) == "{{b}}"


def copy_repo(tmp_path):
    root = tmp_path / "repo"
    shutil.copytree(ROOT / "site", root / "site")
    shutil.copy2(ROOT / "CONTRIBUTING.md", root / "CONTRIBUTING.md")
    for folder in ("profiles", "scripts", "cloud"):
        if (ROOT / folder).is_dir():
            shutil.copytree(ROOT / folder, root / folder)
    return root


def test_builds_the_whole_site(tmp_path):
    root = copy_repo(tmp_path)
    out = tmp_path / "dist"
    counts = build_site.build(root, out, "https://github.com/example/SAMURAI-CLOUD", "0123456789abcdef", "January 1, 2027")

    page = (out / "index.html").read_text()
    assert "{{" not in page
    assert "Simardeep Singh" in page
    assert "https://github.com/example/SAMURAI-CLOUD/commit/0123456789abcdef" in page
    assert ">0123456<" in page
    assert "cd SAMURAI-CLOUD" in page
    for name in ("styles.css", "app.js", "favicon.svg", "404.html", "healthz"):
        assert (out / name).is_file(), name
    assert list((out / "fonts").glob("*.woff2"))
    assert counts[("contributor", "contributors")] >= 4


def test_handles_a_repository_with_nothing_added_yet(tmp_path):
    root = tmp_path / "repo"
    shutil.copytree(ROOT / "site", root / "site")
    out = tmp_path / "dist"
    build_site.build(root, out, "https://github.com/example/empty", "local", "January 1, 2027")
    page = (out / "index.html").read_text()
    assert "0 contributors" in page
    assert "Nobody has added their name yet" in page
    assert "No cloud projects yet" in page


def test_not_found_page_uses_the_base_path(tmp_path):
    root = copy_repo(tmp_path)
    out = tmp_path / "dist"
    build_site.build(root, out, "https://github.com/example/x", "local", "today", base_path="/SAMURAI-CLOUD/")
    page = (out / "404.html").read_text()
    assert 'href="/SAMURAI-CLOUD/styles.css"' in page
    assert 'href="/SAMURAI-CLOUD/"' in page
