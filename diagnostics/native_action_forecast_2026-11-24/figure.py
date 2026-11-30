"""Display the archived recording, the joint forecast and both same-seed feedback forecasts."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from prepare import CANONICAL,HERE,OUT,SOURCE

def main(run):
    folder=OUT/run
    keys=['future_image','future_image2','future_wrist_image']
    cameras=['robot0_agentview_left_image','robot0_agentview_right_image','robot0_eye_in_hand_image']
    # Current camera frames in the exact archived model raster, inverted to RGB for display.
    with np.load(SOURCE) as z:
        video=z['video'][0]
        start=[np.uint8(np.clip((video[:,t].transpose(1,2,0)+1)*127.5,0,255)) for t in (9,13,5)]
    with np.load(CANONICAL) as z:actual=[z[k] for k in cameras]
    panels=[('Start (step 96)',start),('Recorded at 128',actual)]
    for name,caption in [('joint','Joint'),('native','Action fed back'),('commands','Commands fed back')]:
        with np.load(folder/f'{name}-195.npz') as z:panels.append((caption,[z[k] for k in keys]))
    tile=174
    canvas=Image.new('RGB',(80+(tile+7)*5,639),'#f8f7f3');draw=ImageDraw.Draw(canvas)
    def label(x,y,s,size,bold=False):
        f='DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'
        draw.text((x,y),s,font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/'+f,size),fill='#203037')
    label(12,8,'One recorded mug reach, three forecasts',26,True)
    label(12,47,'Same starting observation and 32 executed commands. All forecasts shown use sampling seed 195.',15)
    for col,(text,views) in enumerate(panels):
        x=76+col*(tile+7);label(x,84,text,15,True)
        for row,im in enumerate(views):
            canvas.paste(Image.fromarray(im).resize((tile,tile),Image.Resampling.LANCZOS),(x,112+row*(tile+2)))
    for row,tag in enumerate(('Left','Right','Wrist')):label(10,187+row*(tile+2),tag,15,True)
    canvas.save(HERE/'camera-comparison.png')

if __name__=='__main__':main(sys.argv[1])
