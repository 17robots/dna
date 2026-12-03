#!/usr/bin/env python3
"""Exercise production pacing with a missing display mode and vsync transitions."""
import os
from pathlib import Path
import subprocess
import tempfile
import private_display  # hides the desktop display; see tests/private_display.py
ROOT = Path(__file__).resolve().parents[1]
DYN = os.environ.get('DYN', str(ROOT.parent/'dyn/compiler/build/dyn-release'))
def function(source, name):
    start = source.index('fn '+name+'(')
    body = source.index('{', start)
    depth, end = 1, body+1
    while depth:
        if source[end] == '{': depth += 1
        elif source[end] == '}': depth -= 1
        end += 1
    return source[start:end]+'\n'
view = (ROOT/'src/view.dyn').read_text()
scheduler = (ROOT/'src/scheduler.dyn').read_text()
base = '''use platform "./platform"
struct Animation {active:bool,frame:u64,frame_ns:i64}
struct Views {vsync,vsync_supported:bool,refresh_ms:f32,animation:Animation,vblank_ns:i64,vblank_period:f32,frame_signal:bool,frame_ids:[8]u64,frame_starts:[8]i64,frame_learned:u64,frame_delay_ns:i64,frame_lead_ready:bool}
struct Config {frame_interval_ms:f32}
struct App {view:Views,config:Config,render_pending:u64}
const RenderKey:u64=1
const RenderText:u64=2
const RenderMouse:u64=4
const RenderIme:u64=8
const RenderWindow:u64=16
fn answering_input(app:*const App)bool{return (app.render_pending&(RenderKey|RenderText|RenderMouse|RenderIme|RenderWindow))!=0}
'''
cases = '''fn main(){
 app:=App{config:Config{frame_interval_ms:4.0}}
 display_refresh(&app,nil)
 if app.view.refresh_ms<16.0 || animation_interval(&app)<16 {#panic("unknown native refresh spins animation at 250 Hz")}
 app.view.refresh_ms=1000.0/144.0
 if animation_interval(&app)!=7 {#panic("timer wakes before the fractional refresh deadline")}
 app.config.frame_interval_ms=20.0
 if animation_interval(&app)!=20 {#panic("configured animation floor ignored")}
 app.view.vsync_supported=true
 app.view.animation.active=true
 present_pacing(&app,nil)
 if !app.view.vsync || platform.last!=1 {#panic("animation not synchronized")}
 if animation_interval(&app)!=20 {#panic("vsync floor ignored")}
 app.config.frame_interval_ms=4.0
 app.view.refresh_ms=1000.0/60.0
 if animation_interval(&app)!=15 {#panic("vsync without a phase must start shortly before the next refresh")}
 app.config.frame_interval_ms=20.0
 app.render_pending=RenderText
 present_pacing(&app,nil)
 if app.view.vsync || platform.last!=0 {#panic("input delayed by animation vsync")}
 app.render_pending=0
 app.view.animation.active=false
 present_pacing(&app,nil)
 if app.view.vsync {#panic("settled frame retains animation pacing")}
 app.view.vsync_supported=false
 app.view.animation.active=true
 present_pacing(&app,nil)
 if app.view.vsync {#panic("unsupported vsync enabled")}
 phase_checks()
 signal_checks()
}
fn between(value,low,high:i32,message:[]const u8) {if value<low || value>high {#panic(message)}}
// Refresh phase: animation frames start 3 ms before a refresh, one per refresh,
// so a vsync present waits briefly instead of a whole refresh with input queued.
fn phase_checks(){
 v:i64=1000000000
 ms:i64=1000000
 if refresh_phase_wait(0,16.67,0,v)!= -1 {#panic("no measured phase must use the interval")}
 between(refresh_phase_wait(v,16.67,v-3*ms,v+ms/5),13,14,"frame after a waited present must start before the next refresh")
 if refresh_phase_wait(v,16.67,v-3*ms,v+13*ms+ms/2)!=0 {#panic("frame due just before its refresh")}
 if refresh_phase_wait(v,16.67,v-3*ms,v+20*ms)!=0 {#panic("late wake must be due at once, not pushed a refresh")}
 between(refresh_phase_wait(v,16.67,v+13*ms+ms/2,v+14*ms),15,17,"two animation frames in one refresh")
 between(refresh_phase_wait(v,16.67,v+5*ms,v+5*ms+ms/2),8,9,"input frame mid-refresh must not delay the next animation frame a refresh")
 if refresh_phase_wait(v,16.67,v,v+2500*ms)!= -1 {#panic("stale phase must fall back to the interval")}
 app:=App{config:Config{frame_interval_ms:4.0}}
 app.view.refresh_ms=1000.0/60.0
 present_observe(&app,v-10*ms,v)
 if app.view.vblank_ns!=0 {#panic("present without vsync measured as a refresh")}
 app.view.vsync=true
 present_observe(&app,v-ms/2,v)
 if app.view.vblank_ns!=0 {#panic("present that did not wait measured as a refresh")}
 present_observe(&app,v-10*ms,v)
 if app.view.vblank_ns!=v || app.view.vblank_period!=0.0 {#panic("first waited present sets the phase only")}
 present_observe(&app,v+10*ms,v+16*ms+700000)
 if app.view.vblank_period<16.6 || app.view.vblank_period>16.8 {#panic("refresh period from successive waits")}
 present_observe(&app,v+40*ms,v+50*ms)
 if app.view.vblank_period<16.6 || app.view.vblank_period>16.8 {#panic("a wait spanning two refreshes must count as two")}
 fast:=App{config:Config{frame_interval_ms:4.0}}
 fast.view.refresh_ms=1000.0/60.0
 fast.view.vsync=true
 present_observe(&fast,v-5*ms,v)
 present_observe(&fast,v+2*ms,v+6*ms+940000)
 if fast.view.vblank_period<6.9 || fast.view.vblank_period>7.0 {#panic("144 Hz refresh not measured")}
}
// Frame signal: every present is immediate, the next animation frame starts
// when the window system asks for it, and motion time follows the refresh
// grid of presentation feedback.
fn signal_checks(){
 ms:i64=1000000
 app:=App{config:Config{frame_interval_ms:4.0}}
 app.view.vsync_supported=true
 app.view.frame_signal=true
 app.view.animation.active=true
 platform.last=-1
 present_pacing(&app,nil)
 if app.view.vsync || platform.last==1 {#panic("frame signal presents must not wait for vsync")}
 waiting:=platform.FrameTiming{frame:5,requested:5,signaled:4}
 if signal_wait_ms(&waiting,1000,1010,4.0,-1)!=240 {#panic("an outstanding signal waits (with patience)")}
 if signal_wait_ms(&waiting,1000,1300,4.0,-1)!=0 {#panic("a lost signal must not stop motion")}
 due:=platform.FrameTiming{frame:5,requested:5,signaled:5}
 if signal_wait_ms(&due,1000,1001,4.0,-1)!=3 || signal_wait_ms(&due,1000,1010,4.0,-1)!=0 {#panic("a signaled frame is due after the floor")}
 // A frame drawn before the signal requested it again, which drops the
 // pending request: the next frame is due when that signal was, after the floor.
 if signal_wait_ms(&waiting,1000,1001,4.0,12)!=12 || signal_wait_ms(&waiting,1000,1001,4.0,0)!=3 || signal_wait_ms(&waiting,1000,1010,4.0,0)!=0 {#panic("a replaced signal is due when it would have come")}
 if signal_wait_ms(&waiting,1000,1010,4.0,500)!=240 {#panic("patience still bounds a replaced signal")}
 if replaced_wait_ms(0,5*ms)!=-1 || replaced_wait_ms(5*ms,6*ms)!=0 || replaced_wait_ms(5*ms+1,5*ms)!=1 || replaced_wait_ms(9*ms,5*ms)!=4 {#panic("replaced signal wait rounds up")}
 period:i64=16666667
 grid:=platform.FrameTiming{frame:20,requested:20,signaled:20,signal_ns:1000*ms,refresh_ns:period}
 if frame_anchor(&grid,1000*ms+5*ms)!=1000*ms {#panic("a frame within the refresh follows its signal")}
 if frame_anchor(&grid,1000*ms+3*period+ms)!=1000*ms+3*period {#panic("after a pause, the latest repaint on the grid")}
 unknown:=platform.FrameTiming{signal_ns:1000*ms}
 if frame_anchor(&unknown,1000*ms)!=0 {#panic("no anchor without a refresh period")}
 // A replaced frame's signal: the repaint after the frame that requested it.
 if replaced_signal_ns(&grid,period,1000*ms+ms)!=1000*ms+period+period/8 {#panic("replaced signal one refresh after the answered one")}
 if replaced_signal_ns(&grid,period,1000*ms+3*period+ms)!=1000*ms+4*period+period/8 {#panic("replaced signal after a pause follows the grid")}
 never:=platform.FrameTiming{}
 if replaced_signal_ns(&grid,0,1000*ms)!=0 || replaced_signal_ns(&unknown,period,999*ms)!=0 || replaced_signal_ns(&never,period,ms)!=0 {#panic("no replaced signal without a grid")}
 measured:=Views{vblank_period:8.0}
 unmeasured:=Views{}
 if signal_period_ns(&measured,&unknown)!=8*ms || signal_period_ns(&measured,&grid)!=period || signal_period_ns(&unmeasured,&unknown)!=0 {#panic("signal period from feedback, then measured")}
 view:=Views{}
 // Frame 21 answers the signal at 1000 ms and is shown 40 ms later.
 frame_start(&view,&grid,1000*ms+ms)
 shown:=platform.FrameTiming{frame:21,requested:21,signaled:20,signal_ns:1000*ms,presented:21,shown_ns:1040*ms,refresh_ns:period}
 frame_learn(&view,&shown)
 if view.frame_delay_ns!=40*ms {#panic("delay from the answered signal to the screen")}
 // A later frame, however late in its refresh, lands on the shown grid.
 later:=platform.FrameTiming{frame:22,requested:22,signaled:22,signal_ns:1000*ms+period,presented:21,shown_ns:1040*ms,refresh_ns:period}
 lead:=frame_lead_ms(&view,&later,1000*ms+period+9*ms)
 if lead<30.9 || lead>31.1 {#panic("lead to the shown refresh after the answered signal")}
 // A frame that replaced another is never learned.
 other:=Views{}
 other.frame_ids[23%8]=15
 replaced:=platform.FrameTiming{presented:23,shown_ns:1090*ms,refresh_ns:period}
 frame_learn(&other,&replaced)
 if other.frame_delay_ns!=0 {#panic("replaced frames teach no delay")}
 if frame_lead_ms(&other,&later,1000*ms+period)!=0.0 {#panic("no lead before a delay is known")}
}
'''
with tempfile.TemporaryDirectory(prefix='dna-presentation-') as temporary:
    stage=Path(temporary)
    (stage/'platform').mkdir()
    (stage/'platform/platform.dyn').write_text('''use pacing "vendor/window/pacing"
pub type FrameTiming = pacing.Timing
pub fn frame_due(timing:*const FrameTiming)bool{return pacing.due(timing)}
pub fn frame_refresh_near(timing:*const FrameTiming,at:i64)i64{return pacing.refresh_near(timing,at)}
pub struct DisplayMode {refresh:f32}
pub last:i32=-1
pub fn render_vsync(renderer:rawptr,interval:i32)bool {last=interval
 return true}
pub fn window_display(window:rawptr)u32{return 0}
pub fn display_mode(display:u32)*const DisplayMode{return nil}
''')
    (stage/'main.dyn').write_text(base+function(view,'present_pacing')+function(scheduler,'animation_interval')+function(scheduler,'display_refresh')+function(scheduler,'refresh_phase_wait')+function(scheduler,'present_observe')+function(scheduler,'refresh_observe')+'const FrameSignalPatience: u64 = 250\n'+''.join(function(scheduler,name) for name in ('deadline_wait','signal_wait_ms','replaced_wait_ms','signal_period_ns','replaced_signal_ns','frame_anchor','frame_start','frame_learn','frame_lead_ms'))+cases)
    for mode in os.environ.get('DNA_SMOKE_MODES','debug release').split():
        binary=stage/'test'
        subprocess.run(['python3',str(ROOT/'scripts/compile.py'),DYN,'build',str(stage),'--'+mode,'--output',str(binary)],check=True,stdout=subprocess.DEVNULL)
        subprocess.run([str(binary)],check=True)
        print('PASS presentation pacing ('+mode+'): missing/144Hz refresh, configured floor, input bypass, animation and idle, refresh phase and period, frame signal, replaced signals and presentation grid')
# Pacing must use animation state computed by this draw, immediately before swap.
draw=view[view.index('fn draw('):view.index('fn draw_document(')]
assert draw.index('animation_begin(')<draw.index('present_pacing(')<draw.index('platform.present(')<draw.index('present_observe('), 'presentation uses previous frame animation state'
# Every present asks for the next frame signal before it commits.
assert draw.index('present_pacing(')<draw.index('platform.frame_request(')<draw.index('platform.present('), 'present without a frame request'
# A frame signal received while polling must end that wait.
gui=(ROOT/'src/platform/gui.dyn').read_text()
wait=gui[gui.index('fn gui_wait_timeout('):]
assert wait.index('gui_poll(')<wait.index('after.signaled != before.signaled')<wait.index('window_api.wait('), 'a received frame signal does not end the wait'
# Background slices wake the loop early; an animation frame must still wait for its time.
main=(ROOT/'src/main.dyn').read_text()
assert 'if app.view.animation.active && animation_wait_ms(app, platform.ticks()) == 0 {' in main, 'background wakes draw animation frames early'
