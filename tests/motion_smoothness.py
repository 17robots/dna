#!/usr/bin/env python3
"""Cursor and scroll smoothness of the production motion code, frame by frame.

Compiles src/motion, the motion helpers of src/animation.dyn and the primary
caret block of src/view.dyn with the default settings from
src/settings/options.dyn, then replays scripted input (a held j at the scroll
margin, a held l, typing, half pages, jumps, a far jump) against a 60 Hz
display: animation frames start 3 ms before each refresh, input frames
present at once, and each refresh shows the last frame committed before it.
The checks read the frames the display would show, so they catch text or a
caret that jumps a line per key, stalls between steps, judders unevenly, or
moves by uneven time steps. No window, GPU or timer is used.
"""
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import private_display  # hides the desktop display; see tests/private_display.py

ROOT = Path(__file__).resolve().parents[1]
DYN = os.environ.get('DYN', str(ROOT.parent/'dyn/compiler/build/dyn-release'))
PERIOD = 1000.0/60.0
LINE = 20.0
CELL = 9.0


def function(source, name):
    start = source.index('fn '+name+'(')
    body = source.index('{', start)
    depth, end = 1, body+1
    while depth:
        if source[end] == '{': depth += 1
        elif source[end] == '}': depth -= 1
        end += 1
    return source[start:end]+'\n'


def default(key):
    options = (ROOT/'src/settings/options.dyn').read_text()
    found = re.search(r'key: "'+key+r'".*?default_value: "([0-9.]+)"', options)
    assert found, key
    value = found.group(1)
    return value if '.' in value else value+'.0'


animation = (ROOT/'src/animation.dyn').read_text()
view = (ROOT/'src/view.dyn').read_text()
helpers = ''.join(line+'\n' for line in animation.splitlines() if line.startswith('const '))
helpers += ''.join(function(animation, name) for name in ('animation_time', 'motion_clock', 'animated_follow', 'distance', 'cursor_step_snaps', 'cursor_trail_duration', 'corner_x', 'corner_y', 'draw_cursor_trail', 'editing_scroll_visible', 'animated_scroll'))
primary_start = view.index('  cursor_target_x :=')
primary = view[primary_start:view.index('  if focused {\n    draw_extra_cursors', primary_start)]

BASE = '''use motion "./motion"
use platform "./platform"
use "std/console"
struct MotionClock { now: f32, reduced: bool }
struct Animation { now: f32, line: f32, active: bool, reset: bool }
struct View { reduced_motion: bool, insert: bool, animation: Animation, scroll_x, scroll_y: f32, refresh_ms: f32 }
struct Config { smooth_cursor: bool, smooth_scroll: bool, scroll_animation_ms: f32, cursor_animation_ms: f32, cursor_trail_size: f32, cursor_thickness: f32 }
struct App { view: View, config: Config }
struct Typography { cell: f32, line: f32, points: f32, scale: f32 }
struct CursorTrail { corners: [8]motion.Tween, durations: [4]f32, target_x, target_y: f32 }
struct AnimatedView { x, y, cursor_x, cursor_y: motion.Tween, trail: CursorTrail }
struct Rgb { red, green, blue: u8 }
struct Theme { cursor: Rgb }
fn theme() Theme { return Theme{} }
fn paint(renderer: rawptr, color: Rgb) bool { return true }
fn draw_primary(app: *App, visual: *AnimatedView, typography: *Typography, caret_x, caret_y, scroll_x, scroll_y: f32) {
  renderer: rawptr = nil
  origin: f32 = 0.0
  margin: f32 = 0.0
  focused := true
  cursor_width: f32 = 2.0
  if !app.view.insert {
    cursor_width = typography.cell
  }
  caret_screen_x := origin + caret_x - app.view.scroll_x
  caret_screen_y := margin + caret_y - app.view.scroll_y
''' + primary + '''}
'''
PLATFORM = '''#raw
pub struct Rect { x, y, width, height: f32 }
pub struct Vertex { x, y, red, green, blue, alpha, u, v: f32 }
pub last: Rect
pub trail: bool
pub low_x: f32
pub low_y: f32
pub high_x: f32
pub high_y: f32
pub fn fill(renderer: rawptr, rect: *const Rect) bool {
  last = rect.*
  return true
}
pub fn geometry(renderer: rawptr, texture: rawptr, vertices: *const Vertex, count: i32, indices: *const i32, index_count: i32) bool {
  trail = true
  list := #slice(vertices, #cast(usize, count))
  low_x = list[0].x
  high_x = list[0].x
  low_y = list[0].y
  high_y = list[0].y
  for index in 0..#cast(usize, count) {
    if list[index].x < low_x { low_x = list[index].x }
    if list[index].x > high_x { high_x = list[index].x }
    if list[index].y < low_y { low_y = list[index].y }
    if list[index].y > high_y { high_y = list[index].y }
  }
  return true
}
'''
# Each scenario: start line, start column, insert mode, [(ms, action, amount)],
# end. Actions: 1 lines down, 2 columns right, 3 type a character, 4 Enter.
def held(action, count):
    return [(100.0+index*1000.0/30.0, action, 1) for index in range(count)]
SCENARIOS = {
    'held_j': (36, 0, False, held(1, 45), 2000.0),
    'held_l': (10, 0, False, held(2, 45), 2000.0),
    'typing': (10, 0, True, [(100.0+index*83.0, 3, 1) for index in range(24)]+[(2100.0, 4, 1)], 2600.0),
    'half_page': (10, 0, False, [(100.0, 1, 20), (700.0, 1, 20), (740.0, 1, 20)], 1500.0),
    'jumps': (10, 0, False, [(100.0, 2, 6), (400.0, 1, 10), (700.0, 2, -30), (1000.0, 1, -8)], 1500.0),
    'far': (10, 0, False, [(100.0, 1, 3000)], 900.0),
}


def program(name):
    line, column, insert, script, end = SCENARIOS[name]
    count = len(script)
    return BASE+helpers+'''
fn main() {
  times: [%(n)d]f32 = [%(times)s]
  actions: [%(n)d]i32 = [%(actions)s]
  amounts: [%(n)d]i32 = [%(amounts)s]
  app := App{ config: Config{ smooth_cursor: true, smooth_scroll: true, scroll_animation_ms: %(scroll)s, cursor_animation_ms: %(cursor)s, cursor_trail_size: %(trail)s, cursor_thickness: 2.0 } }
  app.view.insert = %(insert)s
  app.view.animation.line = %(line_height)s
  app.view.animation.now = -1000000.0
  app.view.refresh_ms = %(period)s
  typography := Typography{ cell: %(cell)s, line: %(line_height)s, points: 15.0, scale: 1.0 }
  visual := AnimatedView{}
  line: i32 = %(line)d
  column: i32 = %(column)d
  next: usize = 0
  refresh: f32 = 0.0
  first := true
  for refresh < %(end).1f {
    // The animation frame for the refresh after this one starts 3 ms ahead;
    // input arriving before it is answered by its own frame first.
    start := refresh + app.view.refresh_ms - 3.0
    for first || (next < %(n)d && times[next] < start) || app.view.animation.active {
      answering := first || (next < %(n)d && times[next] < start)
      t := start
      if answering && !first {
        t = times[next]
      }
      if first {
        t = 0.0
      }
      for next < %(n)d && times[next] <= t {
        act := actions[next]
        if act == 1 { line += amounts[next] }
        if act == 2 || act == 3 { column += amounts[next] }
        if act == 4 {
          line += 1
          column = 0
        }
        if line < 0 { line = 0 }
        if column < 0 { column = 0 }
        next += 1
      }
      app.view.animation.now = animation_time(app.view.animation.now, #cast(f32, #cast(u64, t)), app.view.refresh_ms, answering)
      app.view.animation.active = false
      app.view.animation.reset = first
      caret_y := #cast(f32, line) * typography.line
      caret_x := #cast(f32, column) * typography.cell
      margin := 3.0 * typography.line
      if caret_y - margin < app.view.scroll_y { app.view.scroll_y = caret_y - margin }
      if caret_y + typography.line + margin > app.view.scroll_y + 800.0 { app.view.scroll_y = caret_y + typography.line + margin - 800.0 }
      if app.view.scroll_y < 0.0 { app.view.scroll_y = 0.0 }
      if caret_x - 2.0 * typography.cell < app.view.scroll_x { app.view.scroll_x = caret_x - 2.0 * typography.cell }
      if caret_x + 3.0 * typography.cell > app.view.scroll_x + 800.0 { app.view.scroll_x = caret_x + 3.0 * typography.cell - 800.0 }
      if app.view.scroll_x < 0.0 { app.view.scroll_x = 0.0 }
      animated_scroll(motion_clock(&app), &app.view.animation.active, app.config.smooth_scroll, app.config.scroll_animation_ms, &visual, app.view.scroll_x, app.view.scroll_y, 800.0, first)
      if app.view.insert {
        editing_scroll_visible(&visual, caret_x, caret_y, typography.cell, typography.line, 800.0, 800.0, app.view.scroll_x, app.view.scroll_y)
      }
      platform.trail = false
      draw_primary(&app, &visual, &typography, caret_x, caret_y, visual.x.value, visual.y.value)
      // How far the trail reaches beyond the caret it follows.
      reach: f32 = 0.0
      if platform.trail {
        caret := platform.last
        reach = caret.x - platform.low_x
        if platform.high_x - caret.x - caret.width > reach { reach = platform.high_x - caret.x - caret.width }
        if caret.y - platform.low_y > reach { reach = caret.y - platform.low_y }
        if platform.high_y - caret.y - caret.height > reach { reach = platform.high_y - caret.y - caret.height }
        if reach < 0.001 { reach = 0.001 }
      }
      // Shown at the first refresh at least a millisecond after it starts.
      shown := refresh + app.view.refresh_ms
      if t + 1.0 > shown { shown += app.view.refresh_ms }
      console.println("{} {} {} {} {} {} {} {}", shown, app.view.animation.now, visual.y.value, visual.x.value, platform.last.x, platform.last.y, reach, app.view.scroll_y)
      first = false
      if !answering { break }
    }
    refresh += app.view.refresh_ms
  }
}
''' % dict(n=count, times=', '.join('%.3f' % item[0] for item in script), actions=', '.join(str(item[1]) for item in script),
           amounts=', '.join(str(item[2]) for item in script), scroll=default('scroll_animation_ms'), cursor=default('cursor_animation_ms'),
           trail=default('cursor_trail_size'), insert='true' if insert else 'false', line=line, column=column, end=end,
           period='%.6f' % PERIOD, cell='%.1f' % CELL, line_height='%.1f' % LINE)


def displayed(output):
    # Keyed by refresh number; a refresh without a new frame repeats the last.
    shown = {}
    for row in output.splitlines():
        values = [float(value) for value in row.split()]
        shown[int(round(values[0]/PERIOD))] = dict(zip(('shown', 'now', 'scroll_y', 'scroll_x', 'caret_x', 'caret_y', 'trail', 'target_y'), values))
    frames = []
    last = None
    for refresh in range(min(shown), max(shown)+1):
        last = shown.get(refresh, last)
        frames.append(last)
    return frames


def steps(frames, key):
    return [b[key]-a[key] for a, b in zip(frames, frames[1:])]


def check(name, frames):
    failures = []
    scroll = steps(frames, 'scroll_y')
    moving = [index for index, value in enumerate(scroll) if abs(value) > 0.01]
    # Motion advances one refresh per shown frame while anything moves.
    times = [b['now']-a['now'] for a, b in zip(frames, frames[1:])]
    for index, value in enumerate(times):
        active = abs(scroll[index]) > 0.01 or frames[index+1]['trail'] > 0.0
        if active and index > 0 and (abs(scroll[index-1]) > 0.01 or frames[index]['trail'] > 0.0) and abs(value-PERIOD) > 1.5:
            failures.append('motion time step %.1f ms between shown frames' % value)
            break
    if name == 'held_j':
        run = scroll[moving[0]:moving[-1]+1]
        if any(abs(value) <= 0.01 for value in run):
            failures.append('held j scroll stalls between repeats')
        if max(abs(value) for value in run) > LINE*0.75:
            failures.append('held j scroll jumps %.1f px in one frame' % max(abs(value) for value in run))
        steady = run[10:-10]
        mean = sum(steady)/len(steady)
        uneven = sum(abs(a-b) for a, b in zip(steady, steady[1:]))/len(steady)/mean
        if uneven > 0.3:
            failures.append('held j scroll judders: frame-to-frame step varies %.0f%%' % (uneven*100))
        carets = {round(frame['caret_y'], 2) for frame in frames[moving[0]:]}
        if len(carets) != 1:
            failures.append('caret at the scroll margin moves while the text scrolls: %s' % sorted(carets)[:4])
    if name == 'half_page':
        largest = max(abs(value) for value in scroll)
        if largest > 160.0:
            failures.append('half page jumps %.0f px in one frame' % largest)
        if len(moving) < 12:
            failures.append('half page settles in %d frames' % len(moving))
        for index, value in enumerate(scroll):
            if index > 0 and value < -0.01:
                failures.append('half page scroll reverses')
                break
    if name in ('held_l', 'typing', 'jumps'):
        trails = sum(1 for frame in frames if frame['trail'] > 0.0)
        caret_moves = sum(1 for value in steps(frames, 'caret_x') if abs(value) > 0.01)+sum(1 for value in steps(frames, 'caret_y') if abs(value) > 0.01)
        if trails < caret_moves:
            failures.append('%d caret steps but only %d trail frames' % (caret_moves, trails))
    if name == 'typing':
        # Short steps trail briefly: never more than three frames per key.
        # (The final Enter is a long move with a full trail.)
        frames = [frame for frame in frames if frame['shown'] < 2100.0]
        longest = 0
        current = 0
        for frame in frames:
            current = current+1 if frame['trail'] > 0.0 else 0
            longest = max(longest, current)
        if longest > 3:
            failures.append('typing trail lingers %d frames' % longest)
        if max(frame['trail'] for frame in frames) > CELL*2.0+0.01:
            failures.append('typing trail reaches %.1f px' % max(frame['trail'] for frame in frames))
    if name == 'far':
        largest = max((abs(value) for value in scroll[moving[0]+1:]), default=0.0) if moving else 0.0
        if len(moving) < 3 or largest > 800.0*0.15+0.01:
            failures.append('far jump: %d frames, %.0f px after landing' % (len(moving), largest))
    return failures


failures = []
with tempfile.TemporaryDirectory(prefix='dna-motion-smoothness-') as temporary:
    work = Path(temporary)
    for name in SCENARIOS:
        stage = work/name
        stage.mkdir()
        shutil.copytree(ROOT/'src/motion', stage/'motion')
        (stage/'platform').mkdir()
        (stage/'platform/platform.dyn').write_text(PLATFORM)
        (stage/'main.dyn').write_text(program(name))
        binary = work/(name+'-test')
        subprocess.run(['python3', str(ROOT/'scripts/compile.py'), DYN, 'build', str(stage), '--release', '--output', str(binary)], check=True, timeout=120, stdout=subprocess.DEVNULL)
        result = subprocess.run([str(binary)], capture_output=True, text=True, timeout=10, check=True)
        found = check(name, displayed(result.stdout))
        failures += [name+': '+item for item in found]
        if not found:
            print('PASS motion smoothness: '+name, flush=True)
if failures:
    raise AssertionError('\n'.join(failures))
