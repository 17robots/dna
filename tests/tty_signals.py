#!/usr/bin/env python3
"""DNA's terminal session on a real pty: resize and Ctrl-Z style suspend
reach the reader, a mapping truncated after enter and suspend is repaired
without leaving raw mode, and any other fatal SIGBUS restores the terminal
before the process dies.

std/terminal and std/process/signal are qualified by their own tests; this
checks how libdna_native wires them (and the SIGBUS guard's order) on Linux.
"""
import fcntl
import os
from pathlib import Path
import pty
import select
import signal
import struct
import sys
import tempfile
import termios
import time
import private_display  # hides the desktop display; see tests/private_display.py

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = ROOT / 'build/deps/install/lib/libdna_native.so'
CHILD = r'''
import ctypes as c, os, signal, sys, termios
lib = c.CDLL(sys.argv[1])
lib.dna_map_file.argtypes = [c.c_ssize_t, c.c_uint64]
lib.dna_map_file.restype = c.c_void_p
lib.dna_tty_read.argtypes = [c.c_void_p, c.c_int, c.c_int]
def say(text):
    lib.dna_tty_write(text.encode(), len(text))
def raw():
    return not (termios.tcgetattr(0)[3] & termios.ICANON)
def wake(name):
    buffer = c.create_string_buffer(64)
    for _ in range(50):
        if lib.dna_tty_read(buffer, 64, 100) == -2 and lib.dna_tty_resized() == 1:
            return
    say('missing ' + name + '\r\n')
    os._exit(3)
# Mapped before the session exists, so enter (and the enter after suspend)
# install their crash handlers over the SIGBUS guard, which must go back on top.
path = sys.argv[2]
fd = os.open(path, os.O_RDONLY)
mapped = lib.dna_map_file(fd, 1 << 20)
assert mapped
assert lib.dna_tty_enter() == 1 and raw()
say('entered\r\n')
wake('resize')
columns, rows = c.c_int(), c.c_int()
assert lib.dna_tty_size(c.byref(columns), c.byref(rows)) == 1
say('resized %dx%d\r\n' % (columns.value, rows.value))
wake('suspend')
say('resumed raw=%d\r\n' % raw())
os.truncate(path, 4096)
byte = c.string_at(mapped + 65536, 1)[0]
say('repaired %d raw=%d\r\n' % (byte, raw()))
os.kill(os.getpid(), signal.SIGBUS)
say('survived unrelated SIGBUS\r\n')
'''


def drain(master, until, deadline=10.0):
    output = b''
    end = time.monotonic() + deadline
    while until not in output and time.monotonic() < end:
        ready, _, _ = select.select([master], [], [], 0.1)
        if ready:
            try:
                chunk = os.read(master, 65536)
            except OSError:
                break
            if not chunk:
                break
            output += chunk
    return output


def main():
    if not sys.platform.startswith('linux'):
        raise SystemExit('The pty and SIGBUS checks run on Linux.')
    with tempfile.TemporaryDirectory(prefix='dna-tty-signals-') as directory:
        mapped = Path(directory) / 'mapped'
        mapped.write_bytes(b'x' * (1 << 20))
        script = Path(directory) / 'child.py'
        script.write_text(CHILD)
        pid, master = pty.fork()
        if pid == 0:
            os.execv(sys.executable, [sys.executable, '-I', str(script), str(LIBRARY), str(mapped)])
        output = drain(master, b'entered')
        assert b'entered' in output and b'\x1b[?1049h' in output and b'\x1b[>1u' in output, output
        fcntl.ioctl(master, termios.TIOCSWINSZ, struct.pack('HHHH', 37, 101, 0, 0))
        output += drain(master, b'resized')
        assert b'resized 101x37' in output, output
        # External Ctrl-Z: the session leaves, then enters again. The pty's
        # session leader is an orphaned group, so the job is not stopped.
        mark = len(output)
        os.kill(pid, signal.SIGTSTP)
        output += drain(master, b'resumed')
        suspended = output[mark:]
        assert b'\x1b[0 q' in suspended and b'\x1b[?1049l' in suspended, suspended
        assert suspended.index(b'\x1b[?1049l') < suspended.rindex(b'\x1b[?1049h'), suspended
        assert b'resumed raw=1' in suspended, suspended
        output += drain(master, b'repaired')
        repaired = output[output.index(b'resumed raw=1'):]
        assert b'repaired 0 raw=1' in repaired, repaired
        assert b'\x1b[?1049l' not in repaired[:repaired.index(b'repaired 0')], repaired
        output += drain(master, b'\x1b[?1049l', 5.0)
        _, status = os.waitpid(pid, 0)
        assert os.WIFSIGNALED(status) and os.WTERMSIG(status) == signal.SIGBUS, (status, output)
        tail = output[output.index(b'repaired 0'):]
        assert b'\x1b[?1049l' in tail and b'survived' not in tail, tail
        assert termios.tcgetattr(master)[3] & termios.ICANON, 'cooked mode restored on SIGBUS'
        os.close(master)
    print('PASS DNA terminal session: resize, external suspend, SIGBUS mapping repair keeps raw mode, fatal SIGBUS restores')


if __name__ == '__main__':
    main()
