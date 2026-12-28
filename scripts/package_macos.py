#!/usr/bin/env python3
"""Assemble a relocatable macOS preview archive with bundled Homebrew dylibs.

No upload, installation, or system package mutation happens here.
"""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from bundle_grammars import bundle_core_grammars
OUT = ROOT / 'build/packages'
DEPS = ROOT / 'build/deps'
PREFIX = DEPS / 'install'

ARCH = 'aarch64' if platform.machine() in ('arm64', 'aarch64') else platform.machine()
NAME = f'dna-preview-macos-{ARCH}'
VERSION = re.search(r'const DnaVersion: (?:str|\[\]const u8) = "([^"]+)"', (ROOT / 'src/version.dyn').read_text())[1]


def run(command, **kwargs):
    subprocess.run([str(part) for part in command], check=True, **kwargs)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def otool_deps(path: Path) -> list[str]:
    out = subprocess.check_output(['otool', '-L', str(path)], text=True)
    deps = []
    for line in out.splitlines()[1:]:
        dep = line.strip().split(' (', 1)[0].strip()
        if dep:
            deps.append(dep)
    return deps


def is_system_dylib(dep: str) -> bool:
    return dep.startswith(('/System/', '/usr/lib/'))


def resolve_dylib(dep: str, search_dirs: list[Path]) -> Path | None:
    if dep.startswith(('@rpath/', '@loader_path/', '@executable_path/')):
        leaf = Path(dep).name
        for directory in search_dirs:
            candidate = directory / leaf
            if candidate.is_file():
                return candidate.resolve()
        return None
    p = Path(dep)
    if p.is_file():
        return p.resolve()
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skip-build', action='store_true')
    parser.add_argument('--grammars-dir', type=Path, default=None)
    parser.add_argument('--install-core-grammars', action='store_true')
    parser.add_argument('--no-bundle-grammars', action='store_true')
    args = parser.parse_args()
    if sys.platform != 'darwin':
        raise SystemExit('package_macos.py requires a macOS host')
    OUT.mkdir(parents=True, exist_ok=True)
    binary = ROOT / 'build/dna-native-release'
    if not args.skip_build or not binary.is_file():
        run([sys.executable, ROOT / 'scripts/build_native.py', '--mode', 'release', '--output', binary])

    pkg_dirs = []
    for pkg in ('harfbuzz', 'fribidi', 'freetype2', 'libutf8proc', 'vterm', 'tree-sitter', 'libpcre2-8'):
        res = subprocess.run(['pkg-config', '--variable=libdir', pkg], capture_output=True, text=True)
        if res.returncode == 0 and res.stdout.strip():
            pkg_dirs.append(Path(res.stdout.strip()))
    search_dirs = list(dict.fromkeys([PREFIX / 'lib', *pkg_dirs, Path('/opt/homebrew/lib'), Path('/usr/local/lib')]))

    with tempfile.TemporaryDirectory(prefix='dna-macos-pkg-') as temporary:
        tree = Path(temporary) / NAME
        (tree / 'bin').mkdir(parents=True)
        (tree / 'lib').mkdir()
        (tree / 'share/dna').mkdir(parents=True)

        cocoa = tree / 'bin/dna-cocoa'
        lang_helper = tree / 'bin/dna-language'
        shutil.copy2(binary, cocoa)
        shutil.copy2(PREFIX / 'bin/dna-language', lang_helper)
        shutil.copytree(PREFIX / 'share/dna', tree / 'share/dna', dirs_exist_ok=True)
        for directory in ('themes', 'layouts'):
            shutil.copytree(ROOT / directory, tree / 'share/dna' / directory)
        for extra in (
            'config.example.dcf',
            'config.schema.dcf',
            'theme.schema.dcf',
            'languages.schema.dcf',
            'lsp.example.dcf',
            'plugin-catalog.example.dcf',
        ):
            shutil.copy2(ROOT / extra, tree / 'share/dna' / extra)
        for doc in ('PLUGINS.md', 'PRERELEASE.md', 'LICENSE'):
            shutil.copy2(ROOT / doc, tree / doc)
        bundled_grammars = []
        if not args.no_bundle_grammars:
            bundled_grammars = bundle_core_grammars(
                ROOT,
                PREFIX,
                tree / 'share/dna/languages',
                grammars_dir=args.grammars_dir,
                install_missing=args.install_core_grammars,
                helper=PREFIX / 'bin/dna-language',
                allow_offline=True,
            )

        # Collect transitive non-system dylibs plus dynamically loaded text providers.
        providers = []
        for lib_name in ('libharfbuzz.0.dylib', 'libfribidi.0.dylib', 'libfreetype.6.dylib'):
            found = resolve_dylib(f'@rpath/{lib_name}', search_dirs)
            if found is None:
                raise SystemExit(f'Missing macOS text provider: {lib_name}')
            providers.append(found)

        libraries: dict[str, Path] = {
            'libdna_native.dylib': (PREFIX / 'lib/libdna_native.dylib').resolve(),
            'libdyn_window.dylib': (PREFIX / 'lib/libdyn_window.dylib').resolve(),
        }
        pending: list[Path] = [cocoa, lang_helper, *libraries.values(), *providers]
        visited: set[Path] = set()
        while pending:
            item = pending.pop()
            if item in visited:
                continue
            visited.add(item)
            if item.suffix == '.dylib':
                libraries.setdefault(item.name, item)
            for dep in otool_deps(item):
                if is_system_dylib(dep):
                    continue
                resolved = resolve_dylib(dep, search_dirs)
                if resolved is None:
                    raise SystemExit(f'Unresolved macOS dylib {dep} needed by {item.name}')
                if resolved.name not in libraries:
                    libraries[resolved.name] = resolved
                pending.append(resolved)

        inventory = []
        for name, source in sorted(libraries.items()):
            dest = tree / 'lib' / name
            shutil.copyfile(source, dest)
            os.chmod(dest, 0o755)
            inventory.append({'name': name, 'sha256': sha(dest)})

        def otool_rpaths(image_path: Path) -> list[str]:
            out = subprocess.run(['otool', '-l', str(image_path)], check=True, text=True, capture_output=True).stdout
            found = []
            lines = out.splitlines()
            for idx, line in enumerate(lines):
                if line.strip() == 'cmd LC_RPATH':
                    for follow in lines[idx + 1:idx + 5]:
                        stripped = follow.strip()
                        if stripped.startswith('path '):
                            found.append(stripped[5:].split(' (offset', 1)[0])
                            break
            return found

        # Rewrite install names, strip absolute build/Homebrew LC_RPATHs, and ad-hoc sign.
        machos = [cocoa, lang_helper, *(tree / 'lib' / name for name in sorted(libraries))]
        for image in machos:
            if image.suffix == '.dylib':
                run(['install_name_tool', '-id', f'@rpath/{image.name}', image])
            for dep in otool_deps(image):
                if is_system_dylib(dep):
                    continue
                leaf = Path(dep).name
                if leaf in libraries and dep != f'@rpath/{leaf}':
                    run(['install_name_tool', '-change', dep, f'@rpath/{leaf}', image])
            desired_rpath = '@executable_path/../lib' if image.parent == tree / 'bin' else '@loader_path'
            existing_rpaths = otool_rpaths(image)
            for rpath in existing_rpaths:
                if rpath != desired_rpath:
                    run(['install_name_tool', '-delete_rpath', rpath, image])
            if desired_rpath not in existing_rpaths:
                run(['install_name_tool', '-add_rpath', desired_rpath, image])
            run(['codesign', '--force', '--sign', '-', image])

        # Ad-hoc sign any bundled pre-compiled Tree-sitter parsers.
        for parser_lib in sorted((tree / 'share/dna/languages').rglob('parser.*')) if (tree / 'share/dna/languages').is_dir() else []:
            if parser_lib.suffix in ('.so', '.dylib'):
                run(['codesign', '--force', '--sign', '-', parser_lib])

        launcher = tree / 'dna'
        launcher.write_text(
            '#!/bin/sh\n'
            'set -eu\n'
            'self="$0"\n'
            'while [ -L "$self" ]; do\n'
            '  link=$(readlink "$self")\n'
            '  case "$link" in\n'
            '    /*) self="$link" ;;\n'
            '    *) self="$(dirname "$self")/$link" ;;\n'
            '  esac\n'
            'done\n'
            'root=$(CDPATH= cd -- "$(dirname -- "$self")" && pwd)\n'
            'export DYLD_FALLBACK_LIBRARY_PATH="$root/lib${DYLD_FALLBACK_LIBRARY_PATH:+:$DYLD_FALLBACK_LIBRARY_PATH}"\n'
            'exec "$root/bin/dna-cocoa" "$@"\n'
        )
        os.chmod(launcher, 0o755)

        (tree / 'README.md').write_text(
            '# DNA macOS preview\n\n'
            'Run `./dna [file-or-directory]` from this directory, or add this directory to PATH.\n'
            'Keep `bin`, `lib`, and `share` beside the `dna` launcher.\n'
            'Run `./dna --init-config` or `./dna schemas` to set up `~/.config/dna/config.dcf` and `$dna` schemas.\n'
        )
        (tree / 'build-info.json').write_text(json.dumps({
            'version': VERSION,
            'platform': f'macos-{ARCH}',
            'bundled_grammars': bundled_grammars,
            'libraries': inventory,
        }, indent=2) + '\n')

        sums = []
        for path in sorted(tree.rglob('*')):
            if path.is_file():
                sums.append(f'{sha(path)}  {path.relative_to(tree).as_posix()}')
        (tree / 'SHA256SUMS').write_text('\n'.join(sums) + '\n')

        archive = OUT / f'{NAME}.tar.gz'
        with archive.open('wb') as raw:
            with gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as gz:
                with tarfile.open(fileobj=gz, mode='w', format=tarfile.PAX_FORMAT) as tar:
                    for path in sorted(tree.rglob('*')):
                        info = tar.gettarinfo(str(path), arcname=str(Path(NAME) / path.relative_to(tree)))
                        info.uid = info.gid = 0
                        info.uname = info.gname = ''
                        info.mtime = 0
                        info.mode = 0o755 if path.is_dir() or os.access(path, os.X_OK) else 0o644
                        if path.is_file():
                            with path.open('rb') as data:
                                tar.addfile(info, data)
                        else:
                            tar.addfile(info)

        digest = sha(archive)
        (OUT / f'{NAME}.tar.gz.sha256').write_text(f'{digest}  {archive.name}\n')
        print(f'Packaged {archive} ({digest})')


if __name__ == '__main__':
    main()
