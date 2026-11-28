#!/usr/bin/env python3
"""Type-check the editor and native support for every desktop target.

A module's platform files each implement the private primitives its shared
interface file calls. Nothing else checks that every platform still provides
them, so this runs `dyn check --target` for each target on the editor and on
the native library staged the way the build stages it.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from dyn_path import real_dyn

ROOT = Path(__file__).resolve().parents[1]
# aarch64-linux is not a DNA target yet: the compiler has no aarch64 mapping
# for renameat2, copy_file_range, fchmod or pidfd_open.
TARGETS = ('x86_64-linux', 'x86_64-macos', 'aarch64-macos', 'x86_64-windows', 'aarch64-windows')
# Native support imports these editor modules by relative path.
NATIVE_MODULES = ('filesystem', 'host', 'cstring', 'owned_arena')


def check(compiler, target, directory):
    result = subprocess.run([str(compiler), 'check', '--target', target, str(directory)],
                            capture_output=True, text=True)
    output = (result.stdout + result.stderr).strip()
    return result.returncode == 0 and output.endswith('ok'), output


def main():
    compiler = real_dyn()
    if compiler is None:
        raise SystemExit('dyn not found')
    failed = False
    with tempfile.TemporaryDirectory(prefix='dna-check-targets-') as directory:
        native = Path(directory) / 'native'
        shutil.copytree(ROOT / 'src/native/dyn', native)
        for module in NATIVE_MODULES:
            shutil.copytree(ROOT / 'src' / module, native / module)
        for target in TARGETS:
            for name, path in (('editor', ROOT / 'src'), ('native', native)):
                ok, output = check(compiler, target, path)
                if ok:
                    print(f'PASS {name} {target}')
                else:
                    failed = True
                    print(f'FAIL {name} {target}\n{output}')
    if failed:
        sys.exit(1)


if __name__ == '__main__':
    main()
