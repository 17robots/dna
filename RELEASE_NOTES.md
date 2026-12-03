# DNA 0.1.0-preview.29

Experimental Linux x86-64 preview built with the published Dyn
**0.1.0-preview.65** compiler, SDK and runtime. This release adds native DCF
configuration and editing, direct `dyn fmt` / `dcf fmt` formatting, a Linux
Landlock plugin sandbox, and editor polish. The package still needs only
glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and current Arch).

## Native DCF configuration & language support

- **DCF config & themes:** DNA reads `config.dcf`, project `dna.dcf`, and
  `.dcf` theme files natively (with legacy `config.toml` / `dna.toml` fallback),
  shipping canonical `config.schema.dcf`, `config.example.dcf`, and
  `theme.schema.dcf`.
- **Config CLI & validation:** `dna --init-config` generates a commented
  starter `config.dcf`, and `:config-check` validates config and theme files
  with line/column diagnostics.
- **First-class `.dcf` editing:** Bundled `tree-sitter-dcf` `v0.4.1` grammar
  (`9ba78279`) and `dcf.scm` highlights, built-in `.dcf` filetype/commenting/icon,
  and default `dcf lsp` language server registration.

## Formatting & editing ergonomics

- **Native `dyn fmt` / `dcf fmt` integration:** `:format`, Helix `=`, and
  `format_on_save` format `.dyn` buffers directly via `dyn fmt -` (Dyn preview
  65) and `.dcf` buffers via `dcf fmt -`, falling back to LSP formatting when
  appropriate.
- **Visual tab-stop movement & IME polish:** Vertical `j`/`k` cursor movement
  respects visual tab-stop columns, IME preedit displays with an underline and
  caret, and undo history / explorer limits increased to 256 undo states and
  1024 explorer entries.

## Linux plugin sandbox

- **Kernel-enforced Landlock confinement:** On Linux kernels with Landlock
  (ABI v1–v4+), external plugins spawn with `PR_SET_NO_NEW_PRIVS`,
  `RLIMIT_CORE = 0`, read-only filesystem access restricted to the plugin
  directory, executable parent directory, and system runtime libraries
  (`/dev/null` rw), plus ABI v4 TCP bind/connect blocking.

## Since preview 28

- Pinned Dyn `0.1.0-preview.65` and `tree-sitter-dcf` `v0.4.1` (`9ba78279`).

## Verification

- `just fmt-check`, `just check-targets` (all 12 Linux/macOS/Windows targets),
  `just test`, and `just smoke` (including live Linux Landlock plugin sandbox
  tests): pass with the published Dyn `0.1.0-preview.65` SDK.
- CI: Linux checks and the Ubuntu 24.04 glibc 2.38 package verified across
  Ubuntu 24.04, Debian 13 and Fedora 40.
