#!/usr/bin/env python3
"""Run the production clone-seeded save writer (as on APFS) on Linux, with faults."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from source_patch import patched
import private_display  # hides the desktop display; see tests/private_display.py

ROOT = Path(__file__).resolve().parents[1]
DYN = os.environ.get('DYN', 'dyn')

SHIM = r'''
#define _GNU_SOURCE
#include <assert.h>
#include <dirent.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <unistd.h>
int probe_mode(void) {return atoi(getenv("DNA_CLONE_MODE"));}
int probe_edit(void) {return atoi(getenv("DNA_CLONE_EDIT"));}
int probe_mapped(void) {return atoi(getenv("DNA_CLONE_MAP"));}
_Bool probe_expect_seed(void) {int m=probe_mode();return probe_edit()!=6&&probe_edit()!=8&&(m==0||m==8||m==9||m==10||m==11||m==13);}
int probe_descriptors(void) {DIR*d=opendir("/proc/self/fd");assert(d);int n=0;struct dirent*e;while((e=readdir(d)))if(e->d_name[0]!='.')n++;closedir(d);return n;}
void probe_mutate(intptr_t source) {char path[64];snprintf(path,sizeof(path),"/proc/self/fd/%d",(int)source);int fd=open(path,O_WRONLY);assert(fd>=0);assert(pwrite(fd,"Z",1,0)==1);close(fd);}
void *probe_map(intptr_t fd,uint64_t size) {if(!probe_mapped())return NULL;void *p=mmap(NULL,size,PROT_READ,MAP_PRIVATE,(int)fd,0);return p==MAP_FAILED?NULL:p;}
void probe_unmap(void *p,uint64_t size) {assert(!munmap(p,size));}
'''
# The save path as macOS runs it: std/fs clone_file seeds the save (on Linux
# it copies where the volume cannot clone), with faults injected around the
# production calls.
HOOKS = '''
pub test_written: usize = 0
pub test_seeks: usize = 0
pub test_clones: i32 = 0
test_origin: isize = -1
test_mutated: bool = false
extern fn probe_mode "probe_mode"() i32
extern fn probe_mutate "probe_mutate"(fd: isize)
extern fn test_map "probe_map"(fd: isize, length: u64) *u8
extern fn test_unmap "probe_unmap"(bytes: *u8, length: u64)
pub fn test_mode() i32 {return probe_mode()}
fn test_mutate_once() {
  if !test_mutated {
    test_mutated = true
    probe_mutate(test_origin)
  }
}
fn test_clone(source: *fs.File, path: str, scratch: []u8) fs.File!io.IoErr {
  test_clones += 1
  test_origin = source.descriptor
  if probe_mode() == 1 { fail .Unsupported }
  cloned := try fs.clone_file(source, path, scratch)
  if probe_mode() == 4 { probe_mutate(source.descriptor) }
  return cloned
}
fn test_write(file: *fs.File, bytes: []const u8) !io.IoErr {
  if probe_mode() == 9 { fail io.IoErr.System(-5) }
  if probe_mode() == 11 { test_mutate_once() }
  test_written += bytes.len
  try fs.write(file, bytes)
}
fn test_seek(file: *fs.File, offset: isize, origin: usize) usize!io.IoErr {
  test_seeks += 1
  return try fs.seek(file, offset, origin)
}
fn test_copy_range(source: *fs.File, offset: u64, destination: *fs.File, length: u64, scratch: []u8) u64!io.IoErr {
  if probe_mode() == 13 {
    _ = try fs.copy_range(source, offset, destination, length / 2, scratch)
    fail io.IoErr.System(-5)
  }
  return try fs.copy_range(source, offset, destination, length, scratch)
}
fn test_resize(file: *fs.File, length: usize) !io.IoErr {
  if probe_mode() == 10 { test_mutate_once() }
  if probe_mode() == 8 { fail io.IoErr.System(-28) }
  try dna_fs.resize(file, length)
}
'''
with tempfile.TemporaryDirectory(prefix='dna-clone-save-') as directory:
    stage = Path(directory)
    for module in ('owned_arena', 'cstring', 'host', 'filesystem', 'files', 'buffer'):
        shutil.copytree(ROOT/'src'/module, stage/module)
    (stage/'main.dyn').write_text((ROOT/'tests/clone_save/main.dyn').read_text())
    subprocess.run(['cc','-x','c','-c','-o',str(stage/'shim.o'),'-'],input=SHIM,text=True,check=True)
    files_path = stage/'files/files.dyn'
    source = files_path.read_text()
    for old, new in (('job.same && dna_fs.WholeFileClones', 'job.same'),
                     ('Mapper{ map: dna_fs.map_file, unmap: dna_fs.unmap_file }', 'Mapper{ map: test_map, unmap: test_unmap }'),
                     ('fs.clone_file(&origin, #cast(str, temporary), scratch)', 'test_clone(&origin, #cast(str, temporary), scratch)'),
                     ('fs.write(file, source.bytes)', 'test_write(file, source.bytes)'),
                     ('fs.seek(file, #cast(isize, next), 0)', 'test_seek(file, #cast(isize, next), 0)'),
                     ('fs.copy_range(&origin,', 'test_copy_range(&origin,'),
                     ('dna_fs.resize(&job.transaction.file,', 'test_resize(&job.transaction.file,')):
        source = patched(source, old, new)
    files_path.write_text(source + HOOKS)
    line = b'original line of text\n'
    data = line * ((17 << 20) // len(line))
    middle = len(data)//2
    expected = [data+b'APPEND', data[:middle]+b'EDIT'+data[middle+4:],
                data[:middle]+b'INSERT'+data[middle:], data[:middle]+data[middle+12345:],
                data[:middle], b'X'+data[1:], data+b'APPEND', data+b'APPENDSECOND', b'BEGIN'+data]
    cases = [(0, edit, 0) for edit in range(9)] + [(mode, 0, 0) for mode in (1,2,4,8,9,10,11,12)]
    cases += [(13, edit, 0) for edit in (2, 3, 8)]
    cases += [(0, edit, 1) for edit in (*range(6), 7, 8)] + [(mode, 0, 1) for mode in (4,10,11)] + [(13, 2, 1)]
    for mode in ('debug', 'release'):
        binary = stage/mode
        subprocess.run(['python3',str(ROOT/'scripts/compile.py'),DYN,'build',str(stage),'--'+mode,'--link',str(stage/'shim.o'),'--output',str(binary)],check=True)
        for fault, edit, mapped in cases:
            with tempfile.TemporaryDirectory(prefix='dna-clone-case-') as temporary:
                work = Path(temporary)
                original = work/'original.txt'
                original.write_bytes(data)
                original.chmod(0o440 if fault==12 else 0o640)
                (work/'victim.txt').write_bytes(b'untouched victim')
                if fault == 2:
                    (work/'original.txt.dna-write').write_bytes(b'existing temporary')
                try:
                    subprocess.run([str(binary)],cwd=work,env=dict(os.environ,DNA_CLONE_MODE=str(fault),DNA_CLONE_EDIT=str(edit),DNA_CLONE_MAP=str(mapped)),check=True,timeout=30)
                except subprocess.CalledProcessError as error:
                    raise AssertionError((mode, fault, edit, mapped)) from error
                wanted = data if fault in (2,8,9) else (b'Z'+data[1:] if fault in (4,10,11) else expected[edit])
                if edit==6:
                    assert (work/'copy.txt').read_bytes()==wanted
                    wanted=data
                assert original.read_bytes() == wanted, (mode, fault, edit, mapped)
                assert original.stat().st_mode & 0o777 == (0o440 if fault==12 else 0o640)
                assert (work/'victim.txt').read_bytes() == b'untouched victim'
                if fault == 2:
                    assert (work/'original.txt.dna-write').read_bytes() == b'existing temporary'
                else:
                    assert not (work/'original.txt.dna-write').exists(), (mode, fault, edit)
    for target in ('x86_64-macos', 'aarch64-macos', 'x86_64-windows', 'aarch64-windows'):
        subprocess.run(['python3', str(ROOT/'scripts/compile.py'), DYN, 'check', str(stage), '--target', target], check=True)
print('PASS clone saves: append, replacement, shifted insert/delete, truncation, first-byte edit; fallback, races, failed range copies, failures, mode, descriptor cleanup and portable buffer targets (debug/release; whole-file clones forced on)')
