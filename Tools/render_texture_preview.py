#!/usr/bin/env python3
"""Render a compact material-ball preview from the generated PBR maps."""
import os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..'))
TEX=os.path.join(ROOT,'Assets','MSCPartExpansion','Textures')
OUT=os.path.join(ROOT,'Preview','PBR_materials_v0.2.png')
os.makedirs(os.path.dirname(OUT),exist_ok=True)
MATS=[
 ('aluminum','Brushed aluminum',.96,.31),
 ('cast_aluminum','Cast aluminum',.88,.53),
 ('steel','Stainless steel',.96,.29),
 ('black_rubber','EPDM rubber',.00,.88),
 ('red_coat','Red powder coat',.10,.25),
 ('copper','Machined copper',.92,.34),
 ('black_plastic','Molded black plastic',.02,.76),
 ('brass','Machined brass',.90,.28),
 ('filter_media','Pleated filter media',.00,.91),
 ('label_white','Printed equipment label',.00,.54),
 ('carbon','2x2 carbon weave',.34,.19),
 ('dark_slot','Matte dark polymer',.02,.82),
]
S=248
xg,yg=np.meshgrid(np.linspace(-1,1,S),np.linspace(-1,1,S))
r2=xg*xg+yg*yg
mask=r2<=.98**2
nz=np.sqrt(np.clip(1-r2,0,1))
N=np.stack([xg, -yg, nz],axis=2)
N/=np.maximum(np.linalg.norm(N,axis=2,keepdims=True),1e-8)
theta=np.arctan2(-yg,xg)
u=(theta/(2*np.pi)+.5)%1.0
v=(1-np.arccos(np.clip(nz,0,1))/np.pi)


def samp(arr):
    h,w=arr.shape[:2]
    xf=u*w; yf=(1-v)*h
    x0=np.floor(xf).astype(int)%w; y0=np.floor(yf).astype(int)%h
    x1=(x0+1)%w; y1=(y0+1)%h
    dx=(xf-np.floor(xf))[...,None]; dy=(yf-np.floor(yf))[...,None]
    a=arr[y0,x0].astype(np.float32); b=arr[y0,x1].astype(np.float32)
    c=arr[y1,x0].astype(np.float32); d=arr[y1,x1].astype(np.float32)
    return (a*(1-dx)*(1-dy)+b*dx*(1-dy)+c*(1-dx)*dy+d*dx*dy)


def srgb_to_lin(c):
    c=np.clip(c,0,1)
    return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)

def lin_to_srgb(c):
    c=np.clip(c,0,1)
    return np.where(c<=.0031308,12.92*c,1.055*np.power(c,1/2.4)-.055)


def render_ball(name):
    al=np.asarray(Image.open(os.path.join(TEX,name+'.png')).convert('RGB'))
    no=np.asarray(Image.open(os.path.join(TEX,name+'_normal.png')).convert('RGB'))
    mg=np.asarray(Image.open(os.path.join(TEX,name+'_metallicgloss.png')).convert('RGBA'))
    alb=srgb_to_lin(samp(al)/255.0)
    nm=samp(no)/255.0*2-1
    # Sphere tangent basis.
    T=np.stack([-np.sin(theta),np.zeros_like(theta),np.cos(theta)],axis=2)
    B=np.cross(N,T)
    Nmap=T*nm[:,:,0:1]+B*nm[:,:,1:2]+N*nm[:,:,2:3]
    Nmap/=np.maximum(np.linalg.norm(Nmap,axis=2,keepdims=True),1e-6)
    metal=samp(mg)[:,:,0]/255.0
    smooth=samp(mg)[:,:,3]/255.0
    rough=np.clip(1-smooth,.045,.98)
    V=np.zeros_like(N); V[:,:,2]=1
    lights=[(np.array([-.45,.62,.65],np.float32),np.array([1.0,.95,.87],np.float32),3.7),
            (np.array([.72,.16,.68],np.float32),np.array([.52,.68,1.0],np.float32),1.6),
            (np.array([-.15,-.72,.55],np.float32),np.array([1.0,.64,.42],np.float32),.75)]
    F0=.04*(1-metal[:,:,None])+alb*metal[:,:,None]
    result=alb*.075
    for L,lightcol,power in lights:
        L=L/np.linalg.norm(L)
        H=L+V; H/=np.maximum(np.linalg.norm(H,axis=2,keepdims=True),1e-6)
        ndl=np.clip(np.sum(Nmap*L,axis=2),0,1)
        ndv=np.clip(Nmap[:,:,2],.001,1)
        ndh=np.clip(np.sum(Nmap*H,axis=2),0,1)
        vdh=np.clip(np.sum(V*H,axis=2),0,1)
        a=rough*rough; a2=a*a
        denom=np.pi*np.maximum((ndh*ndh*(a2-1)+1)**2,1e-5)
        D=a2/denom
        k=(rough+1)**2/8
        Gv=ndv/(ndv*(1-k)+k)
        Gl=ndl/(ndl*(1-k)+k)
        G=Gv*Gl
        F=F0+(1-F0)*(1-vdh[:,:,None])**5
        spec=(D*G/(4*np.maximum(ndv*ndl,1e-4)))[:,:,None]*F
        diff=alb*(1-metal[:,:,None])/np.pi
        result+=(diff*ndl[:,:,None]+spec*ndl[:,:,None])*lightcol[None,None,:]*power
    # Slight filmic tonemap and sRGB conversion.
    result=result/(1+result)
    col=np.uint8(np.clip(lin_to_srgb(result)*255,0,255))
    # Soft contact shadow and circular crop.
    ball=Image.new('RGBA',(S,S),(0,0,0,0))
    arr=np.dstack([col,np.uint8(mask*255)])
    ball=Image.fromarray(arr,'RGBA')
    return ball

W,H=1760,1260
im=Image.new('RGB',(W,H),(15,18,22)); d=ImageDraw.Draw(im)
fontpath='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
boldpath='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def F(p,s):
    try:return ImageFont.truetype(p,s)
    except:return ImageFont.load_default()
ft=F(boldpath,38); subtitle=F(fontpath,19); title=F(boldpath,22); body=F(fontpath,16); small=F(fontpath,13)
d.text((52,30),'MSC PART EXPANSION  /  PBR MATERIAL LIBRARY',font=ft,fill=(240,242,242))
d.text((55,84),'1024 × 1024 seamless albedo · tangent normal · roughness · metallic / smoothness',font=subtitle,fill=(154,166,174))
cardw=420; cardh=365; x0=38; y0=132; gapx=16; gapy=16
for i,(name,label,metallic,roughness) in enumerate(MATS):
    col=i%4; row=i//4
    x=x0+col*(cardw+gapx); y=y0+row*(cardh+gapy)
    d.rounded_rectangle((x,y,x+cardw,y+cardh),radius=18,fill=(27,32,38),outline=(57,67,76),width=2)
    d.text((x+18,y+14),label,font=title,fill=(228,232,235))
    ball=render_ball(name)
    shadow=Image.new('RGBA',(S+30,S+30),(0,0,0,0)); sd=ImageDraw.Draw(shadow)
    sd.ellipse((18,20,S+12,S+18),fill=(0,0,0,150)); shadow=shadow.filter(ImageFilter.GaussianBlur(12))
    im.paste(shadow,(x+(cardw-S)//2-15,y+42),shadow)
    im.paste(ball,(x+(cardw-S)//2,y+40),ball)
    # Texture strip samples.
    yy=y+294
    for j,(suffix,tag) in enumerate([('.png','ALBEDO'),('_normal.png','NORMAL'),('_roughness.png','ROUGH')]):
        path=os.path.join(TEX,name+suffix)
        if not os.path.exists(path): continue
        tex=Image.open(path).convert('RGB')
        # Show a central crop with enough detail to read the microstructure.
        tw,th=108,42
        crop=tex.crop((250,250,774,774)).resize((tw,th),Image.Resampling.LANCZOS)
        xx=x+18+j*128
        im.paste(crop,(xx,yy))
        d.text((xx,yy+44),tag,font=small,fill=(146,158,168))
    d.text((x+18,y+350),f'METALLIC {metallic:.2f}     ROUGHNESS {roughness:.2f}',font=small,fill=(190,199,205))
d.text((54,H-25),'Material-ball preview is a shader approximation; final appearance depends on in-game lighting and UV scale.',font=small,fill=(116,128,138))
im.save(OUT,quality=95)
print(OUT)
