"""
Core rendering engine for CodeCanvas.

This module implements the main :class:`CodeCanvas` renderer which turns
source code into beautiful, publication-ready screenshot images using
Pillow for drawing and Pygments for syntax highlighting.
"""

from __future__ import annotations

import math
import os
import re
import tempfile
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont, ImageFilter

from pygments import lex
from pygments.lexers import get_lexer_by_name, guess_lexer, ClassNotFound
from pygments.token import (
    Comment,
    Keyword,
    String,
    Number,
    Name,
    Operator,
    Punctuation,
    Token,
    Literal,
    Generic,
)

from .themes import ThemeManager, THEMES
from .utils import (
    detect_language,
    find_font,
    calculate_text_size,
    generate_gradient,
    copy_to_clipboard,
)


# ---------------------------------------------------------------------------
# Pygments-token -> semantic colour key mapping
# ---------------------------------------------------------------------------

_TOKEN_COLOR_MAP: Dict[type, str] = {
    Comment: "comment",
    Comment.Single: "comment",
    Comment.Multiline: "comment",
    Comment.Preproc: "comment",
    Comment.Special: "comment",
    Keyword: "keyword",
    Keyword.Constant: "keyword",
    Keyword.Declaration: "keyword",
    Keyword.Namespace: "keyword",
    Keyword.Pseudo: "keyword",
    Keyword.Reserved: "keyword",
    Keyword.Type: "keyword",
    String: "string",
    String.Single: "string",
    String.Double: "string",
    String.Doc: "string",
    String.Escape: "string",
    String.Interpol: "string",
    String.Other: "string",
    String.Regex: "string",
    String.Symbol: "string",
    String.Affix: "string",
    String.Delimiter: "string",
    String.Heredoc: "string",
    Number: "number",
    Number.Integer: "number",
    Number.Float: "number",
    Number.Hex: "number",
    Number.Oct: "number",
    Number.Bin: "number",
    Literal: "number",
    Name: "variable",
    Name.Function: "function",
    Name.Class: "class_name",
    Name.Decorator: "decorator",
    Name.Builtin: "builtin",
    Name.Builtin.Pseudo: "builtin",
    Name.Constant: "variable",
    Name.Entity: "variable",
    Name.Exception: "class_name",
    Name.Namespace: "class_name",
    Name.Variable: "variable",
    Name.Attribute: "variable",
    Name.Tag: "keyword",
    Name.Label: "keyword",
    Name.Property: "variable",
    Operator: "operator",
    Operator.Word: "keyword",
    Punctuation: "foreground",
    Generic: "foreground",
    Generic.Heading: "keyword",
    Generic.Subheading: "keyword",
    Generic.Emph: "foreground",
    Generic.Strong: "keyword",
    Token: "foreground",
}


def _token_to_color_key(token) -> str:
    """Map a Pygments *token* type to a semantic colour key.

    Pygments tokens are ``_TokenType`` instances (not normal classes),
    so we check the token directly and then walk its ``parent`` chain
    to find the most specific match.
    """
    # Direct lookup first
    if token in _TOKEN_COLOR_MAP:
        return _TOKEN_COLOR_MAP[token]
    # Walk the parent chain (Pygments tokens use a parent attribute)
    current = token
    visited = set()
    while current is not None and current not in visited:
        visited.add(current)
        if current in _TOKEN_COLOR_MAP:
            return _TOKEN_COLOR_MAP[current]
        current = getattr(current, "parent", None)
    return "foreground"


# ---------------------------------------------------------------------------
# Highlighted line parser
# ---------------------------------------------------------------------------

def _parse_highlight_lines(spec: str) -> List[int]:
    """Parse a highlight specification like ``"3,5-8,12"`` into a list of 1-based line numbers."""
    result: List[int] = []
    if not spec:
        return result
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            start_s, end_s = part.split("-", 1)
            try:
                start = int(start_s)
                end = int(end_s)
                result.extend(range(start, end + 1))
            except ValueError:
                continue
        else:
            try:
                result.append(int(part))
            except ValueError:
                continue
    return result


# ---------------------------------------------------------------------------
# Main renderer
# ---------------------------------------------------------------------------

class CodeCanvas:
    """Main code screenshot renderer.

    Turn source code into beautiful, publication-ready images with
    syntax highlighting, window decorations, line numbers, and more.

    Parameters
    ----------
    config:
        Optional dictionary overriding any of the default configuration
        values listed below.

    Attributes
    ----------
    config : dict
        The active configuration.  See ``__init__`` for all keys.
    """

    # Default configuration --------------------------------------------------
    _DEFAULT_CONFIG: Dict[str, object] = {
        "theme": "monokai",
        "background": "#1e1e2e",
        "padding": 40,
        "line_numbers": True,
        "window_style": "macos",  # macos | windows | linux | none
        "window_title": "untitled.py",
        "font_family": "JetBrains Mono",
        "font_size": 16,
        "line_height": 1.6,
        "border_radius": 12,
        "shadow": True,
        "shadow_blur": 40,
        "shadow_opacity": 0.3,
        "width": 800,
        "export_format": "png",
        "export_scale": 2,  # Retina support
        "watermark": None,
        "watermark_opacity": 0.1,
        "language": "auto",
        "highlight_lines": [],
        "first_line_number": 1,
    }

    def __init__(self, config: Optional[Dict] = None) -> None:
        self.config: Dict = dict(self._DEFAULT_CONFIG)
        if config:
            self.config.update(config)
        # Ensure highlight_lines is always a list of ints
        hl = self.config.get("highlight_lines", [])
        if isinstance(hl, str):
            self.config["highlight_lines"] = _parse_highlight_lines(hl)
        elif isinstance(hl, (list, tuple)):
            self.config["highlight_lines"] = [int(x) for x in hl]
        else:
            self.config["highlight_lines"] = []

        self._theme_manager = ThemeManager()
        self._font_cache: Dict[str, ImageFont.FreeTypeFont] = {}

    # ------------------------------------------------------------------
    # Public entry points
    # ------------------------------------------------------------------

    def render_from_file(self, filepath: str, output_path: Optional[str] = None) -> str:
        """Render a source code *file* to an image.

        Parameters
        ----------
        filepath:
            Path to the source file.
        output_path:
            Destination path.  ``None`` generates a unique filename in
            the current working directory.

        Returns
        -------
        str
            The absolute path of the rendered image file.
        """
        filepath = os.path.abspath(filepath)
        if not os.path.isfile(filepath):
            raise FileNotFoundError(f"File not found: {filepath}")

        with open(filepath, "r", encoding="utf-8", errors="replace") as fh:
            code = fh.read()

        # Auto-detect language
        language = self.config.get("language", "auto")
        if language == "auto":
            language = detect_language(filepath=filepath, content=code)

        # Auto-set window title from filename
        if self.config.get("window_title") == "untitled.py":
            self.config["window_title"] = os.path.basename(filepath)

        image = self._create_image(code, language)
        return self._export_image(image, output_path)

    def render_from_string(
        self,
        code: str,
        output_path: Optional[str] = None,
    ) -> str:
        """Render a code *string* to an image.

        Parameters
        ----------
        code:
            The source code to render.
        output_path:
            Destination path.  ``None`` generates a unique filename.

        Returns
        -------
        str
            The absolute path of the rendered image file.
        """
        language = self.config.get("language", "auto")
        if language == "auto":
            language = detect_language(content=code)
        image = self._create_image(code, language)
        return self._export_image(image, output_path)

    def render_from_clipboard(self, output_path: Optional[str] = None) -> str:
        """Read code from the system clipboard and render it.

        Parameters
        ----------
        output_path:
            Destination path.  ``None`` generates a unique filename.

        Returns
        -------
        str
            The absolute path of the rendered image file.
        """
        code = self._read_clipboard()
        if not code:
            raise RuntimeError("Clipboard is empty or could not be read.")
        language = self.config.get("language", "auto")
        if language == "auto":
            language = detect_language(content=code)
        image = self._create_image(code, language)
        return self._export_image(image, output_path)

    # ------------------------------------------------------------------
    # Core rendering pipeline
    # ------------------------------------------------------------------

    def _create_image(self, code: str, language: str) -> Image.Image:
        """Execute the full rendering pipeline and return a PIL Image.

        Pipeline steps:
            1. Syntax highlight via Pygments
            2. Calculate layout dimensions
            3. Draw background with rounded corners
            4. Draw window decorations (title bar, buttons)
            5. Draw syntax-highlighted code
            6. Draw line numbers
            7. Apply highlighted-line backgrounds
            8. Add watermark if configured
            9. Add drop shadow
        """
        # 1. Syntax highlighting
        highlighted = self._syntax_highlight(code, language)

        # Load theme colours
        theme_name = self.config.get("theme", "monokai")
        theme = self._theme_manager.get_theme(theme_name)
        bg_color = self.config.get("background") or theme.get("background", "#1e1e2e")

        # Load fonts
        font_size = self.config.get("font_size", 16)
        font_family = self.config.get("font_family", "JetBrains Mono")
        font = self._get_font(font_family, font_size)
        line_num_font = self._get_font(font_family, font_size)

        # 2. Calculate layout
        padding = self.config.get("padding", 40)
        line_height_px = int(font_size * self.config.get("line_height", 1.6))
        window_style = self.config.get("window_style", "macos")
        title_bar_height = 38 if window_style != "none" else 0

        # Measure code width
        lines = code.split("\n")
        # Remove trailing empty line if present
        if lines and lines[-1] == "":
            lines = lines[:-1]
        line_count = len(lines)

        # Calculate the widest line (accounting for tab expansion)
        tab_width = 4
        max_line_width = 0
        _dummy_img = Image.new("RGB", (1, 1))
        _dummy_draw = ImageDraw.Draw(_dummy_img)
        for line in lines:
            expanded = line.replace("\t", " " * tab_width)
            w, _ = calculate_text_size(_dummy_draw, expanded, font)
            max_line_width = max(max_line_width, w)

        # Line number area width
        show_line_numbers = self.config.get("line_numbers", True)
        first_line = self.config.get("first_line_number", 1)
        last_line = first_line + line_count - 1
        ln_width = 0
        if show_line_numbers:
            ln_text = str(last_line)
            ln_width, _ = calculate_text_size(
                _dummy_draw, ln_text, line_num_font
            )
            ln_width += 20  # gutter between line numbers and code

        code_area_width = max_line_width
        content_width = ln_width + code_area_width
        content_height = line_count * line_height_px

        # Total card size
        card_width = content_width + padding * 2
        card_height = content_height + title_bar_height + padding * 2

        # Clamp to minimum / maximum
        card_width = max(card_width, 300)
        max_width = self.config.get("width", 800)
        if card_width > max_width:
            card_width = max_width

        # 3. Create base image with shadow
        scale = self.config.get("export_scale", 2)
        shadow_blur = self.config.get("shadow_blur", 40)
        shadow_enabled = self.config.get("shadow", True)

        # Extra space for shadow
        shadow_margin = shadow_blur if shadow_enabled else 0
        total_width = (card_width + shadow_margin * 2) * scale
        total_height = (card_height + shadow_margin * 2) * scale

        # Use RGBA for transparency support (shadow)
        image = Image.new("RGBA", (total_width, total_height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)

        # Scale factor for HiDPI
        if scale != 1:
            # We draw at scale and then the image is already at the right resolution
            s = scale
        else:
            s = 1

        # Offset for shadow margin
        ox = shadow_margin * s
        oy = shadow_margin * s

        # 9. Draw shadow first (behind the card)
        if shadow_enabled:
            self._draw_shadow(draw, ox, oy, card_width * s, card_height * s)

        # 3. Draw background
        self._draw_background(
            draw,
            ox,
            oy,
            card_width * s,
            card_height * s,
            bg_color,
            self.config.get("border_radius", 12) * s,
        )

        # 4. Draw window decorations
        code_y_start = oy
        if window_style != "none":
            self._draw_window_decorations(
                draw,
                ox,
                oy,
                card_width * s,
                title_bar_height * s,
                window_style,
                theme,
                s,
            )
            code_y_start = oy + title_bar_height * s

        # Content area origin
        code_x_start = ox + padding * s
        code_y_start += padding * s

        # 7. Draw highlighted line backgrounds (before code text)
        highlight_lines = self.config.get("highlight_lines", [])
        if highlight_lines:
            self._draw_highlight_lines(
                draw,
                highlight_lines,
                first_line,
                line_count,
                code_x_start,
                code_y_start,
                line_height_px * s,
                card_width * s - padding * 2 * s,
                theme.get("highlight", "#49483e"),
                self.config.get("border_radius", 12) * s,
                padding * s,
            )

        # 6. Draw line numbers
        if show_line_numbers:
            self._draw_line_numbers(
                draw,
                line_count,
                first_line,
                code_x_start,
                code_y_start,
                line_height_px * s,
                line_num_font,
                theme.get("line_number", "#90908a"),
                s,
            )

        # 5. Draw syntax-highlighted code
        self._draw_code(
            draw,
            highlighted,
            code_x_start + ln_width * s,
            code_y_start,
            line_height_px * s,
            font,
            theme,
            s,
            tab_width,
        )

        # 8. Draw watermark
        watermark = self.config.get("watermark")
        if watermark:
            self._draw_watermark(
                draw,
                ox,
                oy,
                card_width * s,
                card_height * s,
                watermark,
                self.config.get("watermark_opacity", 0.1),
                s,
            )

        # Convert to RGB for formats that don't support alpha
        export_format = self.config.get("export_format", "png").lower()
        if export_format in ("jpeg", "jpg", "pdf"):
            # Composite onto white background
            bg = Image.new("RGB", image.size, (255, 255, 255))
            bg.paste(image, mask=image.split()[3])
            image = bg

        return image

    # ------------------------------------------------------------------
    # Syntax highlighting
    # ------------------------------------------------------------------

    def _syntax_highlight(self, code: str, language: str) -> List[Tuple[str, str]]:
        """Use Pygments to syntax-highlight *code*.

        Returns a flat list of ``(color_key, text)`` tuples where
        *color_key* is a semantic key like ``"keyword"``, ``"string"``, etc.
        """
        try:
            lexer = get_lexer_by_name(language)
        except ClassNotFound:
            try:
                lexer = guess_lexer(code)
            except Exception:
                lexer = get_lexer_by_name("text")

        tokens = lex(code, lexer)
        result: List[Tuple[str, str]] = []
        for token_type, token_text in tokens:
            color_key = _token_to_color_key(token_type)
            result.append((color_key, token_text))
        return result

    # ------------------------------------------------------------------
    # Drawing helpers
    # ------------------------------------------------------------------

    def _draw_background(
        self,
        draw: ImageDraw.ImageDraw,
        x: int,
        y: int,
        width: int,
        height: int,
        color: str,
        radius: int,
    ) -> None:
        """Draw a filled rounded rectangle as the card background."""
        # Parse colour
        r, g, b = self._hex_to_rgb(color)
        draw.rounded_rectangle(
            [x, y, x + width - 1, y + height - 1],
            radius=radius,
            fill=(r, g, b, 255),
        )

    def _draw_shadow(
        self,
        draw: ImageDraw.ImageDraw,
        x: int,
        y: int,
        width: int,
        height: int,
    ) -> None:
        """Draw a soft drop shadow behind the card."""
        shadow_blur = self.config.get("shadow_blur", 40)
        opacity = int(self.config.get("shadow_opacity", 0.3) * 255)
        radius = self.config.get("border_radius", 12)

        # Create a temporary image for the shadow shape
        shadow_img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        shadow_draw = ImageDraw.Draw(shadow_img)
        shadow_draw.rounded_rectangle(
            [0, 0, width - 1, height - 1],
            radius=radius,
            fill=(0, 0, 0, opacity),
        )

        # Apply Gaussian blur
        blur_amount = shadow_blur
        try:
            shadow_img = shadow_img.filter(
                ImageFilter.GaussianBlur(radius=blur_amount)
            )
        except ValueError:
            # If blur radius is too small, use a minimal blur
            shadow_img = shadow_img.filter(ImageFilter.GaussianBlur(radius=1))

        # Offset shadow slightly down-right
        offset = max(shadow_blur // 4, 4)
        draw.bitmap((x + offset, y + offset), shadow_img, fill=None)

    def _draw_window_decorations(
        self,
        draw: ImageDraw.ImageDraw,
        x: int,
        y: int,
        width: int,
        height: int,
        style: str,
        theme: Dict[str, str],
        scale: int,
    ) -> None:
        """Draw the window title bar and control buttons.

        Supported styles:
            * ``"macos"`` -- three coloured traffic-light dots
            * ``"windows"`` -- minimise / maximise / close rectangles
            * ``"linux"`` -- three small dots
        """
        # Title bar background (slightly darker than card background)
        bg = theme.get("background", "#272822")
        bar_bg = self._adjust_brightness(bg, -15)
        r, g, b = self._hex_to_rgb(bar_bg)

        radius = self.config.get("border_radius", 12) * scale
        # Top portion of the rounded rectangle (only top corners rounded)
        draw.rounded_rectangle(
            [x, y, x + width - 1, y + height - 1],
            radius=radius,
            fill=(r, g, b, 255),
        )
        # Square off the bottom of the title bar
        draw.rectangle(
            [x, y + height - radius, x + width - 1, y + height - 1],
            fill=(r, g, b, 255),
        )

        # Separator line at bottom of title bar
        sep_color = self._adjust_brightness(bg, -30)
        sr, sg, sb = self._hex_to_rgb(sep_color)
        draw.line(
            [(x, y + height - 1), (x + width - 1, y + height - 1)],
            fill=(sr, sg, sb, 80),
            width=scale,
        )

        # Draw buttons
        btn_y = y + height // 2
        if style == "macos":
            # Traffic lights: red, yellow, green
            btn_radius = int(6 * scale)
            spacing = int(22 * scale)
            start_x = x + int(16 * scale)
            colors = [
                ("#ff5f57", "#e0443e"),  # Red
                ("#febc2e", "#dea123"),  # Yellow
                ("#28c840", "#1aab29"),  # Green
            ]
            for i, (fill_c, border_c) in enumerate(colors):
                cx = start_x + i * spacing
                cy = btn_y
                # Outer circle (border)
                br, bg_, bb = self._hex_to_rgb(border_c)
                draw.ellipse(
                    [
                        cx - btn_radius,
                        cy - btn_radius,
                        cx + btn_radius,
                        cy + btn_radius,
                    ],
                    fill=(br, bg_, bb, 255),
                )
                # Inner circle (fill)
                fr, fg, fb = self._hex_to_rgb(fill_c)
                inner_r = btn_radius - max(1, scale)
                draw.ellipse(
                    [
                        cx - inner_r,
                        cy - inner_r,
                        cx + inner_r,
                        cy + inner_r,
                    ],
                    fill=(fr, fg, fb, 255),
                )

            # Window title (centred)
            title = self.config.get("window_title", "untitled.py")
            title_font = self._get_font(
                self.config.get("font_family", "JetBrains Mono"),
                int(13 * scale),
            )
            fg_color = theme.get("foreground", "#f8f8f2")
            tr, tg, tb = self._hex_to_rgb(fg_color)
            # Dim the title
            tr = max(0, int(tr * 0.6))
            tg = max(0, int(tg * 0.6))
            tb = max(0, int(tb * 0.6))
            tw, th = calculate_text_size(draw, title, title_font)
            title_x = x + (width - tw) // 2
            title_y_pos = btn_y - th // 2
            draw.text(
                (title_x, title_y_pos),
                title,
                fill=(tr, tg, tb, 200),
                font=title_font,
            )

        elif style == "windows":
            # Windows-style buttons on the right
            btn_w = int(46 * scale)
            btn_h = height
            close_x = x + width - btn_w
            max_x = close_x - btn_w
            min_x = max_x - btn_w

            # Minimize button
            draw.rectangle(
                [min_x, y, min_x + btn_w - 1, y + btn_h - 1],
                fill=(r, g, b, 255),
            )
            fg_c = theme.get("foreground", "#f8f8f2")
            fr, fg_, fb = self._hex_to_rgb(fg_c)
            fr = max(0, int(fr * 0.6))
            fg_ = max(0, int(fg_ * 0.6))
            fb = max(0, int(fb * 0.6))
            icon_y = y + btn_h // 2
            icon_hw = int(8 * scale)
            draw.line(
                [(min_x + btn_w // 2 - icon_hw, icon_y),
                 (min_x + btn_w // 2 + icon_hw, icon_y)],
                fill=(fr, fg_, fb, 200),
                width=max(1, scale),
            )

            # Maximize button
            draw.rectangle(
                [max_x, y, max_x + btn_w - 1, y + btn_h - 1],
                fill=(r, g, b, 255),
            )
            box_pad = int(6 * scale)
            draw.rectangle(
                [max_x + btn_w // 2 - icon_hw, icon_y - icon_hw,
                 max_x + btn_w // 2 + icon_hw, icon_y + icon_hw],
                outline=(fr, fg_, fb, 200),
                width=max(1, scale),
            )

            # Close button (red on hover, but static here)
            draw.rectangle(
                [close_x, y, close_x + btn_w - 1, y + btn_h - 1],
                fill=(r, g, b, 255),
            )
            cr, cg, cb = self._hex_to_rgb("#ff5f57")
            draw.line(
                [(close_x + btn_w // 2 - icon_hw, icon_y - icon_hw),
                 (close_x + btn_w // 2 + icon_hw, icon_y + icon_hw)],
                fill=(cr, cg, cb, 220),
                width=max(1, scale),
            )
            draw.line(
                [(close_x + btn_w // 2 + icon_hw, icon_y - icon_hw),
                 (close_x + btn_w // 2 - icon_hw, icon_y + icon_hw)],
                fill=(cr, cg, cb, 220),
                width=max(1, scale),
            )

            # Title
            title = self.config.get("window_title", "untitled.py")
            title_font = self._get_font(
                self.config.get("font_family", "JetBrains Mono"),
                int(12 * scale),
            )
            fg_c = theme.get("foreground", "#f8f8f2")
            tr, tg, tb = self._hex_to_rgb(fg_c)
            tr = max(0, int(tr * 0.6))
            tg = max(0, int(tg * 0.6))
            tb = max(0, int(tb * 0.6))
            tw, th = calculate_text_size(draw, title, title_font)
            title_x = x + int(12 * scale)
            title_y_pos = btn_y - th // 2
            draw.text(
                (title_x, title_y_pos),
                title,
                fill=(tr, tg, tb, 200),
                font=title_font,
            )

        elif style == "linux":
            # Simple three dots on the top-right
            dot_radius = int(5 * scale)
            spacing = int(18 * scale)
            start_x = x + width - int(16 * scale) - 2 * spacing
            colors = ["#ff5f57", "#febc2e", "#28c840"]
            for i, color in enumerate(colors):
                cx = start_x + i * spacing
                cy = btn_y
                cr, cg, cb = self._hex_to_rgb(color)
                draw.ellipse(
                    [cx - dot_radius, cy - dot_radius,
                     cx + dot_radius, cy + dot_radius],
                    fill=(cr, cg, cb, 255),
                )

            # Title
            title = self.config.get("window_title", "untitled.py")
            title_font = self._get_font(
                self.config.get("font_family", "JetBrains Mono"),
                int(13 * scale),
            )
            fg_c = theme.get("foreground", "#f8f8f2")
            tr, tg, tb = self._hex_to_rgb(fg_c)
            tr = max(0, int(tr * 0.6))
            tg = max(0, int(tg * 0.6))
            tb = max(0, int(tb * 0.6))
            tw, th = calculate_text_size(draw, title, title_font)
            title_x = x + int(16 * scale)
            title_y_pos = btn_y - th // 2
            draw.text(
                (title_x, title_y_pos),
                title,
                fill=(tr, tg, tb, 200),
                font=title_font,
            )

    def _draw_code(
        self,
        draw: ImageDraw.ImageDraw,
        highlighted: List[Tuple[str, str]],
        x: int,
        y: int,
        line_height: int,
        font: ImageFont.FreeTypeFont,
        theme: Dict[str, str],
        scale: int,
        tab_width: int = 4,
    ) -> None:
        """Draw syntax-highlighted code text.

        Each ``(color_key, text)`` segment is drawn with the colour
        determined by the active theme.
        """
        cursor_x = x
        cursor_y = y

        for color_key, text in highlighted:
            # Expand tabs to spaces
            text = text.replace("\t", " " * tab_width)

            # Handle newlines
            while "\n" in text:
                before, text = text.split("\n", 1)
                if before:
                    color = self._hex_to_rgb(theme.get(color_key, theme.get("foreground", "#f8f8f2")))
                    draw.text(
                        (cursor_x, cursor_y),
                        before,
                        fill=color + (255,),
                        font=font,
                    )
                    w, _ = calculate_text_size(draw, before, font)
                    cursor_x += w
                # Move to next line
                cursor_x = x
                cursor_y += line_height

            if text:
                color = self._hex_to_rgb(theme.get(color_key, theme.get("foreground", "#f8f8f2")))
                draw.text(
                    (cursor_x, cursor_y),
                    text,
                    fill=color + (255,),
                    font=font,
                )
                w, _ = calculate_text_size(draw, text, font)
                cursor_x += w

    def _draw_line_numbers(
        self,
        draw: ImageDraw.ImageDraw,
        line_count: int,
        first_line: int,
        x: int,
        y: int,
        line_height: int,
        font: ImageFont.FreeTypeFont,
        color: str,
        scale: int,
    ) -> None:
        """Draw line numbers to the left of the code area."""
        r, g, b = self._hex_to_rgb(color)
        for i in range(line_count):
            num = first_line + i
            num_str = str(num)
            # Right-align line numbers
            w, h = calculate_text_size(draw, num_str, font)
            ln_x = x + (int(50 * scale) - w - int(8 * scale))
            ln_y = y + i * line_height
            draw.text(
                (ln_x, ln_y),
                num_str,
                fill=(r, g, b, 180),
                font=font,
            )

    def _draw_highlight_lines(
        self,
        draw: ImageDraw.ImageDraw,
        highlight_lines: List[int],
        first_line: int,
        line_count: int,
        x: int,
        y: int,
        line_height: int,
        total_width: int,
        color: str,
        border_radius: int,
        padding: int,
    ) -> None:
        """Draw a subtle background highlight on specified lines."""
        r, g, b = self._hex_to_rgb(color)
        for i in range(line_count):
            line_num = first_line + i
            if line_num in highlight_lines:
                ly = y + i * line_height
                # Small vertical padding
                vpad = max(2, int(line_height * 0.08))
                draw.rounded_rectangle(
                    [x - padding // 2, ly + vpad,
                     x + total_width + padding // 2, ly + line_height - vpad],
                    radius=min(border_radius, line_height // 2),
                    fill=(r, g, b, 100),
                )

    def _draw_watermark(
        self,
        draw: ImageDraw.ImageDraw,
        x: int,
        y: int,
        width: int,
        height: int,
        text: str,
        opacity: float,
        scale: int,
    ) -> None:
        """Draw diagonal watermark text across the card."""
        font_size = int(24 * scale)
        font = self._get_font(
            self.config.get("font_family", "JetBrains Mono"),
            font_size,
        )
        alpha = int(opacity * 255)
        # Use a semi-transparent colour
        draw.text(
            (x + width // 2, y + height // 2),
            text,
            fill=(255, 255, 255, alpha),
            font=font,
            anchor="mm",
        )

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------

    def _export_image(self, image: Image.Image, output_path: Optional[str]) -> str:
        """Save *image* to disk and return the absolute file path.

        Parameters
        ----------
        image:
            The rendered PIL image.
        output_path:
            Destination path.  When ``None``, a unique filename is
            generated in the current working directory.
        """
        export_format = self.config.get("export_format", "png").lower()
        if export_format in ("jpg", "jpeg"):
            ext = ".jpg"
            fmt = "JPEG"
        elif export_format == "pdf":
            ext = ".pdf"
            fmt = "PDF"
        elif export_format == "svg":
            ext = ".svg"
            fmt = "SVG"
        else:
            ext = ".png"
            fmt = "PNG"

        if output_path is None:
            output_path = os.path.join(
                os.getcwd(),
                f"codecanvas_{uuid.uuid4().hex[:8]}{ext}",
            )

        output_path = os.path.abspath(output_path)
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

        if fmt == "SVG":
            self._export_svg(image, output_path)
        else:
            save_kwargs: Dict = {}
            if fmt == "JPEG":
                save_kwargs["quality"] = 95
            elif fmt == "PNG":
                save_kwargs["optimize"] = True
            image.save(output_path, format=fmt, **save_kwargs)

        return output_path

    def _export_svg(self, image: Image.Image, filepath: str) -> None:
        """Export the image as an embedded-raster SVG (simple wrapper).

        A true vector SVG would require a different rendering pipeline;
        this produces a valid SVG with the raster image embedded as a
        base64 data URI.
        """
        import base64
        import io

        buf = io.BytesIO()
        image.save(buf, format="PNG")
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        w, h = image.size

        svg_content = (
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}">\n'
            f'  <image href="data:image/png;base64,{b64}" '
            f'width="{w}" height="{h}"/>\n'
            f'</svg>\n'
        )

        with open(filepath, "w", encoding="utf-8") as fh:
            fh.write(svg_content)

    # ------------------------------------------------------------------
    # Clipboard
    # ------------------------------------------------------------------

    @staticmethod
    def _read_clipboard() -> str:
        """Read text content from the system clipboard."""
        import subprocess

        system = platform.system() if "platform" in dir() else "Linux"
        try:
            from importlib import import_module
            plt = import_module("platform")
            system = plt.system()
        except Exception:
            system = "Linux"

        if system == "Darwin":
            try:
                result = subprocess.run(
                    ["pbpaste"], capture_output=True, text=True, check=True,
                )
                return result.stdout
            except (FileNotFoundError, subprocess.CalledProcessError):
                return ""
        elif system == "Windows":
            try:
                import ctypes
                CF_UNICODETEXT = 13
                user32 = ctypes.windll.user32
                kernel32 = ctypes.windll.kernel32
                if not user32.OpenClipboard(0):
                    return ""
                handle = user32.GetClipboardData(CF_UNICODETEXT)
                if not handle:
                    user32.CloseClipboard()
                    return ""
                data = ctypes.c_wchar_p(kernel32.GlobalLock(handle)).value
                kernel32.GlobalUnlock(handle)
                user32.CloseClipboard()
                return data or ""
            except Exception:
                return ""
        else:  # Linux
            for tool in ("xclip", "xsel", "wl-paste"):
                try:
                    args = [tool]
                    if tool == "xclip":
                        args += ["-selection", "clipboard", "-o"]
                    elif tool == "xsel":
                        args += ["--clipboard", "--output"]
                    result = subprocess.run(
                        args, capture_output=True, text=True, check=True,
                    )
                    return result.stdout
                except (FileNotFoundError, subprocess.CalledProcessError):
                    continue
            return ""

    # ------------------------------------------------------------------
    # Font cache
    # ------------------------------------------------------------------

    def _get_font(
        self,
        family: str,
        size: int,
        bold: bool = False,
        italic: bool = False,
    ) -> ImageFont.FreeTypeFont:
        """Return a cached font instance."""
        cache_key = f"{family}:{size}:{bold}:{italic}"
        if cache_key not in self._font_cache:
            self._font_cache[cache_key] = find_font(
                font_names=[family],
                size=size,
                bold=bold,
                italic=italic,
            )
        return self._font_cache[cache_key]

    # ------------------------------------------------------------------
    # Colour utilities
    # ------------------------------------------------------------------

    @staticmethod
    def _hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
        """Convert a hex colour string ``#RRGGBB`` to an ``(R, G, B)`` tuple."""
        hex_color = hex_color.lstrip("#")
        if len(hex_color) == 3:
            hex_color = "".join(c * 2 for c in hex_color)
        return (
            int(hex_color[0:2], 16),
            int(hex_color[2:4], 16),
            int(hex_color[4:6], 16),
        )

    @staticmethod
    def _adjust_brightness(hex_color: str, amount: int) -> str:
        """Adjust the brightness of a hex colour by *amount* (-255 to +255)."""
        hex_color = hex_color.lstrip("#")
        if len(hex_color) == 3:
            hex_color = "".join(c * 2 for c in hex_color)
        r = max(0, min(255, int(hex_color[0:2], 16) + amount))
        g = max(0, min(255, int(hex_color[2:4], 16) + amount))
        b = max(0, min(255, int(hex_color[4:6], 16) + amount))
        return f"#{r:02x}{g:02x}{b:02x}"
