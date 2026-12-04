# DNA 0.1.0-preview.30

Experimental Linux x86-64 preview built with the published Dyn
**0.1.0-preview.67** compiler, SDK and runtime. This release updates DNA to Dyn
`0.1.0-preview.67`, improves `.dcf` syntax highlighting contrast, and refreshes
syntax grammars automatically after `:language-install`. The package still needs
only glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and current Arch).

## Since preview 29

- **Updated Dyn toolchain to `0.1.0-preview.67`:** Pins Dyn `0.1.0-preview.67`
  in `mise.toml` and CI, picking up the `--release` fused-select register
  allocation fix (`preview.66`) and hidden non-exported executable symbols
  (`preview.67`, preventing root `pub` symbols from interposing shared-library
  calls).
- **Immediate syntax reload after `:language-install`:** When a language
  grammar installation terminal finishes, DNA releases cached syntax state so
  newly installed tree-sitter grammars take effect immediately without
  restarting the editor.
- **DCF highlight palette alignment:** Maps `.dcf` keys (`schema_rule`,
  `member`, quoted keys) to `@function` and table headers to `@type` in
  `languages/queries/dcf.scm`, matching DNA's HCL palette.

## Verification

- `just fmt-check`, `just check-targets` (all 12 Linux/macOS/Windows targets),
  `just build`, `just build release`, and `just smoke`: pass with the published
  Dyn `0.1.0-preview.67` SDK.
- CI: Linux checks and the Ubuntu 24.04 glibc 2.38 package verified across
  Ubuntu 24.04, Debian 13 and Fedora 40.
