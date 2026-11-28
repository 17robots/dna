#!/usr/bin/env python3
"""Check that every platform implements the same public interface.

In a module directory, files marked #target(kernel: ...) compile only for that
kernel. Callers see one interface, so each kernel's files together must
declare the same public functions with the same parameter and result types.
Functions in untargeted files are shared and need no per-platform copy. A
function that exists on purpose for one platform says so in the comment line
right above it, starting "// Only on".
"""
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KERNELS = ('linux', 'darwin', 'windows')
TARGET = re.compile(r'^#target\(([^)]*)\)', re.M)
PUBLIC = re.compile(r'^((?://[^\n]*\n)?)pub fn (\w+)\(([^\n{]*)\)([^\n{]*)\{', re.M)


def kernels_of(text):
    """Kernels a file compiles for; family: unix covers Linux and macOS."""
    found = TARGET.search(text)
    if not found:
        return ()
    kernel = re.search(r'kernel:\s*(\w+)', found.group(1))
    if kernel:
        return (kernel.group(1),)
    if re.search(r'family:\s*unix', found.group(1)):
        return ('linux', 'darwin')
    return ()


def split_top(text):
    parts, depth, current = [], 0, ''
    for character in text:
        if character in '([':
            depth += 1
        elif character in ')]':
            depth -= 1
        if character == ',' and depth == 0:
            parts.append(current)
            current = ''
        else:
            current += character
    if current:
        parts.append(current)
    return parts


def parameter_types(parameters):
    """Types in order; `a, b: T` gives T twice. Names do not matter."""
    types, pending = [], 0
    for part in split_top(re.sub(r'\s+', '', parameters)):
        if ':' in part:
            types += [part.split(':', 1)[1]] * (pending + 1)
            pending = 0
        else:
            pending += 1
    return tuple(types)


def signature(text):
    result = {}
    for comment, name, parameters, returns in PUBLIC.findall(text):
        if comment.startswith('// Only on'):
            continue
        result[name] = (parameter_types(parameters), re.sub(r'\s+', '', returns))
    return result


def check(directory):
    per_kernel = defaultdict(dict)
    for path in sorted(directory.glob('*.dyn')):
        text = path.read_text()
        for kernel in kernels_of(text):
            if kernel in KERNELS:
                per_kernel[kernel].update(signature(text))
    if len(per_kernel) < 2:
        return []
    problems = []
    names = set().union(*(set(functions) for functions in per_kernel.values()))
    for name in sorted(names):
        versions = {kernel: per_kernel[kernel].get(name) for kernel in KERNELS if kernel in per_kernel}
        missing = [kernel for kernel, value in versions.items() if value is None]
        if missing:
            present = sorted(kernel for kernel, value in versions.items() if value is not None)
            problems.append(f'{name}: only on {", ".join(present)}')
        elif len(set(versions.values())) > 1:
            shown = '; '.join(f'{k} ({", ".join(v[0])}) {v[1]}' for k, v in versions.items())
            problems.append(f'{name}: signatures differ: {shown}')
    return problems


def main():
    failed = False
    for directory in sorted({path.parent for path in (ROOT / 'src').rglob('*.dyn')} | {ROOT / 'modules/stubs'}):
        problems = check(directory)
        for problem in problems:
            print(f'{directory.relative_to(ROOT)}: {problem}')
        failed = failed or bool(problems)
    if failed:
        sys.exit(1)
    print('PASS platform interfaces match')


if __name__ == '__main__':
    main()
