# DNA 0.1.0-preview.32

Experimental Linux x86-64 preview built with the published Dyn
**0.1.0-preview.68** compiler, SDK and runtime. This release updates DNA to Dyn
`0.1.0-preview.68`, resolves all `dyn vet` warnings across `src/`, and bumps the
embedded version string (`dna --version` reports `dna 0.1.0-preview.32`). The
package still needs only glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and
current Arch).

## Since preview 30

- **Updated Dyn toolchain to `0.1.0-preview.68`:** Pins Dyn `0.1.0-preview.68`
  in `mise.toml` and CI, picking up x86-64/AArch64 SIMD register promotion,
  stdlib audit/performance fixes, and `MIT OR Apache-2.0` licensing.
- **Clean `dyn vet` across `src/`:** Removed 5 unused imports, replaced 12
  unused side-effect locals with `_ = ...`, extracted `open_freetype_fallback`
  in `src/text/native.dyn`, and cleaned redundant casts.
- **Version metadata synced:** Bumped `DnaVersion`, `README.md`,
  `docs/install.md`, and `RELEASE_NOTES.md` to `0.1.0-preview.32`.

## Verification

- `dyn vet src`, `just fmt-check`, `just check-targets` (all 12
  Linux/macOS/Windows targets), `just build`, `just build release`, and
  `just smoke`: pass with the published Dyn `0.1.0-preview.68` SDK.
- CI: Linux checks and the Ubuntu 24.04 glibc 2.38 package verified across
  Ubuntu 24.04, Debian 13 and Fedora 40.
