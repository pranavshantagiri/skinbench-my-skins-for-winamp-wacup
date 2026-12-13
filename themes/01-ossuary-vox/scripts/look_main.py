"""Quick composition check: renders the main window in its resting state."""
import sys, os, time
sys.path.insert(0, os.path.dirname(__file__))
from relief import downsample, hires_preview
from PIL import Image
import main_window as mw

OUT = os.path.join(os.path.dirname(__file__), '..', 'previews')
t = time.time()
sc = mw.build({'thumbs': {'seek': 60, 'vol': 40, 'bal': 12}})
mw.fill_glow(sc, 'vol', 0.75)
lin = sc.render()
print('render', round(time.time() - t, 1), 's')
hires_preview(lin, 1650).save(os.path.join(OUT, 'look_main_hires.png'))
small = Image.fromarray(downsample(lin))
small.save(os.path.join(OUT, 'look_main_1x.png'))
small.resize((275 * 3, 116 * 3), Image.NEAREST).save(os.path.join(OUT, 'look_main_1x_zoom3.png'))
