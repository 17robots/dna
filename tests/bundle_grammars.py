#!/usr/bin/env python3
"""Unit tests for optional pre-compiled core grammar bundling in scripts/bundle_grammars.py."""
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from bundle_grammars import CORE_GRAMMARS, bundle_core_grammars


def main():
    assert 'dyn' in CORE_GRAMMARS and 'rust' in CORE_GRAMMARS and 'python' in CORE_GRAMMARS

    with tempfile.TemporaryDirectory(prefix='dna-bundle-grammars-') as tmp:
        base = Path(tmp)
        empty_root = base / 'empty_root'
        empty_prefix = base / 'empty_prefix'
        dest = base / 'dest1'

        # Offline / no pre-compiled grammars present: succeeds cleanly with empty list.
        bundled = bundle_core_grammars(empty_root, empty_prefix, dest, allow_offline=True)
        assert bundled == [], f'expected empty list when no grammars present, got {bundled}'
        assert not dest.exists()

        # Present pre-compiled grammars (both flat and versioned/current layouts) bundle cleanly.
        source = base / 'grammars'
        dyn_dir = source / 'dyn'
        dyn_dir.mkdir(parents=True)
        (dyn_dir / 'parser.so').write_bytes(b'fake-dyn-so')
        (dyn_dir / 'highlights.scm').write_text('(identifier) @variable\n', encoding='utf-8')
        (dyn_dir / 'extensions').write_text('dyn\n', encoding='utf-8')

        rust_ver = source / 'rust/v1'
        rust_ver.mkdir(parents=True)
        (rust_ver / 'parser.so').write_bytes(b'fake-rust-so')
        (rust_ver / 'highlights.scm').write_text('(identifier) @variable\n', encoding='utf-8')
        (source / 'rust/current').symlink_to('v1')

        # Incomplete grammar (missing highlights.scm) must be skipped.
        broken = source / 'go'
        broken.mkdir(parents=True)
        (broken / 'parser.so').write_bytes(b'no-highlights')

        dest2 = base / 'dest2'
        bundled2 = bundle_core_grammars(empty_root, empty_prefix, dest2, grammars_dir=source)
        assert bundled2 == ['dyn', 'rust'], f'unexpected bundled grammars: {bundled2}'
        assert (dest2 / 'dyn/parser.so').read_bytes() == b'fake-dyn-so'
        assert (dest2 / 'rust/parser.so').read_bytes() == b'fake-rust-so'
        assert not (dest2 / 'go').exists()

        # DNA_BUNDLE_GRAMMARS=0 disables bundling.
        prev = os.environ.get('DNA_BUNDLE_GRAMMARS')
        os.environ['DNA_BUNDLE_GRAMMARS'] = '0'
        try:
            dest3 = base / 'dest3'
            bundled3 = bundle_core_grammars(empty_root, empty_prefix, dest3, grammars_dir=source)
            assert bundled3 == []
            assert not dest3.exists()
        finally:
            if prev is None:
                os.environ.pop('DNA_BUNDLE_GRAMMARS', None)
            else:
                os.environ['DNA_BUNDLE_GRAMMARS'] = prev

    print('PASS bundle_grammars')


if __name__ == '__main__':
    main()
