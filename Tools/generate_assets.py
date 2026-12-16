import os, math, random, zipfile, textwrap, shutil
from collections import defaultdict
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
PARTS=os.path.join(ROOT,'Assets/MSCPartExpansion/Parts')
TEX=os.path.join(ROOT,'Assets/MSCPartExpansion/Textures')
os.makedirs(PARTS,exist_ok=True); os.makedirs(TEX,exist_ok=True)

# ---------- procedural high-detail material textures ----------
SIZE=768
font_paths=['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf','/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf']
font_path=next((p for p in font_paths if os.path.exists(p)),None)
def font(sz):
    try: return ImageFont.truetype(font_path,sz) if font_path else ImageFont.load_default()
    except: return ImageFont.load_default()

mats={
 'aluminum':((150,158,164),'metal'),
 'cast_aluminum':((119,130,138),'metal'),
 'steel':((82,91,99),'metal'),
 'black_rubber':((26,29,31),'rubber'),
 'red_coat':((146,22,28),'coat'),
 'copper':((171,91,48),'metal'),
 'black_plastic':((31,35,38),'plastic'),
 'brass':((174,137,67),'metal'),
 'filter_media':((115,14,24),'fabric'),
 'label_white':((218,218,206),'label'),
 'carbon':((24,27,30),'carbon'),
 'dark_slot':((9,12,14),'plastic'),
}
random.seed(58126)
rng=np.random.default_rng(58126)
for name,(base,kind) in mats.items():
    arr=np.zeros((SIZE,SIZE,3),dtype=np.uint8)
    noise=rng.normal(0,4.0,(SIZE,SIZE,1))
    yy,xx=np.mgrid[0:SIZE,0:SIZE]
    if kind=='metal':
        # directional brushed grain with fine horizontal striations
        grain=(np.sin(yy*1.35)+0.35*np.sin(yy*4.4)+rng.normal(0,1.5,(SIZE,SIZE)))*3.2
        for c in range(3): arr[:,:,c]=np.clip(base[c]+noise[:,:,0]+grain,0,255)
    elif kind=='rubber':
        # fine diamond tread / rubber grain
        diamond=((np.sin((xx+yy)*0.20)*np.sin((xx-yy)*0.20))>0.38).astype(float)*5
        speck=rng.normal(0,2.4,(SIZE,SIZE))
        for c in range(3): arr[:,:,c]=np.clip(base[c]+speck+diamond,0,255)
    elif kind=='coat':
        mottled=(np.sin(xx*0.045)*np.sin(yy*0.045))*2.0
        for c in range(3): arr[:,:,c]=np.clip(base[c]+noise[:,:,0]+mottled,0,255)
    elif kind=='fabric':
        pleat=(np.sin(xx*0.26)*13 + np.sin(xx*0.52)*3)
        fibre=rng.normal(0,3,(SIZE,SIZE))
        for c in range(3): arr[:,:,c]=np.clip(base[c]+pleat+fibre,0,255)
    elif kind=='plastic':
        speck=rng.normal(0,2.0,(SIZE,SIZE)) + (np.sin(xx*.25)*1.5)
        for c in range(3): arr[:,:,c]=np.clip(base[c]+speck,0,255)
    elif kind=='carbon':
        weave=(((xx//10 + yy//10)%2)*7 + ((xx//10)%2)*4).astype(float)
        for c in range(3): arr[:,:,c]=np.clip(base[c]+weave+noise[:,:,0]*0.5,0,255)
    elif kind=='label':
        for c in range(3): arr[:,:,c]=np.clip(base[c]+noise[:,:,0]*0.6,0,255)
    im=Image.fromarray(arr,'RGB')
    d=ImageDraw.Draw(im)
    if name=='label_white':
        d.rectangle((15,15,SIZE-16,SIZE-16),outline=(38,43,47),width=8)
        d.rectangle((22,22,SIZE-23,128),fill=(34,39,43))
        d.text((43,48),'FARVAHAR',font=font(62),fill=(229,231,222))
        d.text((43,151),'PERFORMANCE PARTS',font=font(36),fill=(48,54,58))
        d.line((43,210,SIZE-42,210),fill=(153,28,33),width=8)
        d.text((43,250),'ENGINEERED COMPONENT',font=font(28),fill=(48,54,58))
        d.text((43,305),'MSC EXTENDED SERIES',font=font(25),fill=(153,28,33))
        d.rectangle((43,380,SIZE-42,500),outline=(65,72,76),width=3)
        d.text((60,400),'CAUTION  /  HOT SURFACE',font=font(27),fill=(75,24,24))
        for i in range(12):
            x=45+i*54
            d.line((x,550,x+30,550),fill=(150,26,32),width=9)
        d.text((43,620),'FINNISH GARAGE EDITION  •  01',font=font(18),fill=(60,66,69))
    elif name=='filter_media':
        # dark red pleat striation with subtle contrasting seams
        for x in range(12,SIZE,42): d.line((x,0,x,SIZE),fill=(170,35,45),width=2)
    elif name=='carbon':
        d.text((30,30),'CF / 2x2 WEAVE',font=font(28),fill=(92,99,104))
    elif name=='black_rubber':
        d.text((28,28),'EPDM',font=font(26),fill=(72,77,80))
    # subtle micro scratches over metallic mats
    if kind=='metal':
        for _ in range(180):
            x=random.randrange(SIZE); y=random.randrange(SIZE); ln=random.randrange(8,70)
            col=tuple(min(255,max(0,int(v+random.choice([-24,18])))) for v in base)
            d.line((x,y,min(SIZE-1,x+ln),y+random.choice([-1,0,1])),fill=col,width=1)
    im.save(os.path.join(TEX,name+'.png'),optimize=True)
    # procedural normal map: neutral blue plus micro detail gradients
    h=(arr.mean(axis=2).astype(np.float32)/255.0)
    gy,gx=np.gradient(h)
    nx=np.clip(128-gx*4200,0,255); ny=np.clip(128-gy*4200,0,255)
    nz=np.clip(255-np.sqrt((nx-128)**2+(ny-128)**2)*.7,170,255)
    nmap=np.stack([nx,ny,nz],axis=2).astype(np.uint8)
    Image.fromarray(nmap,'RGB').save(os.path.join(TEX,name+'_normal.png'),optimize=True)

# ---------- OBJ mesh builder ----------
class OBJ:
    def __init__(self,name):
        self.name=name; self.v=[]; self.uv=[]; self.faces=defaultdict(list)
    def face(self, pts, uvs, mat):
        ids=[]
        for p,t in zip(pts,uvs):
            self.v.append(tuple(float(x) for x in p)); self.uv.append(tuple(float(x) for x in t)); ids.append(len(self.v))
        self.faces[mat].append(ids)
    def box(self,c,s,mat,rot=0):
        cx,cy,cz=c; sx,sy,sz=[v/2 for v in s]
        # each face: 4 points and conventional planar UV
        faces=[
          ([(-sx,-sy,-sz),(sx,-sy,-sz),(sx,sy,-sz),(-sx,sy,-sz)],'front'),
          ([(sx,-sy,sz),(-sx,-sy,sz),(-sx,sy,sz),(sx,sy,sz)],'back'),
          ([(-sx,-sy,sz),(-sx,-sy,-sz),(-sx,sy,-sz),(-sx,sy,sz)],'left'),
          ([(sx,-sy,-sz),(sx,-sy,sz),(sx,sy,sz),(sx,sy,-sz)],'right'),
          ([(-sx,sy,-sz),(sx,sy,-sz),(sx,sy,sz),(-sx,sy,sz)],'top'),
          ([(-sx,-sy,sz),(sx,-sy,sz),(sx,-sy,-sz),(-sx,-sy,-sz)],'bottom')]
        for arr,_ in faces:
            pts=[]
            for x,y,z in arr:
                xr=x*math.cos(rot)+z*math.sin(rot); zr=-x*math.sin(rot)+z*math.cos(rot)
                pts.append((cx+xr,cy+y,cz+zr))
            self.face(pts,[(0,0),(1,0),(1,1),(0,1)],mat)
    def cyl(self,c,r,h,mat,axis='y',n=40):
        cx,cy,cz=c
        if axis=='y':
            basis1=(1,0,0); basis2=(0,0,-1); ax=(0,1,0)
        elif axis=='x':
            basis1=(0,0,1); basis2=(0,1,0); ax=(1,0,0)
        else:
            basis1=(1,0,0); basis2=(0,1,0); ax=(0,0,1)
        def pos(a,hh):
            return (cx+basis1[0]*math.cos(a)*r+basis2[0]*math.sin(a)*r+ax[0]*hh,
                    cy+basis1[1]*math.cos(a)*r+basis2[1]*math.sin(a)*r+ax[1]*hh,
                    cz+basis1[2]*math.cos(a)*r+basis2[2]*math.sin(a)*r+ax[2]*hh)
        for i in range(n):
            a0=2*math.pi*i/n; a1=2*math.pi*(i+1)/n
            self.face([pos(a0,-h/2),pos(a1,-h/2),pos(a1,h/2),pos(a0,h/2)],[(i/n,0),((i+1)/n,0),((i+1)/n,1),(i/n,1)],mat)
        # cap triangles
        bottom=tuple((cx+ax[0]*(-h/2),cy+ax[1]*(-h/2),cz+ax[2]*(-h/2)))
        top=tuple((cx+ax[0]*(h/2),cy+ax[1]*(h/2),cz+ax[2]*(h/2)))
        for i in range(n):
            a0=2*math.pi*i/n; a1=2*math.pi*(i+1)/n
            p0=pos(a0,-h/2); p1=pos(a1,-h/2)
            self.face([bottom,p1,p0],[(.5,.5),(.5+.48*math.cos(a1),.5+.48*math.sin(a1)),(.5+.48*math.cos(a0),.5+.48*math.sin(a0))],mat)
            q0=pos(a0,h/2); q1=pos(a1,h/2)
            self.face([top,q0,q1],[(.5,.5),(.5+.48*math.cos(a0),.5+.48*math.sin(a0)),(.5+.48*math.cos(a1),.5+.48*math.sin(a1))],mat)
    def torus(self,c,R,r,mat,axis='y',n=48,m=12):
        cx,cy,cz=c
        for i in range(n):
            a0=2*math.pi*i/n; a1=2*math.pi*(i+1)/n
            for j in range(m):
                b0=2*math.pi*j/m; b1=2*math.pi*(j+1)/m
                def p(a,b):
                    if axis=='y': return (cx+(R+r*math.cos(b))*math.cos(a),cy+r*math.sin(b),cz+(R+r*math.cos(b))*math.sin(a))
                    if axis=='x': return (cx+r*math.sin(b),cy+(R+r*math.cos(b))*math.cos(a),cz+(R+r*math.cos(b))*math.sin(a))
                    return (cx+(R+r*math.cos(b))*math.cos(a),cy+(R+r*math.cos(b))*math.sin(a),cz+r*math.sin(b))
                self.face([p(a0,b0),p(a1,b0),p(a1,b1),p(a0,b1)],[(i/n,j/m),((i+1)/n,j/m),((i+1)/n,(j+1)/m),(i/n,(j+1)/m)],mat)
    def tube(self,points,r,mat,sides=12):
        pts=[np.array(p,dtype=float) for p in points]
        if len(pts)<2:return
        tang=[]
        for i in range(len(pts)):
            d=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)])
            d=d/(np.linalg.norm(d)+1e-9); tang.append(d)
        prev_n=None; rings=[]; dist=[0.0]
        for i in range(1,len(pts)): dist.append(dist[-1]+float(np.linalg.norm(pts[i]-pts[i-1])))
        total=max(dist[-1],1e-6)
        for i,(p,t) in enumerate(zip(pts,tang)):
            if prev_n is None:
                ref=np.array([0,1,0],dtype=float)
                if abs(np.dot(ref,t))>.9: ref=np.array([1,0,0],dtype=float)
                n=np.cross(t,ref); n=n/(np.linalg.norm(n)+1e-9)
            else:
                n=prev_n-np.dot(prev_n,t)*t; n=n/(np.linalg.norm(n)+1e-9)
            b=np.cross(t,n); b=b/(np.linalg.norm(b)+1e-9); prev_n=n
            ring=[]
            for k in range(sides):
                a=2*math.pi*k/sides
                q=p+r*(math.cos(a)*n+math.sin(a)*b); ring.append(tuple(q))
            rings.append(ring)
        for i in range(len(rings)-1):
            for k in range(sides):
                k2=(k+1)%sides
                self.face([rings[i][k],rings[i][k2],rings[i+1][k2],rings[i+1][k]],[(k/sides,dist[i]/total),((k+1)/sides,dist[i]/total),((k+1)/sides,dist[i+1]/total),(k/sides,dist[i+1]/total)],mat)
    def spring(self,c,radius,wire_r,height,turns,mat):
        cx,cy,cz=c; steps=int(turns*42)
        pts=[]
        for i in range(steps+1):
            t=i/steps; a=2*math.pi*turns*t
            pts.append((cx+radius*math.cos(a),cy-height/2+height*t,cz+radius*math.sin(a)))
        self.tube(pts,wire_r,mat,10)
    def write(self,path):
        with open(path,'w',encoding='utf-8') as f:
            f.write('# Original MSC Part Expansion asset. Units: meters.\n')
            f.write('mtllib materials.mtl\n')
            for v in self.v:f.write('v %.6f %.6f %.6f\n'%v)
            for u in self.uv:f.write('vt %.6f %.6f\n'%u)
            for mat,faces in self.faces.items():
                f.write('usemtl '+mat+'\n')
                for face in faces:
                    f.write('f '+' '.join('%d/%d'%(i,i) for i in face)+'\n')

# common hardware detail

def add_bolt(o,c,r=.009,mat='steel'):
    o.cyl(c,r,.012,mat,'y',6); o.torus((c[0],c[1]+.006,c[2]),r*.72,.0018,'aluminum','y',12,6)

def air_filter():
    o=OBJ('performance_air_filter')
    o.cyl((0,0.12,0),.158,.24,'filter_media','y',64)
    # deep pleat ridges around the filter shell
    for i in range(40):
        a=2*math.pi*i/40
        x=.158*math.cos(a); z=.158*math.sin(a)
        o.box((x,.12,z),(.009,.235,.018),'red_coat',rot=-a)
    o.cyl((0,-.015,0),.178,.035,'aluminum','y',64)
    o.cyl((0,.255,0),.178,.035,'aluminum','y',64)
    o.torus((0,-.034,0),.17,.007,'steel')
    o.torus((0,.274,0),.17,.007,'steel')
    o.cyl((0,.115,0),.052,.32,'black_rubber','y',40)
    o.cyl((0,-.07,0),.067,.03,'steel','y',40)
    o.cyl((0,.305,0),.064,.025,'brass','y',40)
    for i in range(6):
        a=2*math.pi*i/6; add_bolt(o,(.145*math.cos(a),-.035,.145*math.sin(a)),.008)
    # face-mounted brand plaque
    o.box((0,.13,-.166),(.105,.052,.006),'label_white')
    return o

def alternator():
    o=OBJ('alternator_assembly')
    o.cyl((0,0,0),.105,.27,'cast_aluminum','y',48)
    # cooling rings and casing bands
    for y in [-.105,-.07,-.035,0,.035,.07,.105]:
        o.torus((0,y,0),.107,.006,'aluminum')
    # front/back end plates
    o.cyl((0,-.145,0),.12,.025,'steel','y',48)
    o.cyl((0,.145,0),.12,.025,'aluminum','y',48)
    # pulley and belt groove
    o.cyl((0,-.18,0),.055,.052,'steel','y',48)
    o.torus((0,-.18,0),.047,.008,'black_rubber')
    o.cyl((0,-.21,0),.023,.018,'brass','y',32)
    # ventilation ports and internal copper coil hints
    for i in range(14):
        a=2*math.pi*i/14
        x=.104*math.cos(a); z=.104*math.sin(a)
        o.box((x,.02,z),(.012,.115,.008),'dark_slot',rot=-a)
    for i in range(8):
        a=2*math.pi*i/8
        o.torus((.055*math.cos(a),.02,.055*math.sin(a)),.012,.003,'copper')
    for i in range(4):
        a=2*math.pi*i/4; add_bolt(o,(.105*math.cos(a),-.162,.105*math.sin(a)),.008)
    o.box((0,.18,-.107),(.095,.035,.006),'label_white')
    return o

def oil_cooler():
    o=OBJ('oil_cooler')
    o.box((0,0,0),(.34,.22,.11),'aluminum')
    # dense fin stack on the front and back faces
    for i in range(25):
        x=-.158+i*.0132
        o.box((x,0,-.058),(.004,.20,.012),'steel')
    o.box((0,0,.06),(.30,.205,.018),'carbon')
    o.box((-.18,0,0),(.045,.245,.14),'cast_aluminum')
    o.box((.18,0,0),(.045,.245,.14),'cast_aluminum')
    # AN fittings, collars and short braided hose tails
    for x in [-.15,.15]:
        o.cyl((x,.12,0),.025,.045,'brass','y',8)
        o.torus((x,.145,0),.023,.004,'steel')
        o.cyl((x,.16,0),.014,.035,'steel','y',12)
        o.tube([(x,.17,0),(x,.20,0),(x+(-.02 if x<0 else .02),.23,.015)],.011,'black_rubber',10)
    for x in [-.19,.19]:
        for y in [-.09,.09]: add_bolt(o,(x,y,-.02),.007,'steel')
    o.box((0,.035,-.071),(.14,.035,.006),'label_white')
    return o

def coilover():
    o=OBJ('coilover_suspension')
    o.cyl((0,-.01,0),.043,.39,'black_rubber','y',40)
    o.cyl((0,-.23,0),.054,.035,'steel','y',40)
    o.cyl((0,.205,0),.055,.035,'aluminum','y',40)
    o.cyl((0,.28,0),.018,.16,'steel','y',32)
    o.cyl((0,.36,0),.045,.025,'brass','y',32)
    o.torus((0,-.17,0),.069,.008,'steel')
    o.torus((0,.15,0),.069,.008,'steel')
    # red spring + threaded adjuster collars
    o.spring((0,-.005,0),.071,.009,.29,5.2,'red_coat')
    for y in [-.12,-.095,-.07]: o.torus((0,y,0),.057,.006,'brass')
    o.cyl((0,-.255,0),.085,.025,'steel','y',40)
    o.cyl((0,.385,0),.07,.025,'steel','y',40)
    # upper and lower mounting eyes
    o.torus((0,-.29,0),.043,.012,'aluminum')
    o.torus((0,.41,0),.043,.012,'aluminum')
    o.box((0,.08,-.075),(.065,.035,.006),'label_white')
    return o

def header():
    o=OBJ('stainless_exhaust_header')
    # four primary runners sweeping down to collector
    xs=[-.105,-.035,.035,.105]
    endxs=[-.045,-.015,.015,.045]
    for i,(x,ex) in enumerate(zip(xs,endxs)):
        pts=[(x,.22,0),(x,.12,.015),(x*.78,.02,.035),(ex,-.10,.055),(ex,-.20,.06)]
        o.tube(pts,.017,'steel',14)
        o.cyl((x,.245,0),.024,.035,'aluminum','y',20)
    # cylinder collector and outlet
    o.tube([(0,-.18,.06),(0,-.25,.065),(0,-.33,.07),(0,-.40,.07)],.035,'aluminum',18)
    o.torus((0,-.39,.07),.034,.006,'steel','z')
    # flange plate and studs
    o.box((0,.255,0),(.31,.035,.085),'steel')
    for x in xs:
        add_bolt(o,(x,.28,.0),.008,'brass')
    # collector clamp
    o.torus((0,-.31,.07),.039,.006,'brass','z')
    return o

def radiator():
    o=OBJ('performance_radiator')
    o.box((0,0,0),(.38,.34,.075),'aluminum')
    # visible fine core fins on front face
    for i in range(37):
        x=-.18+i*.01
        o.box((x,0,-.043),(.003,.31,.009),'steel')
    o.box((0,.19,0),(.42,.055,.095),'cast_aluminum')
    o.box((0,-.19,0),(.42,.055,.095),'cast_aluminum')
    # filler neck and cap
    o.cyl((-.10,.245,0),.035,.055,'brass','y',32)
    o.cyl((-.10,.278,0),.047,.018,'steel','y',32)
    o.torus((-.10,.29,0),.041,.006,'aluminum')
    # hose necks
    for x in [.13,-.13]:
        o.cyl((x,.23,.015),.025,.07,'aluminum','y',24)
        o.torus((x,.265,.015),.022,.004,'steel')
    # brackets
    o.box((-.225,.08,0),(.035,.12,.11),'steel')
    o.box((.225,.08,0),(.035,.12,.11),'steel')
    o.box((0,-.10,-.052),(.15,.032,.006),'label_white')
    return o

def battery():
    o=OBJ('performance_battery')
    o.box((0,0,0),(.30,.19,.19),'black_plastic')
    # vertical case ribs
    for x in np.linspace(-.137,.137,14):
        o.box((float(x),-.005,-.098),(.006,.15,.008),'carbon')
        o.box((float(x),-.005,.098),(.006,.15,.008),'carbon')
    o.box((0,.108,0),(.31,.035,.20),'black_plastic')
    # lid caps and terminals
    for x,mat in [(-.095,'red_coat'),(.095,'brass')]:
        o.cyl((x,.14,-.045),.022,.028,mat,'y',24)
        o.torus((x,.157,-.045),.021,.003,'steel')
        o.cyl((x,.166,-.045),.010,.018,'steel','y',16)
    for x in [-.11,.11]:
        o.box((x,.135,.06),(.045,.015,.045),'black_rubber')
    o.box((0,.12,-.101),(.17,.085,.006),'label_white')
    return o

def brake_assembly():
    o=OBJ('ventilated_brake_assembly')
    o.cyl((0,0,0),.145,.028,'steel','y',64)
    o.torus((0,.018,0),.132,.004,'aluminum')
    o.cyl((0,.03,0),.064,.035,'cast_aluminum','y',48)
    o.cyl((0,.05,0),.026,.018,'brass','y',32)
    # rotor vent slots, hat bolts and friction face scoring
    for i in range(28):
        a=2*math.pi*i/28
        x=.105*math.cos(a); z=.105*math.sin(a)
        o.box((x,.017,z),(.018,.004,.004),'dark_slot',rot=-a)
    for i in range(8):
        a=2*math.pi*i/8
        x=.048*math.cos(a); z=.048*math.sin(a)
        add_bolt(o,(x,.052,z),.005,'brass')
    # red caliper bridge and piston details
    o.box((.17,.02,0),(.065,.105,.17),'red_coat')
    o.box((.135,.02,0),(.055,.075,.135),'steel')
    for z in [-.045,.045]: o.cyl((.205,.02,z),.018,.035,'brass','x',20)
    o.box((.17,.085,-.04),(.09,.025,.07),'label_white')
    return o

models=[
 ('performance_air_filter','Performance Air Filter',air_filter,0.85,(.40,.45,.40)),
 ('alternator_assembly','Alternator Assembly',alternator,4.2,(.34,.50,.34)),
 ('oil_cooler','Oil Cooler',oil_cooler,1.8,(.48,.38,.35)),
 ('coilover_suspension','Coilover Suspension',coilover,3.8,(.30,.85,.30)),
 ('stainless_exhaust_header','Stainless Exhaust Header',header,4.4,(.45,.90,.30)),
 ('performance_radiator','Performance Radiator',radiator,3.1,(.58,.55,.27)),
 ('performance_battery','Performance Battery',battery,10.5,(.42,.34,.32)),
 ('ventilated_brake_assembly','Ventilated Brake Assembly',brake_assembly,5.6,(.48,.45,.42)),
]
for file,label,fn,mass,coll in models:
    model=fn(); model.write(os.path.join(PARTS,file+'.obj'))

# MTL used by Blender/Unity import tools; runtime plugin uses material-name -> PNG mapping.
with open(os.path.join(PARTS,'materials.mtl'),'w',encoding='utf-8') as f:
    for name,(color,kind) in mats.items():
        f.write('newmtl '+name+'\n')
        f.write('Ka 0.15 0.15 0.15\n')
        f.write('Kd %.4f %.4f %.4f\n'%(color[0]/255,color[1]/255,color[2]/255))
        f.write('Ks 0.45 0.45 0.45\nNs 90\nd 1.0\nillum 2\n')
        f.write('map_Kd ../Textures/'+name+'.png\n')
        f.write('map_Bump ../Textures/'+name+'_normal.png\n\n')

# Manifest consumed by the C# mod.
import json
manifest=[]
for file,label,fn,mass,coll in models:
    manifest.append({'id':file,'name':label,'file':'Parts/'+file+'.obj','mass':mass,'collider':list(coll)})
with open(os.path.join(ROOT,'Assets/MSCPartExpansion/parts.json'),'w',encoding='utf-8') as f:
    json.dump(manifest,f,indent=2,ensure_ascii=False)

print('Generated',len(models),'OBJ models and',len(mats)*2,'texture maps')
