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
