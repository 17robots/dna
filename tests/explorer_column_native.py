#!/usr/bin/env python3
"""Native editable explorer column layout and hit tests."""
import os
from pathlib import Path
import shutil,subprocess,sys,tempfile
from native_gpu_probe import install as gpu_probe
from source_patch import patched
import private_display  # hides the desktop display; see tests/private_display.py
if not private_display.available():
    print('SKIP explorer_column_native: native windows need a private display; see tests/private_display.py')
    raise SystemExit(0)
ROOT=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='dna-explorer-column-native-',dir=ROOT/'build') as temporary:
    work=Path(temporary);stage=work/'src';shutil.copytree(ROOT/'src',stage)
    shutil.copyfile(ROOT/'tests/editor/explorer_column_motion_smoke.dyn',stage/'explorer_column_motion_smoke.dyn')
    platform=stage/'platform/platform.dyn';s=patched(platform.read_text(), 'pub fn ticks() u64 {\n  return native_ticks()\n}', 'pub fn ticks()u64{return popup_probe_now}')
    s+='\nthread_local popup_probe_now:u64=1000\npub fn popup_probe_time(now:u64){popup_probe_now=now}\n';platform.write_text(s)
    gui=stage/'platform/gui.dyn';s=gui.read_text();start=s.index('fn gui_present(');end=s.index('\nfn gui_scale(',start)
    s=s[:start]+'fn gui_present(renderer:rawptr)bool{return true}\n'+s[end:]
    s+='''\npub fn popup_probe_pixels()[]const u8{return native_gui.surface.pixels}
pub fn popup_probe_resize(width,height:i32){native_gui.window.width=width
 native_gui.window.height=height
 if !native_resize(){#panic("popup motion resize")}}
''';gui.write_text(gpu_probe(s))
    (stage/'startup_probe.dyn').write_text('''fn startup_probe(app:*App,typography:*Typography,renderer:rawptr,window:rawptr,input_storage:[]u8){
 explorer_column_motion_smoke(app,typography,renderer,window,ExplorerColumnProbe{time:platform.popup_probe_time,resize:platform.popup_probe_resize})
}
fn finish_probe(app:*App){}
''')
    # The probe owns the clock and presents nothing: motion follows its clock,
    # not window-system frame signals (DNA_FRAME_SIGNAL=0).
    env=dict(os.environ,DYN_EDITOR_SMOKE='1',DNA_FRAME_SIGNAL='0',DNA_DEFAULT_SERVERS='0',DNA_RECOVERY='0',DNA_CONFIG=str(work/'missing.toml'),XDG_CONFIG_HOME=str(work/'config'),XDG_STATE_HOME=str(work/'state'))
    for mode in os.environ.get('DNA_SMOKE_MODES','debug release').split():
        binary=work/'editor'
        subprocess.run([sys.executable,str(ROOT/'scripts/build_native.py'),'--source',str(stage),'--mode',mode,'--output',str(binary)],check=True,stdout=subprocess.DEVNULL)
        subprocess.run([str(binary)],env=env,check=True,timeout=30)
        print(f'PASS native explorer column motion ({mode}): anchored parents, rightmost growth with/without preview, retiring pane, hits and immediate input',flush=True)
