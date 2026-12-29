#!/usr/bin/env python3
"""Optional bundling of pre-compiled Tree-sitter core grammars into packages.

Copies any pre-built core grammars found locally into `<pkg>/share/dna/languages`
so packaged builds provide zero-config syntax highlighting. Never fails when
offline or when pre-compiled grammars are not present unless required.
"""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys

CORE_GRAMMARS = (
    'dyn',
    'dcf',
    'markdown',
    'json',
    'toml',
    'yaml',
    'bash',
    'c',
    'rust',
    'go',
    'python',
    'javascript',
    'typescript',
    'tsx',
)

PARSER_NAMES = ('parser.so', 'parser.dylib', 'parser.dll')
WINDOWS_POINTER_MAGIC = b'DNA language version 1\n'


def _resolve_windows_pointer(candidate: Path) -> Path | None:
    if not candidate.is_file() or candidate.is_symlink():
        return None
    try:
        raw = candidate.read_bytes()
    except OSError:
        return None
    if not raw.startswith(WINDOWS_POINTER_MAGIC) or len(raw) > 8192:
        return None
    target_text = raw[len(WINDOWS_POINTER_MAGIC):].decode('utf-8', errors='strict').strip()
    if not target_text or '\n' in target_text or '\r' in target_text:
        return None
    parent_resolved = candidate.parent.resolve()
    target = Path(target_text)
    if not target.is_absolute():
        target = parent_resolved / target
    target_resolved = target.resolve()
    if target_resolved == parent_resolved or not target_resolved.is_relative_to(parent_resolved):
        return None
    return target_resolved if target_resolved.is_dir() else None


def _resolve_current_target(directory: Path, current: Path) -> Path | None:
    rel = current.read_text(encoding='utf-8').strip()
    if not rel:
        return None
    root_resolved = directory.resolve()
    target = (directory / rel).resolve()
    if target == root_resolved or not target.is_relative_to(root_resolved):
        return None
    return target if target.is_dir() else None


def _has_compiled_grammar(directory: Path) -> bool:
    if directory.is_file():
        pointed = _resolve_windows_pointer(directory)
        if pointed is None:
            return False
        directory = pointed
    if not directory.is_dir():
        return False
    if any((directory / name).is_file() for name in PARSER_NAMES) and (directory / 'highlights.scm').is_file():
        return True
    current = directory / 'current'
    if current.is_dir():
        return any((current / name).is_file() for name in PARSER_NAMES) and (current / 'highlights.scm').is_file()
    if current.is_file():
        target = _resolve_current_target(directory, current)
        if target is not None:
            return any((target / name).is_file() for name in PARSER_NAMES) and (target / 'highlights.scm').is_file()
    return False


def _find_grammar(lang: str, search_dirs: list[Path]) -> Path | None:
    for base in search_dirs:
        candidate = base / lang
        if _has_compiled_grammar(candidate):
            return candidate
    return None


def _copy_grammar(source: Path, dest: Path) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    # Materialize versioned/symlinked/Windows-pointer layouts into a clean flat
    # package dir so archives are portable across POSIX and Windows.
    payload = source
    if source.is_file():
        pointed = _resolve_windows_pointer(source)
        if pointed is not None:
            payload = pointed
    current = payload / 'current'
    if current.is_dir():
        payload = current.resolve()
    elif current.is_file():
        pointed = _resolve_current_target(payload, current)
        if pointed is not None:
            payload = pointed
    shutil.copytree(payload, dest, symlinks=False, ignore=shutil.ignore_patterns('*.dyncache*', '__pycache__'))


def bundle_core_grammars(
    root: Path,
    prefix: Path,
    dest_languages_dir: Path,
    *,
    grammars_dir: Path | None = None,
    grammars: tuple[str, ...] = CORE_GRAMMARS,
    install_missing: bool = False,
    helper: Path | None = None,
    allow_offline: bool = True,
) -> list[str]:
    """Copy pre-compiled core grammars into dest_languages_dir; return bundled names."""
    if os.environ.get('DNA_BUNDLE_GRAMMARS') == '0':
        return []

    search_dirs: list[Path] = []
    if grammars_dir is not None:
        search_dirs.append(Path(grammars_dir))
    env_dir = os.environ.get('DNA_BUNDLE_GRAMMARS_DIR', '').strip()
    if env_dir:
        search_dirs.append(Path(env_dir))
    cache_dir = root / 'build/bundled-languages'
    search_dirs.extend([cache_dir, prefix / 'share/dna/languages'])

    should_install = install_missing or os.environ.get('DNA_INSTALL_CORE_GRAMMARS') == '1'
    strict_require = (not allow_offline) or os.environ.get('DNA_REQUIRE_CORE_GRAMMARS') == '1'
    if should_install and helper is not None and Path(helper).is_file():
        cache_dir.mkdir(parents=True, exist_ok=True)
        env = dict(os.environ, DNA_LANGUAGE_DIR=str(cache_dir))
        lib_dir = str(prefix / 'lib')
        for var in ('LD_LIBRARY_PATH', 'DYLD_LIBRARY_PATH'):
            existing = env.get(var, '')
            env[var] = f'{lib_dir}{os.pathsep}{existing}' if existing else lib_dir
        if os.name == 'nt':
            bin_dir = str(prefix / 'bin')
            env['PATH'] = f'{bin_dir}{os.pathsep}{lib_dir}{os.pathsep}{env.get("PATH", "")}'
        for lang in grammars:
            if _find_grammar(lang, search_dirs) is not None:
                continue
            result = subprocess.run(
                [str(helper), 'install', lang],
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
            if result.returncode != 0:
                if strict_require:
                    raise SystemExit(f'Failed to build core grammar {lang}:\n{result.stdout}')
                print(f'warning: skipping core grammar {lang} (offline or build unavailable)', file=sys.stderr)

    bundled: list[str] = []
    for lang in grammars:
        source = _find_grammar(lang, search_dirs)
        if source is None:
            if strict_require:
                raise SystemExit(f'Missing required bundled core grammar: {lang}')
            continue
        dest_languages_dir.mkdir(parents=True, exist_ok=True)
        _copy_grammar(source, dest_languages_dir / lang)
        bundled.append(lang)
    return bundled
