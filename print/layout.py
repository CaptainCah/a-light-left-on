"""Typeset the illustrated postal edition and its landscape link preview."""
from pathlib import Path
from math import sin, tau
import os
import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageFont
import qrcode

ROOT = Path(__file__).resolve().parents[1]
ART = Image.open(ROOT / 'art/print.png').convert('RGB')
URL = os.environ.get('POSTCARD_URL', 'https://captaincah.github.io/a-light-left-on/')
INK = '#1c3744'
SOFT = '#4f6667'
VERMILION = '#a24d36'
SONG = '/System/Library/Fonts/Supplemental/Songti.ttc'
ROMAN = '/System/Library/Fonts/Supplemental/Baskerville.ttc'
KAI = str(Path.home() / 'Library/Fonts/LXGWWenKai-Medium.ttf')

def font(face, size, index=0):
    return ImageFont.truetype(face, size, index=index)

def paper(width, height):
    rng = np.random.default_rng(1921)
    broad = Image.fromarray(rng.integers(105, 149, (max(2,height//70), max(2,width//70)), dtype=np.uint8)).resize((width, height), Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(13))
    noise = rng.normal(0,1.8,(height,width)) + (np.asarray(broad).astype(float)-127)*0.14
    rgb = np.clip(np.array([231,226,206]) + noise[:,:,None], 0,255).astype(np.uint8)
    return Image.fromarray(rgb)

def stamp_mask(width,height):
    mask = Image.new('L',(width,height),255)
    d = ImageDraw.Draw(mask)
    for length, sides in [(width, 'tb'), (height, 'lr')]:
        count = round(length / 24)
        for j in range(count):
            c = round((j+0.5)*length/count)
            for edge in sides:
                x,y = {'t':(c,0),'b':(c,height-1),'l':(0,c),'r':(width-1,c)}[edge]
                d.ellipse((x-5,y-5,x+5,y+5),fill=0)
    return mask

def add_stamp(canvas, rect):
    x,y,w,h = rect
    mask = stamp_mask(w,h)
    shadow = Image.new('L',canvas.size)
    shadow.paste(mask,(x+2,y+4))
    shadow = shadow.filter(ImageFilter.GaussianBlur(5)).point(lambda a: int(a*0.20))
    canvas.paste('#4b5049',(0,0,canvas.width,canvas.height),shadow)
    stock = paper(w,h).point(lambda a: min(255,a+15))
    inset=24
    stock.paste(ART.resize((w-2*inset,h-2*inset),Image.Resampling.LANCZOS),(inset,inset))
    canvas.paste(stock,(x,y),mask)

def add_postmark(canvas,xy):
    # A fictional night-mail cancellation. The three broken crescents are cut by hand.
    w,h=245,172
    label=Image.new('RGBA',(w,h)); d=ImageDraw.Draw(label)
    color=(147,67,45,194); cx=78; cy=85; r=67
    d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=color,width=3)
    d.ellipse((cx-r+6,cy-r+6,cx+r-6,cy+r-6),outline=color,width=1)
    d.text((cx,cy-17),'夜 郵',font=font(SONG,29,1),fill=color,anchor='mm')
    d.line((cx-40,cy+4,cx+40,cy+4),fill=color,width=1)
    d.text((cx,cy+22),'江   南',font=font(SONG,17,6),fill=color,anchor='mm')
    for row in range(3):
        pts=[(x,66+row*19+3.8*sin((x-142)/75*tau)) for x in range(150,231)]
        d.line(pts,fill=color,width=2)
    label=label.rotate(-12,resample=Image.Resampling.BICUBIC,expand=True)
    canvas.paste(label,xy,label)

def title_column(draw,text,x,y,size,pitch):
    for i,letter in enumerate(text):
        draw.text((x,y+i*pitch),letter,font=font(SONG,size,1),fill=INK,anchor='mt',stroke_width=0)

def qr_image():
    code=qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,box_size=4,border=4)
    code.add_data(URL); code.make(fit=True)
    return code.make_image(fill_color=INK,back_color='#e7e2ce').convert('RGB')

def postcard():
    canvas=paper(1200,1500); d=ImageDraw.Draw(canvas)
    add_stamp(canvas,(430,84,699,1205))
    d.text((85,106),'A light',font=font(ROMAN,43,2),fill=SOFT,anchor='lt')
    d.text((85,152),'left on.',font=font(ROMAN,43,2),fill=SOFT,anchor='lt')
    title_column(d,'给你',282,270,102,120)
    title_column(d,'留了灯',156,415,103,122)
    d.text((84,899),'门口那几级台阶，',font=font(KAI,31),fill=INK,anchor='lt')
    d.text((84,954),'慢点走。',font=font(KAI,31),fill=INK,anchor='lt')
    mark=qr_image();canvas.paste(mark,(69,1117));
    d.text((82,1117+mark.height+13),'扫码点灯',font=font(SONG,25,6),fill=INK,anchor='lt')
    add_postmark(canvas,(856,1190))
    d.line((82,1403,1119,1403),fill='#92a09a',width=1)
    d.text((82,1425),'江 南 夜 邮',font=font(SONG,22,6),fill=SOFT,anchor='lt')
    d.text((1119,1421),'Riverside Night Post',font=font(ROMAN,26,2),fill=SOFT,anchor='rt')
    canvas.save(ROOT/'night-post.jpg',quality=94,subsampling=0,optimize=True)

def social():
    canvas=paper(1200,630); d=ImageDraw.Draw(canvas)
    # Fill the right side with a square detail of the woodcut, preserving the cat and river.
    panel=ART.crop((0,345,941,1286)).resize((650,650),Image.Resampling.LANCZOS)
    canvas.paste(panel,(550,-10))
    d.text((54,48),'Riverside Night Post',font=font(ROMAN,31,2),fill=SOFT,anchor='lt')
    d.text((54,153),'给你',font=font(SONG,85,1),fill=INK,anchor='lt')
    d.text((54,258),'留了灯。',font=font(SONG,88,1),fill=INK,anchor='lt')
    d.line((54,448,118,448),fill=VERMILION,width=3)
    d.text((54,494),'点一下二楼的窗。',font=font(KAI,32),fill=INK,anchor='lt')
    canvas.save(ROOT/'social.jpg',quality=91,optimize=True)

if __name__=='__main__':
    postcard(); social()
