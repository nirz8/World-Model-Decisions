"""One fixed-camera example of the large-motion positive control."""
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from measure_bank import OUT,HERE,archive
d=Image.new('RGB',(905,444),'#f7f6f1');draw=ImageDraw.Draw(d)
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold=font.replace('.ttf','-Bold.ttf')
def label(pos,txt,size=17,weight=font):draw.text(pos,txt,font=ImageFont.truetype(weight,size),fill='#213535')
label((20,14),'Two routes from the same start',26,bold)
label((20,52),'Start 4400 · front-left camera · step 32 · same crop in every panel',16)
x0=28;xx=(317,600)
label((x0,101),'Before the push',17,bold)
for x,p in zip(xx,('Left push','Right push')):label((x,101),p,17,bold)
box=(46,76,169,139)
def panel(a,x,y):
    im=Image.fromarray(a).crop(box).resize((255,130),Image.Resampling.BILINEAR);d.paste(im,(x,y))
with np.load(archive(4400,'left')/'obs0.npz') as z:
    im=Image.fromarray(z['robot0_agentview_left_image'][::-1]).crop((6,6,218,218)).resize((224,224),Image.Resampling.BILINEAR)
    panel(np.array(im),x0,135)
for x,p in zip(xx,('left','right')):
    with np.load(OUT/'codec2'/f'4400-{p}.npz') as z:panel(z['future_image'],x,135)
    with np.load(OUT/'predict2'/f'4400-{p}-305.npz') as z:panel(z['future_image'],x,291)
label((x0,288),'Cosmos forecasts',19,bold)
label((x0,318),'Same sampling seed for',15)
label((x0,339),'both actions.',15)
label((xx[0],267),'Recorded future',14)
label((xx[1],267),'Recorded future',14)
d.save(HERE/'large-motion-control.png')
