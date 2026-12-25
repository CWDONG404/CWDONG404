"""自包含的 SVG 画层。画面内部只用声明式时间轴，无脚本或外链。"""
from pathlib import Path
ART = Path(__file__).resolve().parents[1] / "assets" / "teacup" / "art"
from base64 import b64encode

from random import Random
from functools import lru_cache
from xml.sax.saxutils import escape
import re

def f(v):
    if isinstance(v,(int,float)):
        s=f"{v:.3f}".rstrip('0').rstrip('.')
        return '0' if s=='-0' else s
    if isinstance(v,(list,tuple)):return ' '.join(map(f,v))
    return str(v)

def a(name,dur,steps,mode='linear',phase=0,extra=''):
    """所有分镜在同一时间原点，首尾补齐，避免循环跳帧。"""
    if not steps:return ''
    steps=list(steps)
    if steps[0][0]>0:steps.insert(0,(0,steps[0][1]))
    if steps[-1][0]<dur-1e-7:steps.append((dur,steps[-1][1]))
    assert steps[0][0]==0 and abs(steps[-1][0]-dur)<1e-5,(name,dur,steps)
    assert all(u[0]<v[0] for u,v in zip(steps,steps[1:])),(name,dur,steps[:10])
    special=name in ('translate','rotate','scale','skewX','skewY')
    elem='animateTransform' if special else 'animate'
    attr='attributeName="transform" type="'+name+'"' if special else 'attributeName="'+name+'"'
    times=';'.join(f'{t/dur:.6f}'.rstrip('0').rstrip('.') for t,v in steps)
    vals=';'.join(f(v) for t,v in steps)
    if mode=='ease':
        mode='spline'
        extra+=' keySplines="'+';'.join(['.37 0 .63 1']*(len(steps)-1))+'"'
    begin=f' begin="-{f(phase)}s"' if phase else ''
    return f'<{elem} {attr} values="{vals}" keyTimes="{times}" dur="{f(dur)}s" calcMode="{mode}"{begin} repeatCount="indefinite"{extra}/>'

def op(dur,steps,**opts):return a('opacity',dur,steps,**opts)
def cycle(name,dur,vals,phase=0,mode='ease'):
    return a(name,dur,[(dur*i/(len(vals)-1),v) for i,v in enumerate(vals)],mode,phase)
def group(data,attr='',ani=''):
    return '<g '+attr+'>'+ani+data+'</g>'
def at(x,y,content,scale=1,rotate=0,attr=''):
    tr=f'translate({f(x)} {f(y)})'+(f' rotate({f(rotate)})' if rotate else '')+(f' scale({f(scale)})' if scale!=1 else '')
    return group(content,f'transform="{tr}" {attr}')
def path(d,fill,attr='',ani=''):
    return f'<path d="{d}" fill="{fill}" {attr}>'+ani+'</path>'
def line(d,stroke,w=1,opacity=1,ani='',attr=''):
    return path(d,'none',f'stroke="{stroke}" stroke-width="{f(w)}" opacity="{f(opacity)}" {attr}',ani)
def rect(x,y,w,h,col,attr='',ani=''):
    return f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" fill="{col}" {attr}>'+ani+'</rect>'
def dot(x,y,r,col,opacity=1,ani='',attr=''):
    return f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="{col}" opacity="{f(opacity)}" {attr}>'+ani+'</circle>'
def ellipse(x,y,w,h,col,attr='',ani=''):
    return f'<ellipse cx="{f(x)}" cy="{f(y)}" rx="{f(w)}" ry="{f(h)}" fill="{col}" {attr}>'+ani+'</ellipse>'
def star(x,y,r,col,opacity=1,ani=''):
    return at(x,y,path('M0 -1L.15 -.16 1 0 .15 .16 0 1 -.15 .16 -1 0 -.15 -.16Z',col),r,attr=f'opacity="{opacity}"') if not ani else at(x,y,group(path('M0 -1L.15 -.16 1 0 .15 .16 0 1 -.15 .16 -1 0 -.15 -.16Z',col),f'opacity="{opacity}"',ani),r)
def points(p):return 'M'+'L'.join(f(i) for i in p)
def grad(name,cols,vertical=True,radial=False):
    el='radialGradient' if radial else 'linearGradient'
    attr='' if radial else (' x1="0" y1="0" x2="0" y2="1"' if vertical else ' x1="0" y1="0" x2="1" y2="0"')
    return '<'+el+' id="'+name+'"'+attr+'>'+''.join(f'<stop offset="{f(k)}" stop-color="{c}" stop-opacity="{f(o)}"/>' for k,c,o in cols)+'</'+el+'>'
def label(x,y,s,size,ink,spacing=0,weight=500,face='song',anchor='start',attr=''):
    return f'<text x="{f(x)}" y="{f(y)}" text-anchor="{anchor}" font-size="{f(size)}" fill="{ink}" font-weight="{weight}" letter-spacing="{f(spacing)}" class="{face}" {attr}>'+escape(str(s))+'</text>'
def data_day(day,kind='day'):
    return f'data-{kind}="{day.stamp}" data-count="{day.count}" data-level="{day.level}"'

@lru_cache
def raw(file):
    return 'data:image/webp;base64,'+b64encode((ART/(file+'.webp')).read_bytes()).decode()
def image(file,x,y,w,h):
    return f'<image x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" preserveAspectRatio="none" xlink:href="{raw(file)}"/>'

def chop(x,y,sz,title='散修志',color='#b73a24'):
    h=8+len(title)*22
    edge=f'M1 0H25L26 3V{h-3}L24 {h}H1L0 {h-4}V3Z'
    border=f'M2.4 2.5H23.5V{h-2.5}H2.4Z'
    return at(x,y,path(edge,color)+line(border,'#ffdba8',.84,.75)+''.join(label(13,21+i*21,c,19,'#fff0c7',0,600,'kai','middle') for i,c in enumerate(title)),sz/26,2)
def signature(x,y,w,tint,stamp=True,tag=True):
    return at(x,y,rect(0,0,600,201,tint,'mask="url(#ink)"')+(chop(617,64,41) if stamp else '')+ (label(300,258,'CWDONG404',42,tint,11,600,'latin','middle')+line('M36 244H100M490 244H554',tint,2,.7) if tag else ''),w/600)
def glow(x,y,r,kind='gold',strength=.7,t=3.6,phase=0):
    return dot(x,y,r,'url(#'+kind+')',strength,cycle('opacity',t,[strength*.63,strength,strength*.77,strength*.9,strength*.63],phase))
def flow(d,w,length,t,opacity=.7,phase=0,tint='#f2ffff'):
    return line(d,tint,w,opacity,a('stroke-dashoffset',t,[(0,0),(t,-length)],phase=phase),f'stroke-dasharray="{f(length*.18)} {f(length*.36)} {f(length*.05)} {f(length*.41)}"')
def ripples(x,y,span,high,t,starts,tint,peak,interval=1.6,width=2.5):
    out=''
    for start in starts:
        out+=ellipse(x,y,2,.4,'none',f'stroke="{tint}" stroke-width="{width}" opacity="0"',op(t,[(start,0),(start+.12,peak),(start+interval*.43,peak*.6),(start+interval,0)])+a('rx',t,[(start,2),(start+interval*.32,span*.57),(start+interval,span)])+a('ry',t,[(start,.7),(start+interval*.32,high*.57),(start+interval,high)]))
    return out
def river(x,y,w,h,n,seed,tint,base=.6,drift=9):
    r=Random(seed)
    out=''
    for i in range(n):
        dx,dy=r.uniform(-w,w),r.uniform(-h,h)
        length=r.uniform(4,24)
        period=r.uniform(1.7,5)
        v=r.uniform(.3,1)*base
        phase=r.uniform(0,period)
        out+=rect(x+dx,y+dy,length,r.choice([1.5,2,3]),tint,'opacity=".25"',cycle('opacity',period,[.025,v,.025],phase)+cycle('translate',period,[(0,0),(drift*.36,.6),(drift,0)],phase,'linear'))
    return out
def sparks(loc,n,seed,scale=1,bright=False):
    rng=Random(seed)
    out=''
    for i in range(n):
        x,y,w,h=loc[i%len(loc)]
        t=rng.uniform(5,13)
        phase=rng.uniform(0,t)
        wing=rng.uniform(-16,16)*scale
        color=('#fff5b0','#def7c5','#fcce7a')[i%3] if bright else ('#d7fcfd','#ffeca0','#87f7c7')[i%3]
        out+=at(x+rng.random()*w,y+rng.random()*h,group(dot(0,0,9,'url(#gold)',.37)+rect(-1.7,-1.7,3.4,3.4,color),'opacity=".5"',cycle('opacity',t,[.06,.73,.2,1,.06],phase)+cycle('translate',t,[(0,0),(wing,-20),(-wing*.4,-32),(-wing,-8),(0,0)],phase)),rng.uniform(.54,1.13)*scale)
    return out

STYLE="""text{font-family:"STSong","Songti SC","SimSun","Noto Serif CJK SC",serif}
.kai{font-family:"KaiTi","STKaiti","Kaiti SC","STSong","SimSun",serif}
.latin{font-family:Georgia,"Times New Roman",serif;font-variant-numeric:lining-nums}
.sans{font-family:"Microsoft YaHei","PingFang SC","Noto Sans CJK SC",sans-serif}
.art{isolation:isolate}"""
def mist(x,y,w,h,night,phase):
    tint='#82bed2' if night else '#fff7df'
    easing=cycle('translate',19+phase%6,[(-38,0),(0,-6),(48,1),(0,4),(-38,0)],phase)
    anim=cycle('opacity',24,[.12,.31,.12],phase)
    shape=path('M-100 0Q-66 -3 -47 -3Q-24 -4 -14 -8Q8 -12 30 -6Q41 -4 50 -4Q64 -4 74 -1L100 0L57 3Q34 9 8 7Q-12 6 -37 5Z','url(#mist)', 'opacity=".5"')
    return at(x,y,group(at(0,0,shape,(w/200,h/16)),'opacity=".13"',easing+anim))

def page(night,mobile,still,w,h,desc,defs,body):
    tint='#b1e6fb' if night else '#fffae5'
    base=('夜' if night else '昼')+(' · 移动' if mobile else '')+(' · 静帧' if still else '')
    definitions=grad('gold',[(0,'#fff6bc',.97),(.34,'#ffc559',.55),(1,'#ff8f27',0)],radial=True)
    definitions+=grad('jade',[(0,'#f7ffb2',1),(.23,'#98ffbe',.79),(.51,'#1ddeae',.35),(1,'#05deac',0)],radial=True)
    definitions+=grad('silver',[(0,'#fffefa',1),(.29,'#a8f8ff',.64),(1,'#52d5ff',0)],radial=True)
    definitions+=grad('mist',[(0,tint,0),(.48,tint,1),(1,tint,0)],False)
    definitions+=f'<mask id="ink" x="0" y="0" width="602" height="205" maskUnits="userSpaceOnUse" style="mask-type:alpha">{image("ink",0,0,600,201)}</mask>'
    labeltext=f"凡人修仙 · 散修志 · 百日渡 · {base}"
    final=f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" role="img" aria-labelledby="t d" width="{f(w)}" height="{f(h)}" viewBox="0 0 {f(w)} {f(h)}" overflow="hidden"><title id="t">{labeltext}</title><desc id="d">{escape(desc)}</desc><defs><style>{STYLE}</style>{definitions}{defs}</defs><g class="art">{body}</g></svg>'
    if still:final=re.sub(r'<animate[^>]+/>','',final)
    return final+'\n'

def flypath(dur,pairs):
    """三次样条插值，用时间参数控制加速度。"""
    attrs=[]
    for i in range(len(pairs)-1):
        s,x,y=pairs[i];e,ex,ey=pairs[i+1]
        a1,ax,ay=pairs[max(0,i-1)];b1,bx,by=pairs[min(i+2,len(pairs)-1)]
        for step in range(5):
            k=step/5
            def hermite(u, v, prev, nxt):
                # 限制切向速度，防止等鱼时的短段受上一段大位移影响而反向。
                delta = v-u
                if not delta:
                    return u
                def slope(value):
                    return delta * min(2.0, max(0.0, value/delta))
                before = slope((e-s)*(v-prev)/(e-a1))
                after = slope((e-s)*(nxt-u)/(b1-s))
                return (u + k*k*(3-2*k)*delta + k*(1-k)**2*before
                        - k*k*(1-k)*after)
            attrs.append((s+k*(e-s),(hermite(x,ex,ax,bx),hermite(y,ey,ay,by))))
    attrs.append((pairs[-1][0],tuple(pairs[-1][1:])))
    return a('translate',dur,attrs)
def diamond(x,y,size,color,attr=''):
    return at(x,y,path('M0 -1 1 0 0 1 -1 0Z',color,attr),size)
def beads(night,seq,duration,delay,dx,dy):
    r=Random(114)
    out=''
    for i in range(seq):
        off=delay+r.uniform(0,.13)
        end=off+r.uniform(.38,.81)
        vx=r.uniform(-110,110)
        vy=r.uniform(20,85)
        an=op(duration,[(off,0),(off+.09,1),(end,0)])
        an+=a('translate',duration,[(off+(end-off)*j/7,(vx*j/7,-4*vy*j/7*(1-j/7))) for j in range(8)])
        out+=group(dot(0,0,r.uniform(1.4,4),'#bcfff9' if night else '#fffadb'),'opacity="0"',an)
    return at(dx,dy,out)
