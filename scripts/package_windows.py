#!/usr/bin/env python3
"""Assemble a relocatable Windows x86_64 preview zip archive.

No upload, installation, or system package mutation happens here.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from bundle_grammars import bundle_core_grammars
OUT = ROOT / 'build/packages'
DEPS = ROOT / 'build/deps'
NAME = 'dna-preview-windows-x86_64'
VERSION = re.search(r'const DnaVersion: (?:str|\[\]const u8) = "([^"]+)"', (ROOT / 'src/version.dyn').read_text())[1]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skip-build', action='store_true')
    parser.add_argument('--grammars-dir', type=Path, default=None)
    parser.add_argument('--install-core-grammars', action='store_true')
    parser.add_argument('--no-bundle-grammars', action='store_true')
    args = parser.parse_args()
    if os.name != 'nt':
        raise SystemExit('package_windows.py requires a Windows host')
    OUT.mkdir(parents=True, exist_ok=True)
    binary = ROOT / 'build/dna-native-release.exe'
    if not args.skip_build or not binary.is_file():
        subprocess.run([sys.executable, str(ROOT / 'scripts/build_native.py'),
                        '--mode', 'release', '--output', str(binary)], check=True)

    from native_windows import snapshot_runtime

    with tempfile.TemporaryDirectory(prefix='dna-win-pkg-') as temporary:
        tree = Path(temporary) / NAME
        tree.mkdir(parents=True)
        exe = tree / 'dna.exe'
        shutil.copy2(binary, exe)
        snapshot_runtime(
            (exe, DEPS / 'install/lib/dna_native.dll', DEPS / 'install/lib/dyn_window.dll'),
            tree,
            tools=True,
        )
        share = tree / 'share/dna'
        share.mkdir(parents=True, exist_ok=True)
        for directory in ('themes', 'layouts'):
            shutil.copytree(ROOT / directory, share / directory, dirs_exist_ok=True)
        for extra in (
            'config.example.dcf',
            'config.schema.dcf',
            'theme.schema.dcf',
            'languages.schema.dcf',
            'lsp.example.dcf',
            'plugin-catalog.example.dcf',
        ):
            shutil.copy2(ROOT / extra, share / extra)
        for doc in ('PLUGINS.md', 'PRERELEASE.md', 'LICENSE'):
            shutil.copy2(ROOT / doc, tree / doc)
        bundled_grammars = []
        if not args.no_bundle_grammars:
            bundled_grammars = bundle_core_grammars(
                ROOT,
                DEPS / 'install',
                share / 'languages',
                grammars_dir=args.grammars_dir,
                install_missing=args.install_core_grammars,
                helper=DEPS / 'install/bin/dna-language.exe',
                allow_offline=True,
            )
        (tree / 'README.md').write_text(
            '# DNA Windows preview\n\n'
            'Run `dna.exe [file-or-directory]` from this folder, or add this folder to PATH.\n'
            'Keep the adjacent DLLs and `share` directory beside `dna.exe`.\n'
            'Run `dna.exe --init-config` or `dna.exe schemas` to set up config and `$dna` schemas.\n',
            encoding='utf-8',
        )
        (tree / 'build-info.json').write_text(json.dumps({
            'version': VERSION,
            'platform': 'windows-x86_64',
            'bundled_grammars': bundled_grammars,
        }, indent=2) + '\n', encoding='utf-8')

        sums = []
        for path in sorted(tree.rglob('*')):
            if path.is_file():
                sums.append(f'{sha(path)}  {path.relative_to(tree).as_posix()}')
        (tree / 'SHA256SUMS').write_text('\n'.join(sums) + '\n', encoding='utf-8')

        archive = OUT / f'{NAME}.zip'
        with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for path in sorted(tree.rglob('*')):
                if path.is_file():
                    arcname = (Path(NAME) / path.relative_to(tree)).as_posix()
                    info = zipfile.ZipInfo(arcname, date_time=(1980, 1, 1, 0, 0, 0))
                    info.compress_type = zipfile.ZIP_DEFLATED
                    zf.writestr(info, path.read_bytes())

        digest = sha(archive)
        (OUT / f'{NAME}.zip.sha256').write_text(f'{digest}  {archive.name}\n', encoding='utf-8')
        print(f'Packaged {archive} ({digest})')


if __name__ == '__main__':
    main()
