import json, re, math, sys, pyarrow.parquet as pq
sys.path.insert(0,'.')
from content import *
SP='/tmp/claude-0/s/295649266320/scratchpad/'
def slug(s): return re.sub(r'-+','-',re.sub(r'[^a-z0-9]+','-',s.lower())).strip('-')
STOP=set('the market night of and at walking street gate kad talad talat cafe coffee restaurant chiang mai bangkok thailand floating weekend road soi shop'.split())
def toks(s): return {t for t in re.findall(r'[a-z0-9]+',s.lower()) if t not in STOP and len(t)>1}
def dist(a,b,c,d): return math.hypot((a-c)*111000,(b-d)*111000*math.cos(math.radians(a)))
def snap(items,city,maxd):
    BAD={'Somphet Market','Thipsamai Pad Thai','Prachak Roast Duck','Huai Khwang Night Market','Taling Chan Floating Market','Khlong Toei Market','Chiang Mai Night Bazaar','Kalare Night Bazaar','Pratunam Market','Bang Rak Market','Silom Soi 20 Morning Market','Or Tor Kor Market','Jodd Fairs Ratchada','Kad Na Mor (CMU front gate)'}
    pl=pq.read_table(SP+city+'_places.parquet',columns=['names','confidence','bbox']).to_pylist()
    P=[((r['bbox']['ymin']+r['bbox']['ymax'])/2,(r['bbox']['xmin']+r['bbox']['xmax'])/2,(r['names'] or {}).get('primary') or '',r['confidence'] or 0) for r in pl]
    for it in items:
        if it.get('nosnap') or it['name'] in BAD: it.pop('nosnap',None);continue
        base=it['name'].split('(')[0]
        T=toks(base); th=(it.get('thai') or '').split(' ')[0].split('(')[0]
        best=None
        for la,ln,n,c in P:
            if c<0.5: continue
            d=dist(it['lat'],it['lng'],la,ln)
            if d>maxd: continue
            nt=toks(n)
            sc=0
            if T and nt: sc=len(T&nt)/len(T)
            if th and len(th)>=4 and th in n: sc=max(sc,1)
            isM=it['id'].startswith('markets:')
            if isM and not re.search(r'market|ตลาด|bazaar|walking|ถนนคนเดิน|กาด|plaza|พลาซ่า|village|park|nimman|jungle|ข้างวัด',n,re.I): continue
            if not (sc>=0.99 and (len(T)>=2 or (th and th in n) or not isM)): continue
            if True:
                k=(-sc,d)
                if best is None or k<best[0]: best=(k,la,ln,n,d)
        if best:
            _,la,ln,n,d=best
            print(f'  snap {it["name"][:40]:40} -> {n[:40]:40} {d:6.0f} m')
            it['lat'],it['lng']=round(la,5),round(ln,5)
        else: print(f'  keep {it["name"][:40]}')
def build(key,C,markets,tips,nails,shops,pants,sweets):
    city={'cm':'Chiang Mai','bkk':'Bangkok'}[key]
    for m in markets:
        if m.get('open')=='00:00' and m.get('close')=='23:59': m.pop('open');m.pop('close')
        m['q']=m['name'].split('(')[0].strip()+', '+city
    sights=[dict(name=s[0],thai=s[1],lat=s[2],lng=s[3],desc=s[4],hrs=s[5],tip=s[6]) for s in C['sights']]
    food=[dict(name=s[0],thai=s[1],lat=s[2],lng=s[3],area=s[4],desc=s[5],hrs=s[6],price=s[7]) for s in C['food']]
    cafes=[dict(name=s[0],thai=s[1],lat=s[2],lng=s[3],area=s[4],desc=s[5]) for s in C['cafes']]
    do=[dict(name=s[0],thai=s[1],lat=s[2],lng=s[3],desc=s[4],hrs=s[5],area=s[6],q=None) for s in C['do']]
    nailsL=[dict(name=s[0],thai=s[1],lat=s[2],lng=s[3],area=s[4],desc=s[5],hrs=s[6] or None) for s in nails]
    for x in nailsL:
        h=x.pop('hrs')
        if h and re.search(r'\d',h) and ':' in h: x['hrs']=h
        elif h: x['best_for']=h
    shopsL=[dict(name=s[0],thai=s[1],lat=s[2],lng=s[3],area=s[4],desc=s[5],f=s[6],price=s[7]) for s in shops]
    sweetsL=[dict(name=s[0],thai=s[1],lat=s[2],lng=s[3],area=s[4],desc=s[5],kind=s[6]) for s in sweets]
    for grp,arr in [('sweets',sweetsL),('shops',shopsL),('nails',nailsL),('markets',markets),('sights',sights),('food',food),('cafes',cafes),('do',do)]:
        for x in arr:
            x['id']=grp+':'+slug(x['name'])
            if 'q' not in x: x['q']=x['name'].split('(')[0].strip()+', '+city
            if x.get('q') is None: x.pop('q')
    print(key,'markets');snap(markets,key,1500)
    print(key,'food/cafes/sights');snap(food,key,800);snap(cafes,key,800);snap(sights,key,800)
    areas=[dict(id='areas:'+slug(a[0]),name=a[0],lat=float(a[1].split(',')[0]),lng=float(a[1].split(',')[1]),r=a[2],color=a[3],vibe=a[4],tags=a[5]) for a in C['areas']]
    out=dict(sweets=sweetsL,shops=shopsL,pants=pants,nails=nailsL,markets=markets,sights=sights,food=food,cafes=cafes,do=do,areas=areas,picks=C['picks'],today=C['today'],
      dishes=[dict(en=d[0],th=d[1],desc=d[2]) for d in C['dishes']],
      tips={'sections':[{'title':'Know before you go','items':tips},{'title':'Thailand basics','items':COMMON_TIPS}]},
      phrases=[dict(th=p[0],en=p[1],say=p[2]) for p in PHRASES])
    ids={x['id'] for g in('markets','sights','food','cafes','do') for x in out[g]}
    for p in pants['h']+pants['t']:
        if p not in ids: print('MISSING PANTS REF',p)
    for p in C['picks']:
        if p not in ids: print('MISSING PICK',p)
    json.dump(out,open(f'../data/{key}.json','w'),ensure_ascii=False,separators=(',',':'))
build('cm',CM,json.load(open('cm_markets.json')),CM_TIPS,CM_NAILS,CM_SHOPS,CM_PANTS,CM_SWEETS)
build('bkk',BKK,json.load(open('bkk_markets.json')),BKK_TIPS,BKK_NAILS,BKK_SHOPS,BKK_PANTS,BKK_SWEETS)
