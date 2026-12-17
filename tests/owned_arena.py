#!/usr/bin/env python3
"""Qualify fixed-capacity ownership over SDK pointer handles."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from source_patch import patched
import private_display  # hides the desktop display; see tests/private_display.py

ROOT = Path(__file__).resolve().parents[1]
DYN = os.environ.get('DYN', 'dyn')
SOURCE = r'''use owner "./owned_arena"
use cstring "./cstring"
fn check(ok: bool) { if !ok { #panic("arena ownership contract") } }
fn cstr_ok(storage: []u8, text: []const u8) bool {
  _ = cstring.bounded(storage, text) catch { return false }
  return true
}
fn main() {
  check(owner.try_create(#cast(usize, -1)) == nil)
  check(owner.try_create(#cast(usize, -1) - 4095) == nil)
  arena := owner.try_create(3145728)
  check(arena != nil)
  check(owner.arena_used(arena) == 0 && owner.arena_room(arena) >= 3145728)
  bytes := owner.push_bytes(arena, 2500000)
  bytes[0] = 11
  bytes[2499999] = 99
  check(bytes[0] == 11 && bytes[2499999] == 99)
  // A nonoverflowing but impossible reservation must preserve an existing owner.
  // LINUX_RESERVATION_CHECK
  owner.arena_reset(arena)
  check(owner.arena_used(arena) == 0)
  again := owner.push_bytes(arena, 2500000)
  check(&again[0] == &bytes[0])
  transferred := arena
  arena = nil
  owner.release(arena)
  owner.release(transferred)
  lazy := owner.create(0)
  check(owner.arena_used(lazy) == 0)
  _ = owner.push_bytes(lazy, 32)
  owner.release(lazy)
  storage: [5]u8 = [7,7,7,7,7]
  check(!cstr_ok(storage[..], "large") && storage[0] == 7)
  check(!cstr_ok(storage[..], "a\0b") && storage[0] == 7)
  check(cstr_ok(storage[..], "text") && storage[4] == 0)
}
'''
with tempfile.TemporaryDirectory(prefix='dna-arena-') as directory:
    work = Path(directory)
    for module in ('owned_arena', 'cstring'):
        shutil.copytree(ROOT / 'src' / module, work / module)
    native_source = SOURCE
    if os.uname().sysname == 'Linux':
        native_source = patched(SOURCE, '// LINUX_RESERVATION_CHECK', 'check(owner.try_create(#cast(usize, 1) << 62) == nil)\n  check(bytes[0] == 11 && bytes[2499999] == 99 && owner.arena_used(arena) == 2500000)')
    (work / 'main.dyn').write_text(native_source)
    for mode in ('debug', 'release'):
        output = work / mode
        subprocess.run([DYN, 'build', str(work), '--' + mode, '--output', str(output)], check=True, timeout=300)
        subprocess.run([str(output)], check=True, timeout=60)
    (work / 'main.dyn').write_text(SOURCE)
    for target in ('aarch64-linux', 'riscv64-linux', 'x86_64-macos', 'aarch64-macos', 'x86_64-windows', 'aarch64-windows'):
        output = work / target
        subprocess.run([DYN, 'build', str(work), '--release', '--target', target, '--output', str(output)], check=True, timeout=300)
        emulator = {'aarch64-linux': 'qemu-aarch64', 'riscv64-linux': 'qemu-riscv64', 'x86_64-windows': 'wine'}.get(target)
        if emulator and shutil.which(emulator):
            subprocess.run([emulator, str(output)], check=True, timeout=120)
print('PASS transferable arena ownership, zero marks, reset, demand commitment, release and bounded C strings')
