#!/usr/bin/env python3
"""Run Day-1 UX, keyboard, mouse, settings, and onboarding smoke tests in headless TUI mode."""
import fcntl
import os
from pathlib import Path
import pty
import select
import shutil
import struct
import subprocess
import sys
import tempfile
import termios
import time
import private_display  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]

PROBE = '''fn startup_probe(app: *App, typography: *Typography, renderer: rawptr, window: rawptr, input_storage: []u8) {
  _ = input_storage
  app.view.reduced_motion = true
  day1_ux_smoke(app, typography, renderer, window)
  app.running = false
}
fn finish_probe(app: *App) {
  _ = app
}
'''


def main():
    with tempfile.TemporaryDirectory(prefix='dna-day1-ux-', dir=ROOT / 'build') as temporary:
        work = Path(temporary)
        stage = work / 'src'
        shutil.copytree(ROOT / 'src', stage)
        shutil.copyfile(ROOT / 'tests/editor/smoke_raw.dyn', stage / 'smoke_raw.dyn')
        shutil.copyfile(ROOT / 'tests/editor/day1_ux_smoke.dyn', stage / 'day1_ux_smoke.dyn')
        (stage / 'startup_probe.dyn').write_text(PROBE, encoding='utf-8')
        env = dict(
            os.environ,
            DYN_EDITOR_SMOKE='1',
            DNA_DEFAULT_SERVERS='0',
            DNA_RECOVERY='0',
            DNA_CONFIG=str(work / 'missing.dcf'),
            DNA_LANGUAGE_DIR=str(work / 'languages'),
            XDG_CONFIG_HOME=str(work / 'config'),
            XDG_STATE_HOME=str(work / 'state'),
            TERM='xterm-256color',
            LD_LIBRARY_PATH=str(ROOT / 'build/deps/install/lib'),
        )
        for mode in os.environ.get('DNA_SMOKE_MODES', 'debug').split():
            binary = work / f'editor-{mode}'
            subprocess.run(
                [sys.executable, str(ROOT / 'scripts/build_native.py'),
                 '--source', str(stage), '--mode', mode, '--output', str(binary)],
                check=True,
                stdout=subprocess.DEVNULL,
            )
            master, slave = pty.openpty()
            fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack('HHHH', 40, 120, 0, 0))
            process = subprocess.Popen(
                [str(binary), '--tui'],
                stdin=slave,
                stdout=slave,
                stderr=slave,
                env=env,
                start_new_session=True,
            )
            os.close(slave)
            output = bytearray()
            deadline = time.monotonic() + 30
            try:
                while process.poll() is None:
                    assert time.monotonic() < deadline, 'day1_ux smoke timed out'
                    if select.select([master], [], [], 0.05)[0]:
                        try:
                            output.extend(os.read(master, 65536))
                        except OSError:
                            break
                rc = process.wait(timeout=5)
                if rc != 0:
                    raise SystemExit(f'FAIL day1_ux ({mode}): exit {rc}\n' + output.decode(errors='replace')[-4000:])
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()
                os.close(master)
            print(f'PASS day1_ux ({mode})', flush=True)


if __name__ == '__main__':
    main()
