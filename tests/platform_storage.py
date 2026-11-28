#!/usr/bin/env python3
"""Execute the platform storage adapters std/fs lacks against OS seams on Linux."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from source_patch import patched
import private_display  # hides the desktop display; see tests/private_display.py

ROOT = Path(__file__).resolve().parents[1]
DYN = os.environ.get('DYN', 'dyn')
BASE = """#link("c")
extern fn probe_reset "probe_reset"(mode:i32)
"""
SHIM = r"""
#include <stdint.h>
#include <stddef.h>
#include <assert.h>
static unsigned char mapped[32];
static int mode;
void probe_reset(int m) {mode=m;}
void *probe_mmap(void *p,size_t n,int protection,int flags,int fd,int64_t offset) {assert(!p&&n==4294967313ULL&&protection==1&&flags==(2|0x4000)&&fd==1&&!offset);return mode==1?(void*)-1:mapped;}
int probe_munmap(void *p,size_t n) {assert(p==mapped&&n==4294967313ULL);return 0;}
int probe_mapping_check(_Bool present) {assert(present==(mode==0));return 1;}
"""
with tempfile.TemporaryDirectory(prefix='dna-platform-storage-') as directory:
    stage = Path(directory)
    subprocess.run(['cc','-x','c','-c','-o',str(stage/'shim.o'),'-'],input=SHIM,text=True,check=True)
    macos=(ROOT/'src/filesystem/macos.dyn').read_text()
    macos=patched(patched(macos[macos.index('extern fn darwin_mmap'):macos.index('// APFS can seed')], '"mmap"', '"probe_mmap"'), '"munmap"', '"probe_munmap"')
    (stage/'main.dyn').write_text(BASE+macos+"""
extern fn probe_mapping_check "probe_mapping_check"(present:bool) i32
fn main() {
 for mode in 0..2 {
  probe_reset(#cast(i32,mode))
  mapped:=map_file(1,4294967313)
  if probe_mapping_check(mapped!=nil)!=1 {#panic("resilient mapping")}
  if mapped!=nil {unmap_file(mapped,4294967313)}
 }
}
""")
    for mode in ('debug','release'):
        binary=stage/('mac-'+mode)
        subprocess.run([DYN,'build',str(stage),'--'+mode,'--link',str(stage/'shim.o'),'--output',str(binary)],check=True)
        subprocess.run([str(binary)],check=True,timeout=10)
    (stage/'main.dyn').unlink()
    for module in ('filesystem','host','cstring','owned_arena'):
        shutil.copytree(ROOT/'src'/module,stage/module)
    (stage/'main.dyn').write_text('use fs "std/fs"\nuse dna_fs "./filesystem"\nfn main() { file:=fs.File{}\n _=dna_fs.map_file(file.descriptor,1)\n dna_fs.resize(&file,1) catch {}\n _=dna_fs.WholeFileClones\n dna_fs.make_private_directory("unused") catch {}\n opened:=dna_fs.open_no_follow("unused") catch fs.File{}\n fs.close(&opened) }\n')
    for target in ('x86_64-macos','aarch64-macos','x86_64-windows','aarch64-windows','aarch64-linux'):
        subprocess.run([DYN,'check',str(stage),'--target',target],check=True)
print('PASS platform storage seams: 64-bit resilient mappings and their failures; five target checks of the std/fs supplements (not native OS execution)')
