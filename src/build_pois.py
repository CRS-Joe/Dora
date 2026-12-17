import pyarrow.parquet as pq, json, sys, re, math, collections
city=sys.argv[1]
t=pq.read_table(f'{city}_places.parquet').to_pylist()
def nm(r): return (r['names'] or {}).get('primary') or ''
def bn(r):
    b=r['brand']; return (b and b.get('names') and b['names'].get('primary')) or ''
def tx(r): return (r['taxonomy'] or {}).get('primary') or ''
SUP=re.compile(r"lotus|big ?c\b|tops|rimping|makro|villa market|gourmet market|foodland|max ?valu|familymart|family mart|lawson|cj more|โลตัส|บิ๊กซี|ริมปิง|ท็อปส์|แม็คโคร",re.I)
def layer(r):
    n=nm(r); c=r['confidence'] or 0; k=tx(r); nl=n.lower()
    if re.search(r'^7[- ]?eleven|^7-11|^7 eleven|^เซเว่น ?อีเลฟเว่น',nl) or bn(r).lower()=='7-eleven':
        return 'seven' if 'cctv' not in nl else None
    if SUP.search(n) and k in ('grocery_store','convenience_store','supermarket','shopping','food_and_beverage_store','department_store','shopping_mall','hypermarket','warehouse_club','') and c>=0.5:
        return 'shop'
    if k=='nail_salon' and c>=0.8: return 'nail'
    if k in('ice_cream_shop','gelato_shop','frozen_yogurt_shop','dessert_shop') and c>=0.85: return 'sweet'
    if k in('clothing_store','womens_clothing_store','mens_clothing_store','fashion_and_apparel_store','fashion_boutique','second_hand_clothing_store','vintage_clothing_store') and c>=0.9: return 'clothes'
    if k=='pharmacy' and c>=0.6: return 'pharm'
    if k in('coffee_shop','cafe','coffee_roastery') and c>=0.85: return 'cafe'
    if k=='buddhist_place_of_worship' and c>=0.5 and re.search(r'wat|วัด|temple',nl): return 'temple'
    if (k=='massage_therapy' or (k in('spa','health_spa') and re.search('massage|นวด',nl))) and c>=0.7: return 'massage'
    if k in('laundromat','laundry_service') and c>=0.6: return 'laundry'
    if k in('currency_exchange',) or (re.search('superrich|super rich|exchange',nl) and k in('financial_service','bank_or_credit_union','currency_exchange')): return 'money'
    if k in('vegan_restaurant','vegetarian_restaurant') and c>=0.6: return 'veg'
    if k in('cocktail_bar','beer_bar','wine_bar','brewery','pub','speakeasy','beer_garden') and c>=0.6: return 'bar'
    if k in('night_market','farmers_market','flea_market','market') and c>=0.6: return 'market'
    if k=='hospital' and re.search(r'hospital|โรงพยาบาล',nl) and not re.search('animal|pet|vet|สัตว์',nl) and c>=0.6: return 'health'
    if k=='coworking_space': return 'cowork'
    if 'museum' in k and c>=0.6: return 'museum'
    if k=='bakery' and c>=0.9: return 'cafe'
    return None
out=collections.defaultdict(list); det=collections.defaultdict(list); seen=collections.defaultdict(list)
for r in sorted(t,key=lambda r:-(r['confidence'] or 0)):
    L=layer(r)
    if not L: continue
    b=r['bbox']; lat=(b['ymin']+b['ymax'])/2; lng=(b['xmin']+b['xmax'])/2
    key=(L, round(lat*200), round(lng*200))
    dup=False
    R=60 if L=='seven' else 30
    for (la,ln,n2) in seen[key[0]+str(key[1])+str(key[2])]:
        d=math.hypot((la-lat)*111000,(ln-lng)*105000)
        if d<R and (L=='seven' or n2==nm(r)): dup=True;break
    if dup: continue
    for dx in(-1,0,1):
        for dy in(-1,0,1):
            seen[key[0]+str(key[1]+dx)+str(key[2]+dy)].append((lat,lng,nm(r)))
    n=nm(r)
    if L=='seven': n=''
    if L=='shop':
        n=re.sub(r'\s+',' ',n)[:40]
    out[L].append([round(lat*1e5),round(lng*1e5),n[:60]])
    a=(r['addresses'] or [{}])[0] if r['addresses'] else {}
    addr=', '.join(x for x in [a.get('freeform'),a.get('locality')] if x)[:90]
    web=next((w for w in (r['websites'] or []) if w and w.startswith('http')),'')
    soc=next((w for w in (r['socials'] or []) if w and w.startswith('http')),'')
    ph=(r['phones'] or [''])[0] or ''
    d=[tx(r),addr,ph,web[:120],soc[:120] if not web else '']
    while d and not d[-1]: d.pop()
    det[L].append(d)
s=json.dumps(out,separators=(',',':'),ensure_ascii=False)
open(f'/home/user/thaimap/data/{city}-pois.json','w').write(s)
sd=json.dumps(det,separators=(',',':'),ensure_ascii=False)
open(f'/home/user/thaimap/data/{city}-details.json','w').write(sd)
print('details',len(sd)//1024,'KB')
print(city,len(s)//1024,'KB',{k:len(v) for k,v in out.items()})
