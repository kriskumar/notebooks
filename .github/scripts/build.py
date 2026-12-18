"""
Build script for marimo notebooks.

This script exports marimo notebooks to HTML/WebAssembly format and generates
an index.html file that lists all the notebooks. It handles both regular notebooks
(from the notebooks/ directory) and apps (from the apps/ directory).

The script can be run from the command line with optional arguments:
    uv run .github/scripts/build.py [--output-dir OUTPUT_DIR]

The exported files will be placed in the specified output directory (default: _site).
"""

# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "jinja2==3.1.3",
#     "fire==0.7.0",
#     "loguru==0.7.0"
# ]
# ///

import json
import re
import shutil
import subprocess
from typing import List, Union
from pathlib import Path

import jinja2
import fire

from loguru import logger

_GOOSE_INJECTION = """
<a
  href="https://www.goosehollowcapital.com"
  target="_blank"
  rel="noopener noreferrer"
  style="
    position: fixed;
    bottom: 28px;
    right: 0;
    z-index: 99999;
    font-size: 0.75rem;
    font-weight: 600;
    letter-spacing: 0.03em;
    padding: 4px 12px;
    background: rgba(255,255,255,0.92);
    border-top: 1px solid #ccc;
    border-left: 1px solid #ccc;
    border-radius: 6px 0 0 0;
    color: #333;
    text-decoration: none;
  "
>Made by goose</a>
"""

_GA_SNIPPETS = {
    "ai_negative_growth.html": """
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-1S3B45Z56M"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
  gtag('config', 'G-1S3B45Z56M');
</script>
""",
}

def _rebrand_html(output_file: Path) -> None:
    """Inject Goose Hollow Capital branding and per-notebook GA tags."""
    try:
        html = output_file.read_text(encoding="utf-8")
        injection = _GOOSE_INJECTION
        ga_snippet = _GA_SNIPPETS.get(output_file.name, "")
        if ga_snippet:
            injection = ga_snippet + injection
        html = html.replace("</body>", injection + "</body>", 1)
        output_file.write_text(html, encoding="utf-8")
    except Exception as e:
        logger.warning(f"Could not apply branding to {output_file}: {e}")

def _export_html_wasm(notebook_path: Path, output_dir: Path, as_app: bool = False) -> bool:
    """Export a single marimo notebook to HTML/WebAssembly format.

    This function takes a marimo notebook (.py file) and exports it to HTML/WebAssembly format.
    If as_app is True, the notebook is exported in "run" mode with code hidden, suitable for
    applications. Otherwise, it's exported in "edit" mode, suitable for interactive notebooks.

    Args:
        notebook_path (Path): Path to the marimo notebook (.py file) to export
        output_dir (Path): Directory where the exported HTML file will be saved
        as_app (bool, optional): Whether to export as an app (run mode) or notebook (edit mode).
                                Defaults to False.

    Returns:
        bool: True if export succeeded, False otherwise
    """
    # Convert .py extension to .html for the output file
    output_path: Path = notebook_path.with_suffix(".html")

    # Base command for marimo export
    cmd: List[str] = ["uvx", "marimo", "export", "html-wasm", "--sandbox"]

    # Configure export mode based on whether it's an app or a notebook
    if as_app:
        logger.info(f"Exporting {notebook_path} to {output_path} as app")
        cmd.extend(["--mode", "run", "--no-show-code"])  # Apps run in "run" mode with hidden code
    else:
        logger.info(f"Exporting {notebook_path} to {output_path} as notebook")
        cmd.extend(["--mode", "edit"])  # Notebooks run in "edit" mode

    try:
        # Create full output path and ensure directory exists
        output_file: Path = output_dir / notebook_path.with_suffix(".html")
        output_file.parent.mkdir(parents=True, exist_ok=True)

        # Add notebook path and output file to command
        cmd.extend([str(notebook_path), "-o", str(output_file)])

        # Run marimo export command
        logger.debug(f"Running command: {cmd}")
        subprocess.run(cmd, capture_output=True, text=True, check=True)
        logger.info(f"Successfully exported {notebook_path}")
        _rebrand_html(output_file)
        return True
    except subprocess.CalledProcessError as e:
        # Handle marimo export errors
        logger.error(f"Error exporting {notebook_path}:")
        logger.error(f"Command output: {e.stderr}")
        return False
    except Exception as e:
        # Handle unexpected errors
        logger.error(f"Unexpected error exporting {notebook_path}: {e}")
        return False


def _generate_index(output_dir: Path, template_file: Path, notebooks_data: List[dict] | None = None, apps_data: List[dict] | None = None) -> None:
    """Generate an index.html file that lists all the notebooks.

    This function creates an HTML index page that displays links to all the exported
    notebooks. The index page includes the marimo logo and displays each notebook
    with a formatted title and a link to open it.

    Args:
        notebooks_data (List[dict]): List of dictionaries with data for notebooks
        apps_data (List[dict]): List of dictionaries with data for apps
        output_dir (Path): Directory where the index.html file will be saved
        template_file (Path, optional): Path to the template file. If None, uses the default template.

    Returns:
        None
    """
    logger.info("Generating index.html")

    # Create the full path for the index.html file
    index_path: Path = output_dir / "index.html"

    # Ensure the output directory exists
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        # Set up Jinja2 environment and load template
        template_dir = template_file.parent
        template_name = template_file.name
        env = jinja2.Environment(
            loader=jinja2.FileSystemLoader(template_dir),
            autoescape=jinja2.select_autoescape(["html", "xml"])
        )
        template = env.get_template(template_name)

        # Render the template with notebook and app data
        rendered_html = template.render(notebooks=notebooks_data, apps=apps_data)

        # Write the rendered HTML to the index.html file
        with open(index_path, "w") as f:
            f.write(rendered_html)
        logger.info(f"Successfully generated index.html at {index_path}")

    except IOError as e:
        # Handle file I/O errors
        logger.error(f"Error generating index.html: {e}")
    except jinja2.exceptions.TemplateError as e:
        # Handle template errors
        logger.error(f"Error rendering template: {e}")


def _model_meta(app: Path, guides_dir: Path, videos_dir: Path) -> dict:
    """Landing-page card data for one model: kind, guide headline/blurb, scenario count, video."""
    source = app.read_text()
    # ABM apps embed BaseStepModel (often after a long PEP 723 script header); SD apps don't.
    kind = "Agent-based" if "BaseStepModel" in source or "agent-based" in source[:600].lower() else "System dynamics"
    guide_path = guides_dir / f"{app.stem}.json"
    guide = json.loads(guide_path.read_text()) if guide_path.exists() else {}
    blurb = None
    if guide.get("motivation"):
        para = re.sub(r"[*_`]", "", guide["motivation"].split("\n\n")[0]).strip()
        sentences = re.split(r"(?<=[.!?])\s+", para)
        blurb = ""
        for sent in sentences:
            if blurb and len(blurb) + len(sent) > 240:
                break
            blurb = f"{blurb} {sent}".strip()
    video = videos_dir / f"{app.stem}.mp4"
    chapters = videos_dir / f"{app.stem}_chapters.json"
    poster = videos_dir / f"{app.stem}.jpg"
    return {
        "stem": app.stem,
        "kind": kind,
        "title": guide.get("title"),
        "blurb": blurb,
        "scenarios": len(guide.get("recipes", [])),
        "video": f"videos/{video.name}" if video.exists() else None,
        "poster": f"videos/{poster.name}" if video.exists() and poster.exists() else None,
        "chapters": json.loads(chapters.read_text()) if video.exists() and chapters.exists() else [],
    }


def _copy_videos(videos_dir: Path, output_dir: Path) -> None:
    """Copy explainer videos (mp4, chapters, captions) next to the exported apps."""
    if not videos_dir.exists():
        return
    dest = output_dir / "videos"
    dest.mkdir(parents=True, exist_ok=True)
    for f in videos_dir.iterdir():
        if f.suffix in (".mp4", ".vtt", ".json", ".jpg"):
            shutil.copy2(f, dest / f.name)


def _write_share_pages(apps: List[dict], output_dir: Path, template_file: Path, site_url: str) -> None:
    """One shareable page per explainer video (watch/<stem>.html) with Open Graph tags,
    so a pasted link previews with the poster and title in Slack, email or social media."""
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(template_file.parent), autoescape=True)
    template = env.get_template(template_file.name)
    dest = output_dir / "watch"
    for app in apps:
        if not app.get("video"):
            continue
        dest.mkdir(parents=True, exist_ok=True)
        (dest / f"{app['stem']}.html").write_text(template.render(app=app, site_url=site_url.rstrip("/")))


def _export(folder: Path, output_dir: Path, as_app: bool=False) -> List[dict]:
    """Export all marimo notebooks in a folder to HTML/WebAssembly format.

    This function finds all Python files in the specified folder and exports them
    to HTML/WebAssembly format using the export_html_wasm function. It returns a
    list of dictionaries containing the data needed for the template.

    Args:
        folder (Path): Path to the folder containing marimo notebooks
        output_dir (Path): Directory where the exported HTML files will be saved
        as_app (bool, optional): Whether to export as apps (run mode) or notebooks (edit mode).

    Returns:
        List[dict]: List of dictionaries with "display_name" and "html_path" for each notebook
    """
    # Check if the folder exists
    if not folder.exists():
        logger.warning(f"Directory not found: {folder}")
        return []

    # Find all Python files recursively in the folder
    notebooks = list(folder.rglob("*.py"))
    logger.debug(f"Found {len(notebooks)} Python files in {folder}")

    # Exit if no notebooks were found
    if not notebooks:
        logger.warning(f"No notebooks found in {folder}!")
        return []

    # For each successfully exported notebook, add its data to the notebook_data list
    notebook_data = [
        {
            "display_name": (nb.stem.replace("_", " ").title()),
            "html_path": str(nb.with_suffix(".html")),
            **_model_meta(nb, Path("guides"), Path("videos")),
        }
        for nb in notebooks
        if _export_html_wasm(nb, output_dir, as_app=as_app)
    ]

    logger.info(f"Successfully exported {len(notebook_data)} out of {len(notebooks)} files from {folder}")
    return notebook_data

def main(
    output_dir: Union[str, Path] = "_site",
    template: Union[str, Path] = "templates/tailwind.html.j2",
    site_url: str = "https://notebooks.quantie.com",
) -> None:
    """Main function to export marimo notebooks.

    This function:
    1. Parses command line arguments
    2. Exports all marimo notebooks in the 'notebooks' and 'apps' directories
    3. Generates an index.html file that lists all the notebooks

    Command line arguments:
        --output-dir: Directory where the exported files will be saved (default: _site)
        --template: Path to the template file (default: templates/index.html.j2)

    Returns:
        None
    """
    logger.info("Starting marimo build process")

    # Convert output_dir explicitly to Path (not done by fire)
    output_dir: Path = Path(output_dir)
    logger.info(f"Output directory: {output_dir}")

    # Make sure the output directory exists
    output_dir.mkdir(parents=True, exist_ok=True)

    # Convert template to Path if provided
    template_file: Path = Path(template)
    logger.info(f"Using template file: {template_file}")

    # Export notebooks from the notebooks/ directory
    notebooks_data = _export(Path("notebooks"), output_dir, as_app=False)

    # Export apps from the apps/ directory
    apps_data = _export(Path("apps"), output_dir, as_app=True)

    _copy_videos(Path("videos"), output_dir)

    # Exit if no notebooks or apps were found
    if not notebooks_data and not apps_data:
        logger.warning("No notebooks or apps found!")
        return

    # Generate the index.html file that lists all notebooks and apps
    _generate_index(output_dir=output_dir, notebooks_data=notebooks_data, apps_data=apps_data, template_file=template_file)
    _write_share_pages(apps_data, output_dir, Path("templates/watch.html.j2"), site_url)

    logger.info(f"Build completed successfully. Output directory: {output_dir}")


if __name__ == '__main__':
    fire.Fire(main)
