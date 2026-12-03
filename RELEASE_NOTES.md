# DNA 0.1.0-preview.28

Experimental Linux x86-64 preview built with the published Dyn
**0.1.0-preview.64** compiler, SDK and runtime. This release removes flicker
and makes motion smooth, in the style of Neovide. The package still needs only
glibc 2.38 (Ubuntu 24.04, Debian 13, Fedora 40 and current Arch).

## No flicker

- **Diagnostics stop blinking while you type.** A new diagnostic on the line
  being edited shows after a 500 ms pause in typing, instead of hiding and
  reappearing on every key. The problem count in the status bar no longer
  makes the bar jump. Diagnostics below an edit move with their text.
- **Completion stays open within a word.** An automatic answer with no
  matches no longer closes a list that still matches the typed word.
- **Other lines keep their colors while code is unfinished.** Typing
  `counts.` or an unclosed bracket no longer recolors the line below. The
  tree-sitter-dyn grammar is pinned to `b74da434`, which reserves statement
  keywords. DNA keeps the shown colors of unchanged lines while a syntax error
  sits between them and the edit.

## Smooth motion

- **Frames follow the compositor.** On Wayland, DNA asks the compositor
  for each frame through Dyn preview 64's new frame signal, and times motion
  by the refresh that shows it. Holding `j` no longer hiccups. X11 keeps
  measured pacing.
- **Keys never wait behind animation frames:** about 0.5–1 ms instead of
  9.5 ms while something animates.
- **One-line scrolls glide.** The caret stays still while the text slides,
  and every caret move leaves a trail.
- **New defaults:** cursor and scroll animations last 150 ms.
- **Tests:** `tests/frame_flicker.py`, `tests/motion_smoothness.py`,
  `tests/syntax_unfinished.py`, `tests/native_syntax_unfinished_frames.py`
  and a frame-capture harness, `tests/frame_capture.py`.

## Since preview 27

- Pinned Dyn `0.1.0-preview.64`.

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
