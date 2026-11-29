import numpy as np
from scipy.ndimage import gaussian_filter, binary_dilation
from PIL import Image, ImageFilter, ImageDraw, ImageFont
S="/tmp/claude-0/-home-user-atlas-unbelievable-studio/5f2787c5-2022-5799-b5dc-03f4846d1e47/scratchpad"
T="/home/user/atlas-unbelievable-studio/episodes/ep2-geography-trap/thumb/"
a=np.asarray(Image.open("/tmp/claude-0/-home-user-atlas-unbelievable-studio/5f2787c5-2022-5799-b5dc-03f4846d1e47/images/12.webp").convert("RGB")).astype(np.float32);H,W,_=a.shape
mx=a.max(2);mn=a.min(2);sat=(mx-mn)/(mx+1);yy,xx=np.mgrid[0:H,0:W]
m=(mx>140)&(sat<.4)&(yy<240)&~((xx>535)&(xx<820)&(yy>186+(xx-555)*0.42))&~((xx>548)&(xx<574)&(yy>178))
m=binary_dilation(m,iterations=7)
keep=(~m).astype(np.float32);out=a.copy();filled=~m
for r in (5,12,25,50,100):
    k=gaussian_filter(keep,r)
    todo=m&~filled&(k>.04)
    for c in range(3):
        bc=gaussian_filter(a[...,c]*keep,r)/np.maximum(k,1e-6);out[...,c][todo]=bc[todo]
    filled|=todo
clean=Image.fromarray(np.clip(out,0,255).astype(np.uint8));clean.save(S+"/clean.jpg",quality=92)
F="/usr/share/fonts/opentype/inter/Inter-Black.otf"
for word,name in (("NO WAY OUT","noway"),("TRAPPED","trapped")):
    img=clean.copy();d=ImageDraw.Draw(img);size=240
    while True:
        f=ImageFont.truetype(F,size);bb=d.textbbox((0,0),word,font=f)
        if bb[2]-bb[0]<=1500 and bb[3]-bb[1]<=178:break
        size-=4
    w=bb[2]-bb[0];h=bb[3]-bb[1];x=(W-w)//2-bb[0];y=207-h-bb[1]
    g=Image.new("L",img.size,0);ImageDraw.Draw(g).text((x,y),word,font=f,fill=255)
    img=Image.composite(Image.new("RGB",img.size,(0,0,0)),img,g.filter(ImageFilter.GaussianBlur(16)).point(lambda v:int(v*.8)))
    ImageDraw.Draw(img).text((x,y),word,font=f,fill=(255,255,255))
    img.resize((1280,720),Image.LANCZOS).save(T+f"thumbnail-{name}-chains.jpg",quality=92);print(name,size,w,h)
