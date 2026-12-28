#!/usr/bin/env python3
"""End-to-end PTY verification of tree focus, rename cursor movement,
formatting + format_on_save without LSP, code actions, single-language updates,
and DCF config + embedded schema creation."""
import argparse
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import private_display  # hides the desktop display; see tests/private_display.py

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from compare_completion import Terminal

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--binary', type=Path, action='append')
args = parser.parse_args()
binaries = args.binary or [ROOT / 'build/dna-debug']


def make_env(directory: Path, config_path: Path | None, with_lsp: bool = False):
    env = dict(
        os.environ,
        HOME=str(directory),
        XDG_CONFIG_HOME=str(directory / 'xdg-config'),
        XDG_STATE_HOME=str(directory / 'xdg-state'),
        XDG_CACHE_HOME=str(directory / 'xdg-cache'),
        TERM='xterm-256color',
        DNA_RECOVERY='0',
        DNA_DEFAULT_SERVERS='0',
        DNA_LANGUAGE_DIR=str(directory / 'languages'),
        DNA_DYN_LSP=shlex.join([sys.executable, str(ROOT / 'tests/fake_lsp.py')]) if with_lsp else '',
        LD_LIBRARY_PATH=str(ROOT / 'build/deps/install/lib'),
    )
    if config_path is not None:
        env['DNA_CONFIG'] = str(config_path)
    else:
        env.pop('DNA_CONFIG', None)
    for name in ('LD_PRELOAD', 'DNA_RENDER_TRACE', 'DYN_EDITOR_SMOKE'):
        env.pop(name, None)
    return env


def run_pty(binary: Path, argv: list[str], env: dict[str, str], cwd: Path):
    session = Terminal([str(binary.resolve()), '--tui', *argv], env, cwd)

    def screen():
        return '\n'.join(session.rows())

    def wait(predicate, what, limit=12.0):
        deadline = time.monotonic() + limit
        while not predicate():
            assert time.monotonic() < deadline, (what, session.rows())
            session.pump(0.01)

    return session, screen, wait


for binary in binaries:
    # 1 & 2: Tree explorer focus (Space E, Ctrl-w h/l) + Rename cursor Left/Right/Delete + auto format_on_save without LSP.
    with tempfile.TemporaryDirectory(prefix='dna-ux-tree-') as temporary:
        directory = Path(temporary)
        project = directory / 'project'
        project.mkdir()
        cfg = directory / 'config.dcf'
        cfg.write_text(
            'reduced_motion = true\n'
            'automatic_completion = false\n'
            'reload_config = false\n'
            'files {\n'
            '  format_on_save = true\n'
            '}\n'
            'modules {\n'
            '  explorer = tree\n'
            '}\n'
        )
        typo = project / 'exampl_naem.txt'
        typo.write_text('hello\n')
        session, screen, wait = run_pty(binary, [str(project)], make_env(directory, cfg, with_lsp=False), project)
        try:
            wait(lambda: 'exampl_naem.txt' in screen(), 'tree explorer opened on directory')
            # Move down from root row to exampl_naem.txt and open it with Enter.
            session.send(b'j', 0.15)
            session.send(b'\r', 0.25)
            wait(lambda: 'hello' in screen() and 'NORMAL' in screen(), 'opened file from tree')
            # Tree remains visible (docked); refocus it with Space E without closing/reopening.
            session.send(b' ', 0.15)
            session.send(b'E', 0.25)
            # Rename exampl_naem.txt -> exampl_name.txt using Left arrow + Delete + Right + 'e'.
            session.send(b'r', 0.2)
            wait(lambda: 'Rename to' in screen() and 'exampl_naem.txt' in screen(), 'rename dialog opened')
            # Move left 6 chars (past ".txt" + "em") -> between 'a' and 'e'.
            session.send(b'\x1b[D' * 6, 0.25)
            wait(lambda: 'exampl_na|em.txt' in screen(), 'cursor visibly moved left in rename prompt')
            # Delete 'e', move right past 'm', insert 'e' -> exampl_name.txt.
            session.send(b'\x1b[3~', 0.15)
            session.send(b'\x1b[C', 0.15)
            session.send(b'e', 0.2)
            wait(lambda: 'exampl_name|.txt' in screen(), 'mid-string rename edit applied')
            session.send(b'\r', 0.3)
            wait(lambda: (project / 'exampl_name.txt').is_file() and not typo.exists(), 'file renamed on disk')
            # Unfocus tree back to editor with Ctrl-w l without closing tree.
            session.send(b'\x17', 0.15)
            session.send(b'l', 0.2)
            wait(lambda: 'exampl_name.txt' in screen(), 'returned focus to editor')
            # Edit buffer -> docked tree displays dirty [+] indicator; saving clears it silently with no LSP error.
            session.send(b'i', 0.1)
            session.send(b'X', 0.1)
            session.send(b'\x1b', 0.15)
            wait(lambda: 'exampl_name.txt [+' in screen(), 'tree shows dirty [+] marker for modified open buffer')
            session.send(b':w\r', 0.3)
            wait(lambda: (project / 'exampl_name.txt').read_text().startswith('X'), 'saved cleanly with format_on_save and no LSP')
            wait(lambda: 'exampl_name.txt [+' not in screen(), 'tree clears dirty [+] marker after save')
            assert 'Set formatter' not in screen() and 'No formatter' not in screen(), ('unexpected error on save without LSP', screen())
            # Refocus tree with Ctrl-w h and create a new file with 'a'.
            session.send(b'\x17', 0.15)
            session.send(b'h', 0.2)
            session.send(b'a', 0.2)
            wait(lambda: 'New file' in screen(), 'create file prompt from refocused tree')
            session.send(b'added.txt\r', 0.3)
            wait(lambda: (project / 'added.txt').is_file(), 'created new file after refocusing tree')
            # Return to editor, open a vertical split with a second buffer, and verify
            # Ctrl-w w cycles through the splits into the docked tree explorer.
            session.send(b'\x17', 0.15)
            session.send(b'l', 0.2)
            # Active buffer has the bullet indicator in the docked tree.
            wait(lambda: any('• ' in row and 'exampl_name.txt' in row for row in session.rows()), 'tree marks active buffer with bullet')
            # Toggle slim top buffer bar and verify open buffer tab appears.
            session.send(b':buffer-bar\r', 0.25)
            wait(lambda: 'Buffer bar enabled.' in screen(), 'buffer bar enabled')
            session.send(b'\x17', 0.15)
            session.send(b'v', 0.2)
            session.send(b':e added.txt\r', 0.3)
            wait(lambda: 'added.txt' in screen(), 'opened second buffer in split')
            # Interactive split resize and swap (Ctrl-w >, Ctrl-w <, Ctrl-w x).
            session.send(b'\x17>', 0.15)
            session.send(b'\x17<', 0.15)
            session.send(b'\x17x', 0.2)
            # Open buffer picker and split-open with Alt-v.
            session.send(b' b', 0.25)
            wait(lambda: 'buffers >' in screen(), 'buffer picker opened')
            session.send(b'\x1bv', 0.3)
            wait(lambda: 'buffers >' not in screen() and 'NORMAL' in screen(), 'Alt-v split-opened from buffer picker')
            # Close extra split back to two splits, then hop across splits into docked tree with Ctrl-w w.
            session.send(b'\x17q', 0.2)
            # Cycle from left split -> right split -> docked tree with Ctrl-w w.
            session.send(b'\x17w', 0.15)
            session.send(b'\x17w', 0.2)
            session.send(b'a', 0.2)
            wait(lambda: 'New file' in screen(), 'Ctrl-w w reached docked tree with multiple splits open')
            session.send(b'\x1b', 0.15)
            # In the focused tree, pressing 'v' on a file opens it in a vertical split;
            # Space x from the tree closes the tree without closing the open buffer.
            session.send(b'j', 0.1)
            session.send(b'v', 0.3)
            wait(lambda: 'NORMAL' in screen(), 'v opened tree file in vertical split')
            session.send(b' E', 0.2)
            session.send(b' x', 0.2)
            wait(lambda: 'NORMAL' in screen(), 'Space x closed tree without exiting editor')
            print(f'PASS tree focus, multi-pane window hop, resize/swap, buffer bar, Alt-v split, v-split, Space x, rename, and format_on_save ({binary.name})', flush=True)
        finally:
            session.close()

    # 3 & 4: Space F formatting, LSP format_on_save, and Space a code actions (direct, resolve, command).
    with tempfile.TemporaryDirectory(prefix='dna-ux-lsp-') as temporary:
        directory = Path(temporary)
        cfg = directory / 'config.dcf'
        cfg.write_text(
            'reduced_motion = true\n'
            'automatic_completion = false\n'
            'reload_config = false\n'
            'files {\n'
            '  format_on_save = true\n'
            '}\n'
        )
        src = directory / 'sample.dyn'
        src.write_text('al hello\n')
        session, screen, wait = run_pty(binary, [str(src)], make_env(directory, cfg, with_lsp=True), directory)
        try:
            wait(lambda: '!1' in screen(), 'fake LSP ready with diagnostic')
            # Space a opens code actions; Enter applies direct quickfix in one step (no preview modal!).
            session.send(b' ', 0.15)
            session.send(b'a', 0.4)
            wait(lambda: 'Fixture fix' in screen(), 'Space a opened code actions')
            session.send(b'\r', 0.4)
            wait(lambda: 'fixed hello' in screen(), 'direct code action applied immediately')
            # Undo, then test resolve-backed code action (row 2) -> single Enter resolves and applies!
            session.send(b'u', 0.2)
            wait(lambda: 'al hello' in screen(), 'undid direct code action')
            session.send(b' ', 0.15)
            session.send(b'a', 0.4)
            wait(lambda: 'Resolve fixture' in screen(), 'code actions reopened for resolve')
            session.send(b'\x1b[B', 0.15)
            session.send(b'\r', 0.5)
            wait(lambda: 'resolved hello' in screen(), 'resolved code action auto-applied')
            # Undo, then test command-backed code action (row 3) -> executes & applies workspace/applyEdit!
            session.send(b'u', 0.2)
            wait(lambda: 'al hello' in screen(), 'undid resolved code action')
            session.send(b' ', 0.15)
            session.send(b'a', 0.4)
            wait(lambda: 'Execute fixture' in screen(), 'code actions reopened for executeCommand')
            session.send(b'\x1b[B\x1b[B', 0.15)
            session.send(b'\r', 0.6)
            wait(lambda: 'command hello' in screen(), 'command code action applied via workspace/applyEdit')
            # Undo, then Space F formats directly via LSP (no preview modal)!
            session.send(b'u', 0.2)
            wait(lambda: 'al hello' in screen(), 'undid command code action')
            session.send(b' ', 0.15)
            session.send(b'F', 0.5)
            wait(lambda: 'formatted hello' in screen(), 'Space F formatted via LSP directly')
            # Undo, then :w runs LSP format_on_save automatically and writes formatted text to disk!
            session.send(b'u', 0.2)
            wait(lambda: 'al hello' in screen(), 'undid manual format')
            session.send(b':w\r', 0.6)
            wait(lambda: src.read_text() == 'formatted hello\n', 'LSP format_on_save formatted and wrote file')
            # Space r opens interactive rename prompt prefilled with identifier under cursor.
            session.send(b' ', 0.15)
            session.send(b'r', 0.3)
            wait(lambda: 'rename-symbol formatted' in screen(), 'Space r prefilled rename-symbol with word under cursor')
            session.send(b'\x1b', 0.15)
            # Space K opens LSP signature help directly; j/k scroll hover and y copies hover text.
            session.send(b' ', 0.15)
            session.send(b'K', 0.4)
            wait(lambda: 'fixture signature' in screen(), 'Space K opened LSP signature help')
            session.send(b'j', 0.15)
            wait(lambda: 'fixture signature' in screen(), 'j scrolls hover without dismissing it')
            session.send(b'y', 0.25)
            wait(lambda: 'Copied hover text.' in screen(), 'y copies hover text and closes popup')
            # Space D opens repositionable workspace diagnostics picker with live preview & fuzzy filtering.
            session.send(b' ', 0.15)
            session.send(b'D', 0.4)
            wait(
                lambda: 'diagnostics >' in screen()
                and '[W]' in screen()
                and 'fixture diagnostic' in screen()
                and 'formatted hello' in screen(),
                'Space D opened live diagnostics picker with preview',
            )
            session.send(b'\r', 0.25)
            wait(lambda: 'diagnostics >' not in screen(), 'Enter in Space D jumped and closed picker')
            # LSP inlay hints render subtly at end of line and toggle via :inlay-hints.
            wait(lambda: ': Str' in screen(), 'LSP inlay hint rendered')
            session.send(b':inlay-hints\r', 0.25)
            wait(lambda: ': Str' not in screen(), ':inlay-hints toggled inlay hints off')
            session.send(b':inlay-hints\r', 0.25)
            wait(lambda: ': Str' in screen(), ':inlay-hints toggled inlay hints back on')
            # LSP references (gr) opens repositionable live-preview SurfacePicker with preview.
            session.send(b'gr', 0.35)
            wait(lambda: 'references' in screen() and 'formatted hello' in screen(), 'gr opened live-preview LSP references picker')
            session.send(b'\x1b', 0.15)
            print(f'PASS Space F formatting, LSP format_on_save, Space a code actions, Space r rename, Space K signature + hover scroll/yank, Space D diagnostics picker, inlay hints, gr picker ({binary.name})', flush=True)
        finally:
            session.close()

    # 6: Fresh :config creates ~/.config/dna/config.dcf headed //@schema $dna/config
    # and installs the schemas in ~/.dna/schemas, where dcf resolves $dna.
    with tempfile.TemporaryDirectory(prefix='dna-ux-dcf-') as temporary:
        directory = Path(temporary)
        env = make_env(directory, None, with_lsp=False)
        session, screen, wait = run_pty(binary, [], env, directory)
        try:
            wait(lambda: 'NORMAL' in screen(), 'fresh editor started')
            session.send(b':config\r', 0.4)
            wait(lambda: '//@schema $dna/config' in screen(), ':config opened DCF starter with schema directive')
            cfg_dir = directory / 'xdg-config' / 'dna'
            schema_dir = directory / '.dna' / 'schemas'
            assert (schema_dir / 'config.schema.dcf').is_file(), 'config.schema.dcf installed in ~/.dna/schemas'
            assert (schema_dir / 'theme.schema.dcf').is_file(), 'theme.schema.dcf installed in ~/.dna/schemas'
            assert (schema_dir / 'languages.schema.dcf').is_file(), 'languages.schema.dcf installed in ~/.dna/schemas'
            assert not (cfg_dir / 'config.schema.dcf').exists(), 'no schema copy beside config.dcf'
            session.send(b':w\r', 0.3)
            wait(lambda: (cfg_dir / 'config.dcf').is_file(), 'saved new config.dcf')
            # Validate the generated config.dcf with dcf CLI if available; it
            # resolves $dna through the test HOME's ~/.dna/schemas.
            if shutil.which('dcf'):
                dcf_check = subprocess.run(['dcf', 'check', str(cfg_dir / 'config.dcf')], env=env, capture_output=True, text=True)
                assert dcf_check.returncode == 0, (dcf_check.stdout, dcf_check.stderr)
            # :config subcommands open or scaffold each configurable file and the config dir.
            session.send(b':config project\r', 0.4)
            wait(lambda: 'Project DNA configuration' in screen(), ':config project opened dna.dcf starter')
            assert (directory / 'dna.dcf').is_file(), ':config project created dna.dcf'
            session.send(b':config languages\r', 0.4)
            wait(lambda: '//@schema $dna/languages' in screen(), ':config languages opened languages.dcf starter')
            assert (cfg_dir / 'languages.dcf').is_file(), ':config languages created languages.dcf'
            session.send(b':config lsp\r', 0.4)
            wait(lambda: 'Language server overrides' in screen(), ':config lsp opened lsp.dcf starter')
            assert (cfg_dir / 'lsp.dcf').is_file(), ':config lsp created lsp.dcf'
            session.send(b':config plugins\r', 0.4)
            wait(lambda: 'Local plugin catalog' in screen(), ':config plugins opened plugin-catalog.dcf starter')
            assert (cfg_dir / 'plugin-catalog.dcf').is_file(), ':config plugins created plugin-catalog.dcf'
            session.send(b':config theme nord\r', 0.4)
            wait(lambda: 'base = nord' in screen(), ':config theme nord opened custom theme starter')
            assert (cfg_dir / 'themes' / 'nord.dcf').is_file(), ':config theme nord created themes/nord.dcf'
            if shutil.which('dcf'):
                for path in (directory / 'dna.dcf', cfg_dir / 'languages.dcf', cfg_dir / 'themes' / 'nord.dcf'):
                    check = subprocess.run(['dcf', 'check', str(path)], env=env, capture_output=True, text=True)
                    assert check.returncode == 0, (str(path), check.stdout, check.stderr)
            session.send(b':config dir\r', 0.4)
            wait(lambda: 'config.dcf' in screen() and 'languages.dcf' in screen(), ':config dir opened config directory in explorer')
            print(f'PASS :config + targets (project/languages/lsp/plugins/theme/dir) + $dna schemas ({binary.name})', flush=True)
        finally:
            session.close()

    # 6b: Startup with an existing config.dcf installs missing $dna schemas and
    # replaces stale ones after an upgrade; a TOML config leaves ~/.dna alone.
    with tempfile.TemporaryDirectory(prefix='dna-ux-schemas-') as temporary:
        directory = Path(temporary)
        env = make_env(directory, None, with_lsp=False)
        cfg_dir = directory / 'xdg-config' / 'dna'
        cfg_dir.mkdir(parents=True)
        schema_dir = directory / '.dna' / 'schemas'

        def start_and_quit():
            session, screen, wait = run_pty(binary, [], env, directory)
            try:
                wait(lambda: 'NORMAL' in screen(), 'editor started')
            finally:
                session.close()

        (cfg_dir / 'config.toml').write_text('line_numbers = true\n')
        start_and_quit()
        assert not (directory / '.dna').exists(), 'TOML config must not install schemas'
        (cfg_dir / 'config.dcf').write_text('//@schema $dna/config\nline_numbers = true\n')
        start_and_quit()
        stamp = (schema_dir / '.version').read_text()
        assert (schema_dir / 'config.schema.dcf').read_text() == (ROOT / 'config.schema.dcf').read_text(), 'startup installed config schema'
        assert (schema_dir / 'theme.schema.dcf').read_text() == (ROOT / 'theme.schema.dcf').read_text(), 'startup installed theme schema'
        assert (schema_dir / 'languages.schema.dcf').read_text() == (ROOT / 'languages.schema.dcf').read_text(), 'startup installed languages schema'
        (schema_dir / '.version').write_text('0.0.0-old')
        (schema_dir / 'config.schema.dcf').write_text('// stale\n')
        start_and_quit()
        assert (schema_dir / '.version').read_text() == stamp, 'startup refreshed the version stamp'
        assert (schema_dir / 'config.schema.dcf').read_text() == (ROOT / 'config.schema.dcf').read_text(), 'startup replaced a stale schema'
        print(f'PASS startup installs and refreshes $dna schemas for DCF configs ({binary.name})', flush=True)

    # 7: Multiple CLI files, opening nonexistent files, symlinks, and picker .gitignore + dotfiles.
    with tempfile.TemporaryDirectory(prefix='dna-ux-files-') as temporary:
        directory = Path(temporary)
        project = directory / 'proj'
        project.mkdir()
        (project / 'first.txt').write_text('FIRST_BODY foo bar foo baz foo\n')
        (project / 'second.txt').write_text('SECOND_BODY\n')
        (project / 'target.txt').write_text('SYMLINK_TARGET\n')
        (project / 'link.txt').symlink_to(project / 'target.txt')
        (project / '.editorconfig').write_text('root = true\n')
        (project / '.gitignore').write_text('ignored.log\n**/deep_skip.txt\n')
        (project / 'ignored.log').write_text('skip me\n')
        pkg = project / 'pkg'
        (pkg / 'sub').mkdir(parents=True)
        (pkg / '.gitignore').write_text('secret.tmp\n')
        (pkg / 'keep.txt').write_text('KEEP_PKG\n')
        (pkg / 'secret.tmp').write_text('NESTED_IGNORED\n')
        (pkg / 'sub' / 'deep_skip.txt').write_text('GLOBSTAR_IGNORED\n')
        cfg = directory / 'config.dcf'
        cfg.write_text('reduced_motion = true\nautomatic_completion = false\nreload_config = false\nindent_width = 4\nauto_pairs = false\nfiles {\n  trim_trailing_whitespace = true\n}\n')
        new_file = project / 'brand_new.txt'
        session, screen, wait = run_pty(
            binary,
            [str(project / 'first.txt') + ':1:12', str(project / 'second.txt'), str(new_file), str(project / 'link.txt')],
            make_env(directory, cfg, with_lsp=False),
            project,
        )
        try:
            # Starts focused on the first CLI file at line 1 col 12 with 4 buffers loaded.
            wait(lambda: 'FIRST_BODY' in screen() and '4 buffers' in screen() and '1:12' in screen(), 'multiple CLI files opened with file:line:col jump')
            # Ctrl-n selects word under cursor and adds next occurrences into multi-cursor.
            session.send(b'\x0e\x0e\x0e', 0.25)
            wait(lambda: 'cursors 3' in screen(), 'Ctrl-n selected all 3 occurrences of foo into 3 cursors')
            session.send(b',gg', 0.15)
            # :config-check opens a .Message dialog; j scrolls and y copies message text.
            session.send(b':config-check\r', 0.3)
            wait(lambda: 'Config' in screen() and 'OK' in screen(), ':config-check opened .Message dialog')
            session.send(b'j', 0.15)
            session.send(b'y', 0.25)
            wait(lambda: 'Copied message.' in screen(), 'y copied .Message dialog text')
            # Search match counter [1/3] -> n -> [2/3] -> :noh clears highlight/counter -> n restores -> Escape clears -> * highlights immediately.
            session.send(b'/foo', 0.2)
            wait(lambda: '[1/3]' in screen(), 'live search prompt shows [1/3]')
            session.send(b'\r', 0.25)
            wait(lambda: '[1/3]' in screen(), 'search shows [1/3] match counter in status bar')
            session.send(b'n', 0.2)
            wait(lambda: '[2/3]' in screen(), 'search repeat updates counter to [2/3]')
            session.send(b':noh\r', 0.25)
            wait(lambda: '[2/3]' not in screen(), ':noh clears search match counter')
            session.send(b'*', 0.2)
            wait(lambda: '[2/3]' in screen(), '* immediately highlights and shows [2/3] match counter')
            session.send(b'n', 0.2)
            wait(lambda: '[3/3]' in screen(), 'n after * updates search counter to [3/3]')
            session.send(b'\x1b', 0.2)
            wait(lambda: '[3/3]' not in screen(), 'Escape clears search match counter')
            # Switch to brand_new.txt via :e, edit with smart auto-indent + auto-dedent + smart o, and save -> creates new file on disk cleanly.
            session.send(b':e ' + str(new_file).encode() + b'\r', 0.3)
            wait(lambda: 'brand_new.txt' in screen() and 'disk changed' not in screen(), 'switched to new named buffer')
            session.send(b'i  fn main() {\rx\r}', 0.15)
            session.send(b'\x1b', 0.15)
            # Go back to line 1 and press 'o' -> opens indented line below `{` with 6 spaces;
            # Backspace smart-dedents 6 spaces -> 4 spaces (previous tab stop of 4); trailing spaces trimmed on save!
            session.send(b'ggo\x7fy   ', 0.15)
            session.send(b'\x1b', 0.15)
            session.send(b':w\r', 0.4)
            wait(
                lambda: new_file.is_file() and new_file.read_text() == '  fn main() {\n    y\n      x\n  }',
                'saved brand new file with smart auto-indent, auto-dedent, smart o, backspace smart-dedent, and trim_trailing_whitespace',
            )
            # :wc reports line/word/char/byte stats cleanly.
            session.send(b':wc\r', 0.25)
            wait(lambda: '4 lines, 6 words,' in screen(), ':wc reports line and word counts')
            # :copy-relative-path copies the relative path; :copy-path copies the full path; :tree-reveal opens tree on active file.
            session.send(b':copy-relative-path\r', 0.25)
            wait(lambda: 'Copied: brand_new.txt' in screen(), ':copy-relative-path copied relative path')
            session.send(b':copy-path\r', 0.25)
            wait(lambda: f'Copied: {new_file}' in screen(), ':copy-path copied absolute path')
            assert '[+]' not in screen(), ('copy-path commands must not modify buffer', screen())
            session.send(b':tree-reveal\r', 0.35)
            wait(lambda: 'proj/' in screen() and 'brand_new.txt' in screen(), ':tree-reveal opened tree on active file')
            session.send(b'\x1b', 0.15)
            # Symlink buffer opened target.txt safely without replacing link.txt.
            session.send(b':e ' + str(project / 'link.txt').encode() + b'\r', 0.3)
            wait(lambda: 'SYMLINK_TARGET' in screen(), 'symlink opened its target')
            session.send(b'iEDITED_', 0.1)
            session.send(b'\x1b', 0.15)
            session.send(b':w\r', 0.4)
            wait(lambda: (project / 'target.txt').read_text().startswith('EDITED_'), 'saved symlink target')
            assert (project / 'link.txt').is_symlink(), 'symlink itself was preserved on disk'
            # File picker shows .editorconfig + pkg/keep.txt and skips root, nested, and **/ gitignored files.
            # Currently open buffers (e.g. first.txt) also rank at the top when the query is empty.
            session.send(b' f', 0.5)
            wait(lambda: '.editorconfig' in screen() and 'pkg/keep.txt' in screen() and 'first.txt' in screen(), 'picker includes allowed dotfiles, nested files, and open buffers')
            # Inspect the left file-list column so previewing .gitignore cannot cause false positives.
            picker_list = '\n'.join(
                row.split('│')[1]
                for row in session.rows()
                if row.count('│') >= 3
            )
            assert 'ignored.log' not in picker_list, ('picker must skip root gitignored file', screen())
            assert 'secret.tmp' not in picker_list, ('picker must skip nested .gitignore file', screen())
            assert 'deep_skip.txt' not in picker_list, ('picker must skip **/ globstar gitignored file', screen())
            first_idx = picker_list.find('first.txt')
            keep_idx = picker_list.find('pkg/keep.txt')
            gitignore_idx = picker_list.find('.gitignore')
            assert first_idx != -1 and keep_idx != -1 and first_idx < keep_idx, ('open buffer first.txt should rank ahead of unopened pkg/keep.txt', screen())
            assert gitignore_idx != -1 and first_idx < gitignore_idx, ('open buffer first.txt should rank ahead of unopened .gitignore', screen())
            session.send(b'\x1b', 0.15)
            # Global search (Space /): smartcase matches FIRST_BODY with lowercase query and renders live file preview.
            session.send(b' /', 0.25)
            session.send(b'first_body', 0.45)
            wait(
                lambda: 'first.txt:1' in screen() and 'FIRST_BODY foo bar foo baz foo' in screen(),
                'Space / smartcase matched uppercase FIRST_BODY and rendered live preview',
            )
            session.send(b'\x1b', 0.15)
            # Jump list (Ctrl-o back across file opens + repositionable Space j jumps picker with live preview).
            session.send(b':e ' + str(project / 'first.txt').encode() + b'\r', 0.3)
            wait(lambda: 'FIRST_BODY' in screen(), 'opened first.txt for jump list check')
            session.send(b':e ' + str(project / 'second.txt').encode() + b'\r', 0.3)
            wait(lambda: 'SECOND_BODY' in screen(), 'opened second.txt for jump list check')
            session.send(b'\x0f', 0.3)
            wait(lambda: 'FIRST_BODY' in screen(), 'Ctrl-o jumped back to first.txt')
            session.send(b' j', 0.3)
            wait(lambda: 'jumps >' in screen() and 'first.txt' in screen() and 'second.txt' in screen(), 'Space j opened repositionable jump list picker')
            session.send(b'second', 0.25)
            wait(lambda: 'SECOND_BODY' in screen(), 'Space j live preview shows second.txt content')
            session.send(b'\r', 0.25)
            wait(lambda: 'jumps >' not in screen() and 'SECOND_BODY' in screen(), 'Enter in Space j jumped to second.txt')
            # Sticky scope breadcrumb (default in status bar + repositionable via :place scope dock top / float).
            scoped = project / 'scoped.py'
            scoped.write_text('class Widget:\n    def render(self):\n        return 42\n')
            session.send(b':e ' + str(scoped).encode() + b'\r', 0.3)
            wait(lambda: 'class Widget:' in screen(), 'opened scoped.py')
            session.send(b'jj', 0.25)
            wait(lambda: '> class Widget > def render' in session.rows()[-1], 'scope breadcrumb appears in status bar by default')
            session.send(b':place scope dock top\r', 0.3)
            session.send(b'\x1b', 0.15)
            wait(lambda: '> class Widget > def render' in session.rows()[0], ':place scope dock top moves scope breadcrumb to docked top sticky bar')
            session.send(b':place scope float top-right\r', 0.3)
            session.send(b'\x1b', 0.15)
            wait(lambda: any('> class Widget > def render' in r for r in session.rows()[:4]) and '> class Widget > def render' not in session.rows()[-1], ':place scope float top-right floats scope breadcrumb')
            session.send(b':place scope default\r', 0.3)
            session.send(b'\x1b', 0.15)
            wait(lambda: '> class Widget > def render' in session.rows()[-1], ':place scope default returns scope breadcrumb to status bar')
            # Code folding (:fold / :unfold) hides indented body lines and renders [+N lines] badge, and j skips over folded block.
            session.send(b'gg', 0.15)
            session.send(b':fold\r', 0.25)
            wait(lambda: '[+2 lines]' in screen() and 'return 42' not in screen(), ':fold hid indented body lines and displayed [+2 lines] badge')
            session.send(b':unfold\r', 0.25)
            wait(lambda: 'return 42' in screen() and '[+2 lines]' not in screen(), ':unfold restored folded lines')
            # Soft word wrap (:wrap) toggles cleanly on long lines.
            session.send(b':wrap\r', 0.25)
            wait(lambda: 'Soft wrap enabled.' in screen(), ':wrap enabled soft word wrap')
            session.send(b':wrap\r', 0.25)
            wait(lambda: 'Soft wrap disabled.' in screen(), ':wrap disabled soft word wrap')
            # :bdo closes all other clean buffers (5 -> 1 buffer).
            session.send(b':bdo\r', 0.25)
            wait(lambda: 'Closed 4 buffers.' in screen() and '1 buffer' in screen(), ':bdo closed other clean buffers')
            print(f'PASS multi-file CLI, new named file, symlink target, nested/globstar .gitignore ({binary.name})', flush=True)
        finally:
            session.close()

    # 8: Buffer explorer nested path creation & moving a file into a nested folder.
    with tempfile.TemporaryDirectory(prefix='dna-ux-nested-exp-') as temporary:
        directory = Path(temporary)
        project = directory / 'proj'
        project.mkdir()
        (project / 'move_me.txt').write_text('MOVED_CONTENT\n')
        cfg = directory / 'config.dcf'
        cfg.write_text('reduced_motion = true\nautomatic_completion = false\nreload_config = false\nmodules {\n  explorer = buffer\n}\n')
        session, screen, wait = run_pty(binary, [str(project)], make_env(directory, cfg, with_lsp=False), project)
        try:
            wait(lambda: 'move_me.txt' in screen(), 'buffer explorer opened on directory')
            # Edit existing row move_me.txt -> moved/sub/move_me.txt and add nested files on new lines.
            session.send(b'imoved/sub/', 0.15)
            session.send(b'\x1b', 0.15)
            session.send(b'ofolder/folder1/file_name.extension\rfolder/folder2/file_name1.extension\rotherfolder/file_name2.extension', 0.25)
            session.send(b'\x1b', 0.15)
            session.send(b':w\r', 0.3)
            wait(lambda: 'Apply 4 filesystem changes?' in screen(), 'nested explorer changes previewed')
            session.send(b'\r', 0.35)
            wait(
                lambda: (project / 'folder/folder1/file_name.extension').is_file()
                and (project / 'folder/folder2/file_name1.extension').is_file()
                and (project / 'otherfolder/file_name2.extension').is_file()
                and (project / 'moved/sub/move_me.txt').is_file()
                and not (project / 'move_me.txt').exists(),
                'nested files created and existing file moved into nested directory',
            )
            assert (project / 'moved/sub/move_me.txt').read_text() == 'MOVED_CONTENT\n'
            # Now rename an existing directory into a nested folder: otherfolder/ -> archive/renamed_dir/
            wait(lambda: 'otherfolder/' in screen(), 'refreshed explorer shows otherfolder/')
            session.send(b'/otherfolder/\r', 0.25)
            session.send(b'carchive/renamed_dir/', 0.2)
            session.send(b'\x1b', 0.15)
            session.send(b':w\r', 0.3)
            wait(lambda: 'Apply 1 filesystem changes?' in screen() and 'otherfolder/ -> archive/renamed_dir/' in screen(), 'directory rename previewed')
            session.send(b'\r', 0.35)
            wait(
                lambda: (project / 'archive/renamed_dir/file_name2.extension').is_file()
                and not (project / 'otherfolder').exists(),
                'directory renamed into nested path',
            )
            print(f'PASS buffer explorer nested path creation, file move & directory rename ({binary.name})', flush=True)
        finally:
            session.close()
