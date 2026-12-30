#!/usr/bin/env python3
"""Record every frame DNA presents while scripted input runs, then find flicker.

The harness builds a test copy of the editor (production sources are not
changed) whose present step reads back the complete frame just before the
buffer swap and streams it, with a line of editor state, to this script. A
scripted-input step feeds timed key, text, wheel and resize events through the
same native event translation real input uses, so the real main loop, syntax
worker, language server and animation all run as they do on a desktop.

Windows only ever open on a private display: a headless gamescope (own Wayland
socket and Xwayland display in a private runtime directory), optionally with
niri nested inside it so niri configures, resizes and composites the window
as on the desktop; or a runner's own private server (DNA_TEST_DISPLAY=private).
The desktop display variables are removed first (tests/private_display.py).

Library use (see tests/frame_flicker.py):
    binary = build('wayland')
    script = Script().wait(1500).command(':5\n').command('A').type('hello', 80).exit()
    capture = run(binary, 'wayland', script, file=path)
    report = analyze(capture)
    capture['frames'][i].meta / .us / .pixels()

Analysis is plain Python (zlib, struct, array): CI images need no numpy.

Per-frame state (Frame.meta): panel, reasons (render request bits), insert,
completion/hover (logically open), results, rev/syntax/diag (document,
highlight and diagnostics revisions), diagn/dvis (diagnostics published and
visible), cursor/row, kx0/ky0/kx1/ky1 (cursor and trail box, pixels), sx/sy
(animated scroll), anim, opacity (popup), clive/cx/cy/cw/ch and h* (completion
and hover rectangles), tail (text before the cursor; spaces as '~').

CLI (prints a summary; --meta writes one JSON line per frame, e.g. for cursor
and scroll smoothness):
    tests/frame_capture.py --script STEPS --file F.dyn [--backend x11]
        [--compositor niri] [--lsp] [--save DIR] [--meta FILE]
STEPS has one step per line, "<ms after previous step> <op> <args>":
d|u KEY MODS CHAR (key down/up; KEY is a codepoint or vendor/window/events
key), t HEX (committed UTF-8 text), w X Y DX DY (wheel), m X Y (pointer),
r W H (request a window size), x (exit). Script() writes these.

Detectors (analyze):
  revert    a screen tile changes and returns to its earlier pixels within a
            few frames and REVERT_MS (A->B->A); cursor motion, scrolling and
            refiltered popup lists are excluded
  recolor   a revert whose ink shape stays fixed while colors change
            (syntax colors, diagnostics, underlines blinking)
  blank     a frame that is almost entirely one color while its neighbors
            are not, or a frame with a large black region (half-drawn)
  popup_gap a popup that is logically open, closed for 1+ frames, then open
            again within POPUP_GAP_MS (same_word: while one word was typed)
  popup_jump a popup rectangle that moves while the cursor line does not
"""
import argparse
from array import array
from collections import Counter
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
import zlib
import private_display  # hides the desktop display; see tests/private_display.py
from source_patch import patched

ROOT = Path(__file__).resolve().parents[1]
SDK_EVENTS = dict(Escape=1114112, Enter=1114113, Tab=1114114, Backspace=1114115, Delete=1114116,
                  Left=1114117, Right=1114118, Up=1114119, Down=1114120, Home=1114121, End=1114122,
                  PageUp=1114123, PageDown=1114124)
SHIFT, CONTROL, ALT = 1, 2, 4
REVERT_FRAMES = 4
REVERT_MS = 400
POPUP_GAP_MS = 400
TILE = 16
# Line numbers: relative numbers change with every cursor line move.
GUTTER = 64

# Appended to the staged src/platform/gui.dyn. Reads DNA_CAPTURE_SCRIPT and
# DNA_CAPTURE_OUT once; with neither set it does nothing.
GUI_CAPTURE = r'''
extern fn capture_c_open "open"(path: *const u8, flags: i32, mode: u32) i32
// rawptr signatures match vendor/window/x11 declarations of the same symbols.
extern fn capture_c_read "read"(fd: i32, data: rawptr, length: usize) isize
extern fn capture_c_write "write"(fd: i32, data: rawptr, length: usize) isize
extern fn capture_c_close "close"(fd: i32) i32
extern fn capture_c_exit "_exit"(code: i32)
extern fn capture_c_getenv "getenv"(name: *const u8) *const u8
struct FrameCapture {
  loaded: bool,
  scripted: bool,
  out: i32,
  script: [262144]u8,
  length: usize,
  at: usize,
  started: time.Instant,
  last_ms: i64,
  meta: [8192]u8,
  meta_length: usize,
  owner: *NativeOwner,
  pixels: []u8,
  header: [32]u8,
  frames: u32,
}
thread_local frame_capture: FrameCapture
fn capture_now_us() i64 {
  return time.elapsed(frame_capture.started, time.monotonic_now()) / 1000
}
fn capture_load() {
  if frame_capture.loaded { return }
  frame_capture.loaded = true
  frame_capture.out = -1
  frame_capture.started = time.monotonic_now()
  script_name := "DNA_CAPTURE_SCRIPT\x00"
  path := capture_c_getenv(&script_name[0])
  if path != nil {
    fd := capture_c_open(path, 0, 0)
    if fd < 0 { #panic("capture script open") }
    for frame_capture.length < frame_capture.script.len {
      n := capture_c_read(fd, #cast(rawptr, &frame_capture.script[frame_capture.length]), frame_capture.script.len - frame_capture.length)
      if n <= 0 { break }
      frame_capture.length += #cast(usize, n)
    }
    _ = capture_c_close(fd)
    frame_capture.scripted = true
  }
  out_name := "DNA_CAPTURE_OUT\x00"
  out := capture_c_getenv(&out_name[0])
  if out != nil {
    frame_capture.out = capture_c_open(out, 577, 420)
    if frame_capture.out < 0 { #panic("capture output open") }
  }
}
fn capture_skip_spaces() {
  for frame_capture.at < frame_capture.length && frame_capture.script[frame_capture.at] == 32 {
    frame_capture.at += 1
  }
}
fn capture_number() i64 {
  capture_skip_spaces()
  negative := false
  if frame_capture.at < frame_capture.length && frame_capture.script[frame_capture.at] == 45 {
    negative = true
    frame_capture.at += 1
  }
  value: i64 = 0
  for frame_capture.at < frame_capture.length {
    byte := frame_capture.script[frame_capture.at]
    if byte < 48 || byte > 57 { break }
    value = value * 10 + #cast(i64, byte - 48)
    frame_capture.at += 1
  }
  if negative { return 0 - value }
  return value
}
fn capture_word() u8 {
  capture_skip_spaces()
  first: u8 = 0
  if frame_capture.at < frame_capture.length {
    first = frame_capture.script[frame_capture.at]
  }
  for frame_capture.at < frame_capture.length && frame_capture.script[frame_capture.at] != 32 && frame_capture.script[frame_capture.at] != 10 {
    frame_capture.at += 1
  }
  return first
}
fn capture_line_end() {
  for frame_capture.at < frame_capture.length && frame_capture.script[frame_capture.at] != 10 {
    frame_capture.at += 1
  }
  if frame_capture.at < frame_capture.length {
    frame_capture.at += 1
  }
}
fn capture_hex(byte: u8) u8 {
  if byte >= 97 { return byte - 87 }
  if byte >= 65 { return byte - 55 }
  return byte - 48
}
// Milliseconds until the next scripted step, 0 when due, -1 when none remain.
fn capture_due_in() i64 {
  capture_load()
  if !frame_capture.scripted || frame_capture.at >= frame_capture.length { return -1 }
  saved := frame_capture.at
  delay := capture_number()
  frame_capture.at = saved
  remaining := (frame_capture.last_ms * 1000 + delay * 1000 - capture_now_us()) / 1000
  if remaining < 0 { return 0 }
  return remaining
}
fn capture_step(event: *Event) bool {
  for capture_due_in() == 0 {
    _ = capture_number()
    frame_capture.last_ms = capture_now_us() / 1000
    op := capture_word()
    source := events.Event{}
    produced := false
    if op == 100 || op == 117 {
      source.kind = .KeyDown
      if op == 117 {
        source.kind = .KeyUp
      }
      source.key = #cast(u32, capture_number())
      source.modifiers = #cast(u32, capture_number())
      source.height = #cast(i32, capture_number())
      produced = true
    } else if op == 116 {
      capture_skip_spaces()
      source.kind = .Text
      for frame_capture.at + 1 < frame_capture.length && frame_capture.script[frame_capture.at] != 10 && source.text_length < 255 {
        high := capture_hex(frame_capture.script[frame_capture.at])
        low := capture_hex(frame_capture.script[frame_capture.at + 1])
        source.text[source.text_length] = high * 16 + low
        source.text_length += 1
        frame_capture.at += 2
      }
      produced = true
    } else if op == 119 {
      source.kind = .Wheel
      source.x = #cast(i32, capture_number())
      source.y = #cast(i32, capture_number())
      source.scroll_x = #cast(f32, capture_number())
      source.scroll_y = #cast(f32, capture_number())
      produced = true
    } else if op == 109 {
      source.kind = .PointerMove
      source.x = #cast(i32, capture_number())
      source.y = #cast(i32, capture_number())
      produced = true
    } else if op == 114 {
      width := #cast(i32, capture_number())
      height := #cast(i32, capture_number())
      window_api.set_size(&native_gui.window, width, height) catch {}
    } else if op == 120 {
      if frame_capture.out >= 0 {
        _ = capture_c_close(frame_capture.out)
      }
      capture_c_exit(0)
    }
    capture_line_end()
    if produced && native_event(&source, event) { return true }
  }
  return false
}
fn capture_put(at: usize, value: u64, bytes: usize) {
  for index in 0..bytes {
    frame_capture.header[at + index] = #cast(u8, (value >> (#cast(u64, index) * 8)) & 255)
  }
}
fn capture_write_all(data: *const u8, length: usize) {
  done: usize = 0
  bytes := #slice(data, length)
  for done < length {
    n := capture_c_write(frame_capture.out, #cast(rawptr, &bytes[done]), length - done)
    if n <= 0 { #panic("capture write") }
    done += #cast(usize, n)
  }
}
pub fn capture_meta(text: []const u8) {
  length := slice.copy(frame_capture.meta[..], text)
  frame_capture.meta_length = length
}
// The complete frame as presented, read back before the swap. Rows are bottom-up.
fn capture_frame() {
  capture_load()
  if frame_capture.out < 0 { return }
  width := native_gui.surface.width
  height := native_gui.surface.height
  size := #cast(usize, width) * #cast(usize, height) * 4
  if frame_capture.pixels.len != size {
    native_owner_release(&frame_capture.owner)
    box: region
    owner: *NativeOwner = nil
    buf: []u8
    in box {
      owner = #alloc(NativeOwner)
      buf = #alloc_many(u8, size)
    }
    owner.mem = #take(&box)
    frame_capture.owner = owner
    frame_capture.pixels = buf
  }
  flags: u64 = 0
  if native_gui.direct {
    api := &native_gui.gpu.api
    native_gui.gpu.bind_framebuffer(36160, native_gui.gpu.window_framebuffer)
    api.bind_buffer(35051, 0)
    api.pixel_store_i(3333, 1)
    api.pixel_store_i(3330, 0)
    api.pixel_store_i(3331, 0)
    api.pixel_store_i(3332, 0)
    api.read_pixels(0, 0, width, height, 6408, 5121, #cast(rawptr, &frame_capture.pixels[0]))
    native_gui.gpu.bind_framebuffer(36160, native_gui.gpu.framebuffer)
    if api.get_error() != 0 { #panic("capture readback") }
  } else {
    _ = slice.copy(frame_capture.pixels, native_gui.surface.pixels[..size])
    flags = 1
  }
  frame_capture.frames += 1
  frame_capture.header[0] = 68
  frame_capture.header[1] = 78
  frame_capture.header[2] = 65
  frame_capture.header[3] = 70
  capture_put(4, #cast(u64, width), 4)
  capture_put(8, #cast(u64, height), 4)
  capture_put(12, #cast(u64, capture_now_us()), 8)
  capture_put(20, flags, 4)
  capture_put(24, #cast(u64, frame_capture.meta_length), 4)
  capture_put(28, #cast(u64, frame_capture.frames), 4)
  capture_write_all(&frame_capture.header[0], 32)
  if frame_capture.meta_length > 0 {
    capture_write_all(&frame_capture.meta[0], frame_capture.meta_length)
  }
  capture_write_all(&frame_capture.pixels[0], size)
  frame_capture.meta_length = 0
}
'''

# A new main-package file: one line of editor state per frame.
META = r'''// Test-only: editor state that frame_capture.py checks against pixels.
fn capture_field(text: []u8, used: *usize, name: []const u8, value: i64) {
  add_text(text, used, " ")
  add_text(text, used, name)
  add_text(text, used, "=")
  if value < 0 {
    add_text(text, used, "-")
    add_number(text, used, #cast(usize, 0 - value))
  } else {
    add_number(text, used, #cast(usize, value))
  }
}
fn capture_flag(value: bool) i64 {
  if value { return 1 }
  return 0
}
fn frame_capture_meta(app: *App) {
  text: [2048]u8
  used: usize = 0
  doc := app.documents.current
  animation := &app.view.animation
  add_text(text[..], &used, "panel=")
  add_text(text[..], &used, render_panel(app.prompt_state.panel))
  capture_field(text[..], &used, "reasons", #cast(i64, app.render_pending))
  capture_field(text[..], &used, "ui", #cast(i64, app.ui.frame))
  capture_field(text[..], &used, "insert", capture_flag(app.view.insert))
  capture_field(text[..], &used, "completion", capture_flag(completion_visible(app)))
  capture_field(text[..], &used, "hover", capture_flag(app.prompt_state.panel == .Hover))
  capture_field(text[..], &used, "results", #cast(i64, app.lsp.results.count))
  capture_field(text[..], &used, "pending", #cast(i64, app.lsp.pending))
  capture_field(text[..], &used, "rsource", capture_flag(app.lsp.results.source != nil))
  capture_field(text[..], &used, "rrev", #cast(i64, app.lsp.results.revision))
  capture_field(text[..], &used, "rincomplete", capture_flag(app.lsp.results.incomplete))
  capture_field(text[..], &used, "rnarrowed", capture_flag(app.lsp.results.narrowed))
  capture_field(text[..], &used, "ractive", capture_flag(app.lsp.results.active))
  capture_field(text[..], &used, "rev", #cast(i64, doc.revision))
  capture_field(text[..], &used, "syntax", #cast(i64, app.documents.slots[app.documents.active].syntax_revision))
  capture_field(text[..], &used, "diag", #cast(i64, app.documents.slots[app.documents.active].diagnostics.revision))
  capture_field(text[..], &used, "diagn", #cast(i64, app.documents.slots[app.documents.active].diagnostics.count))
  capture_field(text[..], &used, "dvis", #cast(i64, diagnostics_visible_count(doc, &app.documents.slots[app.documents.active].diagnostics, platform.ticks())))
  capture_field(text[..], &used, "cursor", #cast(i64, doc.cursor))
  capture_field(text[..], &used, "row", #cast(i64, buffer.row_at(doc, doc.cursor)))
  capture_field(text[..], &used, "opacity", #cast(i64, animation.popup.value * 1000.0))
  capture_field(text[..], &used, "anim", capture_flag(animation.active))
  // The primary cursor and its trail: the corners' bounding box in pixels.
  trail := &animation.file.trail
  left := trail.corners[0].value
  right := left
  top := trail.corners[1].value
  bottom := top
  for index in 0..4 {
    x := trail.corners[index * 2].value
    y := trail.corners[index * 2 + 1].value
    if x < left {
      left = x
    }
    if x > right {
      right = x
    }
    if y < top {
      top = y
    }
    if y > bottom {
      bottom = y
    }
  }
  capture_field(text[..], &used, "kx0", #cast(i64, left))
  capture_field(text[..], &used, "ky0", #cast(i64, top))
  capture_field(text[..], &used, "kx1", #cast(i64, right + 1.0))
  capture_field(text[..], &used, "ky1", #cast(i64, bottom + 1.0))
  capture_field(text[..], &used, "sx", #cast(i64, animation.file.x.value))
  capture_field(text[..], &used, "sy", #cast(i64, animation.file.y.value))
  for surface in 6..8 {
    rect := ui_state().placed_rects[surface]
    live: i64 = 0
    if ui_state().placed_frames[surface] == app.ui.frame {
      live = 1
    }
    prefix := "c"
    if surface == 7 {
      prefix = "h"
    }
    add_text(text[..], &used, " ")
    add_text(text[..], &used, prefix)
    capture_field(text[..], &used, "live", live)
    capture_field(text[..], &used, "x", #cast(i64, rect.x))
    capture_field(text[..], &used, "y", #cast(i64, rect.y))
    capture_field(text[..], &used, "w", #cast(i64, rect.width))
    capture_field(text[..], &used, "h", #cast(i64, rect.height))
  }
  // The text before the cursor; spaces and '=' as '~'.
  add_text(text[..], &used, " tail=")
  start := buffer.row_start(doc, buffer.row_at(doc, doc.cursor))
  if doc.cursor > start + 12 {
    start = doc.cursor - 12
  }
  at := start
  for at < doc.cursor {
    byte := buffer.byte_at(doc, at)
    if byte <= 32 || byte == '=' {
      byte = '~'
    }
    text[used] = byte
    used += 1
    at += 1
  }
  platform.capture_meta(text[..used])
}
'''


def stage_sources(stage, source=None):
    """Copy src (or another source tree) to stage and install the capture hooks."""
    if stage.exists():
        shutil.rmtree(stage)
    shutil.copytree(source or ROOT/'src', stage)
    gui = stage/'platform/gui.dyn'
    text = gui.read_text()
    text = patched(text, '''    if !native_present.gpu_flush(&native_gui.gpu) { return false }
    window_api.swap(&native_gui.window) catch { return false }''', '''    if !native_present.gpu_flush(&native_gui.gpu) { return false }
    capture_frame()
    window_api.swap(&native_gui.window) catch { return false }''')
    text = patched(text, '''  native_present.draw(&native_gui.presenter, native_gui.surface) catch {
    return false
  }
  window_api.swap''', '''  capture_frame()
  native_present.draw(&native_gui.presenter, native_gui.surface) catch {
    return false
  }
  window_api.swap''')
    text = patched(text, 'fn gui_poll(event: *Event) bool {\n', 'fn gui_poll(event: *Event) bool {\n  if capture_step(event) { return true }\n')
    text = patched(text, '  if after.signaled != before.signaled { return false }\n  window_api.wait(&native_gui.window, milliseconds)',
                   '''  if after.signaled != before.signaled { return false }
  limit := milliseconds
  due := capture_due_in()
  if due >= 0 && (limit < 0 || due < #cast(i64, limit)) {
    limit = #cast(i32, due)
  }
  window_api.wait(&native_gui.window, limit)''')
    # Scripted keys carry their character; X11 would otherwise look it up
    # from a real scancode.
    text = patched(text, '  return native_backend.character(&native_gui.window, scancode, modifiers, native_gui.character)',
                   '  if frame_capture.scripted { return native_gui.character }\n  return native_backend.character(&native_gui.window, scancode, modifiers, native_gui.character)')
    gui.write_text("#raw\n" + text + GUI_CAPTURE)
    view = stage/'view.dyn'
    view.write_text(patched(view.read_text(), '  present_pacing(app, renderer)\n', '  frame_capture_meta(app)\n  present_pacing(app, renderer)\n'))
    meta = META
    # Older sources count visible diagnostics without a clock.
    if 'Diagnostics, now: u64) usize' not in (stage/'diagnostic_view.dyn').read_text():
        meta = meta.replace(', platform.ticks())))', ')))')
    (stage/'frame_capture_meta.dyn').write_text(meta)
    return stage


def language_root():
    """Grammars for syntax colors, provisioned like native_syntax_settled_frames."""
    root = ROOT/'build/test-languages'
    if not (root/'dyn/parser.so').is_file():
        subprocess.run([sys.executable, str(ROOT/'scripts/compile.py'), str(ROOT/'build/deps/install/bin/dna-language'), 'install', 'dyn'],
                       env=dict(os.environ, DNA_LANGUAGE_DIR=str(root)), check=True, timeout=180)
    return root


def build(backend='wayland', mode='release', work=None, source=None, name=None):
    """Build the capture editor from src (or source); returns its path."""
    work = Path(work or ROOT/'build/frame-capture')
    label = name or backend
    stage = stage_sources(work/f'src-{label}', source)
    output = work/f'dna-capture-{label}-{mode}'
    result = subprocess.run([sys.executable, str(ROOT/'scripts/build_native.py'), '--backend', backend, '--source', str(stage),
                             '--mode', mode, '--output', str(output)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if result.returncode != 0:
        raise SystemExit('frame capture build failed:\n'+result.stdout[-4000:])
    return output


class Script:
    """Timed input steps. Delays are milliseconds after the previous step."""
    def __init__(self):
        self.lines = []
        self.pending = 0

    def wait(self, ms):
        self.pending += int(ms)
        return self

    def _step(self, text):
        self.lines.append(f'{self.pending} {text}')
        self.pending = 0

    def key(self, name, mods=0, hold=0):
        """A key without committed text: a name from SDK_EVENTS or a character."""
        key = SDK_EVENTS[name] if name in SDK_EVENTS else ord(name)
        character = 0 if key >= 0x110000 else key
        if key == SDK_EVENTS['Enter']:
            character = 13
        if character and chr(character).isupper():
            mods |= SHIFT
            key = ord(chr(character).lower())
        self._step(f'd {key} {mods} {character}')
        if hold:
            self.wait(hold)
        self._step(f'u {key} {mods} {character}')
        return self

    def _character(self, character):
        """Key down, committed text, key up, as a backend sends for typing."""
        if character == '\n':
            self.key('Enter')
            return
        code = ord(character)
        mods = SHIFT if character.isupper() else 0
        key = ord(character.lower()) if character.isalpha() else code
        self._step(f'd {key} {mods} {code}')
        self._step('t ' + character.encode().hex())
        self._step(f'u {key} {mods} {code}')

    def type(self, text, interval=60):
        for character in text:
            self._character(character)
            self.wait(interval)
        return self

    def command(self, text):
        """Normal-mode keys at once; the editor drops a command key's text."""
        for character in text:
            self._character(character)
        return self

    def wheel(self, x, y, dy, dx=0):
        self._step(f'w {x} {y} {dx} {dy}')
        return self

    def move(self, x, y):
        self._step(f'm {x} {y}')
        return self

    def resize(self, width, height):
        self._step(f'r {width} {height}')
        return self

    def exit(self):
        self._step('x')
        return self

    def text(self):
        return '\n'.join(self.lines)+'\n'


class Image:
    """RGBA pixels, 4 bytes each, top row first."""
    __slots__ = ('width', 'height', 'data')

    def __init__(self, width, height, raw, top_first=True):
        self.width, self.height = width, height
        if top_first:
            self.data = bytes(raw)
        else:
            # GL readback is bottom row first.
            stride = width*4
            view = memoryview(raw)
            self.data = b''.join(view[y*stride:(y+1)*stride] for y in range(height-1, -1, -1))

    def row(self, y, x=0, width=None):
        """One row's RGBA bytes from x for width pixels (default: to the end)."""
        start = (y*self.width+x)*4
        end = start+((self.width-x) if width is None else width)*4
        return self.data[start:end]


class Frame:
    __slots__ = ('index', 'width', 'height', 'us', 'flags', 'meta', 'data', 'serial')

    def pixels(self):
        return Image(self.width, self.height, zlib.decompress(self.data), top_first=bool(self.flags & 1))


def parse_meta(text):
    result = {}
    prefix = ''
    for part in text.split():
        if '=' not in part:
            prefix = part
            continue
        key, value = part.split('=', 1)
        if key in ('x', 'y', 'w', 'h', 'live'):
            key = prefix+key
        try:
            result[key] = int(value)
        except ValueError:
            result[key] = value
    return result


def _read_exact(stream, length):
    buffer = bytearray(length)
    view = memoryview(buffer)
    done = 0
    while done < length:
        count = stream.readinto(view[done:])
        if not count:
            return bytes(buffer[:done])
        done += count
    return buffer


def _read_stream(stream, raw_frames):
    """Only copy bytes here: slow reading would stall the editor's present."""
    while True:
        header = _read_exact(stream, 32)
        if len(header) < 32:
            return
        magic, width, height, us, flags, meta_length, serial = struct.unpack('<4sIIQIII', bytes(header))
        assert magic == b'DNAF', magic
        meta = bytes(_read_exact(stream, meta_length))
        raw = _read_exact(stream, width*height*4)
        if len(raw) < width*height*4:
            return
        raw_frames.append((width, height, us, flags, meta, serial, raw))


def _decode(raw_frames):
    frames, tiles = [], []
    for index, (width, height, us, flags, meta, serial, raw) in enumerate(raw_frames):
        frame = Frame()
        frame.index = index
        frame.width, frame.height, frame.us, frame.flags = width, height, us, flags
        frame.meta = parse_meta(meta.decode(errors='replace'))
        frame.serial = serial
        frame.data = zlib.compress(raw, 1)
        tiles.append(tile_signature(Image(width, height, raw, top_first=bool(flags & 1))))
        frames.append(frame)
        raw_frames[index] = None
    return frames, tiles


def tile_signature(image):
    """Per-tile digests (row-major, shape rows x cols) and whole-frame statistics.

    Only RGB counts: alpha is cleared before hashing and counting."""
    width, height = image.width, image.height
    rows, cols = height//TILE, width//TILE
    rgb = bytearray(image.data)
    rgb[3::4] = bytes(len(rgb)//4)
    view = memoryview(rgb)
    stride, span = width*4, TILE*4
    digest = []
    for r in range(rows):
        top = r*TILE*stride
        # Each pixel row of this tile row, cut into its column tiles; zip
        # regroups the cuts by column, so each tile's TILE rows hash together.
        cuts = [[view[at:at+span] for at in range(row, row+cols*span, span)]
                for row in range(top, top+TILE*stride, stride)]
        digest.extend(hash(b''.join(tile)) for tile in zip(*cuts))
    # Every 7th pixel as a little-endian word: R | G << 8 | B << 16.
    words = array('I')
    assert words.itemsize == 4
    words.frombytes(view)
    counts = Counter(words[::7])
    total = sum(counts.values())
    top_count = max(counts.values())
    # Ties go to the lowest (R, G, B), as numpy.unique ordering did.
    dominant = min((value & 255, value >> 8 & 255, value >> 16 & 255) for value, count in counts.items() if count == top_count)
    black = sum(count for value, count in counts.items()
                if value & 255 < 8 and value >> 8 & 255 < 8 and value >> 16 & 255 < 8)
    return dict(digest=digest, shape=(rows, cols), dominant=dominant, dominant_share=top_count/total, black=black/total)


def ink_mask(image, r, c, background):
    """Pixels of tile (r, c) that differ from background by more than 24."""
    br, bg, bb = background
    mask = []
    for y in range(r*TILE, (r+1)*TILE):
        row = image.row(y, c*TILE, TILE)
        mask.extend(abs(row[x]-br)+abs(row[x+1]-bg)+abs(row[x+2]-bb) > 24 for x in range(0, len(row), 4))
    return mask


# A complete config, so niri never falls back to its default one (which
# spawns the desktop's bar and shows the hotkey overlay). The headless
# pointer rests in the top-left hot corner, which would open the overview.
NIRI_CONFIG = """screenshot-path null
xwayland-satellite { off; }
prefer-no-csd
hotkey-overlay { skip-at-startup; }
gestures { hot-corners { off; }; }
"""


def default_compositor():
    """gamescope when installed, else a runner's private display, else None."""
    if shutil.which('gamescope'):
        return 'gamescope'
    if os.environ.get('DNA_TEST_DISPLAY') == 'private' and private_display.available():
        return 'current'
    return None


def run(binary, backend, script, file=None, size=(1280, 800), lsp=False, timeout=120, config=None, extra_env=None,
        log=None, compositor='gamescope', actions=(), screenshots=None, wayland_debug=False):
    """Run the capture editor on a private display; return its frames.

    compositor='gamescope' runs the editor directly on a headless gamescope.
    compositor='niri' nests niri (the desktop's compositor) inside that
    headless gamescope, so niri configures, resizes and composites the editor
    window as on the desktop. actions are (ms after start, [niri msg action
    ...]) pairs. screenshots=(start_ms, stop_ms) also captures niri's
    composited output as fast as niri allows (returned as 'screens').
    """
    if compositor == 'current':
        # A runner's own private server (DNA_TEST_DISPLAY=private), e.g. CI's
        # headless weston; never the desktop (tests/private_display.py).
        if os.environ.get('DNA_TEST_DISPLAY') != 'private' or not private_display.available():
            raise SystemExit('compositor="current" needs a private display (DNA_TEST_DISPLAY=private)')
    elif not shutil.which('gamescope'):
        raise SystemExit('frame_capture needs gamescope for a private headless display')
    if compositor == 'niri' and (backend != 'wayland' or not shutil.which('niri')):
        raise SystemExit('nested niri needs niri and the Wayland editor')
    # Unix socket paths are short: keep the runtime directory short too.
    runtime = Path(tempfile.mkdtemp(prefix='dnafc-', dir='/tmp'))
    os.chmod(runtime, 0o700)
    work = Path(tempfile.mkdtemp(prefix='dna-frame-capture-', dir=ROOT/'build'))
    try:
        script_path = work/'script.txt'
        script_path.write_text(script if isinstance(script, str) else script.text())
        fifo = work/'frames'
        os.mkfifo(fifo)
        (work/'config').mkdir()
        (work/'state').mkdir()
        config_path = work/'config.toml'
        config_path.write_text(config or '')
        env = {key: value for key, value in os.environ.items() if compositor == 'current' or key not in private_display.VARIABLES}
        if compositor != 'current':
            env['XDG_RUNTIME_DIR'] = str(runtime)
        env.update(DNA_TEST_DISPLAY='private', DNA_CAPTURE_SCRIPT=str(script_path),
                   DNA_CAPTURE_OUT=str(fifo), DNA_RECOVERY='0', DNA_CONFIG=str(config_path),
                   XDG_CONFIG_HOME=str(work/'config'), XDG_STATE_HOME=str(work/'state'),
                   DNA_LANGUAGE_DIR=str(language_root()))
        if lsp:
            env.pop('DNA_DEFAULT_SERVERS', None)
            env['DNA_DYN_LSP'] = ''
        else:
            env['DNA_DEFAULT_SERVERS'] = '0'
        if wayland_debug:
            env['WAYLAND_DEBUG'] = 'client'
        env.update(extra_env or {})
        editor = 'exec "$0" "$@"'
        if backend == 'wayland':
            editor = 'unset DISPLAY; ' + editor
        else:
            editor = 'unset WAYLAND_DISPLAY; ' + editor
        inner = ['sh', '-c', editor, str(binary)]
        if file:
            inner.append(str(file))
        if compositor == 'niri':
            (runtime/'niri.kdl').write_text(NIRI_CONFIG)
            # The editor runs as niri's child; niri quits when it exits.
            child = 'unset DISPLAY; "$@" > "$DNA_CAPTURE_LOG" 2>&1; niri msg action quit --skip-confirmation'
            env['DNA_CAPTURE_LOG'] = str(work/'editor-inner.log')
            inner = ['sh', '-c', 'unset DISPLAY; config="$0"; child="$1"; shift; exec niri -c "$config" -- sh -c "$child" sh "$@"',
                     str(runtime/'niri.kdl'), child, *inner]
        command = ['gamescope', '--backend', 'headless', '--expose-wayland', '-W', str(size[0]), '-H', str(size[1]),
                   '-w', str(size[0]), '-h', str(size[1]), '--', *inner]
        if compositor == 'current':
            command = inner
        raw_frames = []
        screens = []
        log_file = open(log or work/'editor.log', 'w+')
        started = time.monotonic()
        process = subprocess.Popen(command, env=env, stdout=log_file, stderr=subprocess.STDOUT, cwd=str(Path(file).parent) if file else None)
        reader_error = []

        def reader():
            try:
                with open(fifo, 'rb', buffering=0) as stream:
                    try:
                        import fcntl
                        fcntl.fcntl(stream.fileno(), 1031, 1 << 20)  # F_SETPIPE_SZ
                    except OSError:
                        pass
                    _read_stream(stream, raw_frames)
            except Exception as error:  # surfaced after the run
                reader_error.append(error)
        thread = threading.Thread(target=reader, daemon=True)
        thread.start()
        helpers = []
        if compositor == 'niri' and (actions or screenshots):
            def niri_env():
                sockets = list(runtime.glob('niri.*.sock'))
                if not sockets:
                    return None
                return dict(env, NIRI_SOCKET=str(sockets[0]), WAYLAND_DISPLAY='')

            def act():
                for at, action in sorted(actions, key=lambda item: item[0]):
                    time.sleep(max(0, started+at/1000-time.monotonic()))
                    niri = niri_env()
                    if niri and process.poll() is None:
                        subprocess.run(['niri', 'msg', 'action', *action], env=niri, capture_output=True, timeout=5)

            def shoot():
                begin, stop = screenshots
                time.sleep(max(0, started+begin/1000-time.monotonic()))
                index = 0
                while process.poll() is None and time.monotonic() < started+stop/1000:
                    niri = niri_env()
                    if niri is None:
                        time.sleep(.05)
                        continue
                    path = work/f'screen-{index:04d}.png'
                    at = time.monotonic()-started
                    subprocess.run(['niri', 'msg', 'action', 'screenshot-screen', '-p', 'false', '--path', str(path)], env=niri, capture_output=True, timeout=5)
                    # niri writes the file asynchronously.
                    for _ in range(100):
                        if path.exists() and path.stat().st_size > 0:
                            break
                        time.sleep(.005)
                    if path.exists():
                        time.sleep(.02)
                        screens.append((at, path.read_bytes()))
                        index += 1
            for target in ((act,) if actions else ())+((shoot,) if screenshots else ()):
                helper = threading.Thread(target=target, daemon=True)
                helper.start()
                helpers.append(helper)
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        for helper in helpers:
            helper.join(timeout=10)
        # Unblock the reader if the editor never opened the FIFO.
        if thread.is_alive():
            try:
                fd = os.open(fifo, os.O_WRONLY | os.O_NONBLOCK)
                os.close(fd)
            except OSError:
                pass
        thread.join(timeout=30)
        if reader_error:
            raise reader_error[0]
        frames, tiles = _decode(raw_frames)
        log_file.seek(0)
        output = log_file.read()
        log_file.close()
        inner_log = work/'editor-inner.log'
        if inner_log.exists():
            output += inner_log.read_text(errors='replace')
        return dict(frames=frames, tiles=tiles, log=output, returncode=process.returncode, backend=backend, screens=screens)
    finally:
        shutil.rmtree(work, ignore_errors=True)
        shutil.rmtree(runtime, ignore_errors=True)


def analyze(capture, revert_frames=REVERT_FRAMES, revert_ms=REVERT_MS, popup_gap_ms=POPUP_GAP_MS, ignore=None):
    """Return a report of flicker findings; see the module docstring."""
    frames, tiles = capture['frames'], capture['tiles']
    findings = dict(revert=[], recolor=[], blank=[], popup_gap=[], popup_jump=[], size_change=[])
    count = len(frames)
    for i in range(1, count):
        if (frames[i].width, frames[i].height) != (frames[i-1].width, frames[i-1].height):
            findings['size_change'].append(dict(frame=i, size=[frames[i].width, frames[i].height]))
    # Blank / half drawn.
    for i in range(count):
        share, black = tiles[i]['dominant_share'], tiles[i]['black']
        neighbors = [tiles[j]['dominant_share'] for j in (i-1, i+1) if 0 <= j < count]
        if neighbors and share > 0.985 and min(neighbors) < 0.95:
            findings['blank'].append(dict(frame=i, us=frames[i].us, share=round(share, 4), kind='single-color'))
        elif black > 0.2 and all(tiles[j]['black'] < 0.05 for j in (i-1, i+1) if 0 <= j < count):
            findings['blank'].append(dict(frame=i, us=frames[i].us, black=round(black, 3), kind='black'))
    # A->B->A reverts per tile. Tiles are row-major indices into the digests;
    # reverted maps each tile that returned to the frame it returned in.
    for i in range(1, count-1):
        shape = tiles[i-1]['shape']
        if tiles[i]['shape'] != shape:
            continue
        a = tiles[i-1]['digest']
        changed = [k for k, (before, after) in enumerate(zip(a, tiles[i]['digest'])) if before != after]
        if not changed:
            continue
        reverted = {}
        for j in range(i+1, min(count, i+revert_frames+1)):
            if frames[j].us-frames[i-1].us > revert_ms*1000:
                break
            if tiles[j]['shape'] != shape:
                break
            c = tiles[j]['digest']
            for k in changed:
                if k not in reverted and c[k] == a[k]:
                    reverted[k] = j
        if not reverted:
            continue
        last = max(reverted.values())
        cols = shape[1]

        def clear(r0, r1, c0, c1):
            for k in [k for k in reverted if r0 <= k//cols <= r1 and c0 <= k % cols <= c1]:
                del reverted[k]
        # Scrolled content can match an earlier frame's tiles by chance;
        # scroll smoothness is measured from the sx/sy sequence instead.
        if len({(frames[k].meta.get('sx'), frames[k].meta.get('sy')) for k in range(i-1, last+1)}) > 1:
            continue
        # The cursor moving across a tile and on is motion, not flicker.
        # When the cursor changes line, its line highlight and the relative
        # line numbers move with it: ignore the old and new cursor lines.
        moved_line = len({frames[k].meta.get('row') for k in range(i-1, last+1)}) > 1
        for k in range(i-1, last+1):
            meta = frames[k].meta
            if 'kx0' in meta and meta['kx1'] > meta['kx0']:
                r0, r1 = max(0, (meta['ky0']-2)//TILE), (meta['ky1']+2)//TILE
                c0, c1 = max(0, (meta['kx0']-2)//TILE), (meta['kx1']+2)//TILE
                if moved_line:
                    c0, c1 = 0, cols
                clear(r0, r1, c0, c1)
        if moved_line:
            clear(0, shape[0], 0, GUTTER//TILE)
        # A popup list refiltered by typing reorders its rows.
        if len({frames[k].meta.get('results') for k in range(i-1, last+1)}) > 1:
            for k in range(i-1, last+1):
                meta = frames[k].meta
                for prefix in 'ch':
                    if meta.get(prefix+'live') and meta.get(prefix+'w', 0) > 0:
                        r0, c0 = max(0, meta[prefix+'y']//TILE), max(0, meta[prefix+'x']//TILE)
                        r1, c1 = (meta[prefix+'y']+meta[prefix+'h'])//TILE, (meta[prefix+'x']+meta[prefix+'w'])//TILE
                        clear(r0, r1, c0, c1)
        if not reverted:
            continue
        cells = [divmod(k, cols) for k in sorted(reverted)]
        if ignore:
            cells = [cell for cell in cells if not ignore(frames, i, cell)]
            if not cells:
                continue
        meta = frames[i].meta
        entry = dict(frame=i, us=frames[i].us, tiles=len(cells), until=max(reverted[r*cols+c] for r, c in cells),
                     rows=sorted({r for r, _ in cells}), panel=meta.get('panel'), reasons=meta.get('reasons'),
                     before=frames[i-1].meta, during=meta)
        # Same ink shape, different color: classify by comparing masks.
        before = frames[i-1].pixels()
        during = frames[i].pixels()
        background = tiles[i-1]['dominant']
        recolored = 0
        for r, c in cells:
            ink_a = ink_mask(before, r, c, background)
            ink_b = ink_mask(during, r, c, background)
            if any(ink_a) and sum(x == y for x, y in zip(ink_a, ink_b)) > 0.97*len(ink_a):
                recolored += 1
        entry['recolored_tiles'] = recolored
        findings['revert'].append(entry)
        if recolored and recolored*2 >= len(cells):
            findings['recolor'].append(entry)
    # Popups: logically open, gone, open again; or a rectangle jump.
    for kind, live_key, x_key in (('completion', 'clive', 'cx'), ('hover', 'hlive', 'hx')):
        open_since = None
        last_open = None
        for i, frame in enumerate(frames):
            visible = bool(frame.meta.get(kind)) and bool(frame.meta.get(live_key))
            if visible:
                if last_open is not None and last_open != i-1:
                    gap_ms = (frame.us-frames[last_open].us)/1000
                    if gap_ms <= popup_gap_ms:
                        # Closing as a word ends ('.', space) and opening for
                        # the next one is expected; within one word it is not.
                        tail = str(frames[last_open+1].meta.get('tail', ''))
                        same_word = bool(tail) and (tail[-1].isalnum() or tail[-1] == '_')
                        findings['popup_gap'].append(dict(kind=kind, closed=[last_open+1, i-1], frames=i-last_open-1, gap_ms=round(gap_ms, 1), same_word=same_word))
                if last_open == i-1:
                    previous = frames[i-1].meta
                    dx = abs(frame.meta.get(x_key[0]+'x', 0)-previous.get(x_key[0]+'x', 0))
                    dy = abs(frame.meta.get(x_key[0]+'y', 0)-previous.get(x_key[0]+'y', 0))
                    if (dx > 2 or dy > 2) and frame.meta.get('row') == previous.get('row'):
                        findings['popup_jump'].append(dict(kind=kind, frame=i, dx=dx, dy=dy, before=[previous.get(x_key[0]+k) for k in 'xywh'], after=[frame.meta.get(x_key[0]+k) for k in 'xywh']))
                last_open = i
    summary = {key: len(value) for key, value in findings.items()}
    summary['frames'] = count
    if count > 1:
        summary['seconds'] = round((frames[-1].us-frames[0].us)/1e6, 2)
    return dict(summary=summary, findings=findings)


def save_frames(capture, directory, indices):
    """Write chosen frames as PNG for viewing (needs no extra modules)."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    for index in indices:
        if 0 <= index < len(capture['frames']):
            frame = capture['frames'][index]
            write_png(directory/f'frame-{index:05d}.png', frame.pixels())


def write_png(path, image):
    width, height = image.width, image.height
    rgb = bytearray(width*3)
    rows = []
    for y in range(height):
        row = image.row(y)
        for channel in range(3):
            rgb[channel::3] = row[channel::4]
        rows.append(b'\x00'+rgb)
    raw = b''.join(rows)
    def chunk(kind, data):
        return struct.pack('>I', len(data))+kind+data+struct.pack('>I', zlib.crc32(kind+data) & 0xffffffff)
    Path(path).write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))+chunk(b'IDAT', zlib.compress(raw, 6))+chunk(b'IEND', b''))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--backend', choices=('wayland', 'x11'), default='wayland')
    parser.add_argument('--compositor', choices=('gamescope', 'niri', 'current'))
    parser.add_argument('--binary', type=Path, help='Reuse a capture build')
    parser.add_argument('--script', type=Path, required=True, help='Step file (see above)')
    parser.add_argument('--file', type=Path)
    parser.add_argument('--lsp', action='store_true', help='Start the Dyn language server')
    parser.add_argument('--save', type=Path, help='Write PNGs of frames around findings here')
    parser.add_argument('--meta', type=Path, help='Write per-frame state as JSON lines here')
    args = parser.parse_args()
    compositor = args.compositor or default_compositor()
    if compositor is None:
        raise SystemExit('no private display: install gamescope or run under a private server')
    binary = args.binary or build(args.backend)
    capture = run(binary, args.backend, args.script.read_text(), file=args.file, lsp=args.lsp, compositor=compositor)
    report = analyze(capture)
    print(json.dumps(report['summary']))
    if args.meta:
        with open(args.meta, 'w') as output:
            for frame in capture['frames']:
                output.write(json.dumps(dict(frame=frame.index, us=frame.us, width=frame.width, height=frame.height, **frame.meta))+'\n')
    if args.save:
        indices = set()
        for name in ('revert', 'blank'):
            for entry in report['findings'][name]:
                indices.update(range(entry['frame']-1, entry['frame']+2))
        save_frames(capture, args.save, sorted(indices))


if __name__ == '__main__':
    main()
