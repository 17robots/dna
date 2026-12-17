#!/usr/bin/env python3
"""Qualify built-in region ownership, small_pages, #try_alloc and bounded C strings."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from source_patch import patched
import private_display  # hides the desktop display; see tests/private_display.py

ROOT = Path(__file__).resolve().parents[1]
DYN = os.environ.get('DYN', 'dyn')
SOURCE = r'''use cstring "./cstring"
fn check(ok: bool) { if !ok { #panic("region ownership contract") } }
fn cstr_ok(storage: []u8, text: []const u8) bool {
  _ = cstring.bounded(storage, text) catch { return false }
  return true
}
fn try_bytes(count: usize) bool in region {
  _ = #try_alloc([]u8, count) catch { return false }
  return true
}
fn try_words(count: usize) bool in region {
  _ = #try_alloc([]u64, count) catch { return false }
  return true
}
fn main() {
  region(small_pages: true) {
    check(!try_words(#cast(usize, -1)))
    check(!try_words(#cast(usize, -1) - 4095))
  }
  slab := region(limit: 3145728, small_pages: true)
  bytes: []u8
  in slab {
    check(!try_bytes(#cast(usize, -1)))
    check(!try_bytes(#cast(usize, -1) - 4095))
    bytes = #try_alloc([]u8, 2500000) catch { #panic("slab allocation") }
  }
  bytes[0] = 11
  bytes[2499999] = 99
  check(bytes[0] == 11 && bytes[2499999] == 99)
  // A nonoverflowing but impossible reservation must preserve an existing owner.
  // LINUX_RESERVATION_CHECK
  in slab {
    check(!try_bytes(1048576))
  }
  check(bytes[0] == 11 && bytes[2499999] == 99)
  #clear(&slab)
  in slab {
    again := #try_alloc([]u8, 2500000) catch { #panic("slab reuse") }
    check(again.len == 2500000 && again[0] == 0 && again[2499999] == 0)
  }
  transferred := #take(&slab)
  {
    dropped := #take(&slab)
    _ = dropped
  }
  {
    dropped := #take(&transferred)
    _ = dropped
  }
  lazy: region
  in lazy {
    _ = #alloc([]u8, 32)
  }
  storage: [5]u8 = [7,7,7,7,7]
  check(!cstr_ok(storage[..], "large") && storage[0] == 7)
  check(!cstr_ok(storage[..], "a\0b") && storage[0] == 7)
  check(cstr_ok(storage[..], "text") && storage[4] == 0)
}
'''
with tempfile.TemporaryDirectory(prefix='dna-arena-') as directory:
    work = Path(directory)
    for module in ('cstring',):
        shutil.copytree(ROOT / 'src' / module, work / module)
    native_source = SOURCE
    if os.uname().sysname == 'Linux':
        native_source = patched(SOURCE, '// LINUX_RESERVATION_CHECK', 'region { check(!try_bytes(#cast(usize, 1) << 62)) }\n  check(bytes[0] == 11 && bytes[2499999] == 99)')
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
print('PASS transferable region ownership, #try_alloc, small_pages, reset, demand commitment, release and bounded C strings')
