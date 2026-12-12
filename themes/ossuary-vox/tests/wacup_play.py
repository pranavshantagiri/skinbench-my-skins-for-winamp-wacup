"""Drive WACUP through the classic Winamp IPC messages for a silent playback test.

    python tests/wacup_play.py mute      -> prints previous volume, sets volume 0
    python tests/wacup_play.py play
    python tests/wacup_play.py stop
    python tests/wacup_play.py volume N  -> restore volume (0-255)
"""
import ctypes, sys
user32 = ctypes.windll.user32
WM_USER, WM_COMMAND = 0x400, 0x111
h = user32.FindWindowW('Winamp v1.x', None)
if not h:
    sys.exit('WACUP main window not found')
cmd = sys.argv[1]
if cmd == 'mute':
    prev = user32.SendMessageW(h, WM_USER, -666 & 0xFFFFFFFF, 122)
    print('previous volume', prev)
    user32.SendMessageW(h, WM_USER, 0, 122)
elif cmd == 'volume':
    user32.SendMessageW(h, WM_USER, int(sys.argv[2]), 122)
elif cmd == 'play':
    user32.SendMessageW(h, WM_COMMAND, 40045, 0)
elif cmd == 'stop':
    user32.SendMessageW(h, WM_COMMAND, 40047, 0)
elif cmd == 'pause':
    user32.SendMessageW(h, WM_COMMAND, 40046, 0)
