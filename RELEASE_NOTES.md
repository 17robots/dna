# DNA 0.1.0-preview.63

Experimental preview built with the published Dyn **0.1.0-preview.100** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.63`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch),
alongside macOS ARM64 and Windows x64 release bundles.

## Since preview 62

- **Day-1 UX, onboarding, and CLI ergonomics:**
  - Added welcome overlay, improved chrome/mouse/picker/settings-view UX, and day-1 UX smoke coverage (`tests/day1_ux.py`).
  - Added `dna doctor`, `dna completions <bash|zsh|fish>`, and `--check-config` CLI commands.
  - Added optional pre-compiled Tree-sitter core grammar bundling (`scripts/bundle_grammars.py`) across Linux, macOS, and Windows packaging workflows, plus `deck.dcf` task recipes.
- **Dyn 0.1.0-preview.100 & `kit v0.11.17` upgrade:**
  - Updated pinned Dyn SDK to `0.1.0-preview.100` (`mise.toml`, `.github/workflows/site.yml`) and `kit` to `v0.11.17` (`dyn.dcf`, `dyn.lock`).

## Verification

- `dyn fmt --check` (all `.dyn` directories), `dyn vet src`, `dyn vet site`, `dyn check src`, `dyn check site`, `scripts/platform_api.py`, `scripts/check_targets.py` (all 12 targets), `tests/run.py test`, `tests/day1_ux.py`, `tests/bundle_grammars.py`, `tests/version.py`, and `tests/site.py`: pass with Dyn `0.1.0-preview.100`.

# DNA 0.1.0-preview.62

Experimental preview built with the published Dyn **0.1.0-preview.98** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.62`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch),
alongside macOS ARM64 and Windows x64 release bundles.

## Since preview 61

- **Dyn 0.1.0-preview.98 & `kit v0.11.16` upgrade:**
  - Updated pinned Dyn SDK to `0.1.0-preview.98` (`mise.toml`, `.github/workflows/site.yml`) and `kit` to `v0.11.16` (`dyn.dcf`, `dyn.lock`).

## Verification

- `dyn fmt --check src`, `dyn vet src`, `dyn check src`, `dyn check site`, and `dyn test tests`: pass with Dyn `0.1.0-preview.98`.

# DNA 0.1.0-preview.61

Experimental preview built with the published Dyn **0.1.0-preview.97** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.61`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch),
alongside macOS ARM64 and Windows x64 release bundles.

## Since preview 60

- **Dyn 0.1.0-preview.97 & `kit v0.11.15` upgrade:**
  - Updated pinned Dyn SDK to `0.1.0-preview.97` (`mise.toml`, `.github/workflows/site.yml`) and `kit` to `v0.11.15` (`dyn.dcf`, `dyn.lock`).
  - Ported option reflection, status/notice formatting, and LSP/plugin JSON serialization to `0.1.0-preview.97` reflection, `core/fmt`, and `core/encoding/json`, and applied `dyn fix --vet`.

## Verification

- `just fmt-check`, `dyn vet src`, `just check-targets` (all 12 targets), and `just test`: pass with Dyn `0.1.0-preview.97`.

# DNA 0.1.0-preview.60

Experimental preview built with the published Dyn **0.1.0-preview.95** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.60`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch),
alongside macOS ARM64 and Windows x64 release bundles.

## Since preview 59

- **Terminal-only profile build fix (`modules/stubs/text_native.dyn`):** added the missing `ttf_italic` stub so `scripts/profile.py terminal` builds cleanly without the GUI frontend.
- **Wayland completion smoke fix (`tests/editor/save_smoke.dyn`):** updated completion filtering geometry assertion to match dynamic popup height shrinking while preserving session width and anchor.

## Verification

- `just fmt-check`, `just check-targets`, `tests/site.py`, and CI `Linux checks` (Wayland smoke + multi-distro package checks): pass with Dyn `0.1.0-preview.95`.

# DNA 0.1.0-preview.59

Experimental preview built with the published Dyn **0.1.0-preview.95** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.59`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch),
alongside macOS ARM64 and Windows x64 release bundles.

## Since preview 58

- **TUI OS clipboard (`src/platform/tui_io.dyn`, `tests/tui_clipboard.py`):** integrated OS clipboard copy/paste support in the terminal frontend.
- **GUI italic/bold typography (`src/text/text.dyn`, `src/text/native.dyn`, `src/syntax.dyn`, `src/preview_syntax.dyn`, `docs/themes.md`):** added italic and bold font style rendering across syntax and preview highlighting.
- **Completion documentation & `kit v0.11.14` (`src/completion_view.dyn`, `src/lsp_results.dyn`, `dyn.dcf`, `dyn.lock`, `deps/kit`):** surfaced LSP completion documentation in the completion popup and upgraded `kit` to `v0.11.14`.

## Verification

- `just fmt-check`, `dyn vet src`, `just check-targets`, and `just test`: pass with Dyn `0.1.0-preview.95`.

# DNA 0.1.0-preview.58

Experimental preview built with the published Dyn **0.1.0-preview.95** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.58`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch),
alongside macOS ARM64 and Windows x64 release bundles.

## Since preview 57

- **Dyn 0.1.0-preview.95 & `kit v0.11.13` upgrade:**
  - Updated pinned Dyn SDK to `0.1.0-preview.95` (`mise.toml`, `.github/workflows/site.yml`) and `kit` to `v0.11.13` (`dyn.dcf`, `dyn.lock`, `deps/kit`).

## Verification

- `dyn get --check`, `dyn check .`, `dyn vet` (0 warnings), `just fmt-check`, `just check-targets` (all 12 targets), `tests/site.py`, and `just test`: pass with Dyn `0.1.0-preview.95`.

# DNA 0.1.0-preview.57

Experimental preview built with the published Dyn **0.1.0-preview.94** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.57`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch),
alongside macOS ARM64 and Windows x64 release bundles.

## Since preview 56

- **Dyn 0.1.0-preview.94 & `kit v0.11.12` upgrade:**
  - Updated pinned Dyn SDK to `0.1.0-preview.94` (`mise.toml`, `.github/workflows/site.yml`) and `kit` to `v0.11.12` (`dyn.dcf`, `dyn.lock`, `deps/kit`).
  - Isolated low-level FFI and pointer operations into dedicated `#raw` files (`*_raw.dyn`) across the editor, buffer, pattern, platform, text, installer, and test modules.
  - Updated exclusive-reference / aliasing sites and confined `fs.Root` reads (`read_bytes_in`/`read_text_in`) for Dyn `0.1.0-preview.94` safety and ownership checks.

## Verification

- `just fmt-check`, `just check-targets` (all 12 targets), `dyn vet` (0 warnings), `tests/site.py`, `just test`, and `just smoke`: pass with Dyn `0.1.0-preview.94`.

# DNA 0.1.0-preview.56

Experimental preview built with the published Dyn **0.1.0-preview.91** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.56`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch),
alongside macOS ARM64 and Windows x64 release bundles.

## Since preview 55

- **Ownership & `nocopy` hardening:** Hardened resource, ownership, and large-state structs with `nocopy` (`#94`).
- **Helix comment toggle loop fix (`src/helix_keys.dyn`):** Replaced `#reverse(first..=last)` in `comment_toggle` with an explicit descending index loop.

## Verification

- `just fmt-check` and `just test`: pass with Dyn `0.1.0-preview.91`.

# DNA 0.1.0-preview.55

Experimental preview built with the published Dyn **0.1.0-preview.91** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.55`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch),
alongside macOS ARM64 and Windows x64 release bundles.

## Since preview 54

- **Dyn 0.1.0-preview.91 & kit v0.11.10 migration:**
  - Updated all `heap/*` imports to `core/*`, converted expression `if`/`case` and `break value` to statement form, updated `fs.next_entry`/`unicode_text.next_grapheme` loops to Design 2 iterators, and migrated `nocopy` OS handle moves (`fs.File`, `process.Child`, `pty.Terminal`) to `#take`.
  - Benefits from Dyn `0.1.0-preview.91`'s packed multi-register small `T!E` return ABI across x86-64, AArch64, and Windows.

## Verification

- `dyn check` across all 12 targets (`x86_64`/`aarch64` Linux, macOS, Windows), `just fmt-check`, `just build release`, `just test`, and `tests/site.py`.

# DNA 0.1.0-preview.54

Experimental preview built with the published Dyn **0.1.0-preview.89** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.54`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch),
alongside macOS ARM64 and Windows x64 release bundles.

## Since preview 53

- **Diagnostic rendering fix (`src/diagnostic_view.dyn`):**
  - Fixed a double-`row_y` vertical offset bug in `draw_diagnostics` (`layout_substring`
    already adds `layout.row_y[lidx]` to `first.y`), restoring accurate inline diagnostic
    underline/squiggle placement.
- **Cross-platform CI & test fixes (`tests/`):**
  - Updated `tests/editor/language_smoke.dyn` diagnostic hit-testing for viewport-top `y`.
  - Fixed the `usize * i32` cast in `tests/native_gpu.py`.
  - Included `install_windows.dyn` in `tests/recovery_windows.py` staging.

## Verification

- `dyn check`, `dyn vet` (0 warnings), `dyn fmt --check`, `just test`, and green CI
  across Linux, macOS, and Windows.

# DNA 0.1.0-preview.53

Experimental preview built with the published Dyn **0.1.0-preview.89** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.53`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch),
alongside macOS ARM64 and Windows x64 release bundles.

## Since preview 52

- **Dyn preview 89, `kit` v0.11.9 & Region Architecture alignment:**
  - Updated the pinned Dyn SDK from `0.1.0-preview.88` to `0.1.0-preview.89`
    and `kit` from `v0.11.8` to `v0.11.9` (`mise.toml`, `dyn.dcf`, `dyn.lock`).
  - Fixed LIFO `defer`-before-`region` UAF in `src/ex_commands.dyn`, dropped 44
    redundant `small_pages: true` annotations (now the Dyn Linux default via
    `MADV_NOHUGEPAGE`), and modernized `RegionSlab` and scratch buffers.
  - Cleared all `dyn vet` region warnings across the codebase (0 warnings).

## Verification

- `dyn check`, `dyn vet` (0 warnings), `dyn fmt --check`, and `just test`.

# DNA 0.1.0-preview.52

Experimental preview built with the published Dyn **0.1.0-preview.88** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.52`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch),
alongside macOS ARM64 and Windows x64 release bundles.

## Since preview 51

- **Dyn preview 88 & `kit` v0.11.8 upgrade:**
  - Updated the pinned Dyn SDK from `0.1.0-preview.85` to `0.1.0-preview.88`
    and `kit` from `v0.11.6` to `v0.11.8` (`mise.toml`, `dyn.dcf`, `dyn.lock`).
  - Inherits Dyn `0.1.0-preview.88` UI, graphics, font, and runtime
    improvements (bounded glyph cache slab + metric-only advance measurement,
    `O(L)` box wrapping & scroll culling, OpenGL 2D sub-uploads & VBO reuse,
    macOS/X11/Wayland event-loop reductions, Windows `process.capture` backoff)
    and `kit v0.11.8` fixes (`O(N)` Markdown parsing and lower HTTP download
    memory).

## Verification

- `just fmt-check`, `just check-targets` (all 12 targets), `tests/site.py`,
  `just test`, `scripts/profile.py minimal release`,
  `scripts/profile.py terminal release`, and `just smoke`.

# DNA 0.1.0-preview.51

Experimental preview built with the published Dyn **0.1.0-preview.85** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.51`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch),
alongside macOS ARM64 and Windows x64 release bundles.

## Since preview 50

- **Memory & allocation reductions:**
  - Replaced `256 MiB` upfront allocations in `:s`, `:s///c`, and `"#p`/`".p`
    register pastes with stack-backed (`4 KiB`) growable / exact-sized buffers
    (`src/ex_substitute.dyn`, `src/bindings.dyn`).
  - Reduced the cached regex search window for `>1 MiB` files from a permanent
    `64 MiB` reservation to `~1 MiB`, using a transient region only for rare
    oversized partial-match retries (`src/pattern/pattern.dyn`).
- **GPU, font lookup, search, folding & Windows idle wakeups:**
  - Upgraded the GPU glyph atlas to `2048×2048` (`4×` texel area, `4096` slots)
    with reusable `gpu.scratch` sub-uploads (`src/platform/native_present/gpu.dyn`).
  - Cached monospace font entries in memory so named `dna_match_font` lookups no
    longer rescan up to 4,096 font files from disk, and replaced `O(N²)` family
    deduplication with an open-addressed hash table (`src/native/dyn/fonts.dyn`).
  - Added time budgets to UI-thread `search_update_counts` (`8 ms`) and
    `fold_all` (`50 ms`), widened `hl_query` to `512 B`, shared the compiled
    highlight pattern cache with `search_preview`, and eliminated redundant
    Enter rescans (`src/search.dyn`, `src/folding.dyn`).
  - Switched Windows `notify_worker` to `WaitForMultipleObjects` with a wake
    event (`0 Hz` idle wakeups when no watches are armed) and relaxed the
    `tty_windows` idle resize fallback poll (`src/native/dyn/notify_windows.dyn`,
    `src/native/dyn/tty_windows.dyn`).

## Verification

- `just fmt-check`, `just check-targets` (all 12 targets), `tests/site.py`,
  `just test`, and `just smoke`.

# DNA 0.1.0-preview.50

Experimental preview built with the published Dyn **0.1.0-preview.85** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.50`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch),
alongside macOS ARM64 and Windows x64 release bundles.

## Since preview 49

- **Security & trust hardening:**
  - Fixed custom keybinding heap use-after-free when disabling `reload_config`
    or handling config-watcher errors (`src/config.dyn`).
  - Hardened terminal bracketed paste with strict UTF-8 validation (rejecting
    overlong encodings and surrogates) and decoded `0x1B`/`0x9B` filtering.
  - Enforced explicit workspace trust before running `mise` toolchains, fixed
    section-aware config locks, stopped upward `.editorconfig`/`dna.toml` walks
    at `/tmp`, `/var/tmp`, and Windows drive roots, and atomically deduplicated
    the trust store on write.
  - Hardened Git command invocation (`core.sshCommand=false`, `core.gitProxy=`,
    `core.attributesFile=/dev/null` / `NUL`), file save/copy operations
    (`O_NOFOLLOW`, regular-file checks, `0o600` temp/copy creation, symlink
    guards), and PCRE2 UTF-8 boundary alignment.
  - Hardened self-update and `deps/kit` HTTP/TLS handling (refuse shared
    install prefixes with `.old` rollback, HTTPS-only redirects, tar entry
    validation, minimum TLS 1.2, IP-literal verification, and stripping
    sensitive headers on cross-origin redirects).
  - Hardened Linux launcher `LD_LIBRARY_PATH` handling, macOS Mach-O `LC_RPATH`
    stripping, grammar installer download/tar safety, and site CI checksum
    verification.
- **Crash, data-corruption & platform fixes:**
  - Fixed rope leaf corruption and multi-cursor underflow in `join_lines`,
    `ui_list_window` box-capacity crashes on large smooth-scroll jumps, and Vim
    count-multiplier hangs/OOMs.
  - Fixed `recovery.dyn` ancestor directory checks on `0o711` directories,
    LSP/completion/formatting/editing edge cases, and buffer/rendering memory
    leaks.

## Verification

- `just fmt-check`, `just check-targets` (all 12 targets), `just test`,
  `tests/site.py`, and `just smoke`.

# DNA 0.1.0-preview.49

Experimental preview built with the published Dyn **0.1.0-preview.85** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.49`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch),
alongside macOS ARM64 and Windows x64 release bundles.

## Since preview 48

- **Kit v0.11.6:** Updated `kit` dependency in `dyn.dcf` / `dyn.lock` to
  `v0.11.6` (matching Dyn `0.1.0-preview.85`).

## Verification

- `just fmt-check`, `just check-targets`, `just test`, and `tests/site.py`.

# DNA 0.1.0-preview.48

Experimental preview built with the published Dyn **0.1.0-preview.85** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.48`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch),
alongside macOS ARM64 and Windows x64 release bundles.

## Since preview 47

- **Dyn preview 85:** Pinned Dyn `0.1.0-preview.85` with verified platform
  checksums in `mise.toml`, `DYN_VERSION` in `.github/workflows/site.yml`, and
  build documentation.

## Verification

- `just fmt-check`, `just check-targets` (all 12 targets), `just test`,
  `just smoke`, `tests/site.py`, and release module profiles (`minimal` and
  `terminal`).

# DNA 0.1.0-preview.47

Experimental preview built with the published Dyn **0.1.0-preview.83** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.47`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch),
alongside macOS ARM64 and Windows x64 release bundles.

## Since preview 46

- **Resume last picker (`Space '` / `:last-picker`) & `:search-resume`:**
  Added Helix-compatible `Space '` (`:last-picker` / `:picker-resume`) in both
  Helix and Vim keymaps to reopen the most recently used picker (project search,
  files, buffers, LSP symbols/references/definitions, diagnostics, jump list,
  VCS status, and resource pickers) with its raw query, caret, and selected row
  intact. Project search resumes directly from cached worker hits with zero
  re-scan, and `:search-resume` reopens the last project search even after using
  other pickers.
- **Security hardening:**
  - Fixed swapped `ed25519.verify` arguments in self-update signature checking,
    enforced fail-closed `.minisig` verification, exact tab-delimited `release:`
    matching, HTTPS-only curl redirects, and pre-extraction tar safety checks;
    stripped sensitive headers on cross-origin HTTP redirects and pinned minimum
    TLS 1.2 in `deps/kit`.
  - Made Linux Landlock plugin sandboxing fail-closed (`_exit(126)`), added
    Landlock ABI v5/v6 flags, allowlisted child environment variables, and
    closed inherited FDs `>= 3`.
  - Restricted silent `workspace/applyEdit` auto-apply strictly to in-flight
    user execute-command requests, enforced canonicalized `server.root`
    containment on LSP edit targets, and gated `format_on_save`,
    `default_servers`, `[languages.*] extensions`, and `mise exec` on workspace
    trust.
- **Bug fixes & Linux AArch64 ABI fixes:**
  - Fixed crashes and data-loss issues across folded selection rendering,
    `:d 0` underflow on line 1, `0x0` GUI minimize resize, explorer edit slab
    cleanup, and recovery edge cases.
  - Fixed Linux ARM64 ABI layouts (`epoll_event`, `struct stat`,
    `O_NOFOLLOW`/`O_DIRECTORY`, and runtime page size).
- **Performance improvements:**
  - Optimized core buffer edits, dirty checks, bulk indentation, numeric jumps,
    large-file paging/saving, and long Unicode line navigation: **14–50% faster**
    core buffer operations (`bench-buffer`) and **~20–25% lower** end-to-end PTY
    latency on 10 MiB files and long Unicode lines.

## Verification

- `just fmt-check`, `just check-targets` (all 12 targets), `just test`, and
  `just smoke` (including full paired terminal benchmarks and TUI resume-picker
  PTY checks).

# DNA 0.1.0-preview.46

Experimental preview built with the published Dyn **0.1.0-preview.83** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.46`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch),
alongside macOS ARM64 and Windows x64 release bundles.

## Since preview 45

- **Dyn preview 83 & `kit v0.11.5`:** Pinned Dyn `0.1.0-preview.83` (verified
  platform checksums in `mise.toml` and `DYN_VERSION` in
  `.github/workflows/site.yml`) and updated `kit` to `v0.11.5` in `dyn.dcf` /
  `dyn.lock`.
- **Warm frame memory & CPU frame time optimization:** Reused text/font regions
  across native frames and resolved all `dyn vet` warnings across `src`,
  `packaging/linux_launcher`, and `site`, cutting warm 90-frame allocations by
  ~94% and 1920px p95 CPU frame time by ~16–21%.

## Verification

- `dyn vet src`, `dyn vet packaging/linux_launcher`, `dyn vet site`,
  `just check-targets`, and `just test`: pass with Dyn `0.1.0-preview.83`.

# DNA 0.1.0-preview.45

Experimental preview built with the published Dyn **0.1.0-preview.80** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.45`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch),
alongside macOS ARM64 and Windows x64 release bundles.

## Since preview 44

- **Dyn preview 80 & `kit v0.11.4`:** Pinned Dyn `0.1.0-preview.80` (verified
  platform checksums in `mise.toml` and `DYN_VERSION` in
  `.github/workflows/site.yml`), updated `kit` to `v0.11.4` in `dyn.dcf` /
  `dyn.lock`, and updated build/implementation/install documentation.
- **Zero actionable `dyn vet` findings under preview 80:** Replaced O(N²)
  `LD_LIBRARY_PATH` string concatenation in `packaging/linux_launcher/main.dyn`
  with `strings.Builder` (`dyn vet packaging/linux_launcher` and `dyn vet site`
  report `0` warnings; `dyn vet src` reports only the 7 intentional region-owner
  wrapper structs).

## Verification

- `just fmt-check`, `dyn vet src`, `dyn vet packaging/linux_launcher`,
  `dyn vet site`, `just check-targets` (all 12 targets), `python3 tests/site.py`,
  `just test`, `just smoke`, and `python3 tests/package.py`: pass with Dyn
  `0.1.0-preview.80`.

# DNA 0.1.0-preview.44

Experimental preview built with the published Dyn **0.1.0-preview.79** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.44`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch),
alongside macOS ARM64 and Windows x64 release bundles.

## Since preview 43

- **~24–30× faster Linux package startup via native static Dyn launcher (`packaging/linux_launcher/main.dyn`, `scripts/package.py`):**
  Replaced the POSIX `/bin/sh` wrapper (which forked `ldconfig -p` and scanned
  ~3,000 lines with a shell `case` loop on every launch) with a tiny statically
  linked pure-Dyn launcher binary (`0` dynamic library dependencies, bit-for-bit
  deterministic builds) that mmaps `/etc/ld.so.cache` directly (supporting both
  `glibc-ld.so.cache1.1` and compat `ld.so-1.7.0` formats with exact
  `libc6,x86-64` flag matching, plus standard 64-bit directory fallback if the
  cache is absent), preserves `~/.local/bin` and `mise` shim `PATH` setup,
  resolves symlinks via `/proc/self/exe`, and `execve`s `bin/dna-wayland` or
  `bin/dna-x11`. Cuts packaged `dna --version` startup from **`~17.8 ms` to
  `~0.60–0.75 ms`** (`~0.2 ms` overhead over direct ELF execution).
- **Cleaned up actionable `dyn vet src` findings (`12 → 10`):**
  Pre-reserved `su_env()` list capacity with `#reserve(&list, keys.len)` in
  `src/self_update.dyn`, removed the redundant `#cast(u32, byte)` in
  `src/macros.dyn`, and audited all remaining region-wrapper structs and
  `completion_words.dyn` list allocations (confirmed intentional).
- **Expanded packaging verification (`tests/package.py`):** Added launcher
  symlink resolution and `~/.local/bin` + `mise` shim `PATH` ordering checks
  alongside deterministic archive, `lib/host` fallback (`DNA_LD_SO_CACHE`), and
  mount-isolated relocation tests.

## Verification

- `just fmt-check`, `dyn vet src`, `dyn vet packaging/linux_launcher`,
  `just check-targets` (all 12 targets), `python3 tests/site.py`, `just smoke`
  (including `tests/ux_adjustments.py` and all unit suites),
  `tests/buffer_performance.py`, all 10 Dyn test suites under `--check-memory`
  and `--race`, and `python3 tests/package.py`: pass with Dyn `0.1.0-preview.79`.

# DNA 0.1.0-preview.43

Experimental preview built with the published Dyn **0.1.0-preview.79** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.43`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch),
alongside macOS ARM64 and Windows x64 release bundles.

## Since preview 42

- **Dyn preview 79 & `kit v0.11.1`:** Pinned Dyn `0.1.0-preview.79` (verified
  platform checksums in `mise.toml`) and updated `kit` to `v0.11.1` in
  `dyn.dcf` / `dyn.lock`.
- **Fixed cross-thread region borrow race in desktop threads (`src/native/dyn/sync_desktop.dyn`):**
  Moved worker entry/state/result into a separate `DesktopThreadWork` struct
  without a `region` field so spawned worker threads on Windows and macOS no
  longer auto-pin `DesktopThread.mem` concurrently with creator/joiner threads
  (which could leave `active_count` non-zero and panic with
  `region: destroyed while still borrowed by an active 'in' or read scope` on
  `dna --gui` exit).
- **Fixed file picker open-buffer ranking (`src/completion.dyn`):**
  `picker_open_paths` now resolves `directory == "."` against the active
  working directory, enforces directory-boundary matching, and deduplicates
  relative paths so open buffers reliably rank ahead of unopened files
  (including `.gitignore`) in `Space f`; updated `tests/ux_adjustments.py` to
  assert ignored entries against the picker's left file-list column and verify
  open-buffer ranking ahead of `.gitignore`.
- **Fixed `tests/native_gpu.py` region scope:** Extended the test's lexical
  `region` block to cover the recreated-renderer `snapshot(actual)` checks.

## Verification

- `just fmt-check`, `dyn vet src`, `just check-targets` (all 12 targets),
  `python3 tests/site.py`, `just test`, `just smoke`, `tests/ux_adjustments.py`,
  `tests/native_gpu.py` staged compile check, and Windows cross-object checks:
  pass with Dyn `0.1.0-preview.79`.

# DNA 0.1.0-preview.42

Experimental preview built with the published Dyn **0.1.0-preview.78** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.42`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch),
alongside macOS ARM64 and Windows x64 release bundles.

## Since preview 41

- **Dyn preview 78 & `kit v0.11.0`:** Pinned Dyn `0.1.0-preview.78` (verified
  platform checksums in `mise.toml`) and updated `kit` to `v0.11.0` in
  `dyn.dcf` / `dyn.lock`.
- **Removed `src/owned_arena` & completed native regions migration:** Deleted
  the custom `src/owned_arena/` allocator module and migrated all remaining
  editor, buffer, workspace, explorer, picker, dialog, LSP, TUI, and test
  storage sites onto Dyn's built-in `region`, `region(small_pages: true)`,
  `#try_alloc`, `#take`, and `#clear` primitives.

## Verification

- `just fmt-check`, `just check-targets` (all 12 targets), `python3 tests/site.py`,
  `just test`, Windows cross-object tests (`frontend_windows.py`,
  `installer_windows.py`), and `just smoke`: pass with Dyn `0.1.0-preview.78`.

# DNA 0.1.0-preview.41

Experimental preview built with the published Dyn **0.1.0-preview.77** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.41`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch),
alongside macOS ARM64 and Windows x64 release bundles.

## Since preview 40

- **Dyn preview 77 & native regions migration:** Pinned Dyn `0.1.0-preview.77`
  (verified platform checksums in `mise.toml`) and migrated the entire codebase
  off legacy `heap/mem` / `heap/container` onto native `region`, `in region`,
  struct-owned `region` fields, and built-in `[..]T` / `map[K]V` containers.
  - Cut custom `owned_arena` sites in half (`16 → 8`), dropped the custom
    64-entry `NativeText` freelist in favor of Dyn's built-in 512 B per-shard
    pool, and lifted the 2 MiB `:sort` cap by moving `:sort` onto a lexical
    `region`.
- **2–5.5× faster TUI/headless startup & 71–86% lower RAM:**
  - Dyn `vendor/window/x11` now lazy-loads `libGL.so.1` on demand so TUI and
    headless runs skip OpenGL/GPU driver initialization (`8.67 ms → 1.57 ms`
    small-file startup, `49.5 MiB → 7.1 MiB` RSS, `9.6 MiB → 1.29 MiB` Private
    Dirty, `70–79%` fewer minor page faults).
  - Packed TUI `grid`/`shown` row stride (`grid_stride = state.columns`) for
    contiguous cache layout and ~4× fewer faulted pages on narrow terminals.
  - Switched text shaping, space width measurement, and selection emission in
    `src/text/native.dyn` to stack-backed `region scratch(buf[..])` buffers for
    zero heap/region allocations on common paths.

## Verification

- `just fmt-check`, `just check-targets` (all 12 targets), `python3 tests/site.py`,
  `python3 tests/native_abi.py`, Windows cross-object tests (`frontend_windows.py`),
  and `just smoke`: pass with Dyn `0.1.0-preview.77`.

# DNA 0.1.0-preview.40

Experimental preview built with the published Dyn **0.1.0-preview.76** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.40`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch),
alongside macOS ARM64 and Windows x64 release bundles.

## Since preview 39

- **Dyn preview 76 & `kit v0.10.0`:** Pinned Dyn `0.1.0-preview.76` (verified
  platform checksums in `mise.toml`) and `kit v0.10.0` in `dyn.dcf`.
- **C-FFI `cstr` migration:** Eliminated 80+ NUL-terminated `"\0"` string
  literals across `src/` and `installer/` using Dyn's native `cstr` type while
  preserving C ABI parity across all 12 targets and Windows cross-object tests.
- **Non-buffer `str` & ergonomics pass:** Migrated settings, servers, layout,
  snippets, commands, palette, config, themes, tasks, and LSP callers to `str`
  + `==`/`case`, adopted one-way `str` → `[]const u8`, `fs.read_text_bounded`,
  `base64.*_str`, `process.capture_text`, `.{...}` literals, and expression
  `if`/`case` (keeping `src/buffer/` raw file contents as `[]const u8`).

## Verification

- `just fmt-check`, `just check-targets` (all 12 targets), `just test`,
  `python3 tests/site.py`, `python3 tests/native_abi.py`, Windows cross-object
  tests (`frontend_windows.py`, `installer_windows.py`), and
  `python3 tests/background_worksets.py --expect bounded`: pass with Dyn
  `0.1.0-preview.76`.

# DNA 0.1.0-preview.39

Experimental preview built with the published Dyn **0.1.0-preview.73** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.39`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch),
alongside macOS ARM64 and Windows x64 release bundles.

## Since preview 38

- **Fix LSP arena exhaustion crash on dense semantic token responses:** Sized
  the `lsp_receive` work arena in `src/lsp_requests.dyn` via
  `lsp_receive_budget(size)` using `#sizeof(json.Value)` (up to `~38×` payload
  bytes + `64 KiB` slack, with overflow protection) instead of `size * 16 +
  65536`. Dense integer arrays returned by `textDocument/semanticTokens/full`
  (such as `dyn lsp` on medium/large `.dyn` files) expand by `~33–36×` into
  `json.Value` nodes and previously panicked with `arena exhausted: it reached
  its limit`.
- **Regression coverage:** Added dense `textDocument/semanticTokens/full`
  regression tests in `tests/editor/operation_smoke.dyn` and end-to-end
  JSON-RPC coverage in `tests/lsp_symbols.py` / `tests/fake_lsp.py`.

## Verification

- `dyn vet src`, `just fmt-check`, `just check-targets` (all 12 targets),
  `python3 tests/site.py`, `just smoke`, and direct `dyn lsp` verification on
  `src/main.dyn` and `src/buffer/rope.dyn`: pass with Dyn `0.1.0-preview.73`.

# DNA 0.1.0-preview.38

Experimental preview built with the published Dyn **0.1.0-preview.73** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.38`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch),
alongside macOS ARM64 and Windows x64 release bundles.

## Since preview 37

- **High-fanout B-tree rope & fused parallel loader:** Replaced the binary AVL
  piece-tree and per-leaf heap-allocated newline tables with a `(4, 8)`
  refcounted B-tree (`32 KiB` leaves, `32 × 1 KiB` inline SWAR sub-block newline
  counts, inline branch length/line cache lines, and contiguous `RopeSlab`
  packing), fused UTF-8 validation and newline indexing into one parallel SWAR
  pass, added iterative cursor/subtree-pruned `rope_equal` and `rope_copy`, and
  bounded backward grapheme stepping (`7.3×` less rope heap on 100 MiB files,
  `2.0×` faster 100 MiB warm open, and `2.4–3.0×` faster bulk indentation).
- **Per-buffer & editor memory slimming:** Slimmed `buffer.Snapshot` (`584 B →
  88 B`), `buffer.Document` (`179.2 KiB → 21.6 KiB`, growable undo history),
  `Slot` (`24.0 KiB → 9.2 KiB`, lazy `FileConfig` and terminal directory), and
  `App` (`886.6 KiB → 520.5 KiB`, lazy `UiState`, `PluginState`,
  `PreviewSyntaxState`, `ConfigurationState`, and `Explorer` storage), cutting
  per-tab metadata by `6.6×` (`-172.5 KiB/tab`). Eliminated upfront `4 GiB`
  external-job reservations, `256 MiB` `:pipe` buffers, `1.1 MiB` explorer
  arrays, and clean-file `2×` recovery snapshot serialization/flattening.
- **Leak fixes & LSP / Tree-sitter performance:** Fixed `~1.66 MiB/edit` arena
  leaks in LSP inlay hints and semantic tokens, fixed PCRE2/JIT leaks on new
  searches, skipped identical diagnostic updates and unnecessary full-document
  LSP sync walks, added zero-copy incremental `ts_tree_edit` streaming for large
  files with precomputed capture lookup tables and warm injection caches, and
  restored the HarfBuzz ASCII shaping fast path on Nerd Fonts / ZedMono with
  bounded arena freelists.
- **GPU, TUI, and per-frame rendering:** Upgraded GPU VBO streaming to a 32K
  append-offset ring buffer with warm GL state and a solid-texel shader
  early-out, optimized software glyph blending and circular event queues,
  removed redundant TUI clear/diff passes, and eliminated per-frame PCRE2
  recompilation, quadratic selection/inlay/semantic/fold scans, and redundant
  `file_config()` `realpath()` calls.
- **Search, picker, disk watcher, explorers & keymaps:** Added early 8 KiB
  binary-file rejection and SWAR case-insensitive scanning in project search
  (`5.55×` faster on mixed source + binary trees), batched picker row transfer
  (`dna_picker_rows`), single-pass read+hash and dirty-gated inotify rebuilds in
  the disk watcher, $O(\text{depth})$ tree paths with heapsort, hashed word
  completion deduplication, single-edit `:comment`, and chunked text-object /
  Vim visual scans.

## Verification

- `dyn vet src`, `just fmt-check`, `just check-targets` (all 12 targets),
  `python3 tests/site.py`, `just soak` (300 lifecycle cycles, balanced native
  memory, 0 idle disk stats), and `just smoke`: pass with Dyn
  `0.1.0-preview.73`.

# DNA 0.1.0-preview.37

Experimental preview built with the published Dyn **0.1.0-preview.73** compiler,
SDK and runtime (`dna --version` reports `dna 0.1.0-preview.37`). Linux packages
continue to target glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and Arch), and
automated release packaging now also builds macOS ARM64 and Windows x64 bundles.

## Since preview 36

- **DCF-first configuration & `:config` targets:** Migrated `profiles/*.dcf`,
  `lsp.example.dcf`, and `plugin-catalog.dcf` / `plugin-catalog.example.dcf` to
  DCF (keeping legacy `.toml` fallbacks), removed redundant TOML example files,
  and added `:config <target>` (`global`, `project`, `languages`, `lsp`,
  `plugins`, `theme`, `dir`) with command-palette completion.
- **Window, tree explorer & picker UX:** Fixed `Ctrl-w w` / `Ctrl-w h/l/j/k`
  multi-pane hopping into and out of the docked tree explorer, added `Space c`
  to close a focused tree and `v`/`s` to split-open files from the tree, marked
  the active buffer with `• ` in the tree, added `Alt-v` / `Alt-s` (`Ctrl-s`)
  split-open across file/buffer/project-search/LSP pickers, added interactive
  split resizing (`Ctrl-w > < + -`) and pane swapping (`Ctrl-w x`), and added an
  optional slim clickable buffer bar (`editor.buffer_bar` / `:buffer-bar`).
- **Usability fixes:** Guarded `jump_back` when the jump list is empty, wired
  `Ctrl-n/p/j/k` and `j/k` navigation across LSP/diagnostics/replace-preview/
  explorer-apply lists, stripped CR/LF when pasting into single-line prompts,
  and added PageUp/PageDown fallback scrolling in project search.
- **LSP semantic tokens & Tree-sitter language injections:** Added lazily
  allocated `textDocument/semanticTokens/full` highlighting (`lsp.semantic_tokens`
  / `:semantic-tokens`) and bounded Tree-sitter language injections for Markdown
  fenced code blocks and HTML/Vue/Svelte `<script>`/`<style>` regions.
- **CLI & release automation (`17robots/kit`):** Added `dna schemas` (with
  `$dna` prefix registration in `dcf/prefixes.dcf`) and `dna self-update` /
  `dna update` (with Ed25519 minisign verification and bundle-safe updates),
  added `scripts/package_macos.py`, `scripts/package_windows.py`, and
  `.github/workflows/release.yml`, and modularized `tui.dyn`, `git_gutter.dyn`,
  `vim.dyn`, and `editing_input.dyn`.

## Verification

- `dyn vet src`, `just fmt-check`, `just check-targets` (all 12 targets),
  `dcf check` on configs/themes/registry, `python3 tests/site.py`,
  `minimal` & `terminal` profiles, and `just smoke`: pass with Dyn
  `0.1.0-preview.73`.

# DNA 0.1.0-preview.36

Experimental Linux x86-64 preview built with the published Dyn
**0.1.0-preview.73** compiler, SDK and runtime (`dna --version` reports
`dna 0.1.0-preview.36`). The package still needs only glibc 2.38 (Ubuntu 24.04,
Debian 13, Fedora 40 and current Arch).

## Since preview 35

- **Dyn preview 73 & grammar/library updates:** Pinned Dyn `0.1.0-preview.73`
  across `mise.toml` and CI (Linux CI now reads its Dyn pin directly from
  `mise.toml`), updated `tree-sitter-dyn` (`[_]T` wildcard support) and
  packaged `tree-sitter` to `0.27.2`, and updated `jdx/mise-action` to `v5.6.0`
  with `mise` `2026.12.6`.
- **DCF language registry & `$dna/languages` schema:** Migrated the Tree-sitter
  grammar catalogue from `languages/registry.toml` to `languages/registry.dcf`
  with a new `languages.schema.dcf` installed into `~/.dna/schemas`
  (`//@schema $dna/languages`). Custom `~/.config/dna/languages.dcf` entries
  (including unquoted DCF barewords) are supported alongside legacy
  `~/.config/dna/languages.toml` as a compatibility fallback.
- **Documentation & site:** Added the pure-Dyn DNA documentation site (`site/`
  on `kit/site` v0.4.0) and updated remaining theme, config, key, language,
  project, and plugin docs to DCF.
- **Cleanup & build fixes:** Removed the obsolete `sdk_compat.py` Darwin errno
  compatibility shim and unused `example/` directory, fixed `scripts/clean_scratch.py`
  filtering and `tests/native_triangle_bounds.py` default output path, and fixed
  `scripts/native_test.py` to invoke `sys.executable` so `mise` shims do not
  override `DYN_LIBRARY_PATH`.

## Verification

- `dyn vet src`, `just fmt-check`, `just check-targets` (all 12 targets),
  `dcf check` on configs/themes/registry, `python3 tests/site.py`, and
  `just smoke`: pass with Dyn `0.1.0-preview.73`.

# DNA 0.1.0-preview.35

Experimental Linux x86-64 preview built with the published Dyn
**0.1.0-preview.72** compiler, SDK and runtime (`dna --version` reports
`dna 0.1.0-preview.35`). The package still needs only glibc 2.38 (Ubuntu 24.04,
Debian 13, Fedora 40 and current Arch).

## Since preview 34

- **Dyn preview 72:** DNA builds with Dyn 0.1.0-preview.72, where integer
  overflow panics. The file, head and line hashes in the Git gutter and the
  fold signature wrap on purpose (`#wrapping`).
- **Unknown command ids panic:** a command id past the built-in commands is a bug,
  so DNA panics instead of quietly running Open File.
- **Text arena budget check:** `tests/native_text.py` compares each arena's
  backing bytes with the 1 MiB budget. The old sum wrapped, so the check never
  fired.

## Verification

- `dyn vet src`, `just fmt-check`, `just check-targets` (all 13 targets),
  `just test` and `just smoke`: pass with Dyn `0.1.0-preview.72`.

# DNA 0.1.0-preview.34

Experimental Linux x86-64 preview built with the published Dyn
**0.1.0-preview.68** compiler, SDK and runtime (`dna --version` reports
`dna 0.1.0-preview.34`). The package still needs only glibc 2.38 (Ubuntu 24.04,
Debian 13, Fedora 40 and current Arch).

## Since preview 33

- **Shared `$dna` schemas:** DNA installs `config.schema.dcf` and
  `theme.schema.dcf` in `~/.dna/schemas`, where `dcf check` and `dcf lsp`
  resolve the `$dna` prefix. Configs and themes start with
  `//@schema $dna/config` or `//@schema $dna/theme` wherever they live, with no
  schema copy beside them.
  - `--init-config` and `:config` install the schemas; the starter config uses
    `//@schema $dna/config`.
  - With a `.dcf` config, DNA installs missing schemas at startup and replaces
    them after an upgrade (`~/.dna/schemas/.version`).
  - `config.example.dcf` and `themes/*.dcf` use the prefix, so copies validate.

## Verification

- `dyn vet src`, `just fmt-check`, `just check-targets` (all 13 targets),
  debug/release/minimal/terminal builds, and `just smoke`: pass with Dyn
  `0.1.0-preview.68`.

# DNA 0.1.0-preview.33

Experimental Linux x86-64 preview built with the published Dyn
**0.1.0-preview.68** compiler, SDK and runtime (`dna --version` reports
`dna 0.1.0-preview.33`). The package still needs only glibc 2.38 (Ubuntu 24.04,
Debian 13, Fedora 40 and current Arch).

## Since preview 32

- **DCF configuration & schemas:** Native `.dcf` config (`config.dcf` / `dna.dcf`)
  and themes (`charcoal.dcf` / `light.dcf`) with embedded `config.schema.dcf` and
  `theme.schema.dcf` scaffolding via `:config` / `--init-config`, plus `:config-check`.
- **Git & Jujutsu (`jj`) workflow:** Pure `jj` and Git gutter signs, branch/`(jj)`
  status badge, colorized unified diff preview (`Space d` / `:diff`) with inline
  `r` hunk revert and `:hunk-revert`, interactive VCS changed-files picker (`Space G` /
  `:vcs-status` / `:changed`) with live preview, and async line blame (`Space B` /
  `:blame`).
- **Repositionable live-preview pickers & sticky scope breadcrumb:** Upgraded
  global search (`Space /`, smartcase + split syntax-colored preview), file picker
  (`Space f`, open-buffer ranking boost + nested/globstar `.gitignore`), workspace
  live diagnostics (`Space D` / `:diagnostics`), jump list (`Space j` / `:jumps` +
  `Ctrl-o`/`Ctrl-i` across file opens and search/diagnostic jumps), and LSP
  symbols/references (`Space s` / `Space S` / `gr` / `gd` / `gy` / `gi`). Added a
  Tree-sitter/declaration enclosing-scope breadcrumb (`scope` surface, inline in
  the status bar by default and repositionable via `:place scope dock top` /
  `float` / mouse drag).
- **Editing, folding, soft wrap & LSP polish:**
  - Code folding (`zc`/`zo`/`za`/`zM`/`zR`, `:fold`/`:unfold`/`:fold-all`/`:unfold-all`)
    with gutter fold markers and `[+N lines]` badges.
  - Soft word wrap (`editor.soft_wrap` / `:wrap`) with visual-line `gj`/`gk`
    navigation and vertical column ruler (`editor.ruler`).
  - Subtle LSP inlay hints (`textDocument/inlayHint`, `lsp.inlay_hints` / `:inlay-hints`),
    LSP signature help (`Space K`), direct LSP formatting (`Space F` / `format_on_save`),
    and scrollable/copyable hover and message dialogs (`j`/`k`/`y`).
  - Smart auto-indent/dedent, optional `auto_pairs`, live `:s/pat/rep/flags`
    match highlighting, per-file toggle in `:replace-preview`, matching bracket &
    in-buffer word occurrence highlights, GUI indent guides, live `[index/total]`
    search counters + `:noh`, `Ctrl-n` multi-cursor `select_next_occurrence`,
    `Alt-Up/Down` move/duplicate lines, `file:line[:col]` opening, and nested
    path creation/moves in the editable buffer explorer.
- **Modularization & memory hygiene:** Reduced inline `App` footprint by ~1 MiB
  via lazy subsystem arenas, decomposed large modules (`overlays`, `lsp_*`,
  `ex_*`, `vim_*`, `tree_view`, `explorer_plan`), and resolved all `dyn vet src`
  warnings.

## Verification

- `dyn vet src`, `just fmt-check`, `dcf check config.example.dcf`,
  `just check-targets` (all 12 Linux/macOS/Windows targets), all 5 build
  profiles (`debug`, `release`, `smoke`, `minimal`, `terminal`), and `just smoke`:
  pass with Dyn `0.1.0-preview.68`.
