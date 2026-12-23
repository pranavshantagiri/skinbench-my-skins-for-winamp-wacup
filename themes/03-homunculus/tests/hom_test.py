"""Launch WACUP with HOMUNCULUS, capture every layout and every expression, then close
WACUP and restore the user's settings.

    python tests/hom_test.py <out_dir>

Run it with the DPI override removed (see the handoff notes), otherwise PrintWindow
captures a 1x painting clipped by a 1.5x region. Volume is set to 0 while the test
plays a track; winamp.ini and studio.xnf are restored afterwards, so nothing sticks.
"""
import ctypes, ctypes.wintypes as wt, os, re, shutil, subprocess, sys, time
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', '01-ossuary-vox', 'tests'))
src = open(os.path.join(HERE, '..', '..', '01-ossuary-vox', 'tests', 'wacup_probe.py'), encoding='utf-8').read()
probe = {'__name__': 'probe'}
exec(compile(src.split('wins = windows_of()')[0].replace("out = sys.argv[1] if len(sys.argv) > 1 else '.'", "out = '.'")
             .replace('os.makedirs(out, exist_ok=True)', ''), 'probe', 'exec'), probe)
capture, region_mask = probe['capture'], probe['region_mask']

ctypes.windll.user32.SetProcessDPIAware(); u = ctypes.windll.user32
out = sys.argv[1] if len(sys.argv) > 1 else 'test_out'
os.makedirs(out, exist_ok=True)
cfg = os.path.expandvars(r'%APPDATA%\WACUP')
backups = {}
for f in ('winamp.ini', 'studio.xnf'):
    p = os.path.join(cfg, f); backups[p] = p + '.hom-test'; shutil.copy(p, backups[p])
ini = os.path.join(cfg, 'winamp.ini')
t = open(ini, encoding='mbcs').read()
open(ini, 'w', encoding='mbcs').write(re.sub(r'(?m)^skin=.*$', 'skin=HOMUNCULUS', t))

# skin-px centres of the ear buttons, read from the generated XML
player = open(os.path.join(HERE, '..', 'skin', 'HOMUNCULUS', 'player.xml'), encoding='utf-8').read()
def centre(bid):
    m = re.search(r'<button id="%s"[^>]*?x="(\d+)" y="(\d+)" image="hom\.([^"]+)"' % bid, player)
    im = Image.open(os.path.join(HERE, '..', 'skin', 'HOMUNCULUS', 'img', m.group(3) + '.png'))
    return int(m.group(1)) + im.width // 2, int(m.group(2)) + im.height // 2

p = subprocess.Popen([r'C:\Program Files (x86)\WACUP\wacup.exe'])
try:
    h = 0
    for i in range(240):
        h = u.FindWindowW('Winamp v1.x', None)
        if h: break
        time.sleep(0.25)
    u.SendMessageW(h, 0x400, 0, 122)                           # IPC_SETVOLUME 0
    for i in range(24):
        if u.SendMessageW(h, 0x400, 0, 104) == 1:
            u.SendMessageW(h, 0x111, 40046, 0); print('paused resumed playback'); break
        time.sleep(0.25)
    time.sleep(3)
    P = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
    def windows(cls='BaseWindow_RootWnd'):
        hs = []
        def cb(w, l):
            pid = wt.DWORD(); u.GetWindowThreadProcessId(w, ctypes.byref(pid))
            b = ctypes.create_unicode_buffer(64); u.GetClassNameW(w, b, 64)
            tt = ctypes.create_unicode_buffer(256); u.GetWindowTextW(w, tt, 256)
            r = wt.RECT(); u.GetWindowRect(w, ctypes.byref(r))
            if pid.value == p.pid and u.IsWindowVisible(w) and b.value == cls:
                hs.append((tt.value, w, (r.left, r.top, r.right, r.bottom)))
            return True
        u.EnumWindows(P(cb), 0)
        return hs

    def dialogs():
        """Any message box WACUP raised (a script error would show here)."""
        out_ = []
        for title, d, _ in windows('#32770'):
            texts = []
            def cb(c, l):
                b = ctypes.create_unicode_buffer(512); u.GetWindowTextW(c, b, 512)
                if b.value: texts.append(b.value)
                return True
            u.EnumChildWindows(d, P(cb), 0)
            out_.append((title, texts))
        return out_

    def main_window():
        """Each layout is its own window: take the visible one that is the player."""
        for _ in range(40):
            cand = [x for x in windows() if x[0] not in ('Media Library', 'Playlist Editor', 'Big Clock', 'Video', 'Album Art')
                    and x[2][2] - x[2][0] > 100 and x[2][3] - x[2][1] > 100]
            if cand:
                return cand[-1][1]
            time.sleep(0.25)
        print('  no player window visible:', windows())
        cand = [x for x in windows() if x[0] not in ('Media Library', 'Playlist Editor', 'Big Clock', 'Video', 'Album Art')
                and x[2][2] - x[2][0] > 0 and x[2][3] - x[2][1] > 0]
        if len(cand) != 1:
            print('  player windows:', [(c[0][:30], c[2]) for c in cand])
        return cand[-1][1]

    for x in windows(): print(x[0], x[2])
    print('dialogs after load:', dialogs())

    def grab():
        w = main_window()
        u.InvalidateRect(w, None, 1); u.UpdateWindow(w); time.sleep(0.2)
        r = wt.RECT(); u.GetWindowRect(w, ctypes.byref(r)); ww, hh = r.right - r.left, r.bottom - r.top
        return w, ww, hh, capture(w, ww, hh)

    def shot(name):
        time.sleep(1.3)
        w, ww, hh, img = grab()
        m, kind = region_mask(w, ww, hh)
        a = np.asarray(img).copy()
        if m is not None:
            a[~m] = (40, 30, 70)
        Image.fromarray(a).save(os.path.join(out, name + '.png'))
        st = {1: 'playing', 3: 'paused', 0: 'stopped'}.get(u.SendMessageW(h, 0x400, 0, 104), '?')
        print(f'{name}: {ww}x{hh}, region kind {kind}, inside {None if m is None else int(m.sum())} px, WACUP {st}')
        return np.asarray(img)

    def click(x, y):
        w = main_window(); l = (y << 16) | x
        u.PostMessageW(w, 0x0200, 0, l); time.sleep(0.05)
        u.PostMessageW(w, 0x0201, 1, l); time.sleep(0.05); u.PostMessageW(w, 0x0202, 0, l); time.sleep(1.5)

    def box(bid):
        m = re.search(r'<animatedlayer id="%s" x="(\d+)" y="(\d+)" w="(\d+)" h="(\d+)"' % bid, player)
        x, y, w_, h_ = map(int, m.groups()); return x, y, x + w_, y + h_

    # the script: the knob follows the volume (stopped, so nothing is heard)
    kx0, ky0, kx1, ky1 = box('knob')
    u.SendMessageW(h, 0x400, 0, 122); time.sleep(1.5); k0 = np.asarray(grab()[3])[ky0:ky1, kx0:kx1].astype(int)
    u.SendMessageW(h, 0x400, 255, 122); time.sleep(1.5); k1 = np.asarray(grab()[3])[ky0:ky1, kx0:kx1].astype(int)
    print('  WACUP volume now (IPC_GETVOLUME):', u.SendMessageW(h, 0x400, -666, 122))
    u.SendMessageW(h, 0x400, 0, 122)
    print('script/knob: mean change between volume 0 and 255:', round(float(np.abs(k1 - k0).mean()), 2))
    Image.fromarray(np.hstack([k0, k1]).astype(np.uint8)).resize(((kx1 - kx0) * 8, (ky1 - ky0) * 4), Image.NEAREST).save(os.path.join(out, 'knob_0_255.png'))
    # expressions, in the full layout: stop -> dormant, play -> awake, pause -> lidded
    u.SendMessageW(h, 0x111, 40047, 0); time.sleep(1); shot('stop')
    u.SendMessageW(h, 0x111, 40045, 0); time.sleep(1.5); shot('play')
    # the script: over ~8 s of (muted) play the eyes should blink, glance or change pupil
    ex0, ey0, ex1, ey1 = box('eyes'); seen = set()
    for i in range(40):
        a = np.asarray(grab()[3])[ey0:ey1, ex0:ex1]
        seen.add(hash(a.tobytes())); time.sleep(0.2)
    print('script/eyes: distinct eye frames seen while playing:', len(seen))
    u.SendMessageW(h, 0x111, 40046, 0); time.sleep(1); shot('pause')
    u.SendMessageW(h, 0x111, 40047, 0); time.sleep(0.5)
    # the script while stopped: the dormant eyes should crack open at least once in ~20 s
    seen = set()
    for i in range(80):
        seen.add(hash(np.asarray(grab()[3])[ey0:ey1, ex0:ex1].tobytes())); time.sleep(0.25)
    print('script/dream: distinct eye states while stopped:', len(seen))
    u.SendMessageW(h, 0x400, 0, 122); time.sleep(1.5); k0 = np.asarray(grab()[3])[ky0:ky1, kx0:kx1].astype(int)
    u.SendMessageW(h, 0x400, 255, 122); time.sleep(1.5); k1 = np.asarray(grab()[3])[ky0:ky1, kx0:kx1].astype(int)
    u.SendMessageW(h, 0x400, 0, 122)
    print('script/knob while stopped (2nd try):', round(float(np.abs(k1 - k0).mean()), 2))
    print('dialogs now:', dialogs())
    # fold the arms with the ears: normal -> (left ear) pl -> (right ear) head -> (left ear) eq -> (right ear) normal
    el, er = centre('earl'), centre('earr')
    click(*el); shot('layout_pl_only')
    click(*er); shot('layout_head')
    click(*el); shot('layout_eq_only')
    click(*er); shot('layout_full')
finally:
    hw = u.FindWindowW('Winamp v1.x', None)
    if hw: u.PostMessageW(hw, 0x10, 0, 0)
    try: p.wait(20)
    except Exception: p.kill()
    for f, b in backups.items():
        shutil.copy(b, f); os.remove(b)
    print('closed, settings restored')
