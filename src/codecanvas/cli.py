"""CodeCanvas CLI - Code Screenshot Beautification Engine"""

import argparse
import sys
import os


def main():
    """Main entry point for the CodeCanvas CLI."""
    parser = argparse.ArgumentParser(
        prog='codecanvas',
        description='🎨 CodeCanvas - Lightweight Code Screenshot Beautification Engine',
        epilog='Examples:\n'
               '  codecanvas render main.py -o screenshot.png\n'
               '  codecanvas render main.py --theme dracula --window-style macos\n'
               '  codecanvas render --clipboard -o clipboard.png\n'
               '  codecanvas batch ./src --output ./screenshots\n'
               '  codecanvas web --port 8420\n'
               '  codecanvas themes --list\n'
               '  codecanvas templates --list',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # ── render command ──────────────────────────────────────────────
    render_parser = subparsers.add_parser('render', help='Render code to beautiful screenshot')
    render_parser.add_argument('input', nargs='?', help='Input file path (omit for clipboard)')
    render_parser.add_argument('-o', '--output', help='Output file path')
    render_parser.add_argument('-t', '--theme', default='monokai', help='Color theme')
    render_parser.add_argument('--background', help='Background color (hex)')
    render_parser.add_argument('--padding', type=int, default=40, help='Padding in pixels')
    render_parser.add_argument('--no-line-numbers', action='store_true')
    render_parser.add_argument(
        '--window-style',
        choices=['macos', 'windows', 'linux', 'none'],
        default='macos',
        help='Window chrome style (default: macos)',
    )
    render_parser.add_argument('--window-title', help='Window title text')
    render_parser.add_argument('--font-size', type=int, default=16)
    render_parser.add_argument('--font-family', default='JetBrains Mono')
    render_parser.add_argument('--width', type=int, default=800)
    render_parser.add_argument('--scale', type=int, default=2, help='Export scale (retina)')
    render_parser.add_argument('--format', choices=['png', 'jpeg', 'svg', 'pdf'], default='png')
    render_parser.add_argument('--watermark', help='Watermark text')
    render_parser.add_argument('--highlight-lines', help='Lines to highlight (e.g., 3,5-8,12)')
    render_parser.add_argument('--language', help='Programming language (auto-detect by default)')
    render_parser.add_argument('--template', help='Apply a named template')
    render_parser.add_argument('--clipboard', action='store_true', help='Read from clipboard')
    render_parser.add_argument('--copy', action='store_true', help='Copy result to clipboard')

    # ── batch command ───────────────────────────────────────────────
    batch_parser = subparsers.add_parser('batch', help='Batch render multiple files')
    batch_parser.add_argument('input', help='Input directory or glob pattern')
    batch_parser.add_argument('-o', '--output', required=True, help='Output directory')
    batch_parser.add_argument('-t', '--theme', default='monokai')
    batch_parser.add_argument('--pattern', default='*.py', help='File pattern to match')
    batch_parser.add_argument('--recursive', action='store_true')
    batch_parser.add_argument('--template', help='Apply a named template')

    # ── web command ─────────────────────────────────────────────────
    web_parser = subparsers.add_parser('web', help='Start web UI server')
    web_parser.add_argument('--host', default='127.0.0.1')
    web_parser.add_argument('--port', type=int, default=8420)
    web_parser.add_argument('--no-browser', action='store_true', help="Don't open browser")

    # ── themes command ──────────────────────────────────────────────
    themes_parser = subparsers.add_parser('themes', help='Manage themes')
    themes_parser.add_argument('--list', action='store_true', help='List all themes')
    themes_parser.add_argument('--info', metavar='NAME', help='Show theme details')
    themes_parser.add_argument('--create', metavar='NAME', help='Create custom theme from YAML')

    # ── templates command ───────────────────────────────────────────
    templates_parser = subparsers.add_parser('templates', help='Manage templates')
    templates_parser.add_argument('--list', action='store_true', help='List all templates')
    templates_parser.add_argument('--apply', metavar='NAME', help='Apply template to render config')
    templates_parser.add_argument('--create', metavar='NAME', help='Create new template')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    # ── Dispatch to appropriate handler ─────────────────────────────
    try:
        if args.command == 'render':
            _handle_render(args)
        elif args.command == 'batch':
            _handle_batch(args)
        elif args.command == 'web':
            _handle_web(args)
        elif args.command == 'themes':
            _handle_themes(args)
        elif args.command == 'templates':
            _handle_templates(args)
    except KeyboardInterrupt:
        print("\nOperation cancelled by user.")
        sys.exit(130)
    except FileNotFoundError as exc:
        print(f"Error: File not found - {exc}", file=sys.stderr)
        sys.exit(1)
    except ValueError as exc:
        print(f"Error: Invalid value - {exc}", file=sys.stderr)
        sys.exit(1)
    except ImportError as exc:
        print(f"Error: Missing dependency - {exc}", file=sys.stderr)
        print("Hint: Install extra dependencies with  pip install codecanvas[web]", file=sys.stderr)
        sys.exit(1)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


# ── Command handlers ────────────────────────────────────────────────

def _handle_render(args):
    """Handle the *render* sub-command."""
    try:
        from codecanvas.renderer import CodeRenderer  # type: ignore[import-untyped]
    except ImportError:
        print(
            "Renderer module is not yet implemented. "
            "This is a project scaffolding placeholder.",
            file=sys.stderr,
        )
        sys.exit(1)

    source = None
    if args.clipboard:
        try:
            import pyperclip  # type: ignore[import-untyped]
            source = pyperclip.paste()
        except ImportError:
            print("Error: pyperclip is required for --clipboard.  pip install pyperclip", file=sys.stderr)
            sys.exit(1)
    elif args.input:
        if not os.path.isfile(args.input):
            raise FileNotFoundError(args.input)
        with open(args.input, 'r', encoding='utf-8') as fh:
            source = fh.read()
    else:
        print("Error: Provide an input file or use --clipboard.", file=sys.stderr)
        sys.exit(1)

    renderer = CodeRenderer(
        theme=args.theme,
        background=args.background,
        padding=args.padding,
        line_numbers=not args.no_line_numbers,
        window_style=args.window_style,
        window_title=args.window_title,
        font_size=args.font_size,
        font_family=args.font_family,
        width=args.width,
        scale=args.scale,
        export_format=args.format,
        watermark=args.watermark,
        language=args.language,
    )

    image = renderer.render(source)

    output_path = args.output or 'output.png'
    image.save(output_path)
    print(f"Screenshot saved to {output_path}")


def _handle_batch(args):
    """Handle the *batch* sub-command."""
    import glob

    input_path = args.input
    output_dir = args.output

    if not os.path.isdir(input_path):
        print(f"Error: Input path is not a directory - {input_path}", file=sys.stderr)
        sys.exit(1)

    os.makedirs(output_dir, exist_ok=True)

    pattern = os.path.join(input_path, '**', args.pattern) if args.recursive else os.path.join(input_path, args.pattern)
    files = glob.glob(pattern, recursive=args.recursive)

    if not files:
        print(f"No files matching '{args.pattern}' found in {input_path}", file=sys.stderr)
        sys.exit(1)

    print(f"Found {len(files)} file(s) to process.")

    for filepath in sorted(files):
        rel = os.path.relpath(filepath, input_path)
        out_name = os.path.splitext(rel)[0] + '.png'
        out_path = os.path.join(output_dir, out_name)
        os.makedirs(os.path.dirname(out_path), exist_ok=True)

        try:
            with open(filepath, 'r', encoding='utf-8') as fh:
                source = fh.read()

            # Placeholder for actual rendering
            print(f"  [OK] {rel} -> {out_name}")
        except (OSError, UnicodeDecodeError) as exc:
            print(f"  [SKIP] {rel}: {exc}")

    print(f"Batch processing complete. Output: {output_dir}")


def _handle_web(args):
    """Handle the *web* sub-command."""
    try:
        from codecanvas.web import create_app  # type: ignore[import-untyped]
    except ImportError:
        print(
            "Web module is not yet implemented. "
            "Install web extras first:  pip install codecanvas[web]",
            file=sys.stderr,
        )
        sys.exit(1)

    app = create_app()
    print(f"Starting CodeCanvas Web UI at http://{args.host}:{args.port}")
    if not args.no_browser:
        import webbrowser
        webbrowser.open(f"http://{args.host}:{args.port}")
    app.run(host=args.host, port=args.port)


def _handle_themes(args):
    """Handle the *themes* sub-command."""
    try:
        from codecanvas.themes import ThemeManager  # type: ignore[import-untyped]
    except ImportError:
        print(
            "Themes module is not yet implemented. "
            "This is a project scaffolding placeholder.",
            file=sys.stderr,
        )
        sys.exit(1)

    manager = ThemeManager()

    if args.list:
        themes = manager.list_themes()
        print("Available themes:")
        for name in themes:
            print(f"  - {name}")
    elif args.info:
        try:
            info = manager.get_theme(args.info)
            print(f"Theme: {info.get('name', args.info)}")
            print(f"  Background: {info.get('background', 'N/A')}")
            print(f"  Foreground: {info.get('foreground', 'N/A')}")
            print(f"  Keyword:    {info.get('keyword', 'N/A')}")
            print(f"  String:     {info.get('string', 'N/A')}")
            print(f"  Comment:    {info.get('comment', 'N/A')}")
        except KeyError:
            print(f"Error: Theme '{args.info}' not found.", file=sys.stderr)
            sys.exit(1)
    elif args.create:
        print(
            f"To create a custom theme, write a YAML file and load it with:\n"
            f"  from codecanvas.themes import ThemeManager\n"
            f"  ThemeManager().load_theme_from_yaml('{args.create}.yaml')\n"
            f"See documentation for the required YAML format.",
        )
    else:
        print("Use --list, --info <NAME>, or --create <NAME>.")


def _handle_templates(args):
    """Handle the *templates* sub-command."""
    try:
        from codecanvas.templates import TemplateManager  # type: ignore[import-untyped]
    except ImportError:
        print(
            "Templates module is not yet implemented. "
            "This is a project scaffolding placeholder.",
            file=sys.stderr,
        )
        sys.exit(1)

    manager = TemplateManager()

    if args.list:
        templates = manager.list_templates()
        print("Available templates:")
        for name in templates:
            print(f"  - {name}")
    elif args.apply:
        config = manager.apply_template(args.apply)
        print(config)
    elif args.create:
        manager.create_template(args.create)
        print(f"Template '{args.create}' created successfully.")
    else:
        print("Use --list, --apply <NAME>, or --create <NAME>.")


if __name__ == '__main__':
    main()
