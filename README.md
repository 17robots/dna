# DNA

A native modal editor written in [Dyn](https://github.com/17robots/dyn). The
window shows your document, with line numbers and a slim status line.
Commands, search, files and buffer switching open as keyboard popups. It runs
as a native window (Linux Wayland/X11, macOS Cocoa, Windows Win32; OpenGL) or
in a terminal (`--tui`), with no web runtime. Helix-style and Vim keymaps are
built in.

DNA is an **experimental preview**. Read [PRERELEASE.md](PRERELEASE.md) for
the known limitations before relying on it.

## Install

Release bundles are published for **Linux x86-64** (needs **glibc 2.38 or
newer**, e.g. Ubuntu 24.04, Debian 13, Fedora 39+, Arch), **macOS ARM64**, and
**Windows x64**. The window frontend uses a system monospace font and the host's
desktop graphics libraries.

```sh
mise use -g 'github:17robots/dna[prerelease=true,strip_components=1,bin_path=.]@0.1.0-preview.61'
dna path/to/file.dyn
dna path/to/file.dyn:42 other.dyn
dna path/to/project
```

Passing multiple files opens each in its own buffer (with optional `:LINE` or
`:LINE:COL` jumps); nonexistent paths in an existing directory open as named
empty buffers, and file/directory symlinks follow to their targets safely on
save. Language servers are installed separately. Desktop menu entries, older
releases and the extracted package are covered in
[docs/install.md](docs/install.md).

## First five minutes

| To | Do |
| --- | --- |
| See command-line options | `dna --help` |
| Open the help buffer in the editor | `:help` (key reference only: `:keys`) |
| Open a file (supports `path:line[:col]`) | `Space f`, or `:e path[:line[:col]]` |
| Search across the project (smartcase + preview) | `Space /` (and `:replace-preview text`) |
| Git / `jj` diff, changed files, or line blame | `Space d` (`r` reverts hunk), `Space G`, `Space B` |
| Diagnostics, symbols, references, or jump list | `Space D`, `Space s` / `Space S`, `gr`, `Space j` (`Ctrl-o` / `Ctrl-i`) |
| Fold blocks or toggle soft word wrap | `zc` / `zo` / `za` / `zM` / `zR` (or `:fold` / `:unfold`), `:wrap` |
| Reposition any panel or sticky scope bar | `:place SURFACE float\|dock\|cursor\|default` (or drag with mouse) |
| Insert text, then go back to normal mode | `i`, then Escape |
| Save / save and close | `:w` / `:x` |
| Close the buffer / discard and close | `:q` / `:q!` |
| Quit / discard everything and quit | `:qa` / `:qa!` |
| Run any command | `:` then type; arrows pick a row, Enter runs it |
| See the leader menu | Space |
| Switch keymap | `:keymap vim` or `:keymap helix` |
| Re-read recent status-line messages | `:messages` |

An unknown command reports `Not an editor command` instead of running the
closest match. Settings live in `~/.config/dna/config.dcf` (validated by
[config.schema.dcf](config.schema.dcf), installed for `dcf` as
`//@schema $dna/config`); run `dna --init-config` or start from
[config.example.dcf](config.example.dcf).

## Documentation

- [Keys](docs/keys.md): the Helix-style and Vim keymaps, menus, text objects
- [Helix compatibility](docs/helix-compatibility.md): every Helix default binding, measured
- [Configuration](docs/configuration.md): settings, fonts and layout files
- [Themes](docs/themes.md): built-in themes and writing your own
- [Languages](docs/languages.md): grammars, highlighting and language servers
- [Explorer](docs/explorer.md): the editable directory buffer and file tree
- [Projects](docs/projects.md): project directory, terminals, tasks, sessions, plugins
- [Saving and recovery](docs/saving.md): saving, recovery and external changes
- [Current limits](docs/limits.md)
- [Plugins](PLUGINS.md) and the [release notes](RELEASE_NOTES.md)

For contributors:

- [Building from source](docs/building.md): the pinned Dyn SDK, native macOS
  and Windows builds, renderers
- [Dyn version policy](docs/dyn-versions.md): when DNA ports to a new Dyn preview
- [Validation](docs/internals/validation.md): checks, ownership and latency tests
- [Design](docs/design.md) and [implementation notes](docs/implementation.md)
- [History](docs/history/): past migration notes and reviews

## Build from source

The pinned Dyn SDK and its checksums are in [mise.toml](mise.toml).

```sh
mise install
mise exec -- just run            # debug build of the window frontend
mise exec -- just run-release    # optimized build
mise exec -- just smoke          # full Linux check suite
```

Run `just deps` once after cloning. See [docs/building.md](docs/building.md)
for compiler development, other platforms and renderer options.

## License

[MIT](LICENSE).
