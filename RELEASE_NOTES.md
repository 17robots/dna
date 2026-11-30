# DNA 0.1.0-preview.24

Experimental Linux x86-64 preview built with the published Dyn
**0.1.0-preview.53** compiler, SDK and runtime. It moves DNA from Dyn
preview 50 to preview 53, the release that froze Dyn's language and standard
library. Editing behaviour is unchanged. The package still needs only glibc 2.38
(Ubuntu 24.04, Debian 13, Fedora 40 and current Arch).

## Dyn preview 53

- **System calls:** the direct system calls in DNA's platform code use Dyn's
  `sys.syscallN` library functions and named call numbers instead of the
  removed `#syscall` builtin.
- **Atomics and clearing:** atomics use `core/sync/atomic`, and `mem.clear`
  became `#init`. `dyn fix` applied the remaining pre-freeze renames.
- **Native archive:** SDK symbols are localized by import-path name, which
  replaced the old `dyn_m` module prefix.
- **Generated code:** Dyn source generated or embedded by tests and scripts
  follows the same rules.
- **Faster release build:** small error-returning calls and one-line helpers
  now inline, and system calls run in place.

## Verification

- `just smoke`: 139 checks pass with the published preview 53 SDK.
- CI: Linux, macOS and Windows build on preview 53.
