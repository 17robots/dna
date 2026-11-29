# DNA 0.1.0-preview.23

Experimental Linux x86-64 preview built with the published Dyn
**0.1.0-preview.50** compiler, SDK and runtime. It moves DNA from Dyn
preview 41 to preview 50, replaces DNA's private platform helpers with Dyn's
standard library, merges the two settings systems into one options table, and
fixes five bugs. The package still needs only glibc 2.38 (Ubuntu 24.04, Debian 13,
Fedora 40 and current Arch).

## Fixes

- **`[terminal]` config section:** a config with a `[terminal]` section
  (`shell`, `terminal_escape`) failed to load. It now loads.
- **Sorting in batch line edits:** a stray index increment in the insertion
  sort could skip a line.
- **UTF-8 truncation:** language-server failure reasons, diagnostic text and
  diff previews could end in a lone UTF-8 lead byte. They now cut on a
  character boundary.
- **Completion replace fallback:** the fallback edit for completions without a
  text edit never ran. It does now.
- **Tree explorer names:** repeatedly folding and unfolding a large tree could
  exhaust the explorer's name store.

## Settings

- One options table now drives validation, defaults, `:set`, `:settings` and
  the settings view, replacing two systems that had drifted
  (`close_last_buffer` was missing from `:settings`).
- An out-of-range `font_size` or `line_height` is refused before it is stored.
- A 977-input comparison against preview 22 showed every other accepted
  configuration behaves the same.

## Speed

- Cheaper per-allocation render-trace check, cached theme lookups, O(1) layout
  membership, indexed language-server document offsets instead of flattening
  the document, and less duplicate work in the palette, dialogs, hover and
  search.

## Platform and toolchain

- Built with Dyn preview 50. Files, PATH lookup, text algorithms, processes,
  PTYs and terminal sessions now use Dyn's standard library instead of
  per-platform copies in DNA.
- Linux and macOS share one Unix file for common platform code; the platform
  layer no longer carries SDL names.
- Language-server requests and other numbered states are named enums.

## Compatibility

Configuration, document and session formats are unchanged from preview 22,
apart from `[terminal]` sections now loading.

## Qualification

Cross-target `dyn check` (Linux, Windows, macOS), formatting, the Linux test
suite and the CI matrix (including native host-adapter checks on Linux, macOS,
Windows x64 and Windows ARM64) pass on Dyn preview 50. The package is built in
a clean Ubuntu 24.04 container.

See `PRERELEASE.md` for the remaining limitations.
