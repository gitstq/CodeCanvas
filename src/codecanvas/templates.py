"""
Template system for CodeCanvas.

Provides reusable configuration presets (templates) that bundle theme,
layout, and export settings for common use-cases such as social media
cards, blog posts, documentation, and presentations.
"""

from __future__ import annotations

import os
from typing import Dict, List, Optional

import yaml


class Template:
    """A reusable configuration preset for CodeCanvas.

    Parameters
    ----------
    name:
        Human-readable template name.
    config:
        Dictionary of CodeCanvas configuration overrides.  These are
        merged on top of the renderer defaults when the template is
        applied.
    description:
        Optional short description of the template's intended use.
    """

    def __init__(
        self,
        name: str,
        config: Dict,
        description: str = "",
    ) -> None:
        self.name: str = name
        self.config: Dict = config
        self.description: str = description

    def __repr__(self) -> str:
        return f"Template(name={self.name!r}, description={self.description!r})"


class TemplateManager:
    """Manages built-in and user-defined templates.

    Built-in templates are loaded automatically on construction.
    Custom templates can be added at runtime or persisted as YAML files.
    """

    def __init__(self) -> None:
        self.templates: Dict[str, Template] = {}
        self._load_builtin_templates()

    # ------------------------------------------------------------------
    # Built-in templates
    # ------------------------------------------------------------------

    def _load_builtin_templates(self) -> None:
        """Populate the manager with the built-in template presets."""
        builtin: List[Template] = [
            # ── Social Card ────────────────────────────────────────────
            Template(
                name="social-card",
                config={
                    "theme": "dracula",
                    "background": "#1a1b26",
                    "padding": 48,
                    "font_size": 15,
                    "line_height": 1.7,
                    "border_radius": 16,
                    "shadow": True,
                    "shadow_blur": 50,
                    "shadow_opacity": 0.35,
                    "width": 720,
                    "export_scale": 2,
                    "window_style": "macos",
                    "line_numbers": True,
                },
                description=(
                    "Optimised for social media sharing cards. "
                    "Compact layout with generous padding and a soft shadow."
                ),
            ),
            # ── Blog Post ──────────────────────────────────────────────
            Template(
                name="blog-post",
                config={
                    "theme": "github-light",
                    "background": "#ffffff",
                    "padding": 32,
                    "font_size": 14,
                    "line_height": 1.65,
                    "border_radius": 8,
                    "shadow": True,
                    "shadow_blur": 20,
                    "shadow_opacity": 0.12,
                    "width": 780,
                    "export_scale": 2,
                    "window_style": "macos",
                    "line_numbers": True,
                },
                description=(
                    "Clean, light theme suitable for technical blog posts. "
                    "Moderate padding with a subtle shadow."
                ),
            ),
            # ── Documentation ──────────────────────────────────────────
            Template(
                name="documentation",
                config={
                    "theme": "nord",
                    "background": "#2e3440",
                    "padding": 36,
                    "font_size": 14,
                    "line_height": 1.7,
                    "border_radius": 10,
                    "shadow": False,
                    "width": 900,
                    "export_scale": 2,
                    "window_style": "none",
                    "line_numbers": True,
                },
                description=(
                    "Minimal, no-frills style for technical documentation. "
                    "No window decorations or shadow."
                ),
            ),
            # ── Presentation ───────────────────────────────────────────
            Template(
                name="presentation",
                config={
                    "theme": "tokyo-night",
                    "background": "#1a1b26",
                    "padding": 56,
                    "font_size": 18,
                    "line_height": 1.8,
                    "border_radius": 20,
                    "shadow": True,
                    "shadow_blur": 60,
                    "shadow_opacity": 0.4,
                    "width": 960,
                    "export_scale": 3,
                    "window_style": "macos",
                    "line_numbers": False,
                },
                description=(
                    "Large, high-contrast style for slide decks and "
                    "presentations.  No line numbers, larger font."
                ),
            ),
            # ── Minimal ────────────────────────────────────────────────
            Template(
                name="minimal",
                config={
                    "theme": "monokai",
                    "background": "#272822",
                    "padding": 24,
                    "font_size": 14,
                    "line_height": 1.6,
                    "border_radius": 6,
                    "shadow": False,
                    "width": 680,
                    "export_scale": 2,
                    "window_style": "none",
                    "line_numbers": False,
                },
                description=(
                    "Bare-bones minimal style.  No decorations, no shadow, "
                    "no line numbers -- just the code."
                ),
            ),
            # ── Dark Professional ──────────────────────────────────────
            Template(
                name="dark-professional",
                config={
                    "theme": "one-dark",
                    "background": "#21252b",
                    "padding": 40,
                    "font_size": 15,
                    "line_height": 1.65,
                    "border_radius": 12,
                    "shadow": True,
                    "shadow_blur": 40,
                    "shadow_opacity": 0.25,
                    "width": 800,
                    "export_scale": 2,
                    "window_style": "macos",
                    "line_numbers": True,
                },
                description=(
                    "Professional dark theme with balanced contrast. "
                    "Suitable for portfolios and README files."
                ),
            ),
            # ── Print ──────────────────────────────────────────────────
            Template(
                name="print",
                config={
                    "theme": "solarized-light",
                    "background": "#fdf6e3",
                    "padding": 32,
                    "font_size": 12,
                    "line_height": 1.5,
                    "border_radius": 0,
                    "shadow": False,
                    "width": 700,
                    "export_scale": 3,
                    "export_format": "pdf",
                    "window_style": "none",
                    "line_numbers": True,
                },
                description=(
                    "Print-optimised template with a light background, "
                    "no rounded corners, and PDF output."
                ),
            ),
        ]
        for tmpl in builtin:
            self.templates[tmpl.name] = tmpl

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def apply_template(
        self,
        template_name: str,
        overrides: Optional[Dict] = None,
    ) -> Dict:
        """Return a configuration dictionary for the named template.

        Parameters
        ----------
        template_name:
            Name of the template to apply.
        overrides:
            Optional dictionary of additional overrides that take
            precedence over the template settings.

        Returns
        -------
        dict
            Merged configuration dictionary ready to pass to
            :class:`~codecanvas.renderer.CodeCanvas`.
        """
        if template_name not in self.templates:
            available = ", ".join(sorted(self.list_templates()))
            raise KeyError(
                f"Template '{template_name}' not found. "
                f"Available: {available}"
            )
        config = dict(self.templates[template_name].config)
        if overrides:
            config.update(overrides)
        return config

    def create_template(
        self,
        name: str,
        config: Dict,
        description: str = "",
    ) -> Template:
        """Create and register a new template.

        Parameters
        ----------
        name:
            Unique template name.
        config:
            CodeCanvas configuration dictionary.
        description:
            Optional human-readable description.

        Returns
        -------
        Template
            The newly created template instance.
        """
        tmpl = Template(name=name, config=config, description=description)
        self.templates[name] = tmpl
        return tmpl

    def save_template(self, name: str, filepath: str) -> str:
        """Persist a template to a YAML file.

        Parameters
        ----------
        name:
            Name of the template to save.
        filepath:
            Destination file path.

        Returns
        -------
        str
            Absolute path of the saved file.
        """
        if name not in self.templates:
            raise KeyError(f"Template '{name}' not found.")
        tmpl = self.templates[name]
        data = {
            "name": tmpl.name,
            "description": tmpl.description,
            "config": tmpl.config,
        }
        os.makedirs(os.path.dirname(filepath) or ".", exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as fh:
            yaml.dump(data, fh, default_flow_style=False, sort_keys=False)
        return os.path.abspath(filepath)

    def load_template(self, filepath: str) -> Template:
        """Load a template from a YAML file.

        Parameters
        ----------
        filepath:
            Path to the YAML template file.

        Returns
        -------
        Template
            The loaded template instance.
        """
        if not os.path.isfile(filepath):
            raise FileNotFoundError(f"Template file not found: {filepath}")
        with open(filepath, "r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
        if not isinstance(data, dict):
            raise ValueError("Template YAML must contain a mapping.")
        name = data.get("name", os.path.splitext(os.path.basename(filepath))[0])
        config = data.get("config", {})
        description = data.get("description", "")
        tmpl = Template(name=name, config=config, description=description)
        self.templates[name] = tmpl
        return tmpl

    def list_templates(self) -> List[str]:
        """Return a sorted list of all registered template names."""
        return sorted(self.templates.keys())

    def get_template(self, name: str) -> Template:
        """Retrieve a template by name.

        Raises ``KeyError`` if the template does not exist.
        """
        if name not in self.templates:
            available = ", ".join(sorted(self.list_templates()))
            raise KeyError(
                f"Template '{name}' not found. Available: {available}"
            )
        return self.templates[name]
