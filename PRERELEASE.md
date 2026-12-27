# DNA experimental prerelease

This preview is intended for early testing. It is not a claim of daily-driver
reliability or compatibility with every desktop environment.

## Known limitations

- Published release bundles cover Linux x86-64, macOS ARM64, and Windows x64.
  On Linux, check `build-info.json` for the required glibc version (glibc 2.38
  since preview 18, built on Ubuntu 24.04 and checked in clean Ubuntu 24.04,
  Debian 13 and Fedora 40 containers via `tests/package_distros.py`).
  Display/graphics-driver libraries and a monospace font are supplied by the
  host. Full Windows ARM64 bundles await an ARM64 MSYS2 dependency toolchain.
- Language servers are separate installations. Dyn semantic completion can take
  hundreds of milliseconds in large projects. DNA shows matching file words
  first and filters cached results locally; these plain-word suggestions do not
  include the signatures or snippets supplied later by the server.
- Completion shows up to eight visible rows (shrinking cleanly as results
  narrow) and displays LSP item documentation beside the list when space
  permits.
- Buffers grow as needed; limits include 8 views and 268,435,455 text bytes per buffer.
  Sessions above 16 slots use format 3, which older DNA releases cannot read.
  Formats 1 and 2 remain readable; keep a separate session file for rollback.
  Large-file support does not imply every operation has constant latency.
- Complex mixed-direction text, desktop IME integration, and different GPU,
  display, and terminal combinations need broader real-world coverage.
- Recovery is asynchronous. A crash may lose edits newer than the last completed
  recovery snapshot. It does not replace explicit saves or backups.
- Opening a nonexistent file in an existing directory from the command line or
  `:e` opens a named empty buffer (missing parent directories still report an
  error). File and directory symlinks follow to their targets and preserve the
  symlink on save.
- On Linux kernels with Landlock (5.13+; TCP blocking on 6.7+), plugin processes
  are confined with `PR_SET_NO_NEW_PRIVS`, `RLIMIT_CORE = 0`, and read-only
  filesystem access limited to their installation directory and system runtime
  paths. macOS Seatbelt and Windows AppContainer plugin sandboxes are not yet
  implemented.

## Platform release status

Relocatable release bundles are published for Linux x86-64, macOS ARM64, and
Windows x64, backed by native platform implementations and CI qualification:

- **Native boundary implemented:** platform-specific implementations exist for
  event readiness (`notify_{macos,windows}.dyn`), file watching
  (`disk_{macos,windows}.dyn`), terminals and ConPTY/PTY
  (`tty_{macos,windows}.dyn`, `pty_{unix,windows}.dyn`), process ownership
  (`process_{macos,windows}.dyn`), synchronization (`sync_{macos,windows}.dyn`),
  recovery I/O (`rec_io_{macos,windows}.dyn`), memory mappings
  (`mapping_macos.dyn` and bulk-memory host adapters), installer working
  directory (`installer/cwd_*.dyn`), and language/plugin installation
  (`install_{macos,windows}.dyn`, `loader_windows.dyn`). `just check-targets`
  type-checks all 12 Linux/macOS/Windows x64 and ARM64 target variants.
- **Native CI qualification (`.github/workflows/native-ports.yml`):**
  - **Linux x86-64:** builds, tests, and packages relocatable ELF archives
    (`scripts/package.py`) checked across Ubuntu, Debian, and Fedora containers.
  - **macOS ARM64 (`macos-15`):** builds, exercises the full native Cocoa
    editor (`tests/native_macos.py`), desktop adapters, and APFS/clone/host
    suites, and packages relocatable Mach-O (`@rpath`) bundles
    (`scripts/package_macos.py`).
  - **Windows x86-64 (`windows-2022`):** qualifies native Windows I/O, process,
    readiness, ConPTY, console, directory notifications, recovery, module
    loading, and installer/grammar/LSP workflows, builds and exercises the full
    native Win32 editor (`tests/native_windows.py`), and packages relocatable
    PE/DLL bundles (`scripts/package_windows.py`).
  - **Windows ARM64 (`windows-11-arm`):** runs the native ARM64 qualification
    programs (`tests/windows_arm64.py`); the full editor build and release
    bundle on Windows ARM64 still await an ARM64 MSYS2 dependency toolchain.

## Launch

```
./dna --version
./dna path/to/file.dyn
./dna path/to/file.dyn:42 other.dyn
./dna path/to/project
./dna --tui path/to/project
```

Multiple file arguments open each file in its own buffer (focusing the first)
and support `:LINE` and `:LINE:COL` suffixes. Directory launches set the project
directory and open the configured explorer. Quote paths containing spaces; use
`--` before a path that matches an option.

## Validation — October 5, 2026

Passed checks:

- Debug/release unit and native UI suites: Vim/Helix pair selections (including
  the reported `vi{` case), undo/redo, Unicode, completion/snippets, launch
  arguments, unsaved-buffer prompts, and session restoration.
- External-file reload and dirty-buffer conflict protection; disk watcher
  replacement/deletion and polling fallback.
- Partial-write failure and interrupted-save tests preserved original files.
  Recovery setup/flush failures, retries, and interrupted replacement preserved
  the last complete record; abrupt process exit left a recoverable snapshot.
- GUI input fuzzing: seeds 301–304, 1,000 events each, separately for Helix and
  Vim (8,000 events total). TUI fuzzing: seeds 301–303, 300 chunks each.
- Resource lifecycle tests: 60 cycles with no descriptor/thread growth; native
  allocation accounting and worker shutdown checks passed.
- Extracted archive startup, presentation, and shutdown with an isolated HOME
  and no development library paths, on the host with dummy and Wayland backends.
- Clean Arch container: extracted package and one host font only, no SDK,
  repository mount, network, display or writable root filesystem. It checks
  `--version` and a TUI smoke under a pseudo-terminal; it is not a
  cross-machine desktop interaction test.
- Repeated packaging produced identical archives; extracted checksums passed.

Reproduction commands (from the repository, with the pinned SDK):

```
mise exec -- just smoke
mise exec -- env DYN_LIBRARY_PATH="$PWD/build/deps/install/lib" python3 tests/fuzz_input.py 301 4 1000
mise exec -- env DYN_LIBRARY_PATH="$PWD/build/deps/install/lib" DNA_FUZZ_VIM=1 python3 tests/fuzz_input.py 301 4 1000
mise exec -- python3 tests/fuzz_tui.py 301 3 300
mise exec -- env DNA_PACKAGE_IMAGE=docker.io/library/archlinux:base python3 tests/package.py
```

The container check requires the image already present locally (`podman pull
docker.io/library/archlinux:base`). On btrfs, where podman's overlay storage
is unavailable, set `DNA_PODMAN='podman --storage-driver vfs'`. Logs from this
run are under `build/prerelease-*.log`; the exact container image ID and archive
hash are in `build/packages/container-check.json`.

## Release assessment

Suitable for an explicitly experimental preview on compatible Linux systems.
The package now targets glibc 2.38 and runs on current Ubuntu LTS, Debian and
Fedora; distributions older than that are not covered. Broader desktop/IME testing and
sustained use on different projects remain outstanding. The local checks do not
establish that every edit is crash-safe or that memory cannot grow in other
workloads. The first release is `v0.1.0-preview.1`; it is explicitly marked as a prerelease.

## Preview 2

`v0.1.0-preview.2` fixes TUI syntax colors disappearing in splits and beside
docked explorers by aligning their geometry to terminal cells. Both explorer
styles now draw file/folder glyphs in the TUI. Ghostty includes Nerd Font
symbols; other terminals may need a Nerd Font configured.

GUI font-family suggestions now contain family names instead of paths. TUI
`:font` explains that the terminal owns font family and size.

Regression checks cover odd terminal dimensions, nested splits, resizing, all
four dock sides, explorer icon toggles, and font suggestions. Full TUI tests
passed for the normal release and terminal-only build; debug/release native UI
checks passed. Platform and glibc requirements remain unchanged.
