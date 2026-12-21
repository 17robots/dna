#!/usr/bin/env python3
"""Production LSP metadata and shadow-snapshot ownership under growth and allocator failure."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from source_patch import patched
import private_display  # hides the desktop display; see tests/private_display.py
ROOT=Path(__file__).resolve().parents[1]
DYN=str(Path(os.environ.get('DYN',ROOT.parent/'dyn/compiler/build/dyn-release')).resolve())
def function(source,name):
    start=source.index('fn '+name+'(')
    body=source.index('{',start)
    depth,end=1,body+1
    while depth:
        if source[end]=='{':depth+=1
        elif source[end]=='}':depth-=1
        end+=1
    return source[start:end]
HEADER='''use buffer "./buffer"
use host "./host"
use platform "./platform"
struct RegionSlab { mem: region }
fn slab_release(slab: *RegionSlab) { dropped := #take(&slab.mem)
 _ = dropped }
struct LspShadow {snapshot:buffer.TextSnapshot,ready:bool}
struct LspDocument {shadow:LspShadow,identity:u64,revision:u64,observed:u64,changed:u64,path:[4096]u8}
struct LanguageServer {documents:[]LspDocument,documents_slab:RegionSlab,allocation_retry_due:u64,ready:bool,dirty_first:*Slot,attach_scan:bool}
struct State {servers:[8]LanguageServer}
struct Document {revision:u64}
struct Slot {document:*Document,identity:u64,index:usize,lsp_dirty_next:[8]*Slot}
struct Documents {slots:[]*Slot}
struct Config {lsp_change_delay_ms:i32}
struct App {lsp:State,documents:Documents,config:Config}
failed:bool=false
allocations:usize=0
fn fault_region(out: *region) {
 if failed {
  out.* = region(limit: 16)
  return
 }
 allocations+=1
 out.* = region(label: "test.lsp.documents")
}
fn check(value:bool){if !value{#panic("LSP dynamic storage")}}
fn main(){
 app:=App{}
 server:=&app.lsp.servers[0]
 check(lsp_documents_ensure(server,1))
 server.documents[0].identity=77
 shadow:=&server.documents[0].shadow
 shadow.snapshot=buffer.snapshot_take(3)
 shadow.ready=true
 first_record:=&server.documents[0]
 failed=true
 check(!lsp_documents_ensure(server,97) && &server.documents[0]==first_record && server.documents.len==1)
 // No record exists for the unattached new slot, but scheduler still wakes.
 server.ready=true
 platform.now=100
 lsp_allocation_retry(server,platform.now)
 check(lsp_allocation_wait(server,100)==250 && lsp_wait_ms(&app,1000)==250)
 platform.now=250
 check(lsp_wait_ms(&app,1000)==100)
 platform.now=350
 check(lsp_wait_ms(&app,1000)==0)
 server.allocation_retry_due=0
 // A dirty existing shadow must not override backoff with an expired 0ms
 // debounce timer. Once due, retry may proceed immediately.
 document:=Document{revision:2}
 slot:=Slot{document:&document,identity:77}
 slots:[1]*Slot=[&slot]
 app.documents.slots=slots[..]
 server.dirty_first=&slot
 server.documents[0].revision=1
 platform.now=500
 lsp_allocation_retry(server,platform.now)
 check(lsp_wait_ms(&app,1000)==250 && lsp_wait_ms(&app,40)==40)
 platform.now=750
 check(lsp_wait_ms(&app,1000)==0)
 server.allocation_retry_due=0
 failed=false
 check(lsp_documents_ensure(server,97))
 // The record pointer moved; reacquire it before accessing the transferred owner.
 shadow=&server.documents[0].shadow
 check(server.documents[0].identity==77 && shadow.ready && shadow.snapshot.length==3 && buffer.live==1)
 first_record=&server.documents[0]
 check(!lsp_documents_ensure(server,#cast(usize,-1)) && &server.documents[0]==first_record)
 for i in 1..97 {server.documents[i].shadow.snapshot=buffer.snapshot_take(i)}
 check(buffer.live==97)
 lsp_shadows_release(&app,0)
 // Every snapshot is released exactly once and the records are reset.
 check(buffer.live==0)
 for i in 0..97 {check(!server.documents[i].shadow.ready && server.documents[i].shadow.snapshot.length==0)}
 slab_release(&server.documents_slab)
}
'''
source=(ROOT/'src/language_server.dyn').read_text()
helpers=patched('\n'.join(function(source,name) for name in ('lsp_documents_ensure','lsp_shadow_release','lsp_shadows_release','lsp_allocation_retry','lsp_allocation_wait','lsp_wait_ms')), 'box := region(label: "dna.lsp.documents")', 'box: region\n  fault_region(&box)')
with tempfile.TemporaryDirectory(prefix='dna-lsp-storage-') as temporary:
    work=Path(temporary)
    (work/'buffer').mkdir();(work/'buffer/buffer.dyn').write_text('pub struct TextSnapshot {length:usize,held:bool}\npub live:usize=0\npub fn snapshot_take(length:usize)TextSnapshot {live+=1\n return TextSnapshot{length:length,held:true}}\npub fn snapshot_release(snapshot:*TextSnapshot) {if snapshot.held {live-=1}\n snapshot.* = TextSnapshot{}}\n')
    (work/'host').mkdir();(work/'host/host.dyn').write_text('pub fn small_pages(memory:[]u8) {}\n')
    (work/'platform').mkdir();(work/'platform/platform.dyn').write_text('pub now:u64=0\npub fn ticks()u64 {return now}\n')
    (work/'main.dyn').write_text(HEADER+helpers)
    for mode in ('--debug','--release'):
        output=work/('probe'+mode)
        subprocess.run([DYN,'build',str(work),mode,'--quiet','--no-cache','--output',str(output)],check=True,timeout=120)
        subprocess.run([str(output)],check=True,timeout=20)
print('PASS LSP metadata growth, 97 records, allocation failure preservation and shadow snapshot release (debug/release)')
