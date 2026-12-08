#!/usr/bin/env python3
"""Gutter markers for lines added, modified and deleted since the committed
file, updated as you edit and after saving; none outside a repository."""
import argparse
import os
from pathlib import Path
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
binaries = args.binary or [ROOT / 'build/dna-debug', ROOT / 'build/dna-release']
ORIGINAL = ''.join(f'line {number:02}\n' for number in range(1, 21))


def markers(rows, count):
    """Marker per file line (1-based) from the gutter: the glyph right before
    the text column."""
    found = {}
    for row in rows[:-1]:
        text = row.rstrip()
        if 'line ' not in text and 'NEW' not in text and 'CHANGED' not in text:
            continue
        number = text[:6].strip().split(' ')[0] if text[:6].strip() else ''
        if not number.isdigit():
            continue
        sign = text[6:7]
        if sign in ('▎', '▔'):
            found[text[7:].strip() or number] = sign
    return found


for binary in binaries:
    with tempfile.TemporaryDirectory(prefix='dna-git-gutter-') as temporary:
        directory = Path(temporary)
        repository = directory / 'repo'
        repository.mkdir()
        source = repository / 'notes.txt'
        source.write_text(ORIGINAL)
        git = dict(os.environ, GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@e', GIT_COMMITTER_NAME='t',
                   GIT_COMMITTER_EMAIL='t@e', HOME=str(directory))
        for command in (['init', '-q'], ['add', 'notes.txt'], ['commit', '-qm', 'first']):
            subprocess.run(['git', *command], cwd=repository, env=git, check=True)
        outside = directory / 'loose.txt'
        outside.write_text('loose\n')
        config = directory / 'config.toml'
        # Absolute numbers keep the gutter text predictable.
        config.write_text('reduced_motion = true\nreload_config = false\nrelative_numbers = false\n[modules]\nkeymap = "vim"\n')
        env = dict(git, XDG_CONFIG_HOME=str(directory / 'config'), XDG_STATE_HOME=str(directory / 'state'),
                   TERM='xterm-256color', DNA_CONFIG=str(config), DNA_RECOVERY='0', DNA_DEFAULT_SERVERS='0',
                   LD_LIBRARY_PATH=str(ROOT / 'build/deps/install/lib'))
        for name in ('LD_PRELOAD', 'DNA_RENDER_TRACE', 'DYN_EDITOR_SMOKE'):
            env.pop(name, None)
        session = Terminal([str(binary.resolve()), '--tui', str(source)], env, repository)

        def rows():
            return session.rows()

        def wait(predicate, what, limit=10):
            deadline = time.monotonic() + limit
            while not predicate():
                assert time.monotonic() < deadline, (what, rows())
                session.pump(.01)

        def gutter_sign(text):
            for row in rows()[:-1]:
                if row.rstrip().endswith(text):
                    return row[row.index(text) - 2]
            return None

        try:
            wait(lambda: any('line 01' in row for row in rows()), 'file shown')
            session.pump(.5)
            assert gutter_sign('line 05') == ' ', ('clean file has no markers', rows())
            assert '(master)' in rows()[-1] or '(main)' in rows()[-1], ('git branch badge in status bar', rows()[-1])
            # Space B shows inline git blame for the current line (copyable via y, repositionable via SurfaceHover).
            session.send(b' B', .35)
            wait(
                lambda: any('Blame notes.txt:1 (git)' in row for row in rows())
                and any('Summary: first' in row for row in rows()),
                'Space B shows git blame popup for current line',
            )
            session.send(b'y', .2)
            wait(lambda: any('Copied hover text.' in row for row in rows()), 'y copies git blame popup')
            # Modify line 3, add a line after 6, delete line 10.
            session.send(b'3G', .1)
            session.send(b'ccCHANGED\x1b', .2)
            session.send(b'6G', .1)
            session.send(b'oNEW\x1b', .2)
            session.send(b'11Gdd', .3)
            wait(lambda: gutter_sign('CHANGED') == '▎' and gutter_sign('NEW') == '▎', 'modified and added markers')
            wait(lambda: gutter_sign('line 11') == '▔', 'deletion marker on the following line')
            assert gutter_sign('line 05') == ' ' and gutter_sign('line 12') == ' ', ('unchanged lines unmarked', rows())
            # Saving keeps the markers: the comparison is with the commit.
            session.send(b':w\r', .5)
            session.pump(1)
            assert gutter_sign('CHANGED') == '▎', ('markers survive saving', rows())
            # Undoing everything clears them.
            session.send(b'uuu', .5)
            wait(lambda: gutter_sign('line 03') == ' ' and gutter_sign('line 10') == ' ', 'undo clears markers')
            # External git commit updates HEAD and clears markers automatically on next activity (without :reload), preserving zero-polling idle.
            session.send(b'3GccCOMMITTED\x1b', .25)
            wait(lambda: gutter_sign('COMMITTED') == '▎', 'modified line marked before external commit')
            # Space d opens live diff/hunk preview showing old (-) and new (+) lines.
            session.send(b' d', .3)
            wait(lambda: any('- line 03' in row for row in rows()) and any('+ COMMITTED' in row for row in rows()), 'Space d shows git hunk preview')
            session.send(b'\x1b', .15)
            # :hunk-revert reverts the hunk under the cursor back to HEAD and clears the marker.
            session.send(b':hunk-revert\r', .3)
            wait(lambda: gutter_sign('line 03') == ' ', ':hunk-revert restored line 03 and cleared marker')
            # Undo the revert so COMMITTED is back, save, verify Space G git changed-files picker, then commit externally and verify refresh.
            session.send(b'u', .2)
            wait(lambda: gutter_sign('COMMITTED') == '▎', 'undo restored COMMITTED before external commit')
            session.send(b':w\r', .4)
            (repository / 'git_added.txt').write_text('GIT_ADDED_PREVIEW\n')
            session.send(b' G', .35)
            wait(
                lambda: any('git changed >' in row for row in rows())
                and any('M  notes.txt' in row for row in rows())
                and any('?  git_added.txt' in row for row in rows()),
                'Space G lists git modified and untracked files',
            )
            session.send(b'git_added', .25)
            wait(lambda: any('GIT_ADDED_PREVIEW' in row for row in rows()), 'Space G shows live preview of selected git file')
            session.send(b'\r', .3)
            wait(lambda: any(row.rstrip().endswith('GIT_ADDED_PREVIEW') for row in rows()), 'Enter in Space G opens selected git file')
            session.send(b':bp\r', .25)
            wait(lambda: any('COMMITTED' in row for row in rows()), 'switched back to notes.txt')
            (repository / 'git_added.txt').unlink()
            subprocess.run(['git', 'add', 'notes.txt'], cwd=repository, env=git, check=True)
            subprocess.run(['git', 'commit', '-qm', 'second'], cwd=repository, env=git, check=True)
            time.sleep(1.6)
            session.send(b'j', .2)
            wait(lambda: gutter_sign('COMMITTED') == ' ', 'external git commit clears gutter markers on activity', limit=6)
            # A file outside any repository has none.
            session.send(b':e ' + str(outside).encode() + b'\r', .5)
            wait(lambda: any(row.rstrip().endswith('loose') for row in rows()), 'loose file shown')
            session.send(b'ggOEXTRA\x1b', .5)
            session.pump(.5)
            assert gutter_sign('EXTRA') == ' ', ('no markers outside a repository', rows())
            print(f'PASS git gutter: added, modified, deleted, after save, undo, outside a repository ({binary.name})', flush=True)
        finally:
            session.close()

    if shutil.which('jj'):
        with tempfile.TemporaryDirectory(prefix='dna-jj-gutter-') as temporary:
            directory = Path(temporary)
            repository = directory / 'jjrepo'
            repository.mkdir()
            jj_env = dict(os.environ, HOME=str(directory), JJ_USER='t', JJ_EMAIL='t@e')
            subprocess.run(['jj', 'git', 'init', '--no-colocate'], cwd=repository, env=jj_env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            source = repository / 'notes.txt'
            source.write_text(ORIGINAL)
            subprocess.run(['jj', 'commit', '-m', 'first'], cwd=repository, env=jj_env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            config = directory / 'config.toml'
            config.write_text('reduced_motion = true\nreload_config = false\nrelative_numbers = false\n[modules]\nkeymap = "vim"\n')
            env = dict(jj_env, XDG_CONFIG_HOME=str(directory / 'config'), XDG_STATE_HOME=str(directory / 'state'),
                       TERM='xterm-256color', DNA_CONFIG=str(config), DNA_RECOVERY='0', DNA_DEFAULT_SERVERS='0',
                       LD_LIBRARY_PATH=str(ROOT / 'build/deps/install/lib'))
            for name in ('LD_PRELOAD', 'DNA_RENDER_TRACE', 'DYN_EDITOR_SMOKE'):
                env.pop(name, None)
            session = Terminal([str(binary.resolve()), '--tui', str(source)], env, repository)

            def rows():
                return session.rows()

            def wait(predicate, what, limit=10):
                deadline = time.monotonic() + limit
                while not predicate():
                    assert time.monotonic() < deadline, (what, rows())
                    session.pump(.01)

            def gutter_sign(text):
                for row in rows()[:-1]:
                    if row.rstrip().endswith(text):
                        return row[row.index(text) - 2]
                return None

            try:
                wait(lambda: any('line 01' in row for row in rows()), 'jj file shown')
                session.pump(.5)
                assert gutter_sign('line 05') == ' ', ('clean jj file has no markers', rows())
                assert '(jj)' in rows()[-1], ('jj badge in status bar', rows()[-1])
                # Space B shows inline jj file annotate blame for the current line.
                session.send(b' B', .35)
                wait(
                    lambda: any('Blame notes.txt:1 (jj)' in row for row in rows())
                    and any('Change:' in row for row in rows()),
                    'Space B shows jj blame popup for current line',
                )
                session.send(b'\x1b', .15)
                session.send(b'3GccJJ_CHANGED\x1b', .25)
                wait(lambda: gutter_sign('JJ_CHANGED') == '▎', 'jj modified line marked')
                # Space d previews hunk against @-, and pressing r inside the diff popup reverts it directly.
                session.send(b' d', .3)
                wait(lambda: any('@- vs buffer' in row for row in rows()) and any('- line 03' in row for row in rows()) and any('+ JJ_CHANGED' in row for row in rows()) and any('r revert' in row for row in rows()), 'Space d shows jj hunk preview with r revert hint')
                session.send(b'r', .3)
                wait(lambda: gutter_sign('line 03') == ' ', 'r inside Space d diff popup reverted jj hunk')
                session.send(b'u', .2)
                wait(lambda: gutter_sign('JJ_CHANGED') == '▎', 'jj undo restored JJ_CHANGED')
                session.send(b':w\r', .4)
                (repository / 'jj_added.txt').write_text('JJ_ADDED_PREVIEW\n')
                session.send(b' G', .35)
                wait(
                    lambda: any('jj changed >' in row for row in rows())
                    and any('M  notes.txt' in row for row in rows())
                    and any('A  jj_added.txt' in row for row in rows()),
                    'Space G lists jj modified and added files',
                )
                session.send(b'jj_added', .25)
                wait(lambda: any('JJ_ADDED_PREVIEW' in row for row in rows()), 'Space G shows live preview of selected jj file')
                session.send(b'\r', .3)
                wait(lambda: any(row.rstrip().endswith('JJ_ADDED_PREVIEW') for row in rows()), 'Enter in Space G opens selected jj file')
                session.send(b':bp\r', .25)
                wait(lambda: any('JJ_CHANGED' in row for row in rows()), 'switched back to jj notes.txt')
                (repository / 'jj_added.txt').unlink()
                subprocess.run(['jj', 'commit', '-m', 'second'], cwd=repository, env=jj_env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                time.sleep(1.6)
                session.send(b'j', .2)
                wait(lambda: gutter_sign('JJ_CHANGED') == ' ', 'external jj commit clears gutter markers on activity', limit=6)
                print(f'PASS jj gutter: modified, external jj commit refresh ({binary.name})', flush=True)
            finally:
                session.close()
