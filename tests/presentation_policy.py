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
struct View {vsync,vsync_supported:bool,refresh_ms:f32,animation:Animation,vblank_ns:i64,vblank_period:f32}
struct Config {frame_interval_ms:f32}
struct App {view:View,config:Config,render_pending:u64}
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
'''
with tempfile.TemporaryDirectory(prefix='dna-presentation-') as temporary:
    stage=Path(temporary)
    (stage/'platform').mkdir()
    (stage/'platform/platform.dyn').write_text('''pub struct DisplayMode {refresh:f32}
pub last:i32=-1
pub fn render_vsync(renderer:rawptr,interval:i32)bool {last=interval
 return true}
pub fn window_display(window:rawptr)u32{return 0}
pub fn display_mode(display:u32)*const DisplayMode{return nil}
''')
    (stage/'main.dyn').write_text(base+function(view,'present_pacing')+function(scheduler,'animation_interval')+function(scheduler,'display_refresh')+function(scheduler,'refresh_phase_wait')+function(scheduler,'present_observe')+cases)
    for mode in os.environ.get('DNA_SMOKE_MODES','debug release').split():
        binary=stage/'test'
        subprocess.run(['python3',str(ROOT/'scripts/compile.py'),DYN,'build',str(stage),'--'+mode,'--output',str(binary)],check=True,stdout=subprocess.DEVNULL)
        subprocess.run([str(binary)],check=True)
        print('PASS presentation pacing ('+mode+'): missing/144Hz refresh, configured floor, input bypass, animation and idle, refresh phase and period')
# Pacing must use animation state computed by this draw, immediately before swap.
draw=view[view.index('fn draw('):view.index('fn draw_document(')]
assert draw.index('animation_begin(')<draw.index('present_pacing(')<draw.index('platform.present(')<draw.index('present_observe('), 'presentation uses previous frame animation state'
# Background slices wake the loop early; an animation frame must still wait for its time.
main=(ROOT/'src/main.dyn').read_text()
assert 'if app.view.animation.active && animation_wait_ms(app, platform.ticks()) == 0 {' in main, 'background wakes draw animation frames early'
