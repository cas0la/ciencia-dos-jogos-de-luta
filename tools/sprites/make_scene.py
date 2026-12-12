from PIL import Image
import numpy as np
from scipy import ndimage
def cut(path,bg,box,flip=False,nogreen=False,edge=False):
    im=Image.open(path).convert('RGBA').crop(box); a=np.asarray(im).copy(); rgb=a[...,:3].astype(int)
    m=(np.abs(rgb-np.array(bg)).sum(axis=2)<=30)
    if nogreen: m|=(rgb[...,1]>rgb[...,0]+35)&(rgb[...,1]>rgb[...,2]+20)
    a[m,3]=0
    lab,n=ndimage.label(ndimage.binary_dilation(a[...,3]>0,iterations=1))
    if n>1:
        sz=ndimage.sum(np.ones_like(lab),lab,range(1,n+1)); big=sz.max()
        for i,s in enumerate(sz,1):
            ys,xs=np.where(lab==i); touch=xs.min()==0 or xs.max()==a.shape[1]-1
            if s<40 or (edge and touch and s<0.3*big): a[lab==i,3]=0
    ys,xs=np.where(a[...,3]>0); a=a[ys.min():ys.max()+1, xs.min():xs.max()+1]
    t=Image.fromarray(a,'RGBA'); return t.transpose(Image.FLIP_LEFT_RIGHT) if flip else t
def up(t,k): return t.resize((round(t.width*k),round(t.height*k)),Image.NEAREST)
G='C:/Users/nexfar/Downloads/Guile.png'; Bk='C:/Users/nexfar/Downloads/Blanka.png'
gbg=(102,119,136); bbg=(101,141,209); SB,SG=3,3.8
gb={0:(21,2364,100,2451),1:(109,2357,210,2451),2:(220,2361,369,2451),3:(374,2358,512,2451),4:(523,2372,592,2395),5:(601,2372,670,2395),8:(829,2369,861,2395),9:(870,2364,891,2395),10:(902,2361,935,2395)}
gf={k:up(cut(G,gbg,v,True),SG) for k,v in gb.items()}
bf={k:up(cut(Bk,bbg,v,edge=True),SB) for k,v in {1:(0,1251,106,1333),3:(103,1254,195,1332),4:(196,1241,338,1333),7:(341,1263,432,1332)}.items()}
bf['s1']=up(cut(Bk,bbg,(106,9,214,111),nogreen=True,edge=True),SB); bf['s2']=up(cut(Bk,bbg,(209,7,316,111),nogreen=True,edge=True),SB)
def feet(t):
    a=np.asarray(t)[...,3]; ys,xs=np.where(a>0); yb=ys.max(); return int(xs[ys>=yb-18].mean())
W,H=1512,432; GROUND=431; BX,GX=186,1326
IDLE0,THROW,N,ELEAD,IDLE1=10,7,18,6,10
E=[4,4,4,3,4,4,4,1,1,1,4,4,4,7,4,4,4,1,1,1]; throw=[1,1,2,2,3,3,3]
tstart=IDLE0+THROW; estart=tstart+N-ELEAD; dstart=tstart+N; T=max(estart+len(E),dstart+3)+IDLE1
GFEET=GX+(feet(gf[0])-gf[0].width//2)
frames=[]; x0,x1,py=GX-round(80*SG),BX+120,GROUND-round(68*SG)
for t in range(T):
    c=Image.new('RGBA',(W,H),(0,0,0,0))
    b=E[t-estart] if estart<=t<estart+len(E) else ('s1' if (t//4)%2==0 else 's2')
    bk=bf[b]; c.alpha_composite(bk,(int(BX-bk.width/2),GROUND-bk.height+1))
    g=throw[t-IDLE0] if IDLE0<=t<tstart else (3 if tstart<=t<tstart+3 else 0)
    gt=gf[g]; c.alpha_composite(gt,(GFEET-feet(gt),GROUND-gt.height+1))
    if tstart<=t<dstart:
        i=t-tstart; pt=gf[4 if i%2==0 else 5]; xx=x0+(x1-x0)*i/(N-1); c.alpha_composite(pt,(int(xx-pt.width/2),int(py-pt.height/2)))
    elif dstart<=t<dstart+3:
        pt=gf[[8,9,10][t-dstart]]; c.alpha_composite(pt,(int(x1-18-pt.width/2),int(py-pt.height/2)))
    frames.append(c)
arrs=[np.asarray(f) for f in frames]
keys=[(a[...,0].astype(np.int64)<<16)|(a[...,1].astype(np.int64)<<8)|a[...,2].astype(np.int64) for a in arrs]
uniq=np.unique(np.concatenate([k[a[...,3]>0] for k,a in zip(keys,arrs)])); assert len(uniq)<=255, len(uniq)
lut={int(u):i+1 for i,u in enumerate(uniq)}
pal=[0,0,0]+[c for u in uniq for c in (int(u)>>16&255,int(u)>>8&255,int(u)&255)]; pal+=[0]*(768-len(pal)); ps=[]
for k,a in zip(keys,arrs):
    idx=np.zeros(a.shape[:2],np.uint8); m=a[...,3]>0
    idx[m]=np.searchsorted(uniq,k[m])+1
    p=Image.fromarray(idx,'P'); p.putpalette(pal); ps.append(p)
ps[0].save('../site/assets/cover_scene.gif',save_all=True,append_images=ps[1:],duration=[67]*len(ps),loop=0,transparency=0,disposal=2)
f0=Image.open('../site/assets/cover_scene.gif').convert('RGBA'); f0.save('gif_frame0.png')
from PIL import ImageDraw
d=ImageDraw.Draw(f0); d.line([(GX,0),(GX,H)],fill=(255,0,0,255)); d.rectangle([GX-185,0,GX+185,H-1],outline=(0,0,255,255)); f0.save('gif_check.png')
print('ok',T,len(uniq),'cores')
