"""第三卷，盏中百日渡。一道时间的空隙留给一尾鱼。"""
from datetime import date
from math import cos, sin, pi, sqrt
from brush import (
    a, at, beads, cycle, data_day, diamond, dot, ellipse, f, flow, flypath,
    glow, grad, group, image, label, line, mist, op, page, path, points,
    rect, ripples, river, signature, sparks, star,
)
from carp import DURATION as T, swim, skeleton

# 朱鲤的弧线属于首卷的历史事件。盏上的日历则独立滚动。
FIRST, LAST = date(2025, 12, 21), date(2026, 12, 25)
BANKS = (date(2026, 3, 26), date(2026, 7, 5))
SPAN = (LAST - FIRST).days
LEFT, RIGHT = ((d - FIRST).days for d in BANKS)
LEFTX, RIGHTX = 604, 1234


def banks_in(days):
    """原来的两个渡口仍在窗口内时，盏沿的金缮也跟着日期移动。"""
    left, right = ((d - days[0].stamp).days for d in BANKS)
    if (0 <= left < right < len(days) and days[left].count and days[right].count
            and not any(d.count for d in days[left+1:right])):
        return left, right
    return None


def light_position(index, size, banks):
    """釉面总是一日一位，光点只投到实桥上。旧日期过期后按两岸的长度折算。"""
    if banks is not None:
        left, right = banks
        if index == left:
            return LEFT
        if index == right:
            return RIGHT
        if index < left:
            return index * LEFT / left
        return RIGHT + (index-right) * (SPAN-RIGHT) / (size-1-right)
    distance = index * (LEFT + SPAN - RIGHT) / (size - 1)
    return distance if distance <= LEFT else RIGHT + distance - LEFT


def crock(i, size):
    # 青瓷沿口以连续一行环绕，比例取决于窗口内的日数。
    x=336+1102*i/(size-1)
    u=(x-887)/725
    y=499+164*sqrt(1-u*u)
    return (x,y)

def bridge(i):
    p=i/SPAN
    return (LEFTX+(RIGHTX-LEFTX)*p,395+62*p+9*sin(2*pi*p)-20*sin(pi*p))

def lacquer(days,night,still):
    size=len(days)
    banks=banks_in(days)
    # 一道窑变洒金纹，金线在活跃日才垂下。两道边线在原年谱仍可见时留出空隙。
    clay='#efd494' if night else '#66512e'
    bright='#ffe6a0' if night else '#fff099'
    gold='#cba064' if night else '#9e6b2c'
    shade='#04222c' if night else '#183833'
    out=''
    rails=[(0,banks[0]),(banks[1],size-1)] if banks else [(0,size-1)]
    for offset in [-8,4]:
        for a0,b0 in rails:
            pts=[(x,y+offset) for x,y in [crock(a0+(b0-a0)*i/48,size) for i in range(49)]]
            out+=line(points(pts),shade,3,.75)
            out+=line(points(pts),gold,1.2,.68)
    for i,d in enumerate(days):
        x,y=crock(i,size)
        height=12+9*d.level
        if d.count:
            tint=('#ffffff','#ecd183','#fff5b7','#ffb059','#f6773a')[d.level]
            if not night:tint=('#ffffff','#f5c575','#fff087','#ffb752','#c44129')[d.level]
            leaf=rect(-1.29,-8,2.58,height,tint,'stroke="#593917" stroke-width=".51"')+diamond(0,height-5,2.87,tint,'stroke="#703a17" stroke-width=".54"')
            if not still:
                start=2.05+3.5*i/size
                lit=dot(0,1,12+d.level,'url(#gold)',0,op(T,[(start,0),(start+.46,.94),(start+1.3,.31),(6.98,0)]))
                leaf+=lit
            if d.level>=3:leaf+=diamond(0,-11,4,tint)
        else:
            leaf=dot(0,0,1.08,clay,.41)
        out+=at(x,y,leaf,1,(x-887)*.026,attr=data_day(d))
    for mark in banks or ():
        x,y=crock(mark,size)
        out+=line(f'M{f(x)} {f(y+14)}v26',clay,1.8,.81)+diamond(x,y+41,5.67,bright,'stroke="#926534" stroke-width="1.2"')
        if not still:
            out+=star(x,y+41,20,'#ffefaa',0,op(T,[(5.55,0),(6,.96),(7.02,.52),(8.1,0),(14.16,0),(14.8,1),(16,0)]))
    for x in [318,1456]:
        y=crock(0,size)[1]-5
        out+=diamond(x,y,7,clay)+diamond(x,y,3,shade)
    return out

def repair():
    # 两条金缮裂隙的坐标来自茶盏原画。先左后右。
    seams=[('M553 764L508 727 491 688 484 662 453 641 412 577',1.19),
           ('M487 664L525 635 562 603',1.99),
           ('M1348 580L1284 642 1268 665 1211 708 1130 780',17.93),
           ('M1287 642L1281 626 1276 596',18.39)]
    out=''
    for d,tm in seams:
        an=a('stroke-dashoffset',T,[(tm,1),(tm+1.6,-.05),(tm+2.95,-1)])
        an+=op(T,[(tm,0),(tm+.28,1),(tm+1.57,.91),(tm+2.95,0)])
        for col,width in [('#d99f42',5.5),('#fff9c4',2.7)]:
            out+=line(d,col,width,0,an,'pathLength="1" stroke-dasharray=".68 1.8" stroke-linecap="round"')
    for x,y,k in [(484,660,1.98),(1284,643,18.59)]:
        out+=dot(x,y,56,'url(#gold)',0,op(T,[(k-.42,0),(k,.9),(k+.66,.53),(k+.95,0)]))
        out+=star(x,y,18,'#fff6c2',0,op(T,[(k-.23,0),(k,1),(k+.5,0)]))
    return out

def footbridge(days,night):
    size=len(days)
    banks=banks_in(days)
    # 日历在盏上按原比例展开，影桥的起落点仍取自同一组日期。
    out=''
    color='#ffeaa0' if night else '#edba58'
    wood='#734224' if not night else '#8b663c'
    for i,(x0,x1) in enumerate([(0,LEFT),(SPAN,RIGHT)]):
        rise=5.08+i*.19
        paint=a('stroke-dashoffset',T,[(rise,1),(rise+1.77,0),(16.61,0),(18.29,1)],'ease')
        pp=[bridge(x0+(x1-x0)*j/68) for j in range(69)]
        for delta,opacity,width,col in [(4,.57,5,wood),(0,.98,3,color),(-9,.89,1.68,color)]:
            out+=line(points([(x,y+delta) for x,y in pp]),col,width,opacity,paint,'pathLength="1" stroke-dasharray="1 1.4"')
        x,y=bridge(x1)
        out+=group(line(f'M{f(x)} {f(y+8)}v-26',wood,4)+dot(x,y-18,3.7,color),'opacity="0"',op(T,[(rise+1.43,0),(rise+1.79,1),(16.65,1),(17.09,0)]))
    for i,d in enumerate(days):
        if not d.count:
            continue
        pos=light_position(i,size,banks)
        x,y=bridge(pos)
        x0,y0=crock(i,size)
        length=15+d.level*3
        start=2.65+1.9*i/size
        end=5.57+1.38*min(1,pos/(LEFT+1) if pos<=LEFT else (SPAN+1-pos)/(SPAN+1-RIGHT))
        # 光从器壁离开，向空中的桥汇合。
        ember=dot(0,0,10,'url(#gold)')+diamond(0,0,3.3,'#fff6c3')
        an=flypath(T,[(start,x0,y0+10),(start+(end-start)*.56,(x+x0)*.48+17*sin(i),y+106-31*cos(i)),(end,x,y-9)])
        an+=op(T,[(start,0),(start+.4,.83),(end-.09,.78),(end+.09,0)])
        out+=group(ember,'opacity="0"',an)
        timber=line(f'M0 7V-{length}',wood,2.8)+rect(-1.27,-length,2.54,length+3,color)
        timber+=dot(0,-length,11.3,'url(#gold)',.57)+diamond(0,-length,3.4,'#fff6c3')
        out+=at(x,y,group(timber,f'data-light="{i}" opacity="0"',op(T,[(end-.36,0),(end,.97),(16.74,.97),(17.74,0)])))
    return group(out,'opacity="0"',op(T,[(2.2,0),(2.57,1),(17.16,1),(18.33,0)]))

def boat(night):
    # 小舟沿桥驶去，在第一段尽头等待，再随鱼背的法线振动，最终靠岸。
    bx,by=bridge(LEFT);ex,ey=bridge(RIGHT)
    frames=[(4.72,599,380),(5.22,610,380),(5.97,660,392),(6.95,732,397),(7.42,bx-13,by-2),
            (8.31,bx-9,by+1.4),(8.96,bx-8,by-1.72),(9.44,bx-6,by-3),(9.89,bx-5,by-2),(10.10,bx-4,by-1)]
    angles=[(4.72,16),(5.24,-6),(6.27,4),(7.19,-3),(7.63,3),(8.13,-2),(8.75,1),(9.75,-8)]
    for j in range(19):
        t=10.27+.09*j
        x,y=skeleton(t,86,-50)
        frames.append((t,x,y+1))
        theta=(t-11.17)*12
        angles.append((t,theta))
    frames+=[(12.23,ex+23,ey-3),(12.82,ex+54,ey+2),(13.87,1069,424),(15.4,1177,441),(16.21,1231,452),(16.9,1243,449)]
    angles+=[(12.19,6),(12.56,1),(13.98,9),(14.85,3),(15.58,8),(16.21,0)]
    boat=path('M-29 -17L-12 -12 0 -22 13 -11 32 -19 17 0H-16Z','#fff8d9','stroke="#94663e" stroke-width="1.7"')
    boat+=path('M-16 0L-12 -12 13 -11 32 -19 4 0Z','#df9f4d')+path('M0 -22L-1 -12H12Z','#f5be63')
    boat+=line('M-22 -14L1 -5 25 -15','#fff4cd',2.3)
    boat+=dot(0,-19,28,'url(#gold)',.54)+star(0,-23,7,'#fffde0')
    grow=a('scale',T,[(4.71,.06),(5.45,1),(16.1,1),(16.95,.12)],'ease')
    opacity=op(T,[(4.74,0),(5.02,1),(16.45,1),(17,0)])
    return group(group(group(boat,'',grow),'',a('rotate',T,angles)),'opacity="0" data-action="boat"',flypath(T,frames)+opacity)

def stilllife(night):
    out=glow(1278,424,73 if night else 43,'gold',.8 if night else .54,3.83)
    out+=flow('M1069 259L1057 313 1046 388 1036 452 1011 483 980 498',3.5,83,1.17,.74)
    out+=flow('M1072 260L1062 313 1048 408 1042 442',3,65,1.28,.52,.57)
    for i,(x,y,w,h) in enumerate([(946,524,108,17),(843,570,111,15),(1090,556,66,14),(699,569,61,9)]):
        out+=river(x,y,w,h,11,58+i,'#effcff' if night else '#ffffd8',.89)
    if night:out+=river(1279,549,24,18,15,39,'#ffbc59',.97)
    for i,p in enumerate([(834,408,214,49),(822,442,232,45),(508,481,232,55),(1094,271,188,30),(1353,517,224,49)]):
        out+=mist(*p,night,i*3.22)
    # 两缕真正随时间变形的茶烟，几乎融入纸面。
    for i in range(3):
        frames=[]
        for k in range(13):
            r=(k/12)*2*pi
            curve=[]
            for j in range(19):
                q=j/18
                curve.append((674+270*i+q*65*sin(q*11-2*r+i)+q*21*sin(q*8-r),494-390*q))
            frames.append(points(curve)+''.join('L'+f((x+14*sin(pi*j/18),y)) for j,(x,y) in enumerate(reversed(curve)))+'Z')
        out+=path(frames[0],'#aedbf7' if night else '#fff8d8','opacity=".066"',cycle('d',12+2*i,frames,2*i,'linear'))
    out+=sparks([(434,358,233,120),(1179,390,227,136),(733,439,154,85)],13 if night else 7,413,1.06,not night)
    return out

def liquid(night):
    foam='#ecffff' if night else '#fff6c8'
    waves=ripples(670,551,139,19,T,[7.47,7.93,8.3,8.93,9.7,10.18],foam,.86,1.56,2.2)
    waves+=ripples(1105,552,146,23,T,[13.09,13.28,13.77,14.5,15.36,15.67],foam,.84,1.89,2.2)
    waves+=beads(night,15,T,8.1,655,552)+beads(night,13,T,13.28,1106,552)
    waves+=beads(night,7,T,9.67,666,552)+beads(night,8,T,15.26,1105,552)
    # 入水区的倒影仅是光斑，无第二条鱼。
    for j in range(10):
        start=8.31+.46*j
        x=675+j*45
        waves+=ellipse(x,551+(j%4)*5,79,11,'url(#gold)','opacity="0"',op(T,[(start,0),(start+.86,.84),(start+1.53,.44),(start+2.51,0)]))
    return waves

def arrival(night):
    out=dot(1279,425,120,'url(#gold)',0,op(T,[(16,0),(16.97,1),(17.54,.61),(18.77,.77),(20.81,0)],mode='ease'))
    out+=star(1278,422,42,'#fff6b1',0,op(T,[(16.41,0),(17.18,.97),(17.97,0)]))
    for i in range(9):
        t=16.45+i*.19
        x,y=1279+sin(i*6.92)*63,305+cos(i*6.92)*49
        out+=group(dot(0,0,12,'url(#gold)')+diamond(0,0,3.2,'#ffe6a1'),'opacity="0"',flypath(T,[(t,1279,424),(t+1.18,(x+1279)/2+19,(y+424)/2),(t+2.61,x,y)])+op(T,[(t,0),(t+.5,1),(t+2.61,0)]))
    return out

def compose(days,stamp,night,mobile,still):
    left,w=(126,1522) if mobile else (0,1774)
    h=1067 if mobile else 886
    defs='<clipPath id="lake"><path d="M481 205H1304V543Q1130 547 1041 552Q844 562 603 552H481Z"/></clipPath>'
    defs+='<clipPath id="ceramic"><path d="M208 519Q752 733 1552 521Q1308 834 832 794Q397 790 208 519Z"/></clipPath>'
    defs+=grad('fintint',[(0,'#b23515',.85),(.3,'#f27c29',1),(.79,'#f5975a',.91),(1,'#fbd0a3',.62)])
    defs+=grad('lacquer',[(0,'#a02b17',1),(.3,'#ca3c1c',1),(.76,'#ee5926',1),(1,'#c2441e',1)])
    defs+=grad('vermilion',[(0,'#ef792e',1),(.4,'#ffca74',1),(.76,'#e68d34',1),(1,'#ffe3be',1)])
    body=image('tea-night' if night else 'tea',0,0,1774,886)
    tint='#f0d8a8' if night else '#263f3a'
    body+=signature(159 if mobile else 70,16 if mobile else 45,457 if mobile else 388,tint)
    body+=stilllife(night)
    body+=lacquer(days,night,still)
    if not still:
        tail=group(swim(night,True),'clip-path="url(#ceramic)"')
        body+=tail+repair()+footbridge(days,night)+group(swim(night),'clip-path="url(#lake)"')+liquid(night)+boat(night)+arrival(night)
    if mobile:
        base='#0a171e' if night else '#2a1f18'
        defs+=grad('foot',[(0,base,0),(1,base,1)])
        body+=rect(left,784,w,102,'url(#foot)')+rect(left,885,w,h-885,base)
        body+=label(left+62,976,'百日渡',68,'#f0dbad',9,600,'kai')
        body+=label(left+w-64,972,'一盏茶未凉，山中百日过。',47,'#ead9b4',4,400,'song','end')
    count = sum(d.count for d in days)
    active = sum(d.count > 0 for d in days)
    desc = (
        "青瓷盏里，朱鲤接过了断桥上的纸舟。桥记下了 2026 年 3 月 26 日和 7 月 5 日之间的一百日留白。"
        f"盏沿一日一点，{active} 处金纹对应有贡献的日子。"
        f" CWDONG404 公开贡献日历，{days[0].stamp} 至 {days[-1].stamp}，"
        f"{len(days)} 个日期，{count} 次贡献，{active} 个活跃日。{stamp} 北京时间。"
    )
    return page(night,mobile,still,w,h,desc,defs,at(-left,0,body))
