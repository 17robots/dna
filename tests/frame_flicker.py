#!/usr/bin/env python3
"""Every presented frame while typing stays steady: no blinks, no popup flashes.

Builds the frame-capture editor (tests/frame_capture.py), types into a Dyn
file against a deterministic language server, and checks each frame:
  - no screen region changes and reverts within a few frames (A->B->A),
    e.g. a diagnostic underline, problem count or status message that the
    next keystroke hides and the next publish shows again
  - diagnostics on the line being typed change visibility at most once per
    typing burst, and appear after the pause
  - an untouched line's diagnostic never disappears while typing elsewhere
  - a completion popup open for a word never closes and reopens while that
    word is typed, even when the server answers with nothing
  - no blank or largely black frames, including while the window resizes

The server publishes an error on every line just edited (like a real server
seeing an unfinished statement) and a warning on the first line, and answers
completion after 60 ms with an empty list, so the editor's buffer-word
preview is all the popup shows.

usage: tests/frame_flicker.py [--backend wayland|x11] [--source DIR]
--source checks another source tree (for example the pre-fix sources, which
must fail).
"""
import argparse
import os
from pathlib import Path
import shlex
import sys
import tempfile
import private_display  # hides the desktop display; see tests/private_display.py
import frame_capture as capture

ROOT = Path(__file__).resolve().parents[1]
SERVER = r'''
import json, sys, time
texts = {}
edited = {}
def send(message):
    body = json.dumps(dict(jsonrpc='2.0', **message)).encode()
    sys.stdout.buffer.write(b'Content-Length: %d\r\n\r\n' % len(body) + body)
    sys.stdout.buffer.flush()
def line_of(text, line, character):
    at = 0
    for _ in range(line):
        at = text.index('\n', at) + 1
    return at + character
while True:
    headers = {}
    while True:
        line = sys.stdin.buffer.readline()
        if not line:
            sys.exit()
        if line == b'\r\n':
            break
        key, value = line.decode().split(':', 1)
        headers[key.lower()] = value.strip()
    message = json.loads(sys.stdin.buffer.read(int(headers['content-length'])))
    method = message.get('method')
    params = message.get('params', {})
    ident = message.get('id')
    if method == 'initialize':
        send({'id': ident, 'result': {'capabilities': {'positionEncoding': 'utf-16', 'textDocumentSync': {'openClose': True, 'change': 2}, 'completionProvider': {'triggerCharacters': ['.']}}}})
    elif method in ('textDocument/didOpen', 'textDocument/didChange'):
        document = params['textDocument']
        uri = document['uri']
        if method.endswith('didOpen'):
            texts[uri] = document['text']
        else:
            for change in params['contentChanges']:
                if 'range' in change:
                    old = texts[uri]
                    start = line_of(old, change['range']['start']['line'], change['range']['start']['character'])
                    end = line_of(old, change['range']['end']['line'], change['range']['end']['character'])
                    texts[uri] = old[:start] + change['text'] + old[end:]
                    edited[uri] = change['range']['start']['line'] + change['text'].count('\n')
                else:
                    texts[uri] = change['text']
        lines = texts[uri].split('\n')
        diagnostics = [{'range': {'start': {'line': 0, 'character': 0}, 'end': {'line': 0, 'character': 2}}, 'severity': 2, 'message': 'fixture warning'}]
        row = edited.get(uri)
        if row is not None and row < len(lines) and lines[row].strip():
            diagnostics.append({'range': {'start': {'line': row, 'character': 0}, 'end': {'line': row, 'character': len(lines[row])}}, 'severity': 1, 'message': 'unfinished statement'})
        send({'method': 'textDocument/publishDiagnostics', 'params': {'uri': uri, 'version': document['version'], 'diagnostics': diagnostics}})
    elif method == 'textDocument/completion':
        time.sleep(0.06)
        send({'id': ident, 'result': []})
    elif ident is not None and method is not None:
        send({'id': ident, 'result': None})
'''
FIXTURE = '''// fixture: the language server warns about this line
fn main() {
  alphabet := 1
  alpha_beta := 2

  return
}
'''


def typing_script():
    script = capture.Script()
    script.wait(1500).command(':5\n').wait(300).command('A').wait(150)
    # One burst: diagnostics on this line must stay hidden until the pause.
    script.type('  total := alph', 120).wait(1200)
    # A second burst on the same line, then a pause.
    script.type('abet', 120).wait(1200)
    script.key('Escape').wait(300)
    for width, height in ((900, 600), (1000, 700), (1100, 760)):
        script.resize(width, height).wait(250)
    return script.exit()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--backend', choices=('wayland', 'x11'), default='wayland')
    parser.add_argument('--source', type=Path, help='Source tree to check instead of src')
    args = parser.parse_args()
    compositor = capture.default_compositor()
    if compositor is None:
        print('SKIP frame_flicker: needs gamescope or a private display; see tests/private_display.py')
        return
    if compositor == 'current':
        args.backend = 'wayland' if os.environ.get('WAYLAND_DISPLAY') else 'x11'
    binary = capture.build(args.backend, source=args.source, name=args.backend+('-source' if args.source else ''))
    with tempfile.TemporaryDirectory(prefix='dna-frame-flicker-', dir=ROOT/'build') as directory:
        work = Path(directory)
        (work/'server.py').write_text(SERVER)
        document = work/'main.dyn'
        document.write_text(FIXTURE)
        config = 'automatic_completion = true\ncompletion_delay_ms = 25\n'
        result = capture.run(binary, args.backend, typing_script(), file=document, lsp=True, compositor=compositor, config=config,
                             extra_env=dict(DNA_DYN_LSP=shlex.join([sys.executable, '-I', str(work/'server.py')])))
    frames = result['frames']
    assert len(frames) > 40, f'too few frames ({len(frames)}):\n'+result['log'][-3000:]
    report = capture.analyze(result)
    findings = report['findings']
    problems = []
    for entry in findings['revert']:
        problems.append(f"frame {entry['frame']}: {entry['tiles']} tiles at rows {entry['rows'][:6]} changed and reverted by frame {entry['until']} ({entry['during'].get('tail')!r})")
    for entry in findings['blank']:
        problems.append(f"frame {entry['frame']}: blank frame {entry}")
    for entry in findings['popup_gap']:
        if entry['same_word']:
            problems.append(f"completion closed and reopened within one word: frames {entry['closed']} ({entry['gap_ms']} ms)")
    # Visibility of diagnostics: the untouched warning always shows once
    # published; the edited line's error shows only after each pause.
    published = [frame for frame in frames if frame.meta.get('diagn', 0) > 0]
    assert published, 'the fixture server never published diagnostics'
    visible = [frame.meta.get('dvis', 0) for frame in published]
    if min(visible) < 1:
        problems.append('the untouched line\'s diagnostic disappeared while typing elsewhere')
    changes = sum(1 for before, after in zip(visible, visible[1:]) if before != after)
    # Two bursts on the edited line: hidden when each starts, shown after it.
    if changes > 4:
        problems.append(f'edited-line diagnostic changed visibility {changes} times over two typing bursts: {visible}')
    if max(visible) < 2:
        problems.append('the edited line\'s diagnostic never appeared after typing paused')
    sizes = {(frame.width, frame.height) for frame in frames}
    if compositor == 'gamescope' and len(sizes) < 3:
        problems.append(f'resizes did not reach the editor: {sorted(sizes)}')
    if problems:
        raise SystemExit('FAIL frame_flicker:\n  '+'\n  '.join(problems))
    print(f"PASS frame_flicker ({args.backend}, {compositor}): {len(frames)} frames over {report['summary'].get('seconds')} s; "
          f"no reverts, blanks or popup flashes; diagnostic visibility changes {changes}")


if __name__ == '__main__':
    main()
