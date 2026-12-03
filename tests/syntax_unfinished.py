#!/usr/bin/env python3
"""Unfinished Dyn code on the edited line never recolors other lines.

Types each case one byte at a time through the real worker, the way the UI
asks for colors (dna_syntax_colors_kept with the edit and its whole lines),
then presses Enter. Lines outside the edit must keep their settled colors at
every step, while the edited lines always show the newest parse's colors.
Finished code and real multi-line changes, such as opening a block comment
that a later line closes, still recolor other lines.
"""
import ctypes as c
import os
from pathlib import Path
import subprocess
import sys
import time
import private_display  # hides the desktop display; see tests/private_display.py
ROOT = Path(__file__).resolve().parents[1]
lib = c.CDLL(str(ROOT/'build/deps/install/lib/libdna_native.so'))
lib.dna_syntax_open_named.argtypes = [c.c_char_p, c.c_char_p]
lib.dna_syntax_open_named.restype = c.c_void_p
lib.dna_syntax_update.argtypes = [c.c_void_p, c.c_char_p, c.c_uint32, c.c_uint64]
lib.dna_syntax_colors.argtypes = [c.c_void_p, c.c_void_p, c.c_uint32, c.c_uint64]
lib.dna_syntax_colors_kept.argtypes = [c.c_void_p, c.c_void_p, c.c_uint32, c.c_uint64, c.c_void_p]
lib.dna_syntax_close.argtypes = [c.c_void_p]
languages = Path(os.environ.get('DNA_LANGUAGE_DIR', str(ROOT/'build/test-languages')))
if not (languages/'dyn/parser.so').is_file():
    subprocess.run([sys.executable, str(ROOT/'scripts/compile.py'), str(ROOT/'build/deps/install/bin/dna-language'), 'install', 'dyn'],
                   env=dict(os.environ, DNA_LANGUAGE_DIR=str(languages)), check=True, timeout=180)


class Keep(c.Structure):
    _fields_ = [(name, c.c_uint32) for name in ('low', 'old_high', 'high', 'old_length', 'line_low', 'line_high')]


SOURCE = b'''use "std/io"

const Limit := 10

struct Counter {
  counts: [4]u32,
  total: u32,
}

fn count(counter: *Counter, value: u32) u32 {
  counts := counter.counts
  total: u32 = 0
  if value > Limit {
    return 0
  }
  for item in 0..4 {
    total += counts[item]
  }
  name := "total"
  io.println(name)
  return total
}

fn main() {
  counter := Counter{ total: 0 }
  _ = count(&counter, 3)
}
'''
# New lines open after these lines, so the next line starts with an `if`,
# `for`, `return`, local declaration, call or top-level `fn`.
ANCHORS = [b'  total: u32 = 0', b'    total += counts[item]', b'  io.println(name)',
           b'  counts := counter.counts', b'  name := "total"', b'}\n\nfn main']
CASES = [b'counts.', b'counts.x.', b'counts[0].', b'io.', b'name2 := "abc', b"c := 'a",
         b'io.println(', b'x := counts[', b'x := [', b'if total > 0 {', b'c2 := Counter{ total:',
         b'x := total +', b'ok := total > 0 &&', b'total =', b'x :=', b'x:', b'x := List<',
         b'x := #cast(', b'x := try', b'x := f() catch', b'x := &', b'return', b'if', b'for', b'fn']


class Editor:
    def __init__(self, worker, text):
        self.worker = worker
        self.text = text
        self.revision = 1
        self.shown = self.fresh()
        self.kept = 0

    def wait(self, call):
        deadline = time.monotonic()+5
        while True:
            result = call()
            if result:
                return result
            assert time.monotonic() < deadline, 'Dyn worker did not finish'
            time.sleep(.0005)

    def fresh(self):
        lib.dna_syntax_update(self.worker, self.text, len(self.text), self.revision)
        output = c.create_string_buffer(len(self.text)+1)
        self.wait(lambda: lib.dna_syntax_colors(self.worker, output, len(self.text), self.revision))
        return output.raw[:len(self.text)]

    def edit(self, low, old_high, inserted):
        """Replaces [low, old_high) like the UI: one revision, then its colors."""
        old = self.text
        self.text = old[:low]+inserted+old[old_high:]
        self.revision += 1
        high = low+len(inserted)
        lib.dna_syntax_update(self.worker, self.text, len(self.text), self.revision)
        line_low = self.text.rfind(b'\n', 0, low)+1
        line_high = self.text.find(b'\n', high)
        line_high = len(self.text) if line_high < 0 else line_high
        keep = Keep(low, old_high, high, len(old), line_low, line_high)
        output = c.create_string_buffer(self.shown, max(len(old), len(self.text))+1)
        result = self.wait(lambda: lib.dna_syntax_colors_kept(self.worker, output, len(self.text), self.revision, c.byref(keep)))
        self.shown = output.raw[:len(self.text)]
        latest = c.create_string_buffer(len(self.text)+1)
        self.wait(lambda: lib.dna_syntax_colors(self.worker, latest, len(self.text), self.revision))
        latest = latest.raw[:len(self.text)]
        # The line being typed never waits for the edit to settle.
        assert self.shown[line_low:line_high] == latest[line_low:line_high], (self.text[line_low:line_high], 'edited line lags')
        if result == 1:
            assert self.shown == latest, 'adopted colors differ from the parse'
        self.kept += result == 2
        return result


def lines(text, colors, skip_low, skip_high):
    """Colors of each line outside [skip_low, skip_high), keyed by its text and order."""
    result = []
    start = 0
    for line in text.split(b'\n'):
        end = start+len(line)
        if end < skip_low or start > skip_high:
            result.append((line, colors[start:end]))
        start = end+1
    return result


worker = lib.dna_syntax_open_named(os.fsencode(languages), b'dyn')
assert worker, 'Dyn syntax fixture required'
checked = 0
kept = 0
try:
    for anchor in ANCHORS:
        at = SOURCE.index(anchor)+len(anchor)
        if anchor.startswith(b'}'):
            at = SOURCE.index(anchor)+1
        indent = b'  ' if anchor.startswith(b'  ') else b''
        if anchor.startswith(b'    '):
            indent = b'    '
        base = SOURCE[:at]+b'\n'+indent+SOURCE[at:]
        position = at+1+len(indent)
        for case in CASES:
            editor = Editor(worker, base)
            settled = editor.shown
            typed = b''
            for byte in [case[index:index+1] for index in range(len(case))]+[b'\n'+indent]:
                editor.edit(position+len(typed), position+len(typed), byte)
                typed += byte
                expected = lines(base, settled, position, position)
                actual = lines(editor.text, editor.shown, position, position+len(typed))
                assert expected == actual, (anchor, case, typed, [(a, b) for a, b in zip(expected, actual) if a != b][:2])
                checked += 1
            kept += editor.kept
    # Finishing the line settles it: other lines take the newest colors again.
    at = SOURCE.index(b'  total: u32 = 0')+len(b'  total: u32 = 0')
    editor = Editor(worker, SOURCE[:at]+b'\n  '+SOURCE[at:])
    position = at+3
    for byte in b'counts.\n':
        editor.edit(position, position, bytes([byte]))
        position += 1
    editor.edit(position-1, position, b'')
    position -= 1
    for byte in b'total = 1':
        editor.edit(position, position, bytes([byte]))
        position += 1
    assert editor.edit(position, position, b'\n') == 1 and editor.shown == editor.fresh(), 'finished code must settle'
    # Opening a block comment that a later line closes recolors those lines:
    # once complete it is no error, so the change is real.
    source = b'fn first() {\n  return\n}\n// */\nfn second() {\n}\n'
    editor = Editor(worker, source)
    editor.edit(0, 0, b'/')
    assert editor.edit(1, 1, b'*') == 1, 'a complete block comment must recolor the lines it covers'
    covered = editor.text.index(b'  return')
    assert editor.shown[covered:covered+8] == b'\x01'*8, ('covered line not comment', list(editor.shown[covered:covered+8]))
finally:
    lib.dna_syntax_close(worker)
assert kept > 0, 'no case exercised kept colors'
print(f'PASS unfinished Dyn code keeps other lines colored ({checked} typed steps, {kept} kept)')
