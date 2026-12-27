#!/usr/bin/env python3
"""Production picker cache/partial-result transitions with a deterministic worker seam."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from source_patch import patched
import private_display  # hides the desktop display; see tests/private_display.py
ROOT=Path(__file__).resolve().parents[1]
source=Path(os.environ.get('DNA_PICKER_SOURCE',ROOT/'src'))
BASE='''#raw
use fuzzy "core/text/fuzzy"
use "./buffer"
use platform "./platform"
struct RegionSlab { mem: region }
fn slab_release(slab: *RegionSlab) { dropped := #take(&slab.mem); _ = dropped }
struct Entry {name:[512]u8,length:usize,directory:bool}
enum Panel {None,Open,SaveAs}
enum ResourceKind {None,Themes,Layouts,Settings,Recovery,TaskOutput,Languages,VcsStatus,Diagnostics,Jumps}
struct Resource {kind:ResourceKind,fonts:bool}
struct Prompt {panel:Panel,text:[4096]u8,length:usize}
struct PickerState {worker:rawptr,generation,refresh_due:u64,pending,watching,watch_fallback:bool,index:*PickerIndex,slab:RegionSlab,received_count:usize}
struct App {completion:CompletionState,picker_state:PickerState,resource_state:Resource,prompt_state:Prompt}
submits:usize=0
probe_status:i32=0
probe_count:usize=0
probe_flags:u32=0
fn picker_native_open()rawptr{return #cast(rawptr,1)}
fn picker_native_submit(worker:rawptr,root:*const u8)u64{submits+=1;return #cast(u64,submits)}
fn picker_native_poll(worker:rawptr,generation:u64,count:*usize,visited:*usize,flags:*u32)i32{count.*=probe_count;visited.*=probe_count;flags.*=probe_flags;return probe_status}
fn picker_native_row(worker:rawptr,generation:u64,index:usize,output:*u8,capacity:usize)usize{output.*='a'+#cast(u8,index);return 1}
fn picker_native_rows(worker:rawptr,generation:u64,start_index:usize,max_count:usize,names_out:*u8,names_capacity:usize,names_used_out:*usize,offsets_out:*usize,dest_base:usize)usize{used:usize=0;taken:usize=0;out_b:=#slice(names_out,names_capacity);out_o:=#slice(offsets_out,max_count);for i in 0..max_count{if used+2>names_capacity{break};out_o[i]=dest_base+used;out_b[used]='a'+#cast(u8,start_index+i);out_b[used+1]=0;used+=2;taken+=1};names_used_out.*=used;return taken}
fn picker_native_changed(worker:rawptr)i32{return 0}
fn picker_native_close(worker:rawptr){}
fn language_manager_refresh(app:*App){}
fn task_refresh(app:*App){}
fn vcs_status_refresh(app:*App){}
fn picker_target_refresh(app:*App){}
fn font_refresh(app:*App){}
fn picker_open_paths(app:*App,directory:[]const u8,out:[][]const u8)usize{return 0}
fn line_hash(text:[]const u8)u64{h:u64=14695981039346656037;for b in text{h=(h^#cast(u64,b))*1099511628211};return h}
fn lower(byte:u8)u8{return byte}
fn contains(text:[]const u8,query:[]const u8)bool{if query.len>text.len{return false} for at in 0..(text.len-query.len+1){if buffer.equal(text[at..at+query.len],query){return true}}return false}
fn copy_text(output:[]u8,text:[]const u8)usize{for at in 0..text.len{output[at]=text[at]}if text.len<output.len{output[text.len]=0}return text.len}
fn expand_home(path:[]const u8,output:[]u8)[]const u8{return path}
'''
CHECK='''fn main(){
 names:[65536]u8
 offsets:[2048]usize
 index:=PickerIndex{names:names[..],offsets:offsets[..]}
 app:=App{}
 app.prompt_state.panel=Panel.Open
 app.picker_state.index=&index
 completion_refresh(&app)
 if !app.picker_state.pending || app.completion.count!=0 {#panic("cold submit stays asynchronous")}
 probe_count=3;probe_status=1
 _=picker_index_tick(&app)
 if app.completion.count!=3 || app.picker_state.pending {#panic("completed rows imported")}
 app.prompt_state.panel=Panel.None
 _=picker_index_tick(&app)
 probe_status=0
 app.prompt_state.panel=Panel.Open
 completion_refresh(&app)
 if app.completion.count!=3 || !app.picker_state.pending {#panic("same-root reopen must show cached rows before worker ready")}
 // A cold partial snapshot becomes visible while indexing continues.
 index.count=0;app.picker_state.received_count=0
 probe_count=2;probe_status=2
 if !picker_index_tick(&app) || app.completion.count!=2 || !app.picker_state.pending {#panic("cold partial snapshot stays pending and visible")}
 if picker_index_tick(&app) {#panic("unchanged partial snapshot causes no refresh")}
 probe_count=4;probe_status=1
 if !picker_index_tick(&app) || app.completion.count!=4 || app.picker_state.pending {#panic("final snapshot replaces partial")}
 // A refresh keeps the complete cached list until a full new snapshot exists.
 picker_index_submit(&app)
 probe_count=2;probe_status=2
 if picker_index_tick(&app) || app.completion.count!=4 || !app.picker_state.pending {#panic("warm refresh must not shrink cached list")}
 probe_count=1;probe_status=1
 if !picker_index_tick(&app) || app.completion.count!=1 {#panic("refresh may remove deleted rows")}
 app.prompt_state.text[0]='x';app.prompt_state.text[1]='/'
 app.prompt_state.length=2;probe_status=0
 completion_refresh(&app)
 if app.completion.count!=0 || !app.picker_state.pending {#panic("different root never exposes cached paths")}
 probe_count=0;probe_status=1;probe_flags=2
 if !picker_index_tick(&app) || !app.completion.error || app.picker_state.pending {#panic("unreadable root finishes with an error")}
 picker_index_submit(&app)
 probe_status=-1
 if picker_index_tick(&app) || app.picker_state.pending || app.completion.count!=0 {#panic("stale generation cannot restore old rows")}
}'''
with tempfile.TemporaryDirectory(prefix='dna-picker-state-',dir=ROOT/'build') as d:
 stage=Path(d)
 (stage/'buffer').mkdir();(stage/'buffer/buffer.dyn').write_text('pub fn equal(a:[]const u8,b:[]const u8)bool{if a.len!=b.len{return false}\nfor i in 0..a.len{if a[i]!=b[i]{return false}}\nreturn true}\n')
 (stage/'platform').mkdir();(stage/'platform/platform.dyn').write_text('pub fn ticks()u64{return 100}\n')
 completion=(source/'completion.dyn').read_text()
 completion=completion[:completion.index('fn complete_path(')]
 start=completion.index('fn expand_home(');end=completion.index('// Bounded, cached',start)
 completion=completion[:start]+completion[end:]
 index=(source/'picker_index.dyn').read_text();index=index[index.index('fn picker_index_submit('):]
 helpers=(source/'text_helpers.dyn').read_text();start=helpers.index('fn path_leaf_start(');index+='\n'+helpers[start:helpers.index('\n}\n',start)+3]
 (stage/'main.dyn').write_text('\n'.join((patched(BASE, ';', '\n'),completion,index,patched(CHECK, ';', '\n'))).replace('}for','}\nfor').replace('}return','}\nreturn').replace('} for','}\nfor').replace('}if','}\nif'))
 (ROOT/'build/picker-probe-source.dyn').write_text((stage/'main.dyn').read_text())
 for mode in ('debug','release'):
  binary=stage/'probe'
  subprocess.run(['python3',str(ROOT/'scripts/compile.py'),os.environ.get('DYN','dyn'),'build',str(stage),'--'+mode,'--output',str(binary)],check=True)
  subprocess.run([str(binary)],check=True)
print('PASS picker responsiveness: immediate same-root cache, cold partial publication, no redundant refresh, complete warm refresh, root isolation (debug/release)')
