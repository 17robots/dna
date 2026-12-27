#!/usr/bin/env python3
"""Verify unchanged native syntax ink survives edits while parsing is pending."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from native_gpu_probe import install as gpu_probe
import private_display  # hides the desktop display; see tests/private_display.py
if not private_display.available():
    print('SKIP native_syntax_pending_frames: native windows need a private display; see tests/private_display.py')
    raise SystemExit(0)
ROOT=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='dna-syntax-frames-',dir=ROOT/'build') as temporary:
    work=Path(temporary);stage=work/'src';shutil.copytree(ROOT/'src',stage)
    for name in ('smoke_raw.dyn','native_typing_frame_smoke.dyn','native_syntax_pending_frame_smoke.dyn'):
        shutil.copyfile(ROOT/'tests/editor'/name,stage/name)
    gui=stage/'platform/gui.dyn';source=gui.read_text()
    begin=source.index('fn gui_present(');end=source.index('\nfn gui_scale(',begin)
    source=source[:begin]+'fn gui_present(renderer:rawptr)bool{return true}\n'+source[end:]
    source+='''\npub fn typing_probe_pixels() []const u8 {return native_gui.surface.pixels}
pub fn typing_probe_resize(width,height:i32) {
 native_gui.window.width=width
 native_gui.window.height=height
 if !native_resize() {#panic("syntax frame resize")}
}
'''
    gui.write_text(gpu_probe(source))
    (stage/'startup_probe.dyn').write_text('''fn startup_probe(app:*App,typography:*Typography,renderer:rawptr,window:rawptr,input_storage:[]u8){
 native_syntax_pending_frame_smoke(app,typography,renderer,window,NativeTypingFrameProbe{pixels:platform.typing_probe_pixels,resize:platform.typing_probe_resize})
}
fn finish_probe(app:*App){}
''')
    env=dict(os.environ,DYN_EDITOR_SMOKE='1',DNA_DEFAULT_SERVERS='0',DNA_RECOVERY='0',DNA_CONFIG=str(work/'missing.toml'),XDG_CONFIG_HOME=str(work/'config'),XDG_STATE_HOME=str(work/'state'))
    for mode in os.environ.get('DNA_SMOKE_MODES','debug release').split():
        binary=work/'editor'
        subprocess.run([sys.executable,str(ROOT/'scripts/build_native.py'),'--source',str(stage),'--mode',mode,'--output',str(binary)],check=True,stdout=subprocess.DEVNULL)
        subprocess.run([str(binary)],env=env,check=True,timeout=90)
        print(f'PASS pending native syntax framebuffer ({mode}): unchanged prefix/suffix color, inserted bytes plain, expired journal fallback, completed parse and shared-UTF8-prefix undo/redo',flush=True)
