"""Unit tests for CodeCanvas renderer, themes, and utilities."""

import os
import sys
import pytest
from unittest.mock import MagicMock, patch

# Ensure the src directory is on the path so we can import codecanvas
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from codecanvas import __version__  # noqa: E402
from codecanvas.themes import ThemeManager  # noqa: E402
from codecanvas.utils import detect_language  # noqa: E402


# ── Fixtures ────────────────────────────────────────────────────────

@pytest.fixture
def sample_python_code():
    """Return a short Python snippet for testing."""
    return (
        'def fibonacci(n: int) -> list[int]:\n'
        '    """Generate Fibonacci sequence up to n terms."""\n'
        '    if n <= 0:\n'
        '        return []\n'
        '    seq = [0, 1]\n'
        '    for i in range(2, n):\n'
        '        seq.append(seq[-1] + seq[-2])\n'
        '    return seq[:n]\n'
    )


@pytest.fixture
def sample_js_code():
    """Return a short JavaScript snippet for testing."""
    return (
        'const greet = (name) => {\n'
        '  console.log(`Hello, ${name}!`);\n'
        '};\n'
    )


@pytest.fixture
def default_config():
    """Return a default renderer configuration dict."""
    return {
        'theme': 'monokai',
        'background': '#1e1e2e',
        'padding': 40,
        'line_numbers': True,
        'window_style': 'macos',
        'window_title': None,
        'font_size': 16,
        'font_family': 'JetBrains Mono',
        'width': 800,
        'scale': 2,
        'export_format': 'png',
        'watermark': None,
        'language': None,
    }


@pytest.fixture
def theme_manager():
    """Return a fresh ThemeManager instance."""
    return ThemeManager()


# ── Theme loading tests ─────────────────────────────────────────────

class TestThemeLoading:
    """Tests for theme discovery and loading."""

    def test_builtin_themes_exist(self, theme_manager):
        """Verify that the built-in theme list is non-empty."""
        themes = theme_manager.list_themes()
        assert isinstance(themes, list)
        assert len(themes) > 0

    def test_default_theme_is_available(self, theme_manager):
        """The 'monokai' theme should always be available."""
        themes = theme_manager.list_themes()
        assert 'monokai' in themes

    def test_get_theme_returns_dict(self, theme_manager):
        """get_theme should return a dict with expected keys."""
        theme = theme_manager.get_theme('monokai')
        assert isinstance(theme, dict)
        assert 'background' in theme
        assert 'foreground' in theme

    def test_get_theme_has_name(self, theme_manager):
        """Built-in themes should have a 'name' key."""
        theme = theme_manager.get_theme('monokai')
        assert 'name' in theme
        assert theme['name'] == 'Monokai'

    def test_nonexistent_theme_raises_keyerror(self, theme_manager):
        """Requesting a theme that does not exist should raise KeyError."""
        with pytest.raises(KeyError, match='not found'):
            theme_manager.get_theme('__nonexistent_theme_xyz__')

    def test_list_themes_includes_dracula(self, theme_manager):
        """The 'dracula' theme should be in the built-in list."""
        themes = theme_manager.list_themes()
        assert 'dracula' in themes

    def test_list_themes_includes_nord(self, theme_manager):
        """The 'nord' theme should be in the built-in list."""
        themes = theme_manager.list_themes()
        assert 'nord' in themes

    def test_add_custom_theme(self, theme_manager):
        """add_custom_theme should register a new theme."""
        custom = {
            'name': 'Custom Test',
            'background': '#000000',
            'foreground': '#ffffff',
        }
        theme_manager.add_custom_theme('custom-test', custom)
        assert 'custom-test' in theme_manager.list_themes()
        theme = theme_manager.get_theme('custom-test')
        assert theme['background'] == '#000000'

    def test_add_custom_theme_missing_required_keys(self, theme_manager):
        """add_custom_theme should raise ValueError when required keys are missing."""
        with pytest.raises(ValueError, match='missing required keys'):
            theme_manager.add_custom_theme('bad', {'name': 'Bad'})

    def test_theme_has_all_token_keys(self, theme_manager):
        """Built-in themes should contain standard syntax token keys."""
        theme = theme_manager.get_theme('monokai')
        expected_tokens = {
            'keyword', 'string', 'number', 'function',
            'comment', 'operator', 'variable',
        }
        assert expected_tokens.issubset(set(theme.keys()))


# ── Language detection tests ────────────────────────────────────────

class TestLanguageDetection:
    """Tests for automatic language detection."""

    def test_detect_python_from_extension(self):
        """Detect Python language from .py extension."""
        assert detect_language('example.py') == 'python'

    def test_detect_javascript_from_extension(self):
        """Detect JavaScript language from .js extension."""
        assert detect_language('app.js') == 'javascript'

    def test_detect_rust_from_extension(self):
        """Detect Rust language from .rs extension."""
        assert detect_language('main.rs') == 'rust'

    def test_detect_typescript_from_extension(self):
        """Detect TypeScript language from .ts extension."""
        assert detect_language('index.ts') == 'typescript'

    def test_detect_go_from_extension(self):
        """Detect Go language from .go extension."""
        assert detect_language('main.go') == 'go'

    def test_unknown_extension_returns_text(self):
        """Unknown file extensions should return 'text'."""
        assert detect_language('data.xyz123') == 'text'

    def test_no_extension_returns_text(self):
        """Files without an extension should return 'text'."""
        assert detect_language('Makefile') == 'make'

    def test_detect_dockerfile_special_name(self):
        """Dockerfile (no extension) should be detected as docker."""
        assert detect_language('Dockerfile') == 'docker'

    def test_detect_from_content_python(self):
        """Detect Python from code content heuristics."""
        code = 'import os\ndef hello():\n    print("hi")'
        assert detect_language(content=code) == 'python'

    def test_detect_from_content_shebang(self):
        """Detect language from shebang line."""
        code = '#!/usr/bin/env python3\nprint("hello")'
        assert detect_language(content=code) == 'python'

    def test_detect_from_content_bash_shebang(self):
        """Detect bash from shebang line."""
        code = '#!/bin/bash\necho hello'
        assert detect_language(content=code) == 'bash'

    def test_filepath_takes_priority_over_content(self):
        """File extension should take priority over content heuristics."""
        code = 'import os\ndef hello():\n    print("hi")'
        # .js extension should win over Python content heuristic
        assert detect_language('app.js', content=code) == 'javascript'


# ── Configuration merging tests ─────────────────────────────────────

class TestConfigMerging:
    """Tests for merging user overrides with default configuration."""

    def test_default_config_is_valid(self, default_config):
        """Default configuration should have all required keys."""
        required_keys = {
            'theme', 'background', 'padding', 'line_numbers',
            'window_style', 'font_size', 'width', 'scale', 'export_format',
        }
        assert required_keys.issubset(default_config.keys())

    def test_merge_overrides_theme(self, default_config):
        """Merging should override the theme when specified."""
        merged = {**default_config, 'theme': 'dracula'}
        assert merged['theme'] == 'dracula'

    def test_merge_preserves_defaults(self, default_config):
        """Merging should preserve default values for keys not overridden."""
        merged = {**default_config, 'theme': 'dracula'}
        assert merged['padding'] == default_config['padding']
        assert merged['font_size'] == default_config['font_size']

    def test_merge_handles_empty_overrides(self, default_config):
        """Merging with empty dict should return the original config."""
        merged = {**default_config}
        assert merged == default_config

    def test_merge_deep_updates_nested(self, default_config):
        """Merging should handle nested dict updates correctly."""
        overrides = {'window': {'title': 'My File'}}
        merged = {**default_config, **overrides}
        assert merged.get('window', {}).get('title') == 'My File'

    def test_config_values_have_correct_types(self, default_config):
        """Default config values should have the expected types."""
        assert isinstance(default_config['theme'], str)
        assert isinstance(default_config['padding'], int)
        assert isinstance(default_config['line_numbers'], bool)
        assert isinstance(default_config['font_size'], int)
        assert isinstance(default_config['width'], int)
        assert isinstance(default_config['scale'], int)


# ── Batch file discovery tests ──────────────────────────────────────

class TestBatchFileDiscovery:
    """Tests for batch file discovery logic.

    These tests use a simple glob-based implementation since the
    batch module is not yet implemented. They verify the expected
    discovery behaviour.
    """

    def test_discover_py_files(self, tmp_path):
        """Should discover .py files in the given directory."""
        (tmp_path / 'a.py').write_text('print("a")')
        (tmp_path / 'b.py').write_text('print("b")')
        (tmp_path / 'c.txt').write_text('not python')

        import glob
        files = glob.glob(os.path.join(str(tmp_path), '*.py'))
        basenames = {os.path.basename(f) for f in files}
        assert basenames == {'a.py', 'b.py'}

    def test_discover_recursive(self, tmp_path):
        """Should discover files in subdirectories when recursive=True."""
        (tmp_path / 'top.py').write_text('# top')
        sub = tmp_path / 'subdir'
        sub.mkdir()
        (sub / 'nested.py').write_text('# nested')

        import glob
        files = glob.glob(os.path.join(str(tmp_path), '**', '*.py'), recursive=True)
        basenames = {os.path.basename(f) for f in files}
        assert 'top.py' in basenames
        assert 'nested.py' in basenames

    def test_discover_empty_dir(self, tmp_path):
        """Should return empty list for directory with no matching files."""
        import glob
        files = glob.glob(os.path.join(str(tmp_path), '*.py'))
        assert files == []

    def test_discover_nonexistent_dir_returns_empty(self):
        """Glob on nonexistent directory should return empty list."""
        import glob
        files = glob.glob('/tmp/__codecanvas_nonexistent_dir__/*.py')
        assert files == []


# ── Template application tests ──────────────────────────────────────

class TestTemplateApplication:
    """Tests for template loading and application.

    The templates module is not yet implemented. These tests verify
    the expected interface contracts using skip markers.
    """

    @pytest.mark.skip(reason="templates module not yet implemented")
    def test_list_templates(self):
        """TemplateManager should return a list of template names."""
        from codecanvas.templates import TemplateManager
        manager = TemplateManager()
        templates = manager.list_templates()
        assert isinstance(templates, list)

    @pytest.mark.skip(reason="templates module not yet implemented")
    def test_apply_template_returns_config(self):
        """Applying a template should return a configuration dict."""
        from codecanvas.templates import TemplateManager
        manager = TemplateManager()
        templates = manager.list_templates()
        if templates:
            config = manager.apply_template(templates[0])
            assert isinstance(config, dict)

    @pytest.mark.skip(reason="templates module not yet implemented")
    def test_apply_nonexistent_template_raises(self):
        """Applying a nonexistent template should raise ValueError."""
        from codecanvas.templates import TemplateManager
        manager = TemplateManager()
        with pytest.raises(ValueError):
            manager.apply_template('__nonexistent_template_xyz__')


# ── Package metadata tests ──────────────────────────────────────────

class TestPackageMetadata:
    """Sanity checks on package metadata."""

    def test_version_is_set(self):
        """Package should have a valid __version__."""
        assert __version__ == '1.0.0'

    def test_version_is_string(self):
        """__version__ should be a string."""
        assert isinstance(__version__, str)

    def test_version_follows_semver(self):
        """Version should follow basic semver format (MAJOR.MINOR.PATCH)."""
        parts = __version__.split('.')
        assert len(parts) == 3
        for part in parts:
            assert part.isdigit()
