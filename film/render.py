"""Render a postcard in three camera setups, all timed from the frame index."""
import math
import random
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE = Path(__file__).resolve().parent
ART = BASE.parent / 'art'
WIDTH, HEIGHT = 1080, 1920
FPS, DURATION = 24, 15.5
SONG = '/System/Library/Fonts/Supplemental/Songti.ttc'
BASKERVILLE = '/System/Library/Fonts/Supplemental/Baskerville.ttc'

def smooth(x):
    x = min(1.,max(0.,x))
    return x*x*(3-2*x)

def blend(a,b,q):
    return a+(b-a)*q

def caption(lines, sub, size):
    main = ImageFont.truetype(SONG, size, index=6)
    italic = ImageFont.truetype(BASKERVILLE, 39, index=2)
    block=Image.new('RGBA',(1000,350))
    draw=ImageDraw.Draw(block)
    lineheight=int(size*1.33)
    for i,line in enumerate(lines):
        x=8
        baseline=12+size+i*lineheight
        for char in line:
            draw.text((x,baseline), char, font=main, fill=(249,241,217), anchor='ls',stroke_width=0)
            x+=main.getlength(char)+.055*size
    draw.text((10, 12+size+(len(lines)-1)*lineheight+60),sub,font=italic,
        fill=(223,218,199),anchor='ls')
    bounds=block.getbbox()
    block=block.crop((0,0,bounds[2]+12,bounds[3]+12))
    alpha=block.getchannel('A').filter(ImageFilter.GaussianBlur(4)).point(lambda v: v*.68)
    shadow=Image.new('RGBA',block.size,(5,18,27,0)); shadow.putalpha(alpha)
    result=Image.new('RGBA',block.size)
    result.alpha_composite(shadow,(1,4))
    result.alpha_composite(block)
    return result

CAPTIONS=[
    (caption(['檐下还滴着水。'],'Water still drips from the eaves.',59), 74, 162, .04,.57,2.90,3.40),
    (caption(['石板路滑，','慢慢走。'],'Take your time on the wet stones.',62), 75, 150, 3.64,4.19,6.91,7.52),
    (caption(['给你留了灯。'],'I left a light on for you.',83),72, 170, 9.32,10.20,16.,16.5),
]

# Scale the masters once before camera sampling. The original remains unchanged.
def master(file):
    im=Image.open(ART/file).convert('RGB')
    return im.resize((1800,3200),Image.Resampling.LANCZOS)
dark,lit=master('dark.webp'),master('lit.webp')

def geometry(t):
    # Frame a close-up of the water, a wide walk through the alley, then the window.
    if t < 3.54:
        q=smooth(t/3.54)
        return (blend(2.12,2.22,q),blend(.315,.333,q),blend(.765,.788,q))
    q=smooth((t-3.54)/(DURATION-3.54))
    return (blend(1.005,1.25,q),blend(.500,.569,q),blend(.501,.417,q))

def warm(t):
    # Short response of a filament, timed to the double switch contact.
    return 0. if t<7.833 else 1-math.exp(-((t-7.833)/.145)**1.18)

r=random.Random(415)
rain=[(r.random(),r.random(),r.uniform(.52,1.12),r.uniform(.006,.017),r.uniform(.18,.42)) for _ in range(58)]
# Impacts in the stone walkway. Rings grow, stretch with perspective, then dissipate.
puddles=[(.080,.897,.21),(.29,.858,1.25),(.18,.951,2.55),(.13,.839,3.48),
    (.12,.928,5.10),(.32,.882,6.38),(.22,.962,9.42),(.35,.922,11.82),(.16,.946,14.39)]

def draw_atmosphere(im,t,zoom,x0,y0):
    draw=ImageDraw.Draw(im,'RGBA')
    def point(x,y): return ((x-x0)*WIDTH*zoom,(y-y0)*HEIGHT*zoom)
    # The first shot passes through the last patter. After the camera turns, just drips.
    density=1-.83*smooth(t/5)
    for i,(x,y,s,length,opacity) in enumerate(rain[:round(len(rain)*density)]):
        gy=(y+s*.41*t)%1.10
        gx=(x-.19*gy)%1.06
        px,py=point(gx,gy)
        if not (-50 < px < WIDTH+50 and -80<py<HEIGHT+80): continue
        dx=length*WIDTH*zoom*.34; dy=length*HEIGHT*zoom
        draw.line((px,py,px-dx,py+dy),fill=(178,190,190,int(83*opacity*density)),width=max(1,round(zoom)))
    for x,y,start in puddles:
        age=t-start
        if age<0 or age>.82: continue
        k=max(0,1-age/.82)
        cx,cy=point(x,y)
        for pulse in range(2):
            age2=age-.115*pulse
            if age2 <= 0: continue
            rx=(.002+.041*math.sqrt(age2))*WIDTH*zoom
            ry=rx*.145
            rect=(cx-rx,cy-ry,cx+rx,cy+ry)
            tint=(177,194,196,int(112*k**1.25*(1-.4*pulse)))
            draw.arc(rect,7,151,fill=tint,width=max(1,round(1.1*zoom)))
            draw.arc(rect,191,326,fill=tint,width=max(1,round(.80*zoom)))

top=Image.new('L',(1,600))
top.putdata([int(90*(1-smooth(y/600))) for y in range(600)])
opening_glaze=top.resize((WIDTH,600))

def frame(t):
    zoom,cx,cy=geometry(t)
    x0=cx-.5/zoom; y0=cy-.5/zoom
    x0=min(1-1/zoom,max(0,x0)); y0=min(1-1/zoom,max(0,y0))
    light=warm(t)
    im=dark if light <.001 else lit if light>.999 else Image.blend(dark,lit,light)
    affine=(im.width/WIDTH/zoom,0,x0*im.width,0,im.height/HEIGHT/zoom,y0*im.height)
    img=im.transform((WIDTH,HEIGHT),Image.Transform.AFFINE,affine,Image.Resampling.BICUBIC)
    if t<3.54:
        img.paste((4,19,31),(0,0,WIDTH,600),opening_glaze)
    draw_atmosphere(img,t,zoom,x0,y0)
    for layer,x,y,enter,show,hide,exit in CAPTIONS:
        if t<enter or t>exit: continue
        visible=smooth((t-enter)/(show-enter))*(1-smooth((t-hide)/(exit-hide)))
        mask=layer.getchannel('A') if visible>.999 else layer.getchannel('A').point(lambda a: a*visible)
        rise=round(10*(1-smooth((t-enter)/(show-enter))))
        img.paste(layer,(x,y+rise),mask)
    return img

def render():
    output=BASE.parent/'film.mp4'
    tmp=BASE/'encoding.mp4'
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{WIDTH}x{HEIGHT}',
         '-r',str(FPS),'-i','pipe:0','-i',str(BASE/'score.wav'),'-map','0:v','-map','1:a',
         '-c:v','libx264','-preset','medium','-crf','18','-maxrate','10M','-bufsize','20M',
         '-vf','scale=out_color_matrix=bt709,format=yuv420p','-colorspace','bt709',
         '-color_trc','bt709','-color_primaries','bt709','-color_range','tv',
         '-c:a','aac','-b:a','192k','-movflags','+faststart','-metadata','title=给你留了灯',
         '-metadata','comment=Original synthesized score and sound design.',str(tmp)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for i in range(round(DURATION*FPS)):
            proc.stdin.write(frame(i/FPS).tobytes())
        proc.stdin.close()
        if proc.wait(): raise RuntimeError('ffmpeg did not finish encoding')
    tmp.replace(output)

if __name__=='__main__':
    import sys
    if '--proof' in sys.argv:
        im=Image.new('RGB',(1080,640))
        for i,t in enumerate((1.4,5.1,11.3)):
            im.paste(frame(t).resize((360,640),Image.Resampling.LANCZOS),(360*i,0))
        im.save(BASE/'proof.jpg',quality=92)
    else: render()
