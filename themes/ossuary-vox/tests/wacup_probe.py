"""Probe a running WACUP: read the window region Windows actually applied to each
skinned window and capture each skinned window with PrintWindow.

    python tests/wacup_probe.py <out_dir>

Prints each window's region as a pixel count and writes:
    wacup_main.png, wacup_<class>.png, wacup_region_<class>.png/.npy (white = inside)
"""
import ctypes, ctypes.wintypes as wt, sys, os
import numpy as np
from PIL import Image

user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32
out = sys.argv[1] if len(sys.argv) > 1 else '.'
os.makedirs(out, exist_ok=True)


def windows_of(pid_name='wacup.exe'):
    import subprocess
    pids = set()
    for line in subprocess.run(['tasklist', '/fo', 'csv', '/nh'], capture_output=True, text=True).stdout.splitlines():
        parts = [p.strip('"') for p in line.split('","')]
        if parts and parts[0].lower() == pid_name:
            pids.add(int(parts[1]))
    found = []
    EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)

    def cb(h, l):
        pid = wt.DWORD()
        user32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if pid.value in pids and user32.IsWindowVisible(h):
            buf = ctypes.create_unicode_buffer(256)
            user32.GetClassNameW(h, buf, 256)
            r = wt.RECT()
            user32.GetWindowRect(h, ctypes.byref(r))
            found.append((buf.value, h, (r.left, r.top, r.right - r.left, r.bottom - r.top)))
        return True
    user32.EnumWindows(EnumProc(cb), 0)
    return found


def capture(h, w, hgt):
    hdc = user32.GetWindowDC(h)
    mdc = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, hgt)
    gdi32.SelectObject(mdc, bmp)
    user32.PrintWindow(h, mdc, 2)

    class BIH(ctypes.Structure):
        _fields_ = [('biSize', wt.DWORD), ('biWidth', wt.LONG), ('biHeight', wt.LONG), ('biPlanes', wt.WORD),
                    ('biBitCount', wt.WORD), ('biCompression', wt.DWORD), ('biSizeImage', wt.DWORD),
                    ('biXPelsPerMeter', wt.LONG), ('biYPelsPerMeter', wt.LONG), ('biClrUsed', wt.DWORD), ('biClrImportant', wt.DWORD)]
    bih = BIH(ctypes.sizeof(BIH), w, -hgt, 1, 32, 0, 0, 0, 0, 0, 0)
    buf = (ctypes.c_ubyte * (w * hgt * 4))()
    gdi32.GetDIBits(mdc, bmp, 0, hgt, buf, ctypes.byref(bih), 0)
    gdi32.DeleteObject(bmp); gdi32.DeleteDC(mdc); user32.ReleaseDC(h, hdc)
    a = np.frombuffer(buf, np.uint8).reshape(hgt, w, 4)[..., [2, 1, 0]]
    return Image.fromarray(a.copy())


def region_mask(h, w, hgt):
    rgn = gdi32.CreateRectRgn(0, 0, 0, 0)
    kind = user32.GetWindowRgn(h, rgn)
    if kind in (0, 1):   # ERROR or NULLREGION -> no region set
        gdi32.DeleteObject(rgn)
        return None, kind
    m = np.zeros((hgt, w), bool)
    for y in range(hgt):
        for x in range(w):
            if gdi32.PtInRegion(rgn, x, y):
                m[y, x] = True
    gdi32.DeleteObject(rgn)
    return m, kind


wins = windows_of()
for cls, h, (x, y, w, hgt) in wins:
    print(f'{cls:24} {w}x{hgt} at {x},{y}')
    if w <= 0 or hgt <= 0 or w > 3000:
        continue
    img = capture(h, w, hgt)
    img.save(os.path.join(out, f'wacup_{cls.replace(" ", "_").replace(".", "")}.png'))
    tag = cls.replace(' ', '_').replace('.', '')
    if cls == 'Winamp v1.x':
        img.save(os.path.join(out, 'wacup_main.png'))
    m, kind = region_mask(h, w, hgt)
    if m is None:
        print(f'  {cls}: no region applied (GetWindowRgn kind {kind})')
    else:
        print(f'  {cls} region: {int(m.sum())} px inside, {int((~m).sum())} px transparent (kind {kind})')
        Image.fromarray((m * 255).astype(np.uint8)).save(os.path.join(out, f'wacup_region_{tag}.png'))
        np.save(os.path.join(out, f'wacup_region_{tag}.npy'), m)
