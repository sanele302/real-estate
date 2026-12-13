import json, math, pyarrow.parquet as pq
from shapely import wkb
from shapely.geometry import Point, shape, mapping
from shapely.strtree import STRtree
D='/tmp/claude-0/s/049517582099/scratchpad/rm/'
X0,Y0,X1,Y1=30.215,-29.915,30.315,-29.845
def rd(v,n=5): return round(v,n)
def coords(g,n=5):
    gj=mapping(g)
    def r(c):
        if isinstance(c[0],(int,float)): return [rd(c[0],n),rd(c[1],n)]
        return [r(x) for x in c]
    return {'type':gj['type'],'coordinates':r(gj['coordinates'])}

# ---------- POIs (curated) ----------
CAT={'food_and_beverage_store':'shop','fashion_and_apparel_store':'shop','hardware_home_and_garden_store':'shop','shopping':'shop','shopping_mall':'shop',
 'animal_and_pet_store':'shop','sporting_goods_store':'shop','fast_food_restaurant':'shop','restaurant':'shop','bar':'shop',
 'gas_station':'garage','automotive_service':'garage','vehicle_parts_store':'garage',
 'hospital':'health','outpatient_care_facility':'health','pharmacy_and_drug_store':'health','medical_service':'health',
 'place_of_learning':'school','elementary_school':'school','high_school':'school','preschool':'school',
 'police_station':'police','bank_or_credit_union':'bank','atm':'bank'}
SUB={'food_and_beverage_store':'Supermarket / food store','fashion_and_apparel_store':'Clothing store','hardware_home_and_garden_store':'Hardware & home','shopping':'Shop','shopping_mall':'Shopping centre',
 'animal_and_pet_store':'Farm & animal feed','sporting_goods_store':'Sports store','fast_food_restaurant':'Takeaway','restaurant':'Restaurant','bar':'Pub',
 'gas_station':'Fuel station','automotive_service':'Mechanic / tyres','vehicle_parts_store':'Auto spares','hospital':'Clinic','outpatient_care_facility':'Medical centre',
 'pharmacy_and_drug_store':'Pharmacy','place_of_learning':'School','elementary_school':'Primary school','high_school':'High school','preschool':'Crèche / pre-school',
 'police_station':'Police station','bank_or_credit_union':'Bank','atm':'ATM'}
DROP={'Huba high school unedited','UMinathi College','Superspar','SUPERSPAR Richmond','Richmond Superspar Kzn','Tops at Spar','Tops At Richmond (Dc Managed)',
 'Richmond Superspar','Richmond Spar','Mbuthisweni Clinic','Shekinah Dialysis Centre','Richmond Boxer Superstores','GoTyme Bank Kiosk','Sneaky\'s Barber Shop',
 'Ob phone repair and accessories','ANC Parliamentary Constituency Fund (Richmond)','Mandarby Fast Foods','Street Fever Richmond','Mr Price Cellular Richmond Plaza'}
RENAME={'Richmond Hospital':('Richmond Chest Hospital','hospital','Hospital'),'Richmond Police Station':('Richmond Police Station (SAPS)','police_station','Police station'),
 "Anderson'S Garage":("Anderson's Garage",'gas_station','Fuel station & shop'),'Usave Richmond':('Usave','food_and_beverage_store','Supermarket'),
 'Lewis Richmond':('Lewis','shopping','Furniture store'),'Richmond Boxer Liquors':('Boxer Liquors','food_and_beverage_store','Bottle store'),
 'Richpark Bottle Store':('Richpark Bottle Store','food_and_beverage_store','Bottle store'),'My SPAR Richmond':('SPAR Richmond','food_and_beverage_store','Supermarket'),
 'TOPS at SPAR Richmond':('TOPS at SPAR','food_and_beverage_store','Bottle store'),'Richmond Prime Meats':('Richmond Prime Meats','shopping','Butcher'),
 'Coastal Farmers Co-Op':('Coastal Farmers Co-op','shopping','Farm supplies'),'Freshstop Richmond':('FreshStop','gas_station','Forecourt shop'),
 'Ndaleni Clinic':('Ndaleni Clinic','hospital','Clinic'),'Richmond Clinic C':('Richmond Clinic','hospital','Clinic'),
 '212 Linkup Carwash Grill and Chill':('212 Linkup Car Wash','automotive_service','Car wash'),'Downs Service Station':('Downs Service Station','vehicle_parts_store','Service station'),
 'Lewis Richmond':('Lewis','shopping','Furniture store'),'Shalom Day-care':('Shalom Day-care','preschool','Crèche / pre-school'),
 'Kiddies CLOUD Crèche':('Kiddies Cloud Crèche','preschool','Crèche / pre-school'),'Richmond Boxer Superstores':None,
 'Nedbank Boxer Richmond':('Nedbank','bank_or_credit_union','Bank'),'Capitec Bank Richmond Plaza':('Capitec Bank','bank_or_credit_union','Bank'),
 'FNB Richmond':('FNB','bank_or_credit_union','Bank'),'Capitec Bank ATM':('Capitec ATM','atm','ATM'),'TymeBank Kiosk Boxer Superstore Richmond':('TymeBank kiosk','bank_or_credit_union','Bank kiosk'),
 'PEP Stores Richmond':('PEP','fashion_and_apparel_store','Clothing store'),'Relay Jeans - Richmond Durban':('Relay Jeans','fashion_and_apparel_store','Clothing store'),
 'Honchos Richmond':('Honchos','restaurant','Chicken takeaway'),'Hungry Lion Richmond Plaza':('Hungry Lion','restaurant','Chicken takeaway'),'Debonairs Pizza':('Debonairs Pizza','fast_food_restaurant','Pizza'),
 'BHAMJEES PHARMACY':('Bhamjees Pharmacy','pharmacy_and_drug_store','Pharmacy'),'Richmond Peters Safety Kwik Tyres':('Peters Safety Kwik Tyres','automotive_service','Tyres'),
 'Supa Quick Tyre Experts Richmond':('Supa Quick','automotive_service','Tyres'),'Astron Energy Richmond':('Astron Energy','gas_station','Fuel station'),'Engen':('Engen','gas_station','Fuel station'),
 'Sports unltd':('Sports Unlimited','sporting_goods_store','Sports store'),'Russells':('Russells','hardware_home_and_garden_store','Furniture store'),
 'Sleepmasters':('Sleepmasters','hardware_home_and_garden_store','Beds & furniture'),'Kwamlamuli Primary School':('KwaMlamuli Primary School','place_of_learning','Primary school'),
}
GENERIC=[(30.27322,-29.8724),(30.2733,-29.8724),(30.27333,-29.8724),(30.2667,-29.8667)]
pois=[];seen=set()
for r in pq.read_table(D+'places.parquet').to_pylist():
    n=r['names']['primary'];g=wkb.loads(r['geometry']);bc=r.get('basic_category')
    if n in DROP: continue
    if any(abs(g.x-a)<2e-5 and abs(g.y-b)<2e-5 for a,b in GENERIC): continue
    sub=SUB.get(bc)
    if n in RENAME:
        if RENAME[n] is None: continue
        n,bc,sub=RENAME[n]
    if n=='Richmond Boxer Superstores' : continue
    cat=CAT.get(bc)
    if not cat: continue
    if (r.get('confidence') or 0)<0.33: continue
    if n=='Pied Piper Pre-Primary School' and g.x<30.26: continue
    if n=='SunPark Learning Centre' : continue
    if n.strip()=='SunPark Learning Centre' and g.x>30.27: continue
    if n=='Richmond Primary School' and bc=='elementary_school': continue
    if n=='Dunns' and g.x<30.27: continue
    if n=="Anderson's Garage": pass
    if n=='Steers': sub='Burgers (at Anderson\'s Garage)'
    if bc=='preschool' and 'Creche' in n or bc=='preschool': sub='Crèche / pre-school'
    if n=='Richmond Chest Hospital': sub='Hospital · Durban Road'
    key=(n.strip().lower(),cat)
    if key in seen: continue
    seen.add(key)
    a=(r.get('addresses') or [{}])[0].get('freeform') if r.get('addresses') else None
    if a and (a.startswith('-29') or a.startswith('30°') or 'ward 2' in a): a=None
    pois.append({'n':n.strip(),'c':cat,'s':sub,'a':a or '','x':rd(g.x,5),'y':rd(g.y,5)})
# boxer once
for r in pq.read_table(D+'places.parquet').to_pylist():
    if r['names']['primary']=='Richmond Boxer Superstores' and r['confidence']>0.9:
        g=wkb.loads(r['geometry']);pois.append({'n':'Boxer Superstore','c':'shop','s':'Supermarket','a':'Cnr Shepstone & Chilley St','x':rd(g.x,5),'y':rd(g.y,5)});break
print(len(pois))
import collections;print(collections.Counter(p['c'] for p in pois))
for p in sorted(pois,key=lambda p:p['c']): print(p['c'],'|',p['n'],'|',p['s'],'|',p['a'])

# ---------- roads ----------
roads=[]
for r in pq.read_table(D+'seg.parquet').to_pylist():
    g=wkb.loads(r['geometry'])
    n=(r['names'] or {}).get('primary') if r['names'] else None
    if n:
        n={'High':'High Street','Harding':'Harding Street','Beaulieu':'Beaulieu Street','Fielden':'Fielden Street','Hawkins':'Hawkins Street','Shepstone':'Shepstone Street',
           'Albert':'Albert Street','Victoria':'Victoria Street','Church':'Church Street','Russel Street':'Russell Street'}.get(n,n)
    cl=r['class'] if r['subtype']=='road' else 'rail'
    roads.append({'type':'Feature','properties':{'c':cl,**({'n':n} if n else {})},'geometry':coords(g)})
# ---------- land use / water ----------
lu=[];
for r in pq.read_table(D+'lu.parquet').to_pylist():
    g=wkb.loads(r['geometry']).intersection(__import__('shapely').geometry.box(X0-.1,Y0-.1,X1+.1,Y1+.1)).simplify(1e-5)
    if g.is_empty: continue
    nm=(r['names'] or {}).get('primary') if r['names'] else None
    lu.append({'type':'Feature','properties':{'c':r['class'],**({'n':nm} if nm else {})},'geometry':coords(g)})
wat=[]
for r in pq.read_table(D+'water.parquet').to_pylist():
    g=wkb.loads(r['geometry']).simplify(1e-5)
    nm=(r['names'] or {}).get('primary') if r['names'] else None
    wat.append({'type':'Feature','properties':{'c':r['class'],**({'n':nm} if nm else {})},'geometry':coords(g)})
# ---------- buildings ----------
pp=[(Point(p['x'],p['y']),p['c']) for p in pois]
CI={'shop':1,'garage':2,'health':3,'school':4,'police':5,'bank':1}
bl=[];polys=[]
for r in pq.read_table(D+'bld.parquet').to_pylist():
    b=r['bbox']
    if not (X0<=b['xmin'] and b['xmax']<=X1 and Y0<=b['ymin'] and b['ymax']<=Y1): continue
    g=wkb.loads(r['geometry'])
    if g.geom_type=='MultiPolygon': g=max(g.geoms,key=lambda q:q.area)
    polys.append(g)
tree=STRtree(polys)
cat=[0]*len(polys)
for pt,c in pp:
    hits=tree.query(pt,predicate='intersects')
    if len(hits)==0:
        i=tree.nearest(pt)
        if polys[i].distance(pt)*100000>14: continue
        hits=[i]
    for i in hits:
        if cat[i]==0 or c=='health' or c=='police': cat[i]=CI[c]
m=1e6;OX,OY=30.2,-29.95
for g,c in zip(polys,cat):
    lat=math.radians(g.centroid.y);area=g.area*(111320**2)*math.cos(lat)
    h=3 if area<35 else 4 if area<120 else 5.5 if area<350 else 7 if area<1200 else 9
    if c: h+=1.5
    pts=list(g.exterior.coords)[:-1]
    a=[c,int(h*2)]
    px=py=0;first=True
    for x,y in pts:
        ix=round((x-OX)*m);iy=round((y-OY)*m)
        a+= [ix-px,iy-py];px,py=ix,iy
    bl.append(a)
out={'o':[OX,OY],'b':bl,'r':{'type':'FeatureCollection','features':roads},'l':{'type':'FeatureCollection','features':lu},'w':{'type':'FeatureCollection','features':wat},'p':pois,
     'src':'Overture Maps Foundation release 2026-11-18 (OpenStreetMap, Microsoft and Google building footprints, Meta and Microsoft places)'}
s=json.dumps(out,separators=(',',':'),ensure_ascii=False)
open(D+'town.json','w').write(s)
print('buildings',len(bl),'tagged',sum(1 for c in cat if c),'size',len(s)//1024,'KB')
# ---- post-fixes
import re
pois=[p for p in pois if p['n'] not in ('SAPS Richmond KZN','Richmond Honey Farm')]
for p in pois:
    if p['c']=='police': p['a']='40 Albert Street'
    a=p['a']
    for pat in [r', Richmond, KwaZulu[- ]Natal, 3780, South Africa',r', Richmond, KwaZulu[- ]Natal, 3780',r', Richmond, Corner Chilley & Nelson Street, Richmond, South Africa',r', Richmond, KwaZulu Natal',r' Richmond, KwaZulu Natal',r', Richmond - KZN, 3780',r', Richmond, 3780',r' Richmond 3780',r', Richmond, Kwazulu-Natal',r', Richmond Town',r' Richmond$']:
        a=re.sub(pat,'',a)
    if a.isupper(): a=a.title()
    a=a.replace('Chilli ','Chilley ').replace('Chill ','Chilley ').replace('Chilly ','Chilley ').replace('Chiley','Chilley').replace(' Str.',' St').replace('(Taxi Rank','(taxi rank)').replace('4a, "nelson, Benjamin Street"','4a Nelson & Benjamin Street').replace('Indaleni Township Richmond','Indaleni Township')
    p['a']=a.strip(' ,')
out['p']=pois
s=json.dumps(out,separators=(',',':'),ensure_ascii=False)
open(D+'town.json','w').write(s)
print(len(pois),[p['a'] for p in pois if len(p['a'])>45])
