# DNA 0.1.0-preview.27

Experimental Linux x86-64 preview built with the published Dyn
**0.1.0-preview.63** compiler, SDK and runtime. It moves DNA from Dyn
preview 62 to preview 63. Editing behaviour is unchanged. The package still
needs only glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and current Arch).

## Dyn preview 63

- **Pinned SDK:** `mise.toml` and the Linux CI workflow select Dyn
  `0.1.0-preview.63` with its published checksums.
- **Formatting:** DNA sources, tests and examples are formatted with the
  preview 63 `dyn fmt` (struct literals print as `P{ x: 1 }`; parentheses
  around whole conditions are dropped). No behaviour change.
- **Tests:** the clone-save test's source patch follows the new struct
  literal layout.
- `dyn check` and `dyn vet` report nothing new on preview 63; no index,
  format-string or template changes were needed.

## Since preview 25

Preview 26 (Dyn preview 62) kept the completion popup steady while typing,
stopped diagnostics on untouched lines from blinking during re-analysis,
updated the Dyn syntax grammar, and adopted `dyn.dcf` workspace discovery.

## Verification

- `just test` and `just smoke` (139 steps): pass with the published
  preview 63 SDK.
- `just fmt-check`: clean.
- CI: Linux checks and the Ubuntu 24.04 glibc 2.38 package verified across
  Ubuntu 24.04, Debian 13 and Fedora 40.
