#!/usr/bin/env python3
"""Actual LSP JSON helper regression; no editor/native adapters required."""
import json
import os
import shutil
from pathlib import Path
import subprocess
import tempfile
import private_display  # hides the desktop display; see tests/private_display.py

ROOT = Path(__file__).resolve().parents[1]
DYN = os.environ.get('DYN', str(ROOT.parent / 'dyn/compiler/build/dyn-release'))


def initializer(data):
    # An empty array needs no initializer: a declaration is already zero.
    return f' = {bytes_literal(data)}' if data else ''


def bytes_literal(value):
    return '[' + ','.join(str(byte) for byte in value) + ']'


source = (ROOT / 'src/language_server.dyn').read_text()
helpers = source[source.index('// Preflight the complete encoding'):source.index('nocopy struct LspDocument')]
fixture = '''#raw
use "core/encoding/json"
use "core/io"
use "std/thread"
use "std/sync"
use "core/parse"
use "core/math"
use buffer "./buffer"
fn raw_bytes_mut(ptr: *u8, length: usize) []u8 { return #slice(ptr, length) }
fn raw_bytes_const(ptr: *const u8, length: usize) []const u8 { return #slice(ptr, length) }
fn raw_spawn_lsp_escape(entry: fn(*LspEscapeJob), job: *LspEscapeJob, options: thread.SpawnOptions) *thread.Thread!io.IoErr in region {
  return try thread.spawn_raw(#cast(fn(rawptr), entry), #cast(rawptr, job), options)
}
''' + helpers + '''
fn same(a: []const u8, b: []const u8) bool {
  if a.len != b.len { return false }
  for index in 0..a.len { if a[index] != b[index] { return false } }
  return true
}
fn unchanged(value: []const u8) {
  for byte in value { if byte != 165 { #panic("failed encoding changed backing") } }
}
fn check_string(input: []const u8, expected: []const u8) {
  output: [1024]u8
  for index in 0..output.len { output[index] = 165 }
  for capacity in [#cast(usize, 0), expected.len - 1] {
    if lsp_json_string(output[..capacity], input).len != 0 { #panic("short output accepted") }
    unchanged(output[..])
  }
  encoded := lsp_json_string(output[..expected.len], input)
  if !same(encoded, expected) || &encoded[0] != &output[0] { #panic("string exact-fit encoding") }
  unchanged(output[expected.len..])
}
fn check_value(input: []const u8, expected: []const u8) {
  region {
    root := json.parse_borrowed_bytes(input) catch { #panic("invalid test input") }
    output: [1024]u8
    for index in 0..output.len { output[index] = 165 }
    if lsp_json_encode(output[..expected.len - 1], root).len != 0 { #panic("short nested output accepted") }
    unchanged(output[..])
    if !same(lsp_json_encode(output[..expected.len], root), expected) { #panic("nested exact-fit encoding") }
    unchanged(output[expected.len..])
  }
}
fn aliased(input: []const u8) {
  output: [128]u8
  for index in 0..output.len { output[index] = 165 }
  _ = slice.move(output[4..], input)
  saved := output
  if lsp_json_string(output[..64], output[4..4 + input.len]).len != 0 { #panic("alias accepted") }
  if !same(output[..], saved[..]) { #panic("alias modified backing") }
  if lsp_json_string(output[5..64], output[4..4 + input.len]).len != 0 || !same(output[..], saved[..]) { #panic("reverse alias") }
  value := json.Value{ kind: json.Kind.Number, text: #cast(str, output[4..4 + input.len]) }
  if lsp_json_encode(output[..64], &value).len != 0 || !same(output[..], saved[..]) { #panic("number alias") }
  value = json.Value{ kind: json.Kind.Object }
  child := json.Value{ kind: json.Kind.Null, key: #cast(str, output[4..4 + input.len]) }
  value.first = &child
  if lsp_json_encode(output[..64], &value).len != 0 || !same(output[..], saved[..]) { #panic("key alias") }
}
fn expect_write_fail(state: *LspJsonOutput, source: []const u8) {
  _ = lsp_json_write(state, source) catch { return }
  #panic("expected callback failure")
}
fn main() {
  region {
  document := buffer.allocate()
  defer buffer.release(document)
  if !buffer.load(document, "a\\\"\\\\\\n\\té😀") { #panic("document fixture") }
  expected: []const u8 = "\\\"a\\\\\\\"\\\\\\\\\\\\n\\\\té😀\\\""
  encoded: [128]u8
  if !same(lsp_json_document(encoded[..expected.len], document, 0, document.length), expected) { #panic("document JSON exact fit") }
  if lsp_json_document(encoded[..expected.len - 1], document, 0, document.length).len != 0 { #panic("document JSON short output") }
  if lsp_json_document(encoded[..0], document, 0, document.length).len != 0 { #panic("document JSON empty output") }
  // Past LspParallelEscape the encoder splits across threads; slices meet at
  // arbitrary bytes, so the result must still match the serial encoding.
  large := #alloc_many(u8, 20000003)
  pattern: [10]u8 = [97, 98, 34, 92, 10, 9, 1, 195, 169, 122]
  for index in 0..large.len { large[index] = pattern[index % 10] }
  large_document := buffer.allocate()
  defer buffer.release(large_document)
  if !buffer.load(large_document, large) { #panic("large fixture") }
  parallel := #alloc_many(u8, large.len * 6 + 2)
  serial := #alloc_many(u8, large.len * 6 + 2)
  whole := lsp_json_document(parallel, large_document, 0, large_document.length)
  serial_used: usize = 1
  serial[0] = '"'
  serial_used += lsp_escape(&serial[1], large)
  serial[serial_used] = '"'
  if whole.len == 0 || !same(whole, serial[..serial_used + 1]) { #panic("parallel document JSON") }
  if lsp_json_document(parallel[..whole.len - 1], large_document, 0, large_document.length).len != 0 { #panic("parallel short output") }
'''
strings = ['', 'plain', 'a"b\\c\n\r\t\b\f', ''.join(chr(i) for i in range(32)), 'é😀']
for index, value in enumerate(strings):
    raw = value.encode()
    expected = json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode()
    fixture += f'  string{index}: [{len(raw)}]u8{initializer(raw)}\n  expected{index}: [{len(expected)}]u8{initializer(expected)}\n  check_string(string{index}[..], expected{index}[..])\n'
for index, value in enumerate(({'outer': [None, True, False, 12, 'a\nb', {'x': 'é'}]}, [[], {}, [0, -12]], {})):
    encoded = json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode()
    fixture += f'  json{index}: [{len(encoded)}]u8{initializer(encoded)}\n  check_value(json{index}[..], json{index}[..])\n'
for index, value in enumerate((b'raw', b'\n\t', bytes([1, 2, 3]), b'"\\')):
    fixture += f'  alias{index}: [{len(value)}]u8{initializer(value)}\n  aliased(alias{index}[..])\n'
fixture += '''  output: [16]u8
  for index in 0..output.len { output[index] = 165 }
  invalid: [1]u8 = [255]
  if lsp_json_string(output[..], invalid[..]).len != 0 { #panic("invalid utf8 accepted") }
  unchanged(output[..])
  missing := json.Value{}
  if lsp_json_encode(output[..], &missing).len != 0 { #panic("missing value accepted") }
  unchanged(output[..])
  state := LspJsonOutput{ bytes: output[..2], writing: true }
  expect_write_fail(&state, "long")
  if state.used != 0 { #panic("callback partial failure") }
  unchanged(output[..])
  state.writing = false
  expect_write_fail(&state, "long")
  if state.used != 0 { #panic("count callback failure") }
  unchanged(output[..])
  node_storage: [16]u64
  node := #cast(*json.Value, &node_storage[0])
  node.* = json.Value{ kind: json.Kind.Null }
  before := node_storage
  if lsp_json_encode(#slice(#cast(*u8, node), #typeof(json.Value).size), node).len != 0 { #panic("node alias accepted") }
  for index in 0..before.len { if before[index] != node_storage[index] { #panic("node alias changed metadata") } }
  }
}
'''
with tempfile.TemporaryDirectory(prefix='dna-json-scratch-') as directory:
    stage = Path(directory)
    shutil.copytree(ROOT / 'src/buffer', stage / 'buffer')
    (stage / 'main.dyn').write_text(fixture)
    for mode in ('debug', 'release'):
        executable = stage / mode
        subprocess.run([DYN, 'build', str(stage), '--' + mode, '--output', str(executable)], check=True, timeout=120)
        result = subprocess.run([str(executable)], capture_output=True, timeout=15)
        if result.returncode or result.stdout or result.stderr:
            raise AssertionError((mode, result.returncode, result.stdout, result.stderr))
        print(f'PASS JSON scratch {mode}: exact capacity, nested values, escapes, aliases, untouched failure backing')
