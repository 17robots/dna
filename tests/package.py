#!/usr/bin/env python3
"""Verify deterministic packaging, extracted dependencies and isolated startup."""
import hashlib
import json
import os
import re
import shlex
import shutil
import sys
from pathlib import Path
import subprocess
import tarfile
import tempfile
import private_display  # hides the desktop display; see tests/private_display.py

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from dyn_path import real_dyn
archive = ROOT / 'build/packages/dna-preview-linux-x86_64.tar.gz'
subprocess.run([sys.executable, str(ROOT/'tests/desktop_install.py')], check=True)
subprocess.run(['python3', str(ROOT / 'scripts/package.py')], check=True)
first = hashlib.sha256(archive.read_bytes()).hexdigest()
subprocess.run(['python3', str(ROOT / 'scripts/package.py')], check=True)
assert hashlib.sha256(archive.read_bytes()).hexdigest() == first, 'archive is not deterministic'
with tempfile.TemporaryDirectory(prefix='dna-clean-package-') as temporary:
    directory = Path(temporary)
    with tarfile.open(archive) as bundle:
        assert not any('.dyncache' in p.name or '__pycache__' in p.name for p in bundle.getmembers())
        bundle.extractall(directory, filter='data')
    package = directory / 'dna-preview-linux-x86_64'
    assert (package / 'LICENSE').read_bytes() == (ROOT / 'LICENSE').read_bytes()
    for entry in (package / 'SHA256SUMS').read_text().splitlines():
        digest, filename = entry.split('  ', 1)
        assert hashlib.sha256((package / filename).read_bytes()).hexdigest() == digest
    # Load the extracted Dyn/C adapter without repository library search paths.
    host_env = dict(os.environ, PATH=os.defpath, HOME=str(directory),
                    DYN_EDITOR_SMOKE='1', DNA_RECOVERY='0',
                    DNA_CONFIG=str(directory/'config.toml'),
                    DNA_LANGUAGE_DIR=str(directory/'languages'))
    for variable in ('LD_LIBRARY_PATH', 'DYN_LIBRARY_PATH', 'LD_PRELOAD', 'DNA_WORKFLOW_TEST', 'DYN_SDK'):
        host_env.pop(variable, None)
    desktop_data = directory/'desktop-data'
    subprocess.run([str(package/'dna-install-desktop')],
                   env=dict(host_env, XDG_DATA_HOME=str(desktop_data)), check=True)
    for name, mode, terminal in (('dna', '--gui', 'false'), ('dna-tui', '--tui', 'true')):
        entry = desktop_data/'applications'/(name+'.desktop')
        subprocess.run(['desktop-file-validate', str(entry)], check=True)
        content = entry.read_text()
        assert str(package/'dna') in content and str(ROOT) not in content, content
        assert mode+' %f' in content and 'Terminal='+terminal in content, content
    print('PASS packaged desktop registration: relocated GUI/TUI entries')
    # Resolve everything from the package alone, as on a host with no display
    # libraries: lib/ plus every lib/host/<soname> fallback.
    fallbacks = sorted((package/'lib/host').iterdir())
    assert any(p.name.startswith('libwayland-client.') for p in fallbacks), fallbacks
    assert not any(p.name.startswith(('libwayland-', 'libEGL.', 'libGL', 'libX11.', 'libxcb.'))
                   for p in (package/'lib').iterdir() if p.is_file()), 'display library outside lib/host'
    library_env = dict(host_env, LD_LIBRARY_PATH=os.pathsep.join(map(str, [package/'lib', *fallbacks])))
    for binary in [*(package / 'bin').iterdir(), *(p for p in (package / 'lib').rglob('*') if p.is_file())]:
        paths = subprocess.check_output(['ldd', str(binary)], env=library_env, text=True)
        assert 'not found' not in paths, paths
        assert str(ROOT) not in paths, paths
        dynamic = subprocess.check_output(['readelf', '-d', str(binary)], text=True)
        assert str(ROOT) not in dynamic, dynamic
    subprocess.run([str(package/'dna')], cwd=directory, env=host_env, check=True, timeout=30)
    for backend, display in (('wayland', 'WAYLAND_DISPLAY'), ('x11', 'DISPLAY')):
        if host_env.get(display):
            backend_env = dict(host_env)
            if backend == 'x11':
                backend_env.pop('WAYLAND_DISPLAY', None)
            subprocess.run([str(package / 'dna')], cwd=directory,
                           env=backend_env, check=True, timeout=30)
            print('PASS extracted ' + backend + ' startup/presentation/shutdown')
    # The launcher prefers the host's display libraries (a bundled
    # libwayland-client 1.22 broke NVIDIA's EGL on newer hosts) and falls back
    # to lib/host only for sonames the ldconfig cache does not list.
    def loaded_wayland_client(env):
        trace = subprocess.run([str(package/'dna'), '--version'], cwd=directory, capture_output=True, text=True,
                               env=dict(env, WAYLAND_DISPLAY='dna-package-probe', LD_DEBUG='libs'), timeout=30)
        assert trace.returncode == 0, trace.stderr[-2000:]
        paths = re.findall(r'calling init: (\S*/libwayland-client\.so\.0)', trace.stderr)
        assert len(paths) == 1, trace.stderr[-2000:]
        return paths[0]
    host_cache = subprocess.run(['ldconfig', '-p'], capture_output=True, text=True).stdout
    if '\tlibwayland-client.so.0 (libc6,x86-64' in host_cache:
        used = loaded_wayland_client(host_env)
        assert str(package) not in used, used
        print('PASS launcher uses the host libwayland-client:', used)
    used = loaded_wayland_client(dict(host_env, DNA_LD_SO_CACHE='/dev/null'))
    assert used.startswith(str(package/'lib/host')), used
    print('PASS launcher falls back to lib/host without host display libraries')
    # Verify launcher symlink resolution and desktop PATH enrichment (~/.local/bin, mise shims).
    symlink = directory/'dna-symlink'
    symlink.symlink_to(package/'dna')
    sym_out = subprocess.check_output([str(symlink), '--version'], cwd=directory, env=host_env, text=True, timeout=15)
    assert sym_out.startswith('dna '), sym_out
    probe_pkg = directory/'launcher-path-probe'
    (probe_pkg/'bin').mkdir(parents=True)
    (probe_pkg/'lib').mkdir()
    shutil.copy2(package/'dna', probe_pkg/'dna')
    (probe_pkg/'bin/dna-x11').write_text('#!/bin/sh\nprintf "%s\\n" "$PATH"\n')
    (probe_pkg/'bin/dna-x11').chmod(0o755)
    probe_home = directory/'probe-home'
    local_bin = probe_home/'.local/bin'
    mise_shims = probe_home/'.local/share/mise/shims'
    local_bin.mkdir(parents=True)
    mise_shims.mkdir(parents=True)
    probe_env = dict(host_env, HOME=str(probe_home), PATH='/usr/bin:/bin')
    probe_env.pop('WAYLAND_DISPLAY', None)
    probe_env.pop('MISE_DATA_DIR', None)
    probe_env.pop('XDG_DATA_HOME', None)
    seen = subprocess.check_output([str(probe_pkg/'dna')], cwd=directory, env=probe_env, text=True, timeout=15).strip().split(os.pathsep)
    assert seen[:2] == [str(mise_shims), str(local_bin)], seen
    installs = str(probe_home/'.local/share/mise/installs/dyn/1/bin')
    seen2 = subprocess.check_output([str(probe_pkg/'dna')], cwd=directory,
                                    env=dict(probe_env, PATH=f'{installs}:/usr/bin:/bin'), text=True, timeout=15).strip().split(os.pathsep)
    assert seen2[0] == installs and seen2[-2:] == [str(local_bin), str(mise_shims)], seen2
    print('PASS launcher resolves symlinks and updates PATH for ~/.local/bin and mise shims')
    subprocess.run(['python3', str(ROOT/'tests/version.py'), '--binary', str(package/'dna'),
                    '--binary', str(package/'bin/dna-wayland'), '--binary', str(package/'bin/dna-x11')],
                   env=host_env, check=True, timeout=30)
    print('PASS relocated launcher and dependencies without checkout library paths')
    isolation = shutil.which('bwrap')
    if isolation:
        probe = subprocess.run([isolation, '--ro-bind', '/', '/', '--', '/usr/bin/true'],
                               capture_output=True, text=True)
        if probe.returncode:
            print('UNAVAILABLE mount isolation: ' + probe.stderr.strip())
            isolation = None
    if isolation:
        sandbox = ['bwrap', '--ro-bind', '/', '/', '--bind', str(directory), str(directory),
                   '--tmpfs', str(ROOT), '--tmpfs', str(real_dyn().parent.parent), '--']
        subprocess.run([*sandbox, str(package / 'dna')], cwd=directory,
                       env=host_env, check=True, timeout=30)
        print('PASS extracted package with checkout and Dyn SDK hidden by mount namespace')
    else:
        print('UNAVAILABLE mount isolation; extracted startup and dependency checks still required')
    print('PASS package contains no SDL dependency')
    assert not any('SDL' in p.name for p in (package/'lib').rglob('*'))
    image = os.environ.get('DNA_PACKAGE_IMAGE')
    if image:
        # A clean image with only the extracted package and one font: no SDK,
        # checkout, network or writable root. No display, so the GUI cannot
        # start there; --version and a TUI smoke under a pseudo-terminal can.
        # DNA_PODMAN overrides the command, e.g. 'podman --storage-driver vfs'.
        podman = shlex.split(os.environ.get('DNA_PODMAN', 'podman'))
        identity = subprocess.check_output([*podman, 'image', 'inspect', '--format', '{{.Id}}', image], text=True).strip()
        font = subprocess.check_output(['fc-match', '-f', '%{file}', 'monospace'], text=True).strip()
        container = [*podman, 'run', '--rm', '--pull=never', '--network=none', '--read-only', '--tmpfs', '/tmp',
                     '-v', f'{package}:/preview:ro', '-v', f'{font}:/font.ttf:ro',
                     '-e', 'HOME=/tmp', '-e', 'DNA_FONT=/font.ttf', '-e', 'TERM=xterm-256color',
                     '-e', 'DYN_EDITOR_SMOKE=1', '-e', 'DNA_RECOVERY=0', '-e', 'DNA_CONFIG=/tmp/config.toml',
                     '-e', 'DNA_LANGUAGE_DIR=/tmp/languages']
        version = subprocess.run([*container, identity, '/preview/dna', '--version'],
                                 capture_output=True, text=True, timeout=60)
        assert version.returncode == 0 and version.stdout.startswith('dna '), (version.stdout, version.stderr)
        tui = subprocess.run(['script', '-qec', shlex.join([*container, '-t', identity, 'timeout', '30',
                                                            '/preview/dna', '--tui']) + '; echo "exit=$?"',
                              '/dev/null'], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
        assert tui.stdout.rstrip().endswith('exit=0'), (tui.stdout[-400:], tui.stderr)
        report = {'image': identity, 'archive_sha256': first,
                  'mode': 'clean image: --version and a TUI smoke under a pseudo-terminal; no SDK, repository, network or display'}
        (ROOT / 'build/packages/container-check.json').write_text(json.dumps(report, indent=2) + '\n')
        print('PASS clean-image version and TUI startup:', identity)
    else:
        print('Container check not requested; set DNA_PACKAGE_IMAGE to a local image')
