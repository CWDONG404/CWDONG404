"""第三卷的朱鲤。局部坐标以鼻尖为原点，沿鱼身按等弧长排布骨节。
鱼身、鳞片、须、背鳍与飘带共用骨架，尾部的水波在各个部位有相位差。
"""
from bisect import bisect
from math import pi, hypot, sin, cos
from functools import lru_cache
from brush import a, op, path, group, star

DURATION=40
TAKE=8.10
LAND=15.8
FRAMES=42
WIDTH=237
DEPTH=162
PIVOT=(878,596)
ANGLE=[(i-1800)*pi/1800 for i in range(3601)]
ARC=[0]
for u,v in zip(ANGLE,ANGLE[1:]):
    mid=(u+v)/2
    ARC.append(ARC[-1]+hypot(WIDTH*cos(mid),DEPTH*sin(mid))*(v-u))
ARC=[v-ARC[1800] for v in ARC]
def arcpos(s):
    j=min(len(ANGLE)-1,max(1,bisect(ARC,s)))
    q=(s-ARC[j-1])/(ARC[j]-ARC[j-1])
    return ANGLE[j-1]+q*(ANGLE[j]-ANGLE[j-1])
# 在空中略缓、入水略快。时间单位为秒，s 为画布弧长。
def head(t):
    k=(t-11.87)/3.82
    return 141+347*k+93*k**3

def skeleton(t,u,v,flap=0):
    theta=arcpos(head(t)-u)
    wave=2*pi*((t-TAKE)/1.38-u/231)
    ydev=(.55+min(1.36,(max(0,u)/260)**2.6)*14.2)*sin(wave)
    flex=flap*(.49*sin(wave+1.3)+.4*sin(wave*.58))
    side=v+ydev+flex
    nx,ny=cos(theta)*WIDTH,sin(theta)*DEPTH
    l=hypot(nx,ny)
    x=PIVOT[0]+sin(theta)*WIDTH-side*ny/l
    y=PIVOT[1]-cos(theta)*DEPTH+side*nx/l
    return x,y

def glaze(t,u,v,flap=0):
    """尾声里，鱼从瓷釉中游过。"""
    k=(t-25.2)/9.5
    x=1207-765*k+u*.71
    wave=2*pi*((t-25.2)/2.6-u/252)
    y=723-.00024*(x-879)**2+v*.68+(1.4+13*max(0,u/300)**2+flap*.55)*sin(wave)
    return x,y
def xy(t,pts,form):
    return [form(t,*v) for v in pts]
def data(pts):
    return 'M'+'L'.join(f'{round(x)} {round(y)}' for x,y in pts)
def shape(chains,t,form,closed):
    return ''.join(data(xy(t,p,form))+('Z' if closed else '') for p in chains)

@lru_cache(maxsize=4)
def swim(night,ceramic=False):
    start,end,steps,form=(25.2,34.7,31,glaze) if ceramic else (TAKE,LAND,FRAMES,skeleton)
    ts=[start+(end-start)*k/steps for k in range(steps+1)]
    ochre='#ffdb8e' if night else '#b47833'
    edge='#ffdd91' if night else '#893320'
    s=[]
    def layer(pts,fill,stroke='none',thick=1.1,opacity=1,closed=True,compound=False,small=False):
        if ceramic and small:return
        frames=[(t,shape(pts if compound else [pts],t,form,closed)) for t in ts]
        if ceramic:
            stroke=ochre
            if fill!='none':
                fill='#214643' if night else '#406154'
                opacity*=.77
            thick=thick*.81
        s.append(path(frames[0][1],fill,f'stroke="{stroke}" stroke-width="{thick}" opacity="{opacity}" stroke-linejoin="round"',a('d',DURATION,frames)))
    def edgepath(pts,col,thick=1.4,opac=1,small=False):
        layer(pts,'none',col,thick,opac,False,False,small)
    # 尾梢和长飘带。浅橘的下叶摆动比上叶略迟。
    layer([(162,-3),(193,-10),(214,-19,1),(235,-34,4),(267,-45,13),(298,-45,23),(325,-57,30),(310,-34,26),(277,-18,17),(246,-17,12),(217,-4,9),(205,2),(233,9,5),(253,19,6),(288,18,15),(310,9,22),(295,29,23),(262,39,19),(229,33,10),(208,20,3),(192,9),(172,6)],'url(#fintint)',edge,1.8,.94)
    layer([(202,-5),(238,-29,6),(261,-31,8),(244,-24,7),(293,-36,18),(267,-24,12),(239,-21,10)],'#ffd078','none',1,.8)
    layer([(208,6),(236,14,7),(279,24,17),(294,20,19),(275,30,15),(250,32,14),(240,25,8),(262,28,10)],'#ffe1b2','none',1,.92)
    for v in [-1,1]:
        edgepath([(179,0),(204,v*5),(230,v*19,6),(267,v*25,11),(298,v*22,17),(324,v*8,23),(354,v*9,32)],'#fdd899',1.6,.95)
        edgepath([(202,2),(232,v*11,5),(251,v*14,8),(288,v*9,20),(305,v*11,24)],'#ffaf5b',1.1,.84,True)
    layer([(48,-17),(63,-35),(76,-48,2),(92,-55,5),(123,-53,11),(117,-47,7),(148,-40,8),(135,-37,5),(161,-26,8),(145,-24,4),(173,-13),(161,-7),(116,-14),(83,-14)],'#e6783a',edge,1.8,.97)
    for i in range(5):
        x=69+i*15
        edgepath([(x,-24+i*1.3),(x+11,-38+3*i,3),(x+23,-50+5*i,5)],'#ffcc6c',1.35,.93,True)
    layer([(95,13),(111,37,4),(141,47,8),(133,41,8),(155,47,15),(131,24),(136,17)],'#e3743b',edge,1.5,.95)
    exterior=[(1,-2),(6,-8),(15,-14),(30,-19),(43,-23),(56,-25),(71,-29),(90,-30),(107,-28),(123,-24),(141,-17),(160,-12),(176,-8),(191,-7),(201,-10),(199,6),(178,8),(155,13),(137,19),(121,25),(98,31),(78,34),(53,32),(31,24),(12,14),(3,8),(2,4),(8,3)]
    layer(exterior,'url(#vermilion)',edge,2.2)
    layer([(4,-2),(14,-13),(31,-18),(62,-24),(74,-27),(94,-27),(115,-24),(142,-15),(161,-9),(190,-4),(167,-2),(147,3),(118,-1),(98,8),(72,3),(60,8),(34,1),(27,6)],'url(#lacquer)','none',1,.98,True,False,True)
    layer([(6,5),(19,8),(24,4),(38,6),(64,19),(78,15),(90,18),(114,12),(139,11),(158,8),(177,5),(154,12),(129,20),(115,24),(99,28),(77,33),(53,30),(32,23),(18,15)],'#ffeacc','none',1,.92)
    layer([(27,-18),(45,-21),(53,-17),(46,-9),(39,-8),(40,-3),(24,-9)],'#fff2ce','none',1,1,True,False,True)
    layer([(66,-25),(77,-28),(84,-29),(89,-21),(82,-19),(86,-14),(77,-9),(65,-13),(61,-20)],'#fff1c3','none',1,.94,True,False,True)
    layer([(116,-22),(133,-18),(144,-12),(132,-4),(117,-11)],'#fff6cc','none',1,.94,True,False,True)
    edgepath([(3,5),(11,4),(16,1)],'#783723',2)
    edgepath([(1,-4),(16,-15),(36,-20),(52,-24),(69,-30),(89,-30),(105,-29),(121,-25),(135,-21)],'#fff3bf',2.8)
    # 四到七枚一行的鱼鳞，在动态骨架上保持弧形。
    scales=[]
    for r in range(5):
        for j in range(7-r%2):
            x=57+j*14+r%2*7
            y=-16+r*8
            if (x>122 and abs(y)>11) or (x<75 and y>4):continue
            scales.append([(x,y-4),(x+5,y-2),(x+6,y+2),(x+2,y+5)])
    layer(scales,'none','#ffe697',1.43,.87,False,True)
    if not ceramic:
        for u,v in [(62,-10),(98,-3),(130,-9),(145,8),(84,8),(86,-24)]:
            begin=10.05+(u-62)*.021
            q=[(t,form(t,u,v)) for t in ts]
            s.append(group(star(0,0,8,'#fff9b5'),'opacity="0"',a('translate',DURATION,q)+op(DURATION,[(begin,0),(begin+.16,.99),(begin+.39,0)])))
    # 鳃和胸鳍的角度相互独立。
    edgepath([(38,-14),(46,-8),(49,2),(44,12),(32,16),(25,14)],'#af421f',2)
    edgepath([(49,-10),(53,2),(49,11),(41,17)],'#ffe2a9',2.7)
    layer([(49,7),(59,9),(73,19,6),(95,40,11),(106,47,21),(122,52,23),(98,58,23),(79,49,16),(76,51,14),(61,37,8),(53,25,3)],'url(#fintint)',edge,1.7)
    for i in range(3):
        edgepath([(52,12),(61+i*5,28-i*3,6),(81+i*5,46-i*4,12),(96+i*7,53-i*3,21)],'#ffcf84',1.6,.91,True)
    # 眼及两根长须
    for u,v,r,col in [(19,-5,6.5,'#fdde8a'),(19,-5,4.5,'#301f20'),(17,-6,1.7,'#fffbe0')]:
        layer([(u+r*cos(2*pi*j/9),v+r*sin(2*pi*j/9)) for j in range(9)],col,'none',1,1,True,False,r==1.7)
    edgepath([(3,4),(-10,6,2),(-14,17,3),(-2,28,6),(16,32,9),(37,42,11),(55,52,16)],'#ffe2a0',2.1)
    edgepath([(4,6),(-2,11,1),(3,19,2),(20,23,4),(29,31,5)],'#ffe3ad',1.5)
    if ceramic:
        fade=op(DURATION,[(25.2,0),(26.92,.79),(31.35,.85),(34.7,0)],mode='ease')
    else:
        fade=op(DURATION,[(start,0),(8.31,1),(15.47,1),(end,0)])
    return group(''.join(s),'opacity="0" data-action="'+('glaze' if ceramic else 'leap')+'"',fade)
