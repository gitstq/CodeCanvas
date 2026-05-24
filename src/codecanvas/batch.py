"""
Batch processing for CodeCanvas.

Provides the :class:`BatchRenderer` which can render multiple source files
in a single invocation -- by directory, file list, or glob pattern.
"""

from __future__ import annotations

import fnmatch
import os
from pathlib import Path
from typing import Dict, List, Optional

from .renderer import CodeCanvas
from .utils import detect_language


class BatchResult:
    """Result of a single file render in a batch operation.

    Attributes
    ----------
    source : str
        Absolute path to the source file.
    output : str
        Absolute path to the rendered image (empty on failure).
    success : bool
        Whether the render succeeded.
    error : str
        Error message when *success* is ``False``.
    """

    __slots__ = ("source", "output", "success", "error")

    def __init__(
        self,
        source: str,
        output: str = "",
        success: bool = True,
        error: str = "",
    ) -> None:
        self.source: str = source
        self.output: str = output
        self.success: bool = success
        self.error: str = error

    def __repr__(self) -> str:
        status = "OK" if self.success else f"FAIL: {self.error}"
        return f"BatchResult({self.source!r} -> {status})"


class BatchRenderer:
    """Render multiple source files to images in one batch.

    Parameters
    ----------
    config:
        Base configuration passed to every :class:`CodeCanvas` instance.
        Individual files may override settings such as ``language`` via
        auto-detection.
    """

    def __init__(self, config: Optional[Dict] = None) -> None:
        self.config: Dict = dict(config) if config else {}
        self.results: List[BatchResult] = []

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def render_directory(
        self,
        dir_path: str,
        output_dir: str,
        pattern: str = "*.py",
        recursive: bool = False,
    ) -> List[BatchResult]:
        """Render all files matching *pattern* inside *dir_path*.

        Parameters
        ----------
        dir_path:
            Root directory to scan for source files.
        output_dir:
            Directory where rendered images are saved.  Created
            automatically if it does not exist.
        pattern:
            Glob pattern to filter files (e.g. ``"*.py"``,
            ``"*.js"``, ``"*"``).
        recursive:
            When ``True``, scan sub-directories recursively.

        Returns
        -------
        list[BatchResult]
            One result per file processed.
        """
        dir_path = os.path.abspath(dir_path)
        if not os.path.isdir(dir_path):
            raise FileNotFoundError(f"Directory not found: {dir_path}")

        os.makedirs(output_dir, exist_ok=True)

        file_paths: List[str] = []
        if recursive:
            for root, _dirs, files in os.walk(dir_path):
                for fname in files:
                    if fnmatch.fnmatch(fname, pattern):
                        file_paths.append(os.path.join(root, fname))
        else:
            for entry in os.listdir(dir_path):
                full = os.path.join(dir_path, entry)
                if os.path.isfile(full) and fnmatch.fnmatch(entry, pattern):
                    file_paths.append(full)

        return self.render_file_list(file_paths, output_dir)

    def render_file_list(
        self,
        file_paths: List[str],
        output_dir: str,
    ) -> List[BatchResult]:
        """Render an explicit list of files.

        Parameters
        ----------
        file_paths:
            List of source file paths.
        output_dir:
            Directory where rendered images are saved.

        Returns
        -------
        list[BatchResult]
            One result per file processed.
        """
        os.makedirs(output_dir, exist_ok=True)
        self.results = []

        for fp in file_paths:
            fp = os.path.abspath(fp)
            if not os.path.isfile(fp):
                self.results.append(
                    BatchResult(source=fp, success=False, error="File not found")
                )
                continue

            try:
                # Determine output filename: source_stem.png
                stem = Path(fp).stem
                export_format = self.config.get("export_format", "png")
                ext = f".{export_format}" if export_format != "jpeg" else ".jpg"
                out = os.path.join(output_dir, f"{stem}{ext}")

                renderer = CodeCanvas(config=dict(self.config))
                renderer.config["window_title"] = os.path.basename(fp)
                output = renderer.render_from_file(fp, output_path=out)
                self.results.append(
                    BatchResult(source=fp, output=output, success=True)
                )
            except Exception as exc:
                self.results.append(
                    BatchResult(source=fp, success=False, error=str(exc))
                )

        return self.results

    def render_glob(
        self,
        glob_pattern: str,
        output_dir: str,
    ) -> List[BatchResult]:
        """Render files matching a shell glob pattern.

        Parameters
        ----------
        glob_pattern:
            A glob pattern such as ``"src/**/*.py"``.
        output_dir:
            Directory where rendered images are saved.

        Returns
        -------
        list[BatchResult]
            One result per file processed.
        """
        matched = [p for p in Path().glob(glob_pattern) if p.is_file()]
        file_paths = [str(p.absolute()) for p in matched]
        return self.render_file_list(file_paths, output_dir)

    # ------------------------------------------------------------------
    # Convenience
    # ------------------------------------------------------------------

    @property
    def success_count(self) -> int:
        """Number of successfully rendered files."""
        return sum(1 for r in self.results if r.success)

    @property
    def failure_count(self) -> int:
        """Number of files that failed to render."""
        return sum(1 for r in self.results if not r.success)

    def summary(self) -> str:
        """Return a human-readable summary of the last batch run."""
        total = len(self.results)
        ok = self.success_count
        fail = self.failure_count
        lines = [
            f"Batch render complete: {ok}/{total} succeeded, {fail} failed.",
        ]
        for r in self.results:
            status = "OK" if r.success else f"FAIL ({r.error})"
            lines.append(f"  {r.source} -> {status}")
        return "\n".join(lines)
