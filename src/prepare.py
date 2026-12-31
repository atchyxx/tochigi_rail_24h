# 公開データ → 路線・駅・全列車の位置データ   python3 -I prepare.py <取得したJSONのフォルダー> <出力先>
import json,sys,os,glob,math,struct,collections
SRC,OUT=sys.argv[1:3]
L=lambda f:json.load(open(os.path.join(SRC,f),encoding='utf8'))
K=2.6;EX=1.9                                          # 1 = 2.6km、高さは1.9倍に強調
LON0,LAT0=139.79,36.66;KX=math.cos(math.radians(LAT0))*111.32/K;KY=110.97/K
xy=lambda p:((p[0]-LON0)*KX,(p[1]-LAT0)*KY)          # 東が+x、北が+y
BOX=(*xy((139.30,36.18)),*xy((140.32,37.17)))
STEP=.04;W=.075;NEAR=5/K                              # 点の間隔 / 並走路線のずらし幅 / 県境の外を何kmまで描くか
USE='JR-East.Utsunomiya JR-East.Tohoku JR-East.Nikko JR-East.Karasuyama JR-East.Ryomo JR-East.Mito Tobu.Nikko Tobu.Utsunomiya Tobu.Kinugawa Tobu.Sano Tobu.Isesaki UtsunomiyaLightRail.UtsunomiyaLightRail Moka.Moka WataraseKeikoku.WataraseKeikoku Tobu.JRTobuConnection'.split()
NAME={'JR-East.Utsunomiya':'JR宇都宮線','JR-East.Tohoku':'JR東北本線*','JR-East.Nikko':'JR日光線','JR-East.Karasuyama':'JR烏山線','JR-East.Ryomo':'JR両毛線','JR-East.Mito':'JR水戸線','Tobu.Nikko':'東武日光線','Tobu.Utsunomiya':'東武宇都宮線','Tobu.Kinugawa':'東武鬼怒川線','Tobu.Sano':'東武佐野線','Tobu.Isesaki':'東武伊勢崎線','UtsunomiyaLightRail.UtsunomiyaLightRail':'宇都宮LRT','Moka.Moka':'真岡鐵道','WataraseKeikoku.WataraseKeikoku':'わたらせ渓谷鐵道','Tobu.JRTobuConnection':'JR・東武直通特急'}
COL={'Tobu.Nikko':'#35d9c8','Tobu.JRTobuConnection':'#35d9c8','Tobu.Utsunomiya':'#b08cff','Tobu.Kinugawa':'#ff8fd0'}   # もとの色はJR宇都宮線と見分けにくいので変える
def chains(W):                                        # 端がつながる線をまとめる
    st=collections.defaultdict(list)
    for w in W:st[w[0]].append(w);st[w[-1]].append(w[::-1])
    used=set();r=[];key=lambda w:min(tuple(w),tuple(w[::-1]))
    for w in W:
        if key(w) in used:continue
        c=list(w);used.add(key(w))
        for _ in (0,1):
            while c[-1]!=c[0]:
                n=[x for x in st[c[-1]] if key(x) not in used]
                if not n:break
                used.add(key(n[0]));c+=n[0][1:]
            c.reverse()
        r.append(c)
    return r
geom=lambda g:[(q['lon'],q['lat']) for q in g]
PREF=max(chains([geom(m['geometry']) for m in L('pref.json')['elements'][0]['members'] if m['role']=='outer']),key=len)
assert PREF[0]==PREF[-1],'県境が閉じていない'
def simp(P,e):                                        # 形を保って点を減らす
    if len(P)<3:return P
    a,b=P[0],P[-1];n=math.dist(a,b);d=[abs((b[0]-a[0])*(a[1]-p[1])-(a[0]-p[0])*(b[1]-a[1]))/n if n else math.dist(a,p) for p in P];k=max(range(len(P)),key=d.__getitem__)
    return simp(P[:k+1],e)[:-1]+simp(P[k:],e) if d[k]>e else [a,b]
PREF=simp([xy(p) for p in PREF],.02)
def inpoly(q):
    r=False
    for a,b in zip(PREF,PREF[1:]):
        if (a[1]>q[1])!=(b[1]>q[1]) and q[0]<(b[0]-a[0])*(q[1]-a[1])/(b[1]-a[1])+a[0]:r=not r
    return r
def border(q):return near(PREF,q)[0]
def inbox(q):return BOX[0]<=q[0]<=BOX[2] and BOX[1]<=q[1]<=BOX[3] and (inpoly(q) or border(q)<NEAR)
DEM={}
for f in glob.glob(SRC+'/dem/*.txt'):
    a,b=map(int,os.path.basename(f)[:-4].split('-'));DEM[a,b]=[[0. if v=='e' else float(v) for v in l.split(',')] for l in open(f).read().split()]
def elev(q):                                          # 標高m（国土地理院 標高タイル、拡大率10）
    lo,la=q[0]/KX+LON0,math.radians(q[1]/KY+LAT0);u=(lo+180)/360*262144-.5;v=(1-math.asinh(math.tan(la))/math.pi)/2*262144-.5;i,j=int(u),int(v);f,g=u-i,v-j
    e=lambda a,b:DEM[a//256,b//256][b%256][a%256]
    return (e(i,j)*(1-f)+e(i+1,j)*f)*(1-g)+(e(i,j+1)*(1-f)+e(i+1,j+1)*f)*g
Z=lambda q:elev(q)/1000/K*EX
RW={r['id']:r for r in L('railways.json')};CO={r['id']:r for r in L('coordinates.json')['railways']};ST={s['id']:s for s in L('stations.json')}
dist=math.dist
def near(P,q):
    b=(9e9,0,0)
    for i in range(len(P)-1):
        a,c=P[i],P[i+1];dx,dy=c[0]-a[0],c[1]-a[1];n=dx*dx+dy*dy
        t=0 if n==0 else max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/n));d=math.hypot(a[0]+dx*t-q[0],a[1]+dy*t-q[1])
        if d<b[0]:b=(d,i,t)
    return b
RAW={};SHIFT={};SEG={}
def segs(i):                                          # 並走区間は端の点しかないので、相手の線をなぞって補う
    if i in SEG:return SEG[i]
    out=[];SEG[i]=[[xy(c) for c in s['coords']] for s in CO[i]['sublines']]
    for s in CO[i]['sublines']:
        c=[xy(p) for p in s['coords']];r=s.get('start',{}).get('railway')
        if s['type']=='sub' and r in CO and r==s.get('end',{}).get('railway') and len(c)<30:
            R=raw(r);N=len(R);loop=CO[r].get('loop');n=[c[0]];H=[near(R,q) for q in c]
            for (d0,i0,t0),(d1,i1,t1),q in zip(H,H[1:],c[1:]):
                a=R[i0+1:i1+1] if (i0,t0)<=(i1,t1) else R[i1+1:i0+1][::-1]
                if loop:
                    b=R[i0::-1]+R[:i1:-1] if (i0,t0)<=(i1,t1) else R[i0+1:]+R[:i1+1]
                    ln=lambda x:sum(dist(u,v) for u,v in zip([n[-1]]+x,x+[q]))
                    if ln(b)<ln(a):a=b
                n+=a+[q]
            c=n
        out.append(c)
    SEG[i]=out;return out
def raw(i):
    if i not in RAW:RAW[i]=[c for s in segs(i) for c in s]
    return RAW[i]
def shift(i,stack=()):                                # 並走する相手の線に対する横ずれ
    if i in SHIFT:return SHIFT[i]
    out=[]
    for s,c in zip(CO[i]['sublines'],segs(i)):
        A,B=s.get('start'),s.get('end')
        def off(e,q):
            if not e or e.get('railway') not in CO or e['railway'] in stack+(i,):return (0,0)
            R=raw(e['railway']);d,k,t=near(R,q);S=shift(e['railway'],stack+(i,));dx,dy=R[k+1][0]-R[k][0],R[k+1][1]-R[k][1];h=math.hypot(dx,dy) or 1;o=e.get('offset',0)*W
            return (S[k][0]*(1-t)+S[k+1][0]*t+dy/h*o,S[k][1]*(1-t)+S[k+1][1]*t-dx/h*o)
        cum=[0]
        for a,b in zip(c,c[1:]):cum.append(cum[-1]+dist(a,b))
        T=cum[-1] or 1
        if s['type']=='main':
            a,b=off(A,c[0]),off(B,c[-1]);r=min(.5,T/2) or 1;e=lambda u:(lambda v:v*v*(3-2*v))(max(0,min(1,u)))
            out+=[tuple(a[j]*e(1-x/r)+b[j]*e(1-(T-x)/r) for j in (0,1)) for x in cum]
        else:
            for p,x in zip(c,cum):
                a,b=off(A,p),off(B or A,p);f=x/T;out.append((a[0]*(1-f)+b[0]*f,a[1]*(1-f)+b[1]*f))
    SHIFT[i]=out
    return out
def project(P,cum,stns):                              # 駅の並び順を守って線路上の位置を決める
    C=[]
    for q in stns:
        c=[]
        for i in range(len(P)-1):
            a,b=P[i],P[i+1];dx,dy=b[0]-a[0],b[1]-a[1];n=dx*dx+dy*dy
            if n==0:continue
            t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/n));c.append((math.hypot(a[0]+dx*t-q[0],a[1]+dy*t-q[1]),cum[i]+t*math.sqrt(n)))
        m=min(c)[0];C.append(sorted((x for x in c if x[0]<m+.35/K),key=lambda x:x[1]))
    best=[(d,s,None) for d,s in C[0]];H=[best]
    for c in C[1:]:
        cur=[];j=0;bb=(9e9,None)
        for d,s in c:
            while j<len(best) and best[j][1]<=s+1e-6:
                if best[j][0]<bb[0]:bb=(best[j][0],j)
                j+=1
            cur.append((bb[0]+d,s,bb[1]))
        best=cur;H.append(cur)
    k=min(range(len(best)),key=lambda k:best[k][0]);cost=best[k][0];r=[]
    for h in reversed(H):r.append(h[k][1]);k=h[k][2] if h[k][2] is not None else 0
    return cost,r[::-1]
def sec(t):h,m=map(int,t.split(':'));return (h+(24 if h<3 else 0))*3600+m*60-10800
def day(t):                                           # 末尾の .1 .2 は、途中で種別が変わる・分割する列車を2つに分けた記録
    p=t['id'].split('.');return p[-2] if p[-1] in('1','2') else p[-1]
DAYS=[('trips',('Weekday',)),('trips_holiday',('SaturdayHoliday','Saturday'))]   # 都電荒川線だけ土曜と休日が別なので、土曜を使う
lines=[];S0=[];TR=[[] for _ in DAYS];hub=collections.Counter();skipped=collections.Counter()
TN=[''];TT={}
for f in glob.glob(SRC+'/tt/*.json'):T=json.load(open(f,encoding='utf8'));TT[T[0]['r']]=T
# ── 東北本線（黒磯〜新白河）：本数は実データ、時刻は推定 ──
#   本数＝全国鉄道運行本数データ2026。時刻は「黒磯で宇都宮線に接続し、1日にほぼ均等」と仮定して作る。実際の時刻表ではない
import csv
def tohoku():
    rid='JR-East.Tohoku';row=next(r for r in csv.reader(open(SRC+'/honsu2026.csv',encoding='cp932')) if r[4]=='東北線' and r[6]=='黒磯' and r[7]=='新白河');km=float(row[9])
    S=[('Kuroiso','黒磯',140.0601,36.9702),('Takaku','高久',140.0873,36.9966),('Kurodahara','黒田原',140.1196,37.0228),('Toyohara','豊原',140.1556,37.0555),('Shirasaka','白坂',140.1843,37.0948),('ShinShirakawa','新白河',140.1884,37.1231)]
    H=chains([geom(e['geometry']) for e in L('norail.json')['elements'] if '東北本線' in e['tags']['name']])
    H=[c if c[0][1]<c[-1][1] else c[::-1] for c in H]     # どれも南から北の向きにそろえる
    N=max(H,key=len);G=[c for c in H if c[-1][1]<=N[0][1]+.001 and c is not N]
    if G:N=min(G,key=lambda c:math.dist(xy(c[-1]),xy(N[0])))+N   # 黒磯のすぐ北で途切れた約600mを直線でつなぐ
    C=N
    i,j=[min(range(len(C)),key=lambda k:math.dist(C[k],s[2:])) for s in(S[0],S[-1])];C=C[i:j+1];cum=[0]
    for a,b in zip(C,C[1:]):cum.append(cum[-1]+math.dist(xy(a),xy(b)))
    at=[cum[min(range(len(C)),key=lambda k:math.dist(C[k],s[2:]))]/cum[-1] for s in S];run=round(km/57*60)   # 表定時速57kmと仮定
    for s in S:ST[f'{rid}.{s[0]}']=dict(id=f'{rid}.{s[0]}',title=dict(ja=s[1]),coord=list(s[2:]),railway=rid)
    ids=[f'{rid}.{s[0]}' for s in S];RW[rid]=dict(id=rid,title=dict(ja='東北本線'),stations=ids,color='#b6f03c',carComposition=2);CO[rid]=dict(id=rid,sublines=[dict(type='main',coords=C)])
    mi=lambda t:sec(t)//60;hm=lambda m:'%02d:%02d'%((m//60+3)%24,m%60);T=[]
    for d in('Weekday','SaturdayHoliday'):
        U=[t['tt'] for t in TT['JR-East.Utsunomiya'] if day(t)==d];K='JR-East.Utsunomiya.Kuroiso'
        arr=sorted(mi(x[-1]['a']) for x in U if x[-1]['s']==K and x[-1].get('a'));dep=sorted(mi(x[0]['d']) for x in U if x[0]['s']==K)
        for k,n,conn,s in((0,int(row[10]),arr,6),(1,int(row[11]),dep,-6)):
            used=set()
            for q in range(n):                        # 5:50〜22:00に均等に置き、近い接続列車に合わせる
                m=170+round(970*q/(n-1));c=[x for x in conn if x not in used and abs(x+s-m)<=25];b=min(c,key=lambda x:abs(x+s-m)) if c else None
                if b is not None:used.add(b);m=b+s
                ts=[m+round(run*p) for p in at] if k==0 else [m-round(run*p) for p in at][::-1];I=ids if k==0 else ids[::-1]
                T.append(dict(id=f'{rid}.est{k}{q}.{d}',r=rid,tt=[{'s':i,('d' if z<5 else 'a'):hm(t)} for z,(i,t) in enumerate(zip(I,ts))]))
    TT[rid]=T;print('東北本線（推定）',row[10],row[11],'本 所要',run,'分',[t['tt'][0].get('d') for t in T if t['id'].endswith('.Weekday')])
tohoku()
for rid in USE:
    T=TT[rid];R=RW[rid];P=raw(rid);S=shift(rid)
    ids=R['stations'];pts=[xy(ST[i]['coord']) for i in ids];cum=[0]
    for a,b in zip(P,P[1:]):cum.append(cum[-1]+dist(a,b))
    cost,pos=project(P,cum,pts);c2,p2=project([*reversed(P)],[cum[-1]-c for c in reversed(cum)],pts)
    if c2<cost:cost,pos=c2,[cum[-1]-p for p in p2]
    if cost/len(ids)>.15/K:print('!! 駅と線路のずれ',rid,round(cost/len(ids),3))
    n=max(2,math.ceil(cum[-1]/STEP-1e-9)+1);Q=[];j=0             # 等間隔に取り直す
    for k in range(n):
        x=k*STEP
        while j<len(cum)-2 and cum[j+1]<x:j+=1
        g=max(0,min(1,(x-cum[j])/((cum[j+1]-cum[j]) or 1)));q=[(P[j][m]+S[j][m])*(1-g)+(P[j+1][m]+S[j+1][m])*g for m in (0,1)]
        Q.append((*q,0.))
    Q=[(*[sum(v[m] for v in Q[max(0,i-2):i+3])/len(Q[max(0,i-2):i+3]) for m in (0,1)],q[2]) for i,q in enumerate(Q)]
    I=[k for k,q in enumerate(Q) if inbox(q)]
    if not I:print('範囲外',rid);continue
    a,b=I[0],I[-1];z=[Z(q) if a-30<=k<=b+30 else 0. for k,q in enumerate(Q)]
    for h in (9,6):z=[sum(z[max(0,i-h):i+h+1])/len(z[max(0,i-h):i+h+1]) for i in range(len(z))]
    Q=[(q[0],q[1],v) for q,v in zip(Q,z)];s0,s1=a*STEP,b*STEP;li=len(lines);names=[ST[i]['title']['ja'] for i in ids]
    lines.append(dict(id=rid,name=NAME[rid],inside=[int(inpoly(q)) for q in Q[a:b+1]],op=rid.split('.')[0],color=COL.get(rid,R['color']),cars=R.get('carComposition',10),path=[round(v*1000) for q in Q[a:b+1] for v in q],
        st=[[nm,round((p-s0)*1000),i] for nm,p,i in zip(names,pos,ids) if s0<=p<=s1]))
    S0.append(s0);where=collections.defaultdict(list);tot=[0]*len(DAYS)
    for i,p in zip(ids,pos):where[i].append(p)
    for t in T:
        w=next((k for k,(_,d) in enumerate(DAYS) if day(t) in d),None)
        if w is None:continue
        trips=TR[w];seq=[x for x in t['tt'] if x['s'] in where and (x.get('a') or x.get('d'))]
        if len(seq)<2:skipped[rid]+=1;continue
        cand=[where[x['s']] for x in seq];mid=[c[0] for c in cand if len(c)==1];nm=t['nm'][0]['ja'].split()[0] if t.get('nm') else '';sgn=len(mid)>1 and mid[-1]>mid[0];ev=[]
        for k,(x,c) in enumerate(zip(seq,cand)):
            p=c[0] if len(c)==1 else (min(c) if (k==0)==sgn else max(c))   # 山手線の大崎は線の両端にある
            A,D=x.get('a'),x.get('d');A=sec(A) if A else None;D=sec(D) if D else None
            if A is None:A=D-(20 if ev else 30)
            if D is None:D=A+20
            if D-A<20:h=(20-(D-A))/2;A,D=A-h,D+h
            if ev:g=abs(p-ev[-1][1]);A=max(A,ev[-1][0]+max(8,g/(.022/K if g*K<3 else .036/K)))   # 1分単位の時刻表による速すぎを防ぐ
            D=max(D,A+4);ev+=[(A,p),(D,p)]
            if w==0 and s0<=p<=s1:hub[x['s']]+=1
        if nm not in TN:TN.append(nm)
        ni=TN.index(nm);cur=[]
        for (ta,pa),(tb,pb) in zip(ev,ev[1:]):       # 地図の外に出た部分を切り落とす
            lo,hi=0.,1.
            if pa==pb:
                if not s0<=pa<=s1:continue
            else:
                u,v=sorted(((s0-pa)/(pb-pa),(s1-pa)/(pb-pa)));lo,hi=max(lo,u),min(hi,v)
                if hi<=lo:
                    if len(cur)>1:trips.append((li,cur,ni))
                    cur=[];continue
            if not cur:cur=[(ta+(tb-ta)*lo,pa+(pb-pa)*lo)]
            cur.append((ta+(tb-ta)*hi,pa+(pb-pa)*hi))
            if hi<1:trips.append((li,cur,ni));cur=[]
        if len(cur)>1:trips.append((li,cur,ni))
        tot[w]+=1
    lines[-1]['n']=tot[0];lines[-1]['nh']=tot[1]
for (fn,_),trips in zip(DAYS,TR):
    trips.sort(key=lambda t:t[1][0][0])
    off=[0];tt=[];ss=[]
    for li,e,_ in trips:
        for t,p in e:tt.append(max(0,min(65535,round(t/2))));ss.append(max(0,min(65535,round((p-S0[li])*1000))))
        off.append(len(tt))
    with open(OUT+'/'+fn+'.bin','wb') as f:              # [列車数,点数] 開始位置u32 時刻u16(3時からの秒/2) 位置u16(m) 線番号u8 列車名の番号u8
        f.write(struct.pack('<2I',len(trips),len(tt)));f.write(struct.pack(f'<{len(off)}I',*off));f.write(struct.pack(f'<{len(tt)}H',*tt));f.write(struct.pack(f'<{len(ss)}H',*ss));f.write(bytes(t[0] for t in trips));f.write(bytes(t[2] for t in trips))
    print(fn,len(trips),'列車',len(tt),'点')
G=[]                                                  # 同じ名前で近い駅をまとめる
for k,l in enumerate(lines):
    for nm,p,i in l['st']:
        j=min(p//40,len(l['path'])//3-1)*3;q=[v/1000 for v in l['path'][j:j+3]]
        g=next((g for g in G if g['name']==nm and dist(g['q'],q[:2])<.4),None)
        if not g:g=dict(name=nm,q=q[:2],pts=[],n=0,ids=set());G.append(g)
        g['pts'].append((*q,k))
        if i not in g['ids']:g['ids'].add(i);g['n']+=hub[i]
stations=[dict(name=g['name'],x=round(sum(p[0] for p in g['pts'])/len(g['pts']),3),y=round(sum(p[1] for p in g['pts'])/len(g['pts']),3),n=g['n'],lines=sorted({p[3] for p in g['pts']}),z=round(min(p[2] for p in g['pts']),3)) for g in G]
stations.sort(key=lambda s:-s['n'])
rnd=lambda P:[round(v,3) for p in P for v in p]
# ── 地形：線路のそばは、線路が埋まらないように削る ──
CELL=.17;NX,NY=[int((BOX[k+2]-BOX[k])/CELL)+1 for k in (0,1)];H=[[Z((BOX[0]+i*CELL,BOX[1]+j*CELL)) for i in range(NX)] for j in range(NY)];ND={}
for l in lines:
    P=l['path']
    for k in range(0,len(P),6):
        x,y,z=[v/1000 for v in P[k:k+3]];ci,cj=(x-BOX[0])/CELL,(y-BOX[1])/CELL
        for j in range(max(0,int(cj)-3),min(NY,int(cj)+5)):
            for i in range(max(0,int(ci)-3),min(NX,int(ci)+5)):
                d=math.hypot(i-ci,j-cj)*CELL
                if d<ND.get((i,j),(9,))[0]:ND[i,j]=(d,z)
for (i,j),(d,z) in ND.items():
    t=max(0,min(1,(d-.25)/.28));t=t*t*(3-2*t);H[j][i]=(z-.02)*(1-t)+H[j][i]*t
IN=[[1 if inpoly(q) else max(0,1-border(q)/NEAR)*.45 for i in range(NX) for q in [(BOX[0]+i*CELL,BOX[1]+j*CELL)]] for j in range(NY)]
terrain=dict(x=round(BOX[0],3),y=round(BOX[1],3),cell=CELL,nx=NX,ny=NY,h=[round(v,3) for r in H for v in r],inn=[round(v,2) for r in IN for v in r])
def ground(q):
    u,v=(q[0]-BOX[0])/CELL,(q[1]-BOX[1])/CELL;i,j=min(NX-2,max(0,int(u))),min(NY-2,max(0,int(v)));f,g=min(1,max(0,u-i)),min(1,max(0,v-j))
    return (H[j][i]*(1-f)+H[j][i+1]*f)*(1-g)+(H[j+1][i]*(1-f)+H[j+1][i+1]*f)*g
def drape(P,up):                                      # 地面に沿わせる
    o=[]
    for a,b in zip(P,P[1:]):n=max(1,int(dist(a,b)/.12));o+=[(a[0]+(b[0]-a[0])*k/n,a[1]+(b[1]-a[1])*k/n) for k in range(n)]
    return [(*q,ground(q)+up) for q in o+[P[-1]]]
def cut(P,ok):                                        # 範囲の中だけ残す
    r=[];c=[]
    for q in P:
        if ok(q):c.append(q)
        else:
            if len(c)>1:r.append(c)
            c=[]
    return r+([c] if len(c)>1 else [])
WID={'鬼怒川':.13,'那珂川':.11,'渡良瀬川':.1,'思川':.06,'箒川':.05,'大谷川':.05,'小貝川':.05,'荒川':.05,'五行川':.04,'田川':.04}
near_ok=lambda q:inpoly(q) or (border(q)<NEAR*.8 and inbox(q))
E=L('river.json')['elements'];rivers=[dict(name=nm,w=w,p=rnd(drape(simp(p,.015),.012))) for nm,w in WID.items() for c in chains([geom(e['geometry']) for e in E if e['tags'].get('name')==nm]) if len(c)>5 for p in cut([xy(q) for q in c],near_ok) if len(p)>5]
lakes=[]
for e in L('lake.json')['elements']:
    c=max(chains([geom(m['geometry']) for m in e['members'] if m['role']!='inner' and m.get('geometry')]),key=len);q=simp([xy(p) for p in c],.008);c0=(sum(p[0] for p in q)/len(q),sum(p[1] for p in q)/len(q));lakes.append(dict(name=e['tags']['name'],z=round(max(ground(c0),min(ground(p) for p in q))+.03,3),p=rnd(q)))
ghost=[]                                              # 時刻表データのない路線は、線だけ描く
for nm,k in (('東北新幹線','東北新幹線'),('野岩鉄道','野岩')):
    for c in chains([geom(e['geometry']) for e in L('norail.json')['elements'] if k in e['tags']['name']]):
        P=[xy(q) for q in c]
        for p in cut(P,near_ok):
            if sum(dist(a,b) for a,b in zip(p,p[1:]))>.8:ghost.append(dict(name=nm,p=rnd(drape(simp(p,.01),.03))))
out=rnd(drape(PREF,.02))
def inside_at(li,e,t):                                # その時刻に県内にいるか
    for a,b in zip(e,e[1:]):
        if a[0]<=t<=b[0]:p=a[1]+(b[1]-a[1])*((t-a[0])/((b[0]-a[0]) or 1))-S0[li];F=lines[li]['inside'];return F[max(0,min(len(F)-1,int(p/STEP)))]
    return 0
act,acth=[[sum(inside_at(li,e,k*600) for li,e,_ in trips) for k in range(145)] for trips in TR]
json.dump(dict(lines=lines,stations=stations,pref=out,rivers=rivers,lakes=lakes,ghost=ghost,terrain=terrain,names=TN,active=act,activeHoliday=acth,box=[round(b,3) for b in BOX]),open(OUT+'/network.json','w',encoding='utf8'),ensure_ascii=False,separators=(',',':'))
print(len(lines),'路線',len(stations),'駅','/ 除外',dict(skipped));print('本数(3時から1時間ごと)',act[::6],'土休日',acth[::6]);print([(s['name'],s['n'],len(s['lines'])) for s in stations[:25]])
for l in lines:
    P=l['path'];m=max(dist(P[i:i+2],P[i+3:i+5]) for i in range(0,len(P)-3,3))
    if m>75:print('線路に飛び',l['id'],round(m))
fast=collections.Counter()
for li,e,_ in TR[0]+TR[1]:
    for a,b in zip(e,e[1:]):
        if abs(b[1]-a[1])/(b[0]-a[0])*3600*K>170:fast[lines[li]['id']]+=1
print('時速170km超の区間',fast.most_common(12))
print('列車名',TN);print('地形',NX,NY,'最高',max(terrain['h']),'川',len(rivers),'湖',[(l['name'],l['z']) for l in lakes],'線だけ',[(g['name'],len(g['p'])//3) for g in ghost])
for l in lines:print(l['name'],'平日',l['n'],'土休日',l['nh'],'点',len(l['path'])//3,'県内',round(sum(l['inside'])/len(l['inside']),2),[x[0] for x in l['st']][:1],[x[0] for x in l['st']][-1:],'標高',min(l['path'][2::3]),max(l['path'][2::3]))
