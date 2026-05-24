"""
Theme management system for CodeCanvas.

Provides 20+ built-in color themes and a ThemeManager class
for creating, loading, and applying themes.
"""

from typing import Dict, List, Optional, Any
import os
import yaml


# ---------------------------------------------------------------------------
# Built-in themes – each theme maps semantic token names to hex colour strings.
# ---------------------------------------------------------------------------

THEMES: Dict[str, Dict[str, str]] = {
    # ── Monokai ──────────────────────────────────────────────────────────
    "monokai": {
        "name": "Monokai",
        "background": "#272822",
        "foreground": "#f8f8f2",
        "comment": "#75715e",
        "keyword": "#f92672",
        "string": "#e6db74",
        "number": "#ae81ff",
        "function": "#a6e22e",
        "class_name": "#a6e22e",
        "decorator": "#fd971f",
        "builtin": "#66d9ef",
        "operator": "#f92672",
        "variable": "#f8f8f2",
        "type": "#66d9ef",
        "line_number": "#90908a",
        "highlight": "#49483e",
    },
    # ── Dracula ──────────────────────────────────────────────────────────
    "dracula": {
        "name": "Dracula",
        "background": "#282a36",
        "foreground": "#f8f8f2",
        "comment": "#6272a4",
        "keyword": "#ff79c6",
        "string": "#f1fa8c",
        "number": "#bd93f9",
        "function": "#50fa7b",
        "class_name": "#8be9fd",
        "decorator": "#ffb86c",
        "builtin": "#8be9fd",
        "operator": "#ff79c6",
        "variable": "#f8f8f2",
        "type": "#8be9fd",
        "line_number": "#6272a4",
        "highlight": "#44475a",
    },
    # ── One Dark ─────────────────────────────────────────────────────────
    "one-dark": {
        "name": "One Dark",
        "background": "#282c34",
        "foreground": "#abb2bf",
        "comment": "#5c6370",
        "keyword": "#c678dd",
        "string": "#98c379",
        "number": "#d19a66",
        "function": "#61afef",
        "class_name": "#e5c07b",
        "decorator": "#d19a66",
        "builtin": "#e5c07b",
        "operator": "#56b6c2",
        "variable": "#e06c75",
        "type": "#e5c07b",
        "line_number": "#4b5263",
        "highlight": "#2c313c",
    },
    # ── GitHub Dark ──────────────────────────────────────────────────────
    "github-dark": {
        "name": "GitHub Dark",
        "background": "#0d1117",
        "foreground": "#c9d1d9",
        "comment": "#8b949e",
        "keyword": "#ff7b72",
        "string": "#a5d6ff",
        "number": "#79c0ff",
        "function": "#d2a8ff",
        "class_name": "#ffa657",
        "decorator": "#ffa657",
        "builtin": "#79c0ff",
        "operator": "#ff7b72",
        "variable": "#ffa657",
        "type": "#ffa657",
        "line_number": "#484f58",
        "highlight": "#161b22",
    },
    # ── GitHub Light ─────────────────────────────────────────────────────
    "github-light": {
        "name": "GitHub Light",
        "background": "#ffffff",
        "foreground": "#24292f",
        "comment": "#6e7781",
        "keyword": "#cf222e",
        "string": "#0a3069",
        "number": "#0550ae",
        "function": "#8250df",
        "class_name": "#953800",
        "decorator": "#953800",
        "builtin": "#0550ae",
        "operator": "#cf222e",
        "variable": "#953800",
        "type": "#953800",
        "line_number": "#b1bac4",
        "highlight": "#f6f8fa",
    },
    # ── Nord ─────────────────────────────────────────────────────────────
    "nord": {
        "name": "Nord",
        "background": "#2e3440",
        "foreground": "#d8dee9",
        "comment": "#616e88",
        "keyword": "#81a1c1",
        "string": "#a3be8c",
        "number": "#b48ead",
        "function": "#88c0d0",
        "class_name": "#8fbcbb",
        "decorator": "#ebcb8b",
        "builtin": "#88c0d0",
        "operator": "#81a1c1",
        "variable": "#d8dee9",
        "type": "#8fbcbb",
        "line_number": "#4c566a",
        "highlight": "#3b4252",
    },
    # ── Solarized Dark ───────────────────────────────────────────────────
    "solarized-dark": {
        "name": "Solarized Dark",
        "background": "#002b36",
        "foreground": "#839496",
        "comment": "#586e75",
        "keyword": "#859900",
        "string": "#2aa198",
        "number": "#d33682",
        "function": "#268bd2",
        "class_name": "#b58900",
        "decorator": "#cb4b16",
        "builtin": "#268bd2",
        "operator": "#859900",
        "variable": "#b58900",
        "type": "#b58900",
        "line_number": "#586e75",
        "highlight": "#073642",
    },
    # ── Solarized Light ──────────────────────────────────────────────────
    "solarized-light": {
        "name": "Solarized Light",
        "background": "#fdf6e3",
        "foreground": "#657b83",
        "comment": "#93a1a1",
        "keyword": "#859900",
        "string": "#2aa198",
        "number": "#d33682",
        "function": "#268bd2",
        "class_name": "#b58900",
        "decorator": "#cb4b16",
        "builtin": "#268bd2",
        "operator": "#859900",
        "variable": "#b58900",
        "type": "#b58900",
        "line_number": "#93a1a1",
        "highlight": "#eee8d5",
    },
    # ── VS Code Dark ─────────────────────────────────────────────────────
    "vs-code-dark": {
        "name": "VS Code Dark+",
        "background": "#1e1e1e",
        "foreground": "#d4d4d4",
        "comment": "#6a9955",
        "keyword": "#569cd6",
        "string": "#ce9178",
        "number": "#b5cea8",
        "function": "#dcdcaa",
        "class_name": "#4ec9b0",
        "decorator": "#c586c0",
        "builtin": "#4ec9b0",
        "operator": "#d4d4d4",
        "variable": "#9cdcfe",
        "type": "#4ec9b0",
        "line_number": "#858585",
        "highlight": "#264f78",
    },
    # ── VS Code Light ────────────────────────────────────────────────────
    "vs-code-light": {
        "name": "VS Code Light+",
        "background": "#ffffff",
        "foreground": "#000000",
        "comment": "#008000",
        "keyword": "#0000ff",
        "string": "#a31515",
        "number": "#098658",
        "function": "#795e26",
        "class_name": "#267f99",
        "decorator": "#811f3f",
        "builtin": "#267f99",
        "operator": "#000000",
        "variable": "#001080",
        "type": "#267f99",
        "line_number": "#237893",
        "highlight": "#e4e6f1",
    },
    # ── Ayu Dark ─────────────────────────────────────────────────────────
    "ayu-dark": {
        "name": "Ayu Dark",
        "background": "#0a0e14",
        "foreground": "#e6e1cf",
        "comment": "#5c6773",
        "keyword": "#ff8f40",
        "string": "#aad94c",
        "number": "#d2a6ff",
        "function": "#ffb454",
        "class_name": "#ffb454",
        "decorator": "#95e6cb",
        "builtin": "#e6b450",
        "operator": "#f29668",
        "variable": "#e6e1cf",
        "type": "#39bae6",
        "line_number": "#3d4455",
        "highlight": "#131820",
    },
    # ── Ayu Light ────────────────────────────────────────────────────────
    "ayu-light": {
        "name": "Ayu Light",
        "background": "#fafafa",
        "foreground": "#5c6773",
        "comment": "#abb0b6",
        "keyword": "#ff8f40",
        "string": "#86b300",
        "number": "#d2a6ff",
        "function": "#e6b450",
        "class_name": "#e6b450",
        "decorator": "#4cbf99",
        "builtin": "#e6b450",
        "operator": "#f29668",
        "variable": "#5c6773",
        "type": "#39bae6",
        "line_number": "#d3d3d3",
        "highlight": "#f0eee4",
    },
    # ── Gruvbox Dark ─────────────────────────────────────────────────────
    "gruvbox-dark": {
        "name": "Gruvbox Dark",
        "background": "#282828",
        "foreground": "#ebdbb2",
        "comment": "#928374",
        "keyword": "#fb4934",
        "string": "#b8bb26",
        "number": "#d3869b",
        "function": "#8ec07c",
        "class_name": "#fabd2f",
        "decorator": "#fe8019",
        "builtin": "#8ec07c",
        "operator": "#fb4934",
        "variable": "#ebdbb2",
        "type": "#fabd2f",
        "line_number": "#665c54",
        "highlight": "#3c3836",
    },
    # ── Gruvbox Light ────────────────────────────────────────────────────
    "gruvbox-light": {
        "name": "Gruvbox Light",
        "background": "#fbf1c7",
        "foreground": "#3c3836",
        "comment": "#928374",
        "keyword": "#9d0006",
        "string": "#79740e",
        "number": "#8f3f71",
        "function": "#427b58",
        "class_name": "#b57614",
        "decorator": "#af3a03",
        "builtin": "#427b58",
        "operator": "#9d0006",
        "variable": "#3c3836",
        "type": "#b57614",
        "line_number": "#d5c4a1",
        "highlight": "#ebdbb2",
    },
    # ── Tokyo Night ──────────────────────────────────────────────────────
    "tokyo-night": {
        "name": "Tokyo Night",
        "background": "#1a1b26",
        "foreground": "#a9b1d6",
        "comment": "#565f89",
        "keyword": "#bb9af7",
        "string": "#9ece6a",
        "number": "#ff9e64",
        "function": "#7aa2f7",
        "class_name": "#e0af68",
        "decorator": "#ff9e64",
        "builtin": "#2ac3de",
        "operator": "#89ddff",
        "variable": "#c0caf5",
        "type": "#2ac3de",
        "line_number": "#3b4261",
        "highlight": "#1f2335",
    },
    # ── Catppuccin Mocha ─────────────────────────────────────────────────
    "catppuccin-mocha": {
        "name": "Catppuccin Mocha",
        "background": "#1e1e2e",
        "foreground": "#cdd6f4",
        "comment": "#6c7086",
        "keyword": "#cba6f7",
        "string": "#a6e3a1",
        "number": "#fab387",
        "function": "#89b4fa",
        "class_name": "#f9e2af",
        "decorator": "#fab387",
        "builtin": "#94e2d5",
        "operator": "#89dceb",
        "variable": "#cdd6f4",
        "type": "#f9e2af",
        "line_number": "#45475a",
        "highlight": "#313244",
    },
    # ── Catppuccin Latte ─────────────────────────────────────────────────
    "catppuccin-latte": {
        "name": "Catppuccin Latte",
        "background": "#eff1f5",
        "foreground": "#4c4f69",
        "comment": "#9ca0b0",
        "keyword": "#8839ef",
        "string": "#40a02b",
        "number": "#fe640b",
        "function": "#1e66f5",
        "class_name": "#df8e1d",
        "decorator": "#fe640b",
        "builtin": "#179299",
        "operator": "#04a5e5",
        "variable": "#4c4f69",
        "type": "#df8e1d",
        "line_number": "#bcc0cc",
        "highlight": "#e6e9ef",
    },
    # ── Rose Pine ────────────────────────────────────────────────────────
    "rose-pine": {
        "name": "Rose Pine",
        "background": "#191724",
        "foreground": "#e0def4",
        "comment": "#6e6a86",
        "keyword": "#c4a7e7",
        "string": "#f6c177",
        "number": "#ebbcba",
        "function": "#9ccfd8",
        "class_name": "#c4a7e7",
        "decorator": "#f6c177",
        "builtin": "#9ccfd8",
        "operator": "#c4a7e7",
        "variable": "#e0def4",
        "type": "#ebbcba",
        "line_number": "#26233a",
        "highlight": "#1f1d2e",
    },
    # ── Rose Pine Dawn ───────────────────────────────────────────────────
    "rose-pine-dawn": {
        "name": "Rose Pine Dawn",
        "background": "#faf4ed",
        "foreground": "#575279",
        "comment": "#9893a5",
        "keyword": "#907aa9",
        "string": "#ea9d34",
        "number": "#b4637a",
        "function": "#56949f",
        "class_name": "#907aa9",
        "decorator": "#ea9d34",
        "builtin": "#56949f",
        "operator": "#907aa9",
        "variable": "#575279",
        "type": "#b4637a",
        "line_number": "#dedcd8",
        "highlight": "#fffaf3",
    },
    # ── Night Owl ────────────────────────────────────────────────────────
    "night-owl": {
        "name": "Night Owl",
        "background": "#011627",
        "foreground": "#d6deeb",
        "comment": "#637777",
        "keyword": "#c792ea",
        "string": "#ecc48d",
        "number": "#f78c6c",
        "function": "#82aaff",
        "class_name": "#ffcb8b",
        "decorator": "#f78c6c",
        "builtin": "#82aaff",
        "operator": "#c792ea",
        "variable": "#d6deeb",
        "type": "#ffcb8b",
        "line_number": "#4b6479",
        "highlight": "#1d3b53",
    },
    # ── Shades of Purple ─────────────────────────────────────────────────
    "shades-of-purple": {
        "name": "Shades of Purple",
        "background": "#2d2b55",
        "foreground": "#e3e3e3",
        "comment": "#6d6d6d",
        "keyword": "#ffadff",
        "string": "#ffd700",
        "number": "#a990ff",
        "function": "#a990ff",
        "class_name": "#ff9fff",
        "decorator": "#ffadff",
        "builtin": "#a990ff",
        "operator": "#ffadff",
        "variable": "#e3e3e3",
        "type": "#a990ff",
        "line_number": "#5a5a8a",
        "highlight": "#3d3a6e",
    },
    # ── Vitesse Dark ─────────────────────────────────────────────────────
    "vitesse-dark": {
        "name": "Vitesse Dark",
        "background": "#121212",
        "foreground": "#dbd7ca",
        "comment": "#758575",
        "keyword": "#4d9375",
        "string": "#c98a7d",
        "number": "#4c9a91",
        "function": "#80a665",
        "class_name": "#bd976a",
        "decorator": "#bd976a",
        "builtin": "#6cb6ff",
        "operator": "#cb7676",
        "variable": "#bd976a",
        "type": "#5da9a7",
        "line_number": "#3d3d3d",
        "highlight": "#1a1a1a",
    },
    # ── Vitesse Light ────────────────────────────────────────────────────
    "vitesse-light": {
        "name": "Vitesse Light",
        "background": "#ffffff",
        "foreground": "#393a34",
        "comment": "#a0a1a7",
        "keyword": "#1e754f",
        "string": "#b56959",
        "number": "#2f798a",
        "function": "#59873a",
        "class_name": "#b5802d",
        "decorator": "#b5802d",
        "builtin": "#1e754f",
        "operator": "#ab5959",
        "variable": "#b5802d",
        "type": "#2f798a",
        "line_number": "#c2c2c2",
        "highlight": "#f3f3f3",
    },
}


class ThemeManager:
    """Manages built-in and custom colour themes.

    Provides methods to retrieve, list, add, import, and export themes.
    Custom themes can be stored as YAML files for persistence.
    """

    def __init__(self) -> None:
        self.themes: Dict[str, Dict[str, str]] = dict(THEMES)
        self.custom_themes: Dict[str, Dict[str, str]] = {}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_theme(self, name: str) -> Dict[str, str]:
        """Return the theme dictionary for *name*.

        Raises ``KeyError`` when the theme does not exist.
        """
        if name in self.custom_themes:
            return self.custom_themes[name]
        if name in self.themes:
            return self.themes[name]
        available = ", ".join(sorted(self.list_themes()))
        raise KeyError(
            f"Theme '{name}' not found. Available themes: {available}"
        )

    def list_themes(self) -> List[str]:
        """Return a sorted list of all available theme names."""
        return sorted(set(self.themes) | set(self.custom_themes))

    def add_custom_theme(self, name: str, theme_dict: Dict[str, str]) -> None:
        """Register a custom theme at runtime.

        *theme_dict* must contain at least a ``background`` and ``foreground``
        key.  Missing optional keys are filled with sensible defaults.
        """
        required = {"background", "foreground"}
        missing = required - set(theme_dict)
        if missing:
            raise ValueError(
                f"Theme dict is missing required keys: {', '.join(missing)}"
            )
        # Fill in optional keys with defaults from Monokai
        defaults = THEMES["monokai"]
        filled = {k: theme_dict.get(k, defaults[k]) for k in defaults}
        filled["name"] = theme_dict.get("name", name)
        self.custom_themes[name] = filled

    def load_theme_from_yaml(self, filepath: str) -> Dict[str, str]:
        """Load a theme from a YAML file and register it.

        The YAML file must contain a top-level ``name`` key and colour
        mappings.  Returns the loaded theme dictionary.
        """
        if not os.path.isfile(filepath):
            raise FileNotFoundError(f"Theme file not found: {filepath}")
        with open(filepath, "r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
        if not isinstance(data, dict):
            raise ValueError("YAML theme file must contain a mapping.")
        name = data.pop("name", os.path.splitext(os.path.basename(filepath))[0])
        self.add_custom_theme(name, data)
        return self.custom_themes[name]

    def save_theme_to_yaml(self, name: str, filepath: str) -> str:
        """Export a theme (built-in or custom) to a YAML file.

        Returns the absolute path of the written file.
        """
        theme = self.get_theme(name)
        os.makedirs(os.path.dirname(filepath) or ".", exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as fh:
            yaml.dump(theme, fh, default_flow_style=False, sort_keys=False)
        return os.path.abspath(filepath)
