#!/usr/bin/env python3
"""Check development-UI SDK preflight for installed and source layouts."""
import os
from pathlib import Path
import sys
import tempfile
import private_display  # hides the desktop display; see tests/private_display.py

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from sdk_check import require_ui_sdk, window_builder

with tempfile.TemporaryDirectory(prefix='dna-sdk-requirements-') as directory:
    work = Path(directory)
    installed = work / 'installed/bin/dyn'
    installed.parent.mkdir(parents=True)
    installed.touch()
    try:
        require_ui_sdk(installed, {})
    except SystemExit as error:
        assert 'heap/ui/box' in str(error)
        assert 'preview.49' in str(error)
        assert 'DYN_SDK=' in str(error)
    else:
        raise AssertionError('SDK without UI modules accepted')
    (work / 'installed/share/dyn/heap/ui/box').mkdir(parents=True)
    try:
        require_ui_sdk(installed, {})
    except SystemExit as error:
        assert 'vendor/window/pacing' in str(error)
    else:
        raise AssertionError('SDK without frame pacing accepted')
    (work / 'installed/share/dyn/vendor/window/pacing').mkdir(parents=True)
    require_ui_sdk(installed, {})
    source = work / 'source/build/dyn-release'
    source.parent.mkdir(parents=True)
    source.touch()
    (work / 'source/heap/ui/box').mkdir(parents=True)
    (work / 'source/vendor/window/pacing').mkdir(parents=True)
    require_ui_sdk(source, {})
    override = work / 'override/heap/ui/box'
    override.mkdir(parents=True)
    (work / 'override/vendor/window/pacing').mkdir(parents=True)
    other = work / 'other/bin/dyn'
    require_ui_sdk(other, {'DYN_SDK': str(work / 'override')})
print('PASS SDK preflight: missing UI and frame pacing diagnostics, installed/source layouts and DYN_SDK')

# The layouts below are found from the compiler; a developer's DYN_SDK
# override (a source SDK) would take precedence over them.
os.environ.pop('DYN_SDK', None)
with tempfile.TemporaryDirectory(prefix='dna-window-builder-') as directory:
    work = Path(directory)
    compiler = work / 'bin/dyn'
    installed = work / 'share/dyn/vendor/window/native/build.py'
    installed.parent.mkdir(parents=True)
    installed.touch()
    assert window_builder(compiler) == installed
    installed.unlink()
    source = work / 'vendor/window/native/build.py'
    source.parent.mkdir(parents=True)
    source.touch()
    assert window_builder(compiler) == source
print('PASS window builder: installed and source layouts')
