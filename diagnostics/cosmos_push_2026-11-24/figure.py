"""Show the same magnified right-camera crop for both actions and sources."""
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from measure_bank import HERE,OUT

def main():
    dest=Image.new('RGB',(980,505),'#f6f5f0')
    draw=ImageDraw.Draw(dest)
    regular='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    def title(x,y,s,size=16,font=regular,color='#253034'):
        draw.text((x,y),s,font=ImageFont.truetype(font,size),fill=color)
    title(18,12,'The same two pushes, recorded and predicted',25,bold)
    title(18,47,'Right camera at step 32. Each forecast uses the first fixed sample (305).',15)
    for j,text in enumerate(('Recorded · tight','Recorded · wide','Cosmos · tight','Cosmos · wide')):
        title(118+212*j,84,text,16,bold)
    for i,(origin,crop_box,win) in enumerate(((4504,(14,56,165,157),'Tight finished'),(4505,(75,52,224,151),'Wide finished'))):
        y=112+188*i
        title(12,y+50,str(origin),21,bold)
        title(12,y+83,win,12)
        for j,(mode,plan) in enumerate(((m,p) for m in ('codec','forecast') for p in ('tight','wide'))):
            path=OUT/'codec2'/f'{origin}-{plan}.npz' if mode=='codec' else OUT/f'predict{2+(origin-4500)%2}'/f'{origin}-{plan}-305.npz'
            with np.load(path) as z:im=Image.fromarray(z['future_image2']).crop(crop_box).resize((205,138),Image.Resampling.BILINEAR)
            dest.paste(im,(118+j*212,y))
    title(18,471,'Recorded images went through the same Cosmos image compression. Crops are shared within each row.',14)
    dest.save(HERE/'saved-futures.png')
if __name__=='__main__':main()
