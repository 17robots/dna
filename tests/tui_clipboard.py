#!/usr/bin/env python3
"""TUI OS clipboard read/write via Wayland, X11, macOS helpers and in-memory fallback."""
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
from source_patch import patched
import private_display  # hides the desktop display; see tests/private_display.py

ROOT = Path(__file__).resolve().parents[1]
CHECK = '''use "core/slice"
fn check(ok: bool, message: str) {
  if !ok { #panic(message) }
}
fn main() {
  mode_buf: [64]u8
  mode := host.environment("TUI_CLIP_MODE", mode_buf[..]) catch mode_buf[..0]
  if slice.equal(mode, "read") {
    expected_buf: [256]u8
    expected := host.environment("TUI_CLIP_EXPECT", expected_buf[..]) catch expected_buf[..0]
    got := tui_clipboard_get()
    check(got != nil, "clipboard get returned nil")
    len := string_length(got)
    check(slice.equal(text_bytes_slice(got, len), expected), "clipboard get mismatch")
    tui_free(raw_from_const(got))
    return
  }
  if slice.equal(mode, "roundtrip") {
    payload: []const u8 = "copied from dna tui"
    tui_clipboard_set(&payload[0], payload.len)
    got := tui_clipboard_get()
    check(got != nil, "clipboard get after set returned nil")
    len := string_length(got)
    check(slice.equal(text_bytes_slice(got, len), payload), "clipboard roundtrip mismatch")
    tui_free(raw_from_const(got))
    return
  }
  #panic("unknown TUI_CLIP_MODE")
}
'''


def write_script(path: Path, body: str) -> None:
    path.write_text('#!/bin/sh\n' + body)
    path.chmod(path.stat().st_mode | stat.S_IXUSR)


with tempfile.TemporaryDirectory(prefix='dna-tui-clipboard-') as directory:
    work = Path(directory)
    stage = work / 'probe'
    shutil.copytree(ROOT / 'src/platform', stage)
    for module in ('host', 'cstring'):
        shutil.copytree(ROOT / 'src' / module, stage / module)
    tui = stage / 'tui.dyn'
    tui.write_text(patched(tui.read_text(), 'use "../host"', 'use "./host"'))
    (stage / 'main.dyn').write_text(CHECK)
    binary = work / 'check'
    build_env = dict(
        os.environ,
        DYN_LIBRARY_PATH=str(ROOT / 'build/deps/install/lib'),
        LD_LIBRARY_PATH=str(ROOT / 'build/deps/install/lib'),
    )
    subprocess.run(
        ['python3', str(ROOT / 'scripts/compile.py'), os.environ.get('DYN', 'dyn'),
         'build', str(stage), '--release', '--output', str(binary)],
        env=build_env,
        check=True,
        timeout=120,
    )

    def run_case(bin_dir: Path, extra_env: dict[str, str], mode: str, expect: str = '') -> None:
        env = dict(
            LD_LIBRARY_PATH=str(ROOT / 'build/deps/install/lib'),
            PATH=str(bin_dir),
            HOME=str(work),
            TUI_CLIP_MODE=mode,
            TUI_CLIP_EXPECT=expect,
        )
        env.update(extra_env)
        subprocess.run([str(binary)], env=env, stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True, timeout=10)

    # 1. Wayland: wl-paste -n and wl-copy.
    wl_dir = work / 'bin-wl'
    wl_dir.mkdir()
    wl_store = work / 'wl.txt'
    wl_store.write_text('external wayland text')
    write_script(wl_dir / 'wl-paste', f'if [ "$1" != "-n" ]; then exit 2; fi\nexec /bin/cat "{wl_store}"\n')
    write_script(wl_dir / 'wl-copy', f'exec /bin/sh -c \'/bin/cat > "{wl_store}"\'\n')
    run_case(wl_dir, {'WAYLAND_DISPLAY': 'wayland-test'}, 'read', 'external wayland text')
    run_case(wl_dir, {'WAYLAND_DISPLAY': 'wayland-test'}, 'roundtrip')
    assert wl_store.read_text() == 'copied from dna tui', wl_store.read_text()

    # 2. X11: xclip -o/-i -selection clipboard.
    xclip_dir = work / 'bin-xclip'
    xclip_dir.mkdir()
    xclip_store = work / 'xclip.txt'
    xclip_store.write_text('external xclip text')
    write_script(
        xclip_dir / 'xclip',
        f'if [ "$1" = "-o" ]; then exec /bin/cat "{xclip_store}"; else exec /bin/sh -c \'/bin/cat > "{xclip_store}"\'; fi\n',
    )
    run_case(xclip_dir, {'DISPLAY': ':99'}, 'read', 'external xclip text')
    run_case(xclip_dir, {'DISPLAY': ':99'}, 'roundtrip')
    assert xclip_store.read_text() == 'copied from dna tui', xclip_store.read_text()

    # 3. X11 fallback: xsel -ob / -ib when xclip is absent.
    xsel_dir = work / 'bin-xsel'
    xsel_dir.mkdir()
    xsel_store = work / 'xsel.txt'
    xsel_store.write_text('external xsel text')
    write_script(
        xsel_dir / 'xsel',
        f'if [ "$1" = "-ob" ]; then exec /bin/cat "{xsel_store}"; else exec /bin/sh -c \'/bin/cat > "{xsel_store}"\'; fi\n',
    )
    run_case(xsel_dir, {'DISPLAY': ':99'}, 'read', 'external xsel text')
    run_case(xsel_dir, {'DISPLAY': ':99'}, 'roundtrip')
    assert xsel_store.read_text() == 'copied from dna tui', xsel_store.read_text()

    # 4. macOS: pbpaste / pbcopy when display env vars are unset.
    pb_dir = work / 'bin-pb'
    pb_dir.mkdir()
    pb_store = work / 'pb.txt'
    pb_store.write_text('external macos text')
    write_script(pb_dir / 'pbpaste', f'exec /bin/cat "{pb_store}"\n')
    write_script(pb_dir / 'pbcopy', f'exec /bin/sh -c \'/bin/cat > "{pb_store}"\'\n')
    run_case(pb_dir, {}, 'read', 'external macos text')
    run_case(pb_dir, {}, 'roundtrip')
    assert pb_store.read_text() == 'copied from dna tui', pb_store.read_text()

    # 5. Fallback to in-memory cache when no clipboard tools exist or helper fails.
    empty_dir = work / 'bin-empty'
    empty_dir.mkdir()
    run_case(empty_dir, {}, 'roundtrip')
    fail_dir = work / 'bin-fail'
    fail_dir.mkdir()
    write_script(fail_dir / 'wl-paste', 'exit 1\n')
    write_script(fail_dir / 'wl-copy', 'exit 1\n')
    run_case(fail_dir, {'WAYLAND_DISPLAY': 'wayland-test'}, 'roundtrip')

print('PASS TUI OS clipboard: Wayland (wl-paste/wl-copy), X11 (xclip/xsel), macOS (pbpaste/pbcopy), and in-memory fallback')
