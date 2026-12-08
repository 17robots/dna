#!/usr/bin/env python3
"""Version requests work without a display, terminal, or readable configuration."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import tempfile
import private_display  # hides the desktop display; see tests/private_display.py

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--binary', action='append', type=Path, required=True)
args = parser.parse_args()
version = re.search(r'const DnaVersion: (?:str|\[\]const u8) = "([^"]+)"', (ROOT/'src/version.dyn').read_text())[1]
with tempfile.TemporaryDirectory(prefix='dna-version-') as directory:
    work = Path(directory)
    config = work/'config.toml'
    config.write_text('this is deliberately invalid TOML = [')
    env = dict(os.environ, HOME=directory, DNA_CONFIG=str(config), DNA_FONT='/no/such/font',
               XDG_CONFIG_HOME=str(work/'config'), XDG_STATE_HOME=str(work/'state'))
    for variable in ('DISPLAY', 'WAYLAND_DISPLAY', 'DYN_EDITOR_SMOKE', 'DNA_WORKFLOW_TEST'):
        env.pop(variable, None)
    for binary in args.binary:
        for command in (['--version'], ['version'], ['--gui', '--version'], ['--tui', '--version']):
            result = subprocess.run([str(binary.resolve()), *command], cwd=work, env=env,
                                    stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=5)
            assert result.returncode == 0, result.stderr
            assert result.stdout == f'dna {version}\n', repr(result.stdout)
            assert result.stderr == '', result.stderr
        print('PASS headless version command: '+binary.name)
    assert not (work/'state').exists() and not (work/'config').exists(), 'version touched editor state'
    # --init-config creates config.dcf referencing config.schema.dcf and writes DNA's schemas beside it.
    init_env = dict(env, XDG_CONFIG_HOME=str(work/'init-config'))
    init_env.pop('DNA_CONFIG', None)
    init_bin = args.binary[0].resolve()
    init_res = subprocess.run([str(init_bin), '--init-config'], cwd=work, env=init_env,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=5)
    assert init_res.returncode == 0, init_res.stderr
    cfg_dir = work / 'init-config' / 'dna'
    cfg_file = cfg_dir / 'config.dcf'
    schema_file = cfg_dir / 'config.schema.dcf'
    theme_schema_file = cfg_dir / 'theme.schema.dcf'
    assert cfg_file.is_file(), 'init-config must create config.dcf'
    assert '//@schema config.schema.dcf' in cfg_file.read_text(), 'config.dcf must reference config.schema.dcf'
    assert schema_file.is_file() and schema_file.read_text() == (ROOT / 'config.schema.dcf').read_text(), 'config.schema.dcf mismatch'
    assert theme_schema_file.is_file() and theme_schema_file.read_text() == (ROOT / 'theme.schema.dcf').read_text(), 'theme.schema.dcf mismatch'
    print('PASS --init-config creates config.dcf with embedded schemas')
