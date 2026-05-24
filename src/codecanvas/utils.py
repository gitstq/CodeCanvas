"""
Utility functions for CodeCanvas.

Provides language detection, font discovery, text measurement,
gradient generation, clipboard support, and CLI argument parsing.
"""

from __future__ import annotations

import argparse
import glob
import os
import subprocess
import sys
import platform
from pathlib import Path
from typing import List, Optional, Tuple, Dict

from PIL import Image, ImageDraw, ImageFont


# ---------------------------------------------------------------------------
# Language detection
# ---------------------------------------------------------------------------

# Map of file extensions to Pygments lexer names (lowercase).
_EXTENSION_MAP: Dict[str, str] = {
    ".py": "python",
    ".pyw": "python",
    ".pyx": "cython",
    ".pxd": "cython",
    ".js": "javascript",
    ".jsx": "jsx",
    ".ts": "typescript",
    ".tsx": "tsx",
    ".java": "java",
    ".kt": "kotlin",
    ".kts": "kotlin",
    ".scala": "scala",
    ".go": "go",
    ".rs": "rust",
    ".rb": "ruby",
    ".php": "php",
    ".swift": "swift",
    ".c": "c",
    ".h": "c",
    ".cpp": "cpp",
    ".cc": "cpp",
    ".cxx": "cpp",
    ".hpp": "cpp",
    ".cs": "csharp",
    ".m": "objective-c",
    ".mm": "objective-c",
    ".r": "r",
    ".R": "r",
    ".sql": "sql",
    ".sh": "bash",
    ".bash": "bash",
    ".zsh": "zsh",
    ".fish": "fish",
    ".ps1": "powershell",
    ".lua": "lua",
    ".pl": "perl",
    ".pm": "perl",
    ".ex": "elixir",
    ".exs": "elixir",
    ".erl": "erlang",
    ".hrl": "erlang",
    ".clj": "clojure",
    ".cljs": "clojure",
    ".hs": "haskell",
    ".lhs": "haskell",
    ".ml": "ocaml",
    ".mli": "ocaml",
    ".fs": "fsharp",
    ".fsx": "fsharp",
    ".dart": "dart",
    ".groovy": "groovy",
    ".gradle": "groovy",
    ".vue": "vue",
    ".svelte": "svelte",
    ".html": "html",
    ".htm": "html",
    ".css": "css",
    ".scss": "scss",
    ".sass": "scss",
    ".less": "less",
    ".json": "json",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".toml": "toml",
    ".xml": "xml",
    ".svg": "xml",
    ".md": "markdown",
    ".markdown": "markdown",
    ".rst": "rst",
    ".tex": "latex",
    ".dockerfile": "docker",
    ".makefile": "make",
    ".cmake": "cmake",
    ".proto": "protobuf",
    ".graphql": "graphql",
    ".gql": "graphql",
    ".tf": "hcl",
    ".zig": "zig",
    ".nim": "nim",
    ".v": "v",
    ".wasm": "wat",
    ".sol": "solidity",
    ".move": "move",
}


def detect_language(filepath: Optional[str] = None, content: Optional[str] = None) -> str:
    """Auto-detect the programming language of a file or code snippet.

    Priority:
        1. File extension (when *filepath* is given).
        2. Simple heuristics on *content* (shebang lines, keywords).
        3. Falls back to ``"text"`` when detection fails.

    Returns a Pygments-compatible lexer name (lowercase).
    """
    # --- Strategy 1: file extension ---
    if filepath:
        ext = Path(filepath).suffix.lower()
        # Handle special filenames without meaningful extensions
        basename = Path(filepath).name.lower()
        if basename in ("dockerfile", "makefile", "cmakelists.txt", "jenkinsfile"):
            special = {
                "dockerfile": "docker",
                "makefile": "make",
                "cmakelists.txt": "cmake",
                "jenkinsfile": "groovy",
            }
            return special.get(basename, "text")
        if ext in _EXTENSION_MAP:
            return _EXTENSION_MAP[ext]

    # --- Strategy 2: content heuristics ---
    if content:
        first_line = content.split("\n", 1)[0].strip()
        # Shebang detection
        if first_line.startswith("#!"):
            shebang_map = {
                "python": "python",
                "bash": "bash",
                "sh": "bash",
                "zsh": "zsh",
                "node": "javascript",
                "perl": "perl",
                "ruby": "ruby",
                "php": "php",
                "lua": "lua",
                "fish": "fish",
            }
            for lang, lexer in shebang_map.items():
                if lang in first_line:
                    return lexer
        # Simple keyword heuristics
        if "def " in content and "import " in content:
            return "python"
        if "func " in content and "package " in content:
            return "go"
        if "fn " in content and "let " in content and "impl " in content:
            return "rust"
        if "function " in content and "const " in content and "=> " in content:
            return "javascript"
        if "interface " in content and "export " in content:
            return "typescript"
        if "public class " in content:
            return "java"

    return "text"


# ---------------------------------------------------------------------------
# Font discovery
# ---------------------------------------------------------------------------

# Ordered list of preferred monospace fonts to search for.
_PREFERRED_FONTS: List[str] = [
    "JetBrains Mono",
    "Fira Code",
    "Source Code Pro",
    "Cascadia Code",
    "Menlo",
    "Monaco",
    "Consolas",
    "DejaVu Sans Mono",
    "Liberation Mono",
    "Ubuntu Mono",
    "Noto Sans Mono",
    "Courier New",
    "monospace",
]

# Known font directories per platform.
_FONT_DIRS: Dict[str, List[str]] = {
    "Linux": [
        "/usr/share/fonts",
        "/usr/local/share/fonts",
        os.path.expanduser("~/.fonts"),
        os.path.expanduser("~/.local/share/fonts"),
    ],
    "Darwin": [
        "/System/Library/Fonts",
        "/Library/Fonts",
        os.path.expanduser("~/Library/Fonts"),
    ],
    "Windows": [
        os.path.join(os.environ.get("SYSTEMROOT", r"C:\Windows"), "Fonts"),
    ],
}


def _iter_system_font_files() -> List[str]:
    """Yield all font file paths found on the system."""
    paths: List[str] = []
    system = platform.system()
    for base in _FONT_DIRS.get(system, []):
        if os.path.isdir(base):
            for root, _dirs, files in os.walk(base):
                for fname in files:
                    if fname.lower().endswith((".ttf", ".otf", ".ttc", ".woff", ".woff2")):
                        paths.append(os.path.join(root, fname))
    return paths


def _font_name_matches(font_path: str, target: str) -> bool:
    """Check whether a font file's name (derived from its path) matches *target*."""
    # Normalise both sides: lowercase, strip spaces and hyphens.
    normalized = (
        os.path.splitext(os.path.basename(font_path))[0]
        .lower()
        .replace(" ", "")
        .replace("-", "")
        .replace("_", "")
    )
    needle = target.lower().replace(" ", "").replace("-", "").replace("_", "")
    return needle in normalized


def find_font(
    font_names: Optional[List[str]] = None,
    size: int = 16,
    bold: bool = False,
    italic: bool = False,
) -> ImageFont.FreeTypeFont:
    """Find and load the first available font from *font_names*.

    Falls back to a platform-appropriate list of common monospace fonts,
    and ultimately to Pillow's default bitmap font if nothing is found.

    Parameters
    ----------
    font_names:
        Ordered list of font family names to try.  ``None`` uses the
        built-in preference list.
    size:
        Font size in points.
    bold:
        Request a bold variant when available.
    italic:
        Request an italic/oblique variant when available.

    Returns
    -------
    ImageFont.FreeTypeFont
        A loaded Pillow font object.
    """
    candidates = font_names or _PREFERRED_FONTS

    # Build suffixes for bold/italic variants.
    suffixes = ["-Bold" if bold else "", "Italic" if italic else ""]
    suffix_str = "".join(suffixes)

    # Collect all system font files once.
    system_fonts = _iter_system_font_files()

    for name in candidates:
        # Try exact family name with weight/style suffix.
        for fpath in system_fonts:
            if _font_name_matches(fpath, name + suffix_str):
                try:
                    return ImageFont.truetype(fpath, size)
                except (OSError, IOError):
                    continue
        # Try just the family name (any weight/style).
        for fpath in system_fonts:
            if _font_name_matches(fpath, name):
                try:
                    return ImageFont.truetype(fpath, size)
                except (OSError, IOError):
                    continue

    # Ultimate fallback: Pillow default font.
    try:
        return ImageFont.truetype("DejaVuSansMono.ttf", size)
    except (OSError, IOError):
        pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


# ---------------------------------------------------------------------------
# Text measurement
# ---------------------------------------------------------------------------

def calculate_text_size(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
) -> Tuple[int, int]:
    """Return ``(width, height)`` of *text* rendered with *font*.

    This is a thin wrapper around Pillow's ``textbbox`` that returns the
    bounding-box dimensions.
    """
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


# ---------------------------------------------------------------------------
# Gradient generation
# ---------------------------------------------------------------------------

def generate_gradient(
    width: int,
    height: int,
    color1: str,
    color2: str,
    direction: str = "vertical",
) -> Image.Image:
    """Create a linear gradient image.

    Parameters
    ----------
    width, height:
        Dimensions of the output image.
    color1, color2:
        Start and end colours as hex strings (``#RRGGBB``).
    direction:
        ``"vertical"`` (top to bottom) or ``"horizontal"`` (left to right).

    Returns
    -------
    PIL.Image.Image
        An RGB gradient image.
    """
    r1, g1, b1 = int(color1[1:3], 16), int(color1[3:5], 16), int(color1[5:7], 16)
    r2, g2, b2 = int(color2[1:3], 16), int(color2[3:5], 16), int(color2[5:7], 16)

    image = Image.new("RGB", (width, height))
    pixels = image.load()

    if direction == "horizontal":
        for x in range(width):
            ratio = x / max(width - 1, 1)
            r = int(r1 + (r2 - r1) * ratio)
            g = int(g1 + (g2 - g1) * ratio)
            b = int(b1 + (b2 - b1) * ratio)
            for y in range(height):
                pixels[x, y] = (r, g, b)
    else:  # vertical
        for y in range(height):
            ratio = y / max(height - 1, 1)
            r = int(r1 + (r2 - r1) * ratio)
            g = int(g1 + (g2 - g1) * ratio)
            b = int(b1 + (b2 - b1) * ratio)
            for x in range(width):
                pixels[x, y] = (r, g, b)

    return image


# ---------------------------------------------------------------------------
# Clipboard support
# ---------------------------------------------------------------------------

def copy_to_clipboard(image: Image.Image) -> bool:
    """Copy a PIL image to the system clipboard.

    Returns ``True`` on success, ``False`` if the operation is not
    supported on the current platform or fails for any reason.
    """
    system = platform.system()

    if system == "Linux":
        # Try xclip / xsel / wl-copy
        for tool in ("xclip", "xsel", "wl-copy"):
            try:
                import io
                buf = io.BytesIO()
                image.save(buf, format="PNG")
                data = buf.getvalue()
                if tool == "xclip":
                    proc = subprocess.run(
                        ["xclip", "-selection", "clipboard", "-t", "image/png"],
                        input=data,
                        check=True,
                    )
                elif tool == "xsel":
                    proc = subprocess.run(
                        ["xsel", "--clipboard", "--input"],
                        input=data,
                        check=True,
                    )
                else:  # wl-copy
                    proc = subprocess.run(
                        ["wl-copy", "--type", "image/png"],
                        input=data,
                        check=True,
                    )
                return proc.returncode == 0
            except (FileNotFoundError, subprocess.CalledProcessError):
                continue
        return False

    elif system == "Darwin":
        try:
            import io
            buf = io.BytesIO()
            image.save(buf, format="PNG")
            data = buf.getvalue()
            proc = subprocess.run(
                ["pbcopy"],
                input=data,
                check=True,
            )
            return proc.returncode == 0
        except (FileNotFoundError, subprocess.CalledProcessError):
            return False

    elif system == "Windows":
        try:
            from PIL import ImageGrab
            ImageGrab._clipboard_image = image  # type: ignore[attr-defined]
            image.save(os.path.join(os.environ.get("TEMP", ""), "_cc_clip.png"))
            subprocess.run(
                ["powershell", "-command",
                 f"Set-Clipboard -Image '{os.path.join(os.environ.get('TEMP', ''), '_cc_clip.png')}'"],
                check=True,
            )
            return True
        except Exception:
            return False

    return False


# ---------------------------------------------------------------------------
# CLI argument parser
# ---------------------------------------------------------------------------

def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    """Build and parse command-line arguments for the ``codecanvas`` CLI.

    Returns
    -------
    argparse.Namespace
        Parsed arguments.
    """
    parser = argparse.ArgumentParser(
        prog="codecanvas",
        description="CodeCanvas - Lightweight code screenshot beautification engine.",
    )

    # Input source (mutually exclusive)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "-f", "--file",
        help="Path to a source code file to render.",
    )
    group.add_argument(
        "-s", "--string",
        help="Inline code string to render.",
    )
    group.add_argument(
        "-c", "--clipboard",
        action="store_true",
        help="Read code from the system clipboard.",
    )

    # Output
    parser.add_argument(
        "-o", "--output",
        default=None,
        help="Output file path (default: auto-generated in current directory).",
    )

    # Appearance
    parser.add_argument(
        "-t", "--theme",
        default="monokai",
        help="Colour theme name (default: monokai).",
    )
    parser.add_argument(
        "--background",
        default=None,
        help="Override background colour (hex string, e.g. #1e1e2e).",
    )
    parser.add_argument(
        "--padding",
        type=int,
        default=None,
        help="Padding in pixels around the code area.",
    )
    parser.add_argument(
        "--font-family",
        default=None,
        help="Font family name.",
    )
    parser.add_argument(
        "--font-size",
        type=int,
        default=None,
        help="Font size in points.",
    )
    parser.add_argument(
        "--width",
        type=int,
        default=None,
        help="Maximum width of the output image.",
    )
    parser.add_argument(
        "--border-radius",
        type=int,
        default=None,
        help="Border radius for rounded corners.",
    )

    # Features
    parser.add_argument(
        "--no-line-numbers",
        action="store_true",
        help="Disable line numbers.",
    )
    parser.add_argument(
        "--window-style",
        choices=["macos", "windows", "linux", "none"],
        default=None,
        help="Window decoration style.",
    )
    parser.add_argument(
        "--window-title",
        default=None,
        help="Title shown in the window title bar.",
    )
    parser.add_argument(
        "--no-shadow",
        action="store_true",
        help="Disable drop shadow.",
    )
    parser.add_argument(
        "--highlight-lines",
        default=None,
        help="Comma-separated line numbers to highlight (e.g. 3,5-8).",
    )
    parser.add_argument(
        "--first-line-number",
        type=int,
        default=None,
        help="Starting line number.",
    )

    # Export
    parser.add_argument(
        "--format",
        choices=["png", "jpeg", "svg", "pdf"],
        default=None,
        help="Export format.",
    )
    parser.add_argument(
        "--scale",
        type=int,
        default=None,
        help="Export scale factor for Retina displays.",
    )

    # Watermark
    parser.add_argument(
        "--watermark",
        default=None,
        help="Watermark text.",
    )
    parser.add_argument(
        "--watermark-opacity",
        type=float,
        default=None,
        help="Watermark opacity (0.0 - 1.0).",
    )

    # Language
    parser.add_argument(
        "-l", "--language",
        default=None,
        help="Programming language (default: auto-detect).",
    )

    # Template
    parser.add_argument(
        "--template",
        default=None,
        help="Apply a named template.",
    )

    # Batch / web
    parser.add_argument(
        "--batch-dir",
        default=None,
        help="Render all matching files in a directory.",
    )
    parser.add_argument(
        "--batch-output",
        default=None,
        help="Output directory for batch rendering.",
    )
    parser.add_argument(
        "--web",
        action="store_true",
        help="Start the built-in web UI server.",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8420,
        help="Port for the web UI server (default: 8420).",
    )

    return parser.parse_args(argv)
