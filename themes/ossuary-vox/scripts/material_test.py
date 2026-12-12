"""Material calibration sheet: renders each material on simple forms, at hi-res and native size."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from relief import *

OUT = os.path.join(os.path.dirname(__file__), '..', 'previews')

sc = Scene(140, 40, seed=3)
sc.rect(2, 2, 138, 38, r=3, mat=IRON, height=1.5, bevel=1.2)
sc.rect(6, 6, 40, 34, r=2, mat=SILVER, height=3, bevel=1.5)
sc.rect(10, 10, 36, 30, r=1, mat=GLASS, height=1.5, profile='bevel', bevel=0.8, mode='carve')
sc.stroke([(46, 10), (70, 14), (90, 10)], 6, mat=BONE, height=3)
sc.ellipse(56, 26, 7, 6, mat=BONE, height=4, profile='round', bevel=None)
sc.stroke([(46, 32), (95, 32)], 3, mat=SINEW, height=1.6)
sc.ellipse(112, 20, 14, 14, mat=GOLD, height=3, profile='round', bevel=2.5)
sc.ellipse(112, 20, 9, 9, mat=SILVER, height=4.5, profile='round', bevel=None)
g = sc.ellipse(112, 20, 3, 3, mat=GLASS, height=0.8, mode='add')
sc.glow(g, hexc('#ff3a2a') * 3, 1.0, 1.2)
lin = sc.render()
hires_preview(lin, 1120).save(os.path.join(OUT, 'material_test_8x.png'))
small = downsample(lin)
Image.fromarray(small).save(os.path.join(OUT, 'material_test_1x.png'))
Image.fromarray(small).resize((140 * 4, 40 * 4), Image.NEAREST).save(os.path.join(OUT, 'material_test_1x_zoom4.png'))
print('ok')
