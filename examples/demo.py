"""CodeCanvas Demo - Renders sample code with various themes and window styles.

This script demonstrates the core capabilities of CodeCanvas:
  - Rendering code with multiple color themes
  - Trying different window chrome styles
  - Batch processing multiple files

Run from the project root:
    python examples/demo.py
"""

from __future__ import annotations

import os
import sys
import textwrap

# Add src/ to the import path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

# ── Sample code snippets ────────────────────────────────────────────

PYTHON_SAMPLE = textwrap.dedent("""\
    from dataclasses import dataclass
    from typing import Optional

    @dataclass
    class CodeCanvas:
        \"\"\"Lightweight code screenshot beautification engine.\"\"\"
        theme: str = "monokai"
        padding: int = 40
        scale: int = 2

        def render(self, code: str) -> bytes:
            \"\"\"Render source code to a beautiful PNG image.\"\"\"
            highlighted = self._highlight(code)
            framed = self._apply_frame(highlighted)
            return self._export(framed)

        def _highlight(self, code: str) -> str:
            \"\"\"Apply syntax highlighting with Pygments.\"\"\"
            from pygments import highlight
            from pygments.lexers import PythonLexer
            from pygments.formatters import HtmlFormatter
            return highlight(code, PythonLexer(), HtmlFormatter())

        def _apply_frame(self, html: str) -> str:
            \"\"\"Wrap highlighted code in a window frame.\"\"\"
            return f"<div class='frame'>{html}</div>"

        def _export(self, content: str) -> bytes:
            \"\"\"Export the final image.\"\"\"
            # Placeholder for actual Pillow rendering
            return b""

    if __name__ == "__main__":
        canvas = CodeCanvas(theme="dracula")
        print(canvas.render("print('Hello, World!')"))
""")

JAVASCRIPT_SAMPLE = textwrap.dedent("""\
    // Express.js REST API example
    const express = require('express');
    const app = express();

    app.use(express.json());

    const users = new Map();

    app.post('/api/users', (req, res) => {
        const { name, email } = req.body;
        const id = crypto.randomUUID();
        users.set(id, { id, name, email, createdAt: new Date() });
        res.status(201).json(users.get(id));
    });

    app.get('/api/users', (req, res) => {
        res.json(Array.from(users.values()));
    });

    app.listen(3000, () => console.log('Server running on :3000'));
""")

RUST_SAMPLE = textwrap.dedent("""\
    use std::collections::HashMap;

    #[derive(Debug, Clone)]
    struct Config {
        theme: String,
        padding: u32,
        scale: u32,
    }

    impl Default for Config {
        fn default() -> Self {
            Self {
                theme: "monokai".into(),
                padding: 40,
                scale: 2,
            }
        }
    }

    fn main() {
        let mut themes: HashMap<&str, &str> = HashMap::new();
        themes.insert("monokai", "#1e1e2e");
        themes.insert("dracula", "#282a36");
        themes.insert("solarized", "#002b36");

        let config = Config::default();
        println!("CodeCanvas v1.0 - Theme: {}", config.theme);
    }
""")


def demo_single_render():
    """Demo: Render a single Python snippet with the default theme."""
    print("=" * 60)
    print("Demo 1: Single file render with default theme")
    print("=" * 60)
    try:
        from codecanvas.renderer import CodeRenderer  # type: ignore[import-untyped]
        renderer = CodeRenderer(theme='monokai', window_style='macos')
        image = renderer.render(PYTHON_SAMPLE)
        out = os.path.join(OUTPUT_DIR, 'demo_single.png')
        image.save(out)
        print(f"  -> Saved: {out}")
    except ImportError:
        print("  [SKIP] Renderer module not yet implemented (scaffolding mode).")


def demo_multiple_themes():
    """Demo: Render the same code with different color themes."""
    print("\n" + "=" * 60)
    print("Demo 2: Multiple themes")
    print("=" * 60)
    themes = ['monokai', 'dracula', 'solarized-dark', 'github-dark', 'nord', 'one-dark']
    try:
        from codecanvas.renderer import CodeRenderer  # type: ignore[import-untyped]
        for theme_name in themes:
            try:
                renderer = CodeRenderer(theme=theme_name, window_style='macos')
                image = renderer.render(PYTHON_SAMPLE)
                safe_name = theme_name.replace(' ', '_')
                out = os.path.join(OUTPUT_DIR, f'demo_theme_{safe_name}.png')
                image.save(out)
                print(f"  -> Saved: {out}")
            except ValueError:
                print(f"  [SKIP] Theme '{theme_name}' not available.")
    except ImportError:
        print("  [SKIP] Renderer module not yet implemented (scaffolding mode).")


def demo_window_styles():
    """Demo: Render the same code with different window chrome styles."""
    print("\n" + "=" * 60)
    print("Demo 3: Window styles")
    print("=" * 60)
    styles = ['macos', 'windows', 'linux', 'none']
    try:
        from codecanvas.renderer import CodeRenderer  # type: ignore[import-untyped]
        for style in styles:
            renderer = CodeRenderer(theme='dracula', window_style=style)
            image = renderer.render(JAVASCRIPT_SAMPLE)
            out = os.path.join(OUTPUT_DIR, f'demo_window_{style}.png')
            image.save(out)
            print(f"  -> Saved: {out}")
    except ImportError:
        print("  [SKIP] Renderer module not yet implemented (scaffolding mode).")


def demo_multiple_languages():
    """Demo: Render code snippets in different programming languages."""
    print("\n" + "=" * 60)
    print("Demo 4: Multiple languages")
    print("=" * 60)
    snippets = [
        ('python', PYTHON_SAMPLE),
        ('javascript', JAVASCRIPT_SAMPLE),
        ('rust', RUST_SAMPLE),
    ]
    try:
        from codecanvas.renderer import CodeRenderer  # type: ignore[import-untyped]
        for lang, code in snippets:
            renderer = CodeRenderer(theme='monokai', language=lang)
            image = renderer.render(code)
            out = os.path.join(OUTPUT_DIR, f'demo_lang_{lang}.png')
            image.save(out)
            print(f"  -> Saved: {out}")
    except ImportError:
        print("  [SKIP] Renderer module not yet implemented (scaffolding mode).")


def demo_batch_processing():
    """Demo: Batch process multiple source files."""
    print("\n" + "=" * 60)
    print("Demo 5: Batch processing")
    print("=" * 60)

    # Write temporary sample files for batch demo
    batch_input_dir = os.path.join(os.path.dirname(__file__), '_batch_input')
    os.makedirs(batch_input_dir, exist_ok=True)

    samples = {
        'example.py': PYTHON_SAMPLE,
        'server.js': JAVASCRIPT_SAMPLE,
        'main.rs': RUST_SAMPLE,
    }
    for filename, content in samples.items():
        filepath = os.path.join(batch_input_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as fh:
            fh.write(content)

    try:
        from codecanvas.batch import batch_render  # type: ignore[import-untyped]
        batch_render(
            input_dir=batch_input_dir,
            output_dir=OUTPUT_DIR,
            pattern='*.py',
            recursive=False,
        )
        print(f"  -> Batch output: {OUTPUT_DIR}")
    except ImportError:
        print("  [SKIP] Batch module not yet implemented (scaffolding mode).")
        # Clean up temp files
        for filename in samples:
            filepath = os.path.join(batch_input_dir, filename)
            if os.path.exists(filepath):
                os.remove(filepath)
        if os.path.isdir(batch_input_dir):
            os.rmdir(batch_input_dir)


def main():
    """Run all demo scenarios."""
    global OUTPUT_DIR
    OUTPUT_DIR = os.path.join(os.path.dirname(__file__), 'output')
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print()
    print("  CodeCanvas Demo")
    print("  Lightweight Code Screenshot Beautification Engine")
    print()

    demo_single_render()
    demo_multiple_themes()
    demo_window_styles()
    demo_multiple_languages()
    demo_batch_processing()

    print("\n" + "=" * 60)
    print(f"All demos complete. Output directory: {OUTPUT_DIR}")
    print("=" * 60)


if __name__ == '__main__':
    main()
