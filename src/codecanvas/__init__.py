"""
CodeCanvas - A lightweight code screenshot beautification engine.

Pure Python code screenshot renderer with syntax highlighting,
multiple themes, window decorations, and export capabilities.
"""

__version__ = "1.0.0"
__author__ = "gitstq"
__license__ = "MIT"

# Import from modules that exist
from .themes import ThemeManager, THEMES  # noqa: F401
from .utils import (  # noqa: F401
    detect_language,
    find_font,
    calculate_text_size,
    generate_gradient,
    copy_to_clipboard,
    parse_args,
)

# Lazy imports for modules not yet implemented
try:
    from .renderer import CodeCanvas  # noqa: F401
except ImportError:
    CodeCanvas = None  # type: ignore[assignment,misc]

try:
    from .templates import TemplateManager, Template  # noqa: F401
except ImportError:
    TemplateManager = None  # type: ignore[assignment,misc]
    Template = None  # type: ignore[assignment,misc]

try:
    from .batch import BatchRenderer  # noqa: F401
except ImportError:
    BatchRenderer = None  # type: ignore[assignment,misc]

try:
    from .web import WebServer  # noqa: F401
except ImportError:
    WebServer = None  # type: ignore[assignment,misc]

__all__ = [
    "CodeCanvas",
    "ThemeManager",
    "THEMES",
    "TemplateManager",
    "Template",
    "BatchRenderer",
    "WebServer",
    "detect_language",
    "find_font",
    "calculate_text_size",
    "generate_gradient",
    "copy_to_clipboard",
    "parse_args",
]
