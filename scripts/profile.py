#!/usr/bin/env python3
"""Build DNA with a chosen set of modules.

A profile names the modules for each slot (keymaps, frontends, explorers,
pickers). Dyn has no conditional compilation, so the build stages a copy of
src/ without the files of modules left out, puts small stubs in their place
(modules/stubs/), and writes build_profile.dyn listing what is included.

Usage: profile.py NAME [MODE]      (profiles/NAME.dcf or ~/.config/dna/profiles/NAME.dcf; .toml fallback)
       profile.py --keymaps helix,vim --frontends gui [--name custom] [MODE]
"""
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

# Every module, its source files under src/, and stubs for files that other
# code calls into. Modules without files are part of the shared core today.
SLOTS = {
    'keymaps': {'helix': [], 'vim': ['vim.dyn', 'vim_dispatch.dyn', 'vim_motions.dyn', 'vim_operators.dyn']},
    'frontends': {'gui': ['platform/gui.dyn', 'platform/gui_raw.dyn', 'text/native.dyn', 'text/native_raw.dyn'], 'tui': []},
    'explorers': {'buffer': [], 'tree': ['tree_explorer.dyn', 'tree_view.dyn']},
    'pickers': {'full': [], 'compact': ['picker_compact.dyn'], 'dropdown': ['picker_dropdown.dyn']},
}
REQUIRED = {'keymaps': 'helix', 'frontends': None, 'explorers': 'buffer', 'pickers': 'full'}
STUBS = {name: f'modules/stubs/{name}' for name in ('vim.dyn', 'tree_explorer.dyn', 'picker_compact.dyn', 'picker_dropdown.dyn')}


# Concrete terminal implementations keep the shared call surface without
# importing native windowing, shaping, or graphics libraries.
GUI_STUBS = {
    'platform/gui.dyn': 'modules/stubs/platform_gui.dyn',
    'text/native.dyn': 'modules/stubs/text_native.dyn',
}


def load(name):
    for directory in (ROOT / 'profiles', Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config')) / 'dna/profiles'):
        for suffix in ('.dcf', '.toml'):
            path = directory / f'{name}{suffix}'
            if path.is_file():
                chosen = {}
                for line in path.read_text().splitlines():
                    line = line.split('//', 1)[0].split('#', 1)[0].strip()
                    if not line:
                        continue
                    key, _, value = line.partition('=')
                    key, value = key.strip(), value.strip()
                    if key not in SLOTS or not (value.startswith('[') and value.endswith(']')):
                        raise SystemExit(f'{path}: expected slot = [module, ...] lines, got: {line}')
                    chosen[key] = [item.strip().strip('"') for item in value[1:-1].split(',') if item.strip()]
                return chosen
    raise SystemExit(f'No profile {name!r} in profiles/ or ~/.config/dna/profiles/.')


def main():
    arguments = sys.argv[1:]
    chosen, name, mode = {}, None, 'release'
    while arguments:
        item = arguments.pop(0)
        if item.startswith('--') and item[2:] in SLOTS:
            chosen[item[2:]] = [value for value in arguments.pop(0).split(',') if value]
        elif item == '--name':
            name = arguments.pop(0)
        elif item in ('debug', 'release'):
            mode = item
        elif name is None and not chosen:
            name = item
            chosen = load(item)
        else:
            raise SystemExit(__doc__)
    name = name or 'custom'
    for slot, modules in SLOTS.items():
        selected = chosen.get(slot, list(modules))
        for module in selected:
            if module not in modules:
                raise SystemExit(f'Unknown {slot[:-1]} module {module!r}; known: {", ".join(modules)}.')
        if REQUIRED[slot] is None and not selected:
            raise SystemExit(f'At least one of {", ".join(modules)} is required in {slot}.')
        if REQUIRED[slot] is not None and REQUIRED[slot] not in selected:
            raise SystemExit(f'{REQUIRED[slot]!r} is required in {slot} for now; it is the shared base.')
        chosen[slot] = selected
    stage = ROOT / 'build' / f'profile-{name}'
    if stage.exists():
        shutil.rmtree(stage)
    shutil.copytree(ROOT / 'src', stage)
    for slot, modules in SLOTS.items():
        for module, sources in modules.items():
            if module in chosen[slot]:
                continue
            for source in sources:
                if source in GUI_STUBS:
                    shutil.copyfile(ROOT / GUI_STUBS[source], stage / source)
                    continue
                (stage / source).unlink()
                if source in STUBS:
                    shutil.copyfile(ROOT / STUBS[source], stage / source)
    if 'gui' not in chosen['frontends']:
        # memory_*.dyn stays: the terminal frontend copies spans with it too.
        for source in (stage / 'platform').glob('window_*.dyn'):
            source.unlink()
        for folder in ('platform/native_present', 'platform/backend'):
            shutil.rmtree(stage / folder, ignore_errors=True)
    (stage / 'build_profile.dyn').write_text(
        '// Generated by scripts/profile.py; do not edit.\n'
        f'const ProfileName: []const u8 = "{name}"\n'
        f'const ProfileKeymaps: []const u8 = "{" ".join(chosen["keymaps"])}"\n'
        f'const ProfileFrontends: []const u8 = "{" ".join(chosen["frontends"])}"\n'
        f'const ProfileExplorers: []const u8 = "{" ".join(chosen["explorers"])}"\n'
        f'const ProfilePickers: []const u8 = "{" ".join(chosen["pickers"])}"\n')
    deps = ROOT / 'build/deps'
    output = ROOT / 'build' / (f'dna-{name}.exe' if sys.platform == 'win32' else f'dna-{name}')
    if 'gui' in chosen['frontends']:
        subprocess.run([sys.executable, str(ROOT / 'scripts/build_native.py'),
                        '--source', str(stage), '--mode', mode,
                        '--output', str(output)], check=True)
    else:
        kit_link = deps / 'kit'
        if not kit_link.exists():
            deps.mkdir(parents=True, exist_ok=True)
            if sys.platform == 'win32':
                shutil.copytree(ROOT / 'deps/kit', kit_link)
            else:
                kit_link.symlink_to(ROOT / 'deps/kit', target_is_directory=True)
        if sys.platform == 'win32':
            from dyn_path import real_dyn
            from native_windows import dependencies, environment as windows_environment, snapshot_runtime
            dependencies()
            subprocess.run([sys.executable, ROOT/'scripts/compile.py', real_dyn(), 'build', stage,
                            '--'+mode, '--output', output], env=windows_environment(real_dyn()), check=True)
            snapshot_runtime((deps/'install/lib/dna_native.dll',), output.parent, tools=True)
        elif sys.platform == 'darwin':
            from dyn_path import real_dyn
            from native_macos import linker_environment
            environment, links = linker_environment(real_dyn())
            subprocess.run([sys.executable, ROOT/'scripts/compile.py', real_dyn(), 'build', stage,
                            '--'+mode, '--output', output, *links], env=environment, check=True)
        else:
            environment = dict(os.environ, DYN_LIBRARY_PATH=str(deps / 'tui-static'))
            subprocess.run([sys.executable, str(ROOT / 'scripts/compile.py'), os.environ.get('DYN', 'dyn'),
                            'build', str(stage), f'--{mode}', '--output', str(output),
                            '--link', f'--version-script={deps / "hide-runtime.map"}'],
                           check=True, env=environment)
    print(f'built {output} (profile {name}: ' + '; '.join(f'{slot} {", ".join(chosen[slot])}' for slot in SLOTS) + ')')


if __name__ == '__main__':
    main()
