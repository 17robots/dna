# DNA 0.1.0-preview.25

Experimental Linux x86-64 preview built with the published Dyn
**0.1.0-preview.58** compiler, SDK and runtime. It moves DNA from Dyn
preview 53 to preview 58, updates standard library imports for the `core/`
and `std/` moves, and adopts recyclable `mem.sub_arena` storage for native
font caches. Editing behaviour is unchanged. The package still needs only
glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and current Arch).

## Dyn preview 58

- **Standard library moves:** migrated DNA sources, installer, examples and
  tests from `heap/io`, `heap/fmt` and `heap/bufio` to `core/io`, `std/console`,
  `core/fmt` and `core/bufio`.
- **Recyclable sub-arenas in native text (`src/text/native.dyn`):**
  `NativeFont` now uses `mem.sub_arena(font.owner, 0)` for glyph, measurement,
  selection and shaping scratch storage so resets recycle blocks inside the
  font owner instead of churning OS mappings while still releasing everything
  on `ttf_close`.
- **Prompt OS reclaim for large buffers:** document storage, oversized text
  layouts and git gutter diff scratch remain on direct OS-backed arenas so
  closing large files and finishing diffs return memory to the OS immediately.

## Verification

- `just check-targets`: all 12 desktop targets pass on Dyn preview 58.
- `just smoke` & `just smoke-direct`: pass with the published preview 58 SDK.
- CI: Linux, macOS, Windows and the Ubuntu 24.04 glibc 2.38 package verified
  across Ubuntu 24.04, Debian 13 and Fedora 40.
