"""HOMUNCULUS behaviour, compiled straight to MAKI bytecode by maki_write.py.

One copy runs in every layout. A 40 ms timer drives it:
  - while playing, the eyes are open: the pupils widen on loud passages and narrow on
    quiet ones, the head blinks every few seconds, twitches its gaze, and now and then
    follows the mouse pointer for a while;
  - while stopped, the face is dormant, but every so often the eyes crack open for a moment;
  - the temple knob turns with the volume (-135..+135 degrees);
  - a new track rolls a CRT channel change over the cranium screen;
  - three quick clicks on the bridge of the nose make it grin.
Eye frame = pupil * 15 + (gy + 1) * 5 + (gx + 2); frames 45 and 46 are half-closed and closed.
"""
from maki_write import Script, SYSTEM, TIMER, GROUP, LAYER, ANIMLAYER, GUIOBJECT, INT

HALF, CLOSED = 45, 46
KNOB_FRAMES = 33
CRT_FRAMES = 8


def build(n_eye_frames):
    s = Script()
    S = s.system
    sysc = lambda name, *a: ('call', S, SYSTEM, name, list(a))
    lay = s.obj(GROUP)
    eyes, knob, crt = s.obj(ANIMLAYER), s.obj(ANIMLAYER), s.obj(ANIMLAYER)
    grin, nose = s.obj(LAYER), s.obj(LAYER)
    tick = s.obj(TIMER)
    t, next_blink, blink, gx, gy, pupil, follow, glance = (s.int() for _ in range(8))
    crt_phase, grin_t, clicks, click_t, doze, vu, frame, tmp = (s.int() for _ in range(8))
    mx, my, vol, ex, ey = (s.int() for _ in range(5))
    lastvol = s.int()
    px, py = s.int(), s.int()                         # onLeftButtonDown parameters
    newvol = s.int(); title = s.string()
    find = lambda v, name: ('set', v, ('call', lay, GROUP, 'findObject', [name]))
    status = sysc('getStatus')
    rnd = lambda n: sysc('random', n)

    s.function('turn', [                               # knob frame for the volume in vol
        ('set', lastvol, vol),
        ('set', tmp, ('/', ('*', vol, KNOB_FRAMES - 1), 255)),
        ('do', ('call', knob, ANIMLAYER, 'gotoFrame', [tmp]))])
    s.function('knob', [                               # polled every tick: dragging, hotkeys and other apps all turn it
        ('set', vol, sysc('getVolume')),
        ('if', ('!=', vol, lastvol), [('fn', 'turn')])])
    s.function('mode', [                               # the eyes are a layer over the face while playing
        ('if', ('&&', ('==', status, 1), ('==', grin_t, 0)),
         [('do', ('call', eyes, ANIMLAYER, 'show', []))],
         [('do', ('call', eyes, ANIMLAYER, 'hide', []))])])
    num = lambda n: n if n >= 0 else ('neg', -n)
    clamp = lambda v, lo, hi: [('if', ('<', v, num(lo)), [('set', v, num(lo))]),
                               ('if', ('>', v, hi), [('set', v, hi)])]
    s.function('look', [
        ('set', vu, ('/', ('+', sysc('getLeftVuMeter'), sysc('getRightVuMeter')), 2)),
        ('set', pupil, 0),
        ('if', ('>', vu, 190), [('set', pupil, 1)]),
        ('if', ('<', vu, 50), [('set', pupil, 2)]),
        ('if', ('>', follow, 0),
         [('set', follow, ('-', follow, 1)),
          ('set', ex, ('+', ('call', lay, GROUP, 'clientToScreenX', [('call', eyes, ANIMLAYER, 'getLeft', [])]), 90)),
          ('set', ey, ('+', ('call', lay, GROUP, 'clientToScreenY', [('call', eyes, ANIMLAYER, 'getTop', [])]), 17)),
          ('set', gx, ('/', ('-', sysc('getMousePosX'), ex), 70)),
          ('set', gy, ('/', ('-', sysc('getMousePosY'), ey), 70))] + clamp(gx, -2, 2) + clamp(gy, -1, 1) +
         [('if', ('==', follow, 0), [('set', gx, 0), ('set', gy, 0)])],
         [('if', ('>', glance, 0),
           [('set', glance, ('-', glance, 1)),
            ('if', ('==', glance, 0), [('set', gx, 0), ('set', gy, 0)])],
           [('if', ('==', rnd(260), 0),                 # a twitch: a sudden look somewhere else
             [('set', gx, ('-', rnd(5), 2)), ('set', gy, ('-', rnd(3), 1)), ('set', glance, ('+', 6, rnd(30)))]),
            ('if', ('==', rnd(500), 0), [('set', follow, ('+', 75, rnd(150)))])])]),
        ('set', next_blink, ('-', next_blink, 1)),
        ('if', ('<=', next_blink, 0), [('set', blink, 1), ('set', next_blink, ('+', 70, rnd(130)))]),
        ('if', ('>', blink, 0),
         [('set', frame, HALF),
          ('if', ('==', blink, 2), [('set', frame, CLOSED)]),
          ('if', ('==', blink, 3), [('set', frame, CLOSED)]),
          ('set', blink, ('+', blink, 1)),
          ('if', ('>', blink, 4), [('set', blink, 0)])],
         [('set', frame, ('+', ('+', ('*', pupil, 15), ('*', ('+', gy, 1), 5)), ('+', gx, 2)))]),
        ('do', ('call', eyes, ANIMLAYER, 'gotoFrame', [frame]))])
    s.function('dream', [                              # stopped: the eyes sometimes crack open
        ('set', doze, ('-', doze, 1)),
        ('if', ('<=', doze, 0), [('set', doze, ('+', 250, rnd(500)))]),
        ('if', ('==', doze, 12), [('do', ('call', eyes, ANIMLAYER, 'gotoFrame', [HALF])), ('do', ('call', eyes, ANIMLAYER, 'show', []))]),
        ('if', ('==', doze, 1), [('do', ('call', eyes, ANIMLAYER, 'hide', []))])])

    s.on(S, SYSTEM, 'onScriptLoaded', [], [
        ('set', lay, sysc('getScriptGroup')),
        find(eyes, 'eyes'), find(knob, 'knob'), find(crt, 'crt'), find(grin, 'grin'), find(nose, 'nose'),
        ('set', tick, ('new', TIMER)),
        ('do', ('call', tick, TIMER, 'setDelay', [40])),
        ('set', next_blink, ('+', 50, rnd(100))),
        ('set', lastvol, ('neg', 1)),
        ('set', doze, ('+', 100, rnd(300))),
        ('fn', 'knob'), ('fn', 'mode'),
        ('do', ('call', tick, TIMER, 'start', []))])
    s.on(S, SYSTEM, 'onScriptUnloading', [], [('do', ('call', tick, TIMER, 'stop', []))])
    for ev in ('onPlay', 'onResume', 'onPause', 'onStop'):
        s.on(S, SYSTEM, ev, [], [('fn', 'mode')])
    s.on(S, SYSTEM, 'onVolumeChanged', [newvol], [('set', vol, newvol), ('fn', 'turn')])
    s.on(S, SYSTEM, 'onTitleChange', [title], [('set', crt_phase, 1)])
    s.on(nose, LAYER, 'onLeftButtonDown', [px, py], [
        ('set', clicks, ('+', clicks, 1)), ('set', click_t, 25),
        ('if', ('>=', clicks, 3),
         [('set', clicks, 0), ('set', grin_t, 70),
          ('do', ('call', eyes, ANIMLAYER, 'hide', [])), ('do', ('call', grin, LAYER, 'show', []))])])
    s.on(tick, TIMER, 'onTimer', [], [
        ('set', t, ('+', t, 1)),
        ('fn', 'knob'),
        ('if', ('>', crt_phase, 0),
         [('do', ('call', crt, ANIMLAYER, 'show', [])),
          ('do', ('call', crt, ANIMLAYER, 'gotoFrame', [('-', crt_phase, 1)])),
          ('set', crt_phase, ('+', crt_phase, 1)),
          ('if', ('>', crt_phase, CRT_FRAMES), [('set', crt_phase, 0), ('do', ('call', crt, ANIMLAYER, 'hide', []))])]),
        ('if', ('>', click_t, 0), [('set', click_t, ('-', click_t, 1)), ('if', ('==', click_t, 0), [('set', clicks, 0)])]),
        ('if', ('>', grin_t, 0),
         [('set', grin_t, ('-', grin_t, 1)),
          ('if', ('==', grin_t, 0), [('do', ('call', grin, LAYER, 'hide', [])), ('fn', 'mode')])],
         [('if', ('==', status, 1), [('fn', 'look')]),
          ('if', ('==', status, 0), [('fn', 'dream')])])])
    return s.compile()
