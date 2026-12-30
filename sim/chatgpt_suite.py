#!/usr/bin/env python3
"""PS-02 synthetic defensive evaluation suite. Python 3.11+, stdlib only."""
import argparse, csv, datetime as dt, hashlib, json, random, string
from collections import Counter
from pathlib import Path

FIELDS = 'application_id ts name dob pin_code device_id sim_hash payout_account_hash ifsc amount channel'.split()
ID_FIELDS = ('device_id','sim_hash','payout_account_hash')
FAMILIES = ('shared_device','shared_sim','shared_payout','repeated_identity','shared_device_and_sim','identity_and_account','branch_burst')
START = dt.datetime(2026, 3, 1, tzinfo=dt.timezone.utc)
N = 5000
LATIN_GIVEN = 'Abhay Aditi Afsana Ajay Alka Amit Anil Anjali Anwar Aparna Arati Arjun Asha Babul Bina Chandan Deepa Dev Divya Farida Gautam Gopal Harini Iqbal Jaya Joseph Jyoti Kamal Kanchan Karim Karthik Kaveri Kishore Lata Leela Mahesh Mala Manju Mary Maya Mina Mira Mohan Mukesh Nandini Naren Nirmal Noor Pankaj Parul Prakash Preeti Rafiq Raj Rani Rashmi Ratan Ritu Roshan Sagar Salim Sandhya Sangeeta Seema Shalini Shankar Shilpa Sita Sonali Suresh Tanvi Usha Vani Vikram Vinod'.split()
LATIN_LAST = 'Acharya Ahmed Barman Basu Biswas Bora Chatterjee Das Deb Deka Dhar Dubey Fernandes Ghosh Gogoi Hazarika Iyer Joshi Kale Kaur Khanna Kurian Lal Mahato Menon Mishra Mondal Mukherjee Naik Narayan Nath Pal Pandey Pillai Prasad Reddy Saha Saikia Saxena Sheikh Sinha Soren Thakur Thomas Tiwari Tripathi'.split()
SCRIPTS = [
('आशा अजय अनिल किरण गीता चंदन जया दीपक नीरज पूजा रमा रमी रानी सीमा सुरेश'.split(),'कुमार शर्मा वर्मा सिंह यादव मिश्रा पांडेय गुप्ता'.split()),
('অরুণ আশা অনিতা কিরণ দীপা জয়া পূজা রমা সুমন মীরা রবি'.split(),'দাস দত্ত রায় সেন ঘোষ বর্মন সাহা বসু'.split()),
('அருண் குமார் கீதா மீனா லதா ரவி சித்ரா மாலா கவிதா'.split(),'ராஜன் மணி கண்ணன் செல்வன் ராமன்'.split()),
('അനു അജയ് ഗീത മീന രവി സീത ലത മായ'.split(),'നായർ മേനോൻ പിള്ള ജോസഫ് തോമസ്'.split())]
# All locations/branches are synthetic categories; no claim of real branch mapping.
BANKS = 'SBIN HDFC ICIC UTIB PUNB BARB CNRB IDIB UBIN KKBK'.split()
# profile, purpose, prevalence count, rings, settings. Same generator engine, varied regimes.
PROFILES = [
('01_reference','Diffuse independent population; ordinary mixed rings',250,15,{}),
('02_low_prevalence','Lower permitted fraud prevalence; few rings',100,5,{'geo':80,'channels':[65,10,25]}),
('03_high_prevalence','Upper permitted fraud prevalence; numerous rings',500,25,{'geo':250,'amount':'continuous'}),
('04_many_small_rings','Many small labelled groups',180,36,{'geo':120,'size':'equal'}),
('05_few_large_rings','Few large labelled groups; unequal sizes',390,3,{'size':'skew','geo':30}),
('06_households','High legitimate household device sharing',200,12,{'house':0.50,'shops':0.02,'repeat':0.08,'geo':45}),
('07_assisted_access','Large legitimate assisted-application populations',250,15,{'shops':0.55,'house':0.05,'repeat':0.06,'geo':60,'clock':'business'}),
('08_returning_customers','Many legitimate returning applicants with persistent identities',250,15,{'repeat':0.52,'house':0.05,'shops':0.02,'clock':'weekly'}),
('09_dense_local_market','Small number of locations and salary branches',200,12,{'geo':4,'branches':2,'work':0.50,'clock':'business','amount':'menu'}),
('10_campaign_shocks','Benign demand shocks, promotions and simultaneous timestamps',250,15,{'clock':'shocks','amount':'menu','geo':45,'work':0.15}),
('11_identity_collisions','Small name vocabulary, common birthdays, dense surnames',200,12,{'names':'small','dob':'heaped','geo':35,'house':0.18}),
('12_multilingual','Multiple Indian writing systems and Roman-script names',250,15,{'names':'multi','geo':90,'id':'mixed'}),
('13_structured_identifiers','Opaque but structured fixed-prefix identifier strings',250,15,{'id':'structured','geo':150,'channels':[55,15,30]}),
('14_heterogeneous_platform','Distinct regional cohorts, channels, amount distributions and activity hours',300,18,{'cohorts':True,'geo':150,'amount':'continuous','house':0.15,'shops':0.18,'repeat':0.16,'work':0.10,'id':'mixed'}),
('15_combined_shift','Multiple simultaneous legitimate distribution shifts',350,20,{'cohorts':True,'geo':12,'branches':3,'clock':'shocks','names':'multi','dob':'heaped','amount':'menu','id':'structured','house':0.20,'shops':0.30,'repeat':0.18,'work':0.15}),
]

def write_csv(path, fields, rows):
    with path.open('w', encoding='utf-8', newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rows)

def read_csv(path):
    with path.open(encoding='utf-8',newline='') as f: return list(csv.DictReader(f))

class World:
    def __init__(self, seed, cfg):
        self.r=random.Random(seed); self.c=cfg; self.counter=0; self.used=set()
        r=self.r
        self.locations=r.sample(range(110001, 799999),cfg.get('geo',120))
        self.locweights=[(i+1)**(-0.8) for i in range(len(self.locations))]
        self.branches={p:[r.choice(BANKS)+'0'+f'{r.randrange(1000000):06d}' for _ in range(cfg.get('branches',5))] for p in self.locations}
        self.shocks=r.sample(range(2,86),7)
    def token(self, kind):
        r=self.r; self.counter+=1; mode=self.c.get('id','hex')
        if mode=='structured':
            s=f'SYN-{kind.upper()}-{self.counter:010d}-{r.randrange(100):02d}'
        elif mode=='mixed':
            alphabet=string.ascii_letters+string.digits+'_-'
            s=''.join(r.choices(alphabet,k=r.choice([12,18,24,36,48])))
        else: s=f'{r.getrandbits(128):032x}'
        if s in self.used: return self.token(kind)
        self.used.add(s); return s
    def name(self):
        r=self.r; mode=self.c.get('names','latin')
        if mode=='multi' and r.random()<0.72:
            a,b=r.choice(SCRIPTS);return r.choice(a)+' '+r.choice(b)
        a,b=(LATIN_GIVEN[:9],LATIN_LAST[:7]) if mode=='small' else (LATIN_GIVEN,LATIN_LAST)
        return r.choice(a)+' '+r.choice(b)
    def house_name(self, name, anchor):
        surname=anchor.split()[-1]; given=name.split()[0]
        if surname.isascii():
            if not given.isascii(): given=self.r.choice(LATIN_GIVEN)
        else:
            for gs,ss in SCRIPTS:
                if surname in ss:
                    if given not in gs: given=self.r.choice(gs)
                    break
        return given+" "+surname
    def birth(self):
        r=self.r; year=r.choices(range(1957,2007),weights=[1+max(0,25-abs(y-1989)) for y in range(1957,2007)])[0]
        if self.c.get('dob')=='heaped' and r.random()<0.34: return dt.date(year,1,1).isoformat()
        return (dt.date(year,1,1)+dt.timedelta(days=r.randrange(365))).isoformat()
    def time(self,cohort=0):
        r=self.r; mode=self.c.get('clock','diffuse')
        if mode=='shocks' and r.random()<0.62:
            day=r.choice(self.shocks);minute=r.choice([600,660,720,900,1020])+r.randrange(0,4);sec=0
        elif mode=='weekly':
            day=r.choices(range(89),weights=[4 if d%7 in (0,1) else 1 for d in range(89)])[0];minute=r.randrange(420,1320);sec=r.randrange(60)
        elif mode=='business': day=r.randrange(89);minute=r.randrange(540,1080);sec=r.randrange(60)
        elif self.c.get('cohorts'): day=r.randrange(89);minute=r.randrange(360+cohort*150,750+cohort*150);sec=r.randrange(60)
        else: day=r.randrange(89);minute=r.randrange(1440);sec=r.randrange(60)
        return (START+dt.timedelta(days=day,minutes=minute,seconds=sec)).replace(tzinfo=None).isoformat()
    def row(self):
        r=self.r; c=self.c; cohort=r.choices([0,1,2,3],[40,30,20,10])[0]
        if c.get('cohorts'):
            pool=self.locations[cohort::4] or self.locations; pin=r.choice(pool); ch=[[95,2,3],[65,30,5],[50,5,45],[80,10,10]][cohort]
        else: pin=r.choices(self.locations,weights=self.locweights,k=1)[0];ch=c.get('channels',[78,8,14])
        mode=c.get('amount','rounded')
        if mode=='continuous': amount=r.randint(1000,50000)
        elif mode=='menu': amount=r.choices([1000,2000,5000,10000,20000,50000],[8,12,40,25,12,3])[0]
        else: amount=min(50000,max(1000,500*round(r.lognormvariate(9.2+0.15*cohort,0.7)/500)))
        return dict(application_id='',ts=self.time(cohort),name=self.name(),dob=self.birth(),pin_code=str(pin),device_id=self.token('d'),sim_hash=self.token('s'),payout_account_hash=self.token('a'),ifsc=r.choice(self.branches[pin]),amount=str(amount),channel=r.choices(['android','ios','web'],ch)[0],ring_id='',family='',segment='independent')
    def legitimate_groups(self,rows):
        r=self.r; pos=0; n=len(rows)
        for mode, default, lo,hi in [('house',.08,2,5),('shops',.08,12,65),('repeat',.08,2,4),('work',.06,8,35)]:
            left=min(n-pos,round(n*self.c.get(mode,default)))
            while left>=lo:
                k=min(left,r.randint(lo,hi)); group=rows[pos:pos+k]; anchor=group[0];pos+=k;left-=k
                for a in group:
                    a['segment']=mode
                    if mode=='house':
                        a['device_id']=anchor['device_id'];a['pin_code']=anchor['pin_code'];a['ifsc']=r.choice(self.branches[int(a['pin_code'])]);a['name']=self.house_name(a['name'],anchor['name'])
                    elif mode=='shops':
                        a['device_id']=anchor['device_id'];a['pin_code']=anchor['pin_code'];a['ifsc']=r.choice(self.branches[int(a['pin_code'])])
                    elif mode=='repeat':
                        for key in ('name','dob','pin_code','ifsc',*ID_FIELDS):a[key]=anchor[key]
                    elif mode=='work': a['ifsc']=anchor['ifsc'];a['pin_code']=anchor['pin_code']
    def ring(self, k, ring_id, family):
        rows=[self.row() for _ in range(k)]; anchor=rows[0]
        keys={'shared_device':('device_id',),'shared_sim':('sim_hash',),'shared_payout':('payout_account_hash',),'repeated_identity':('name','dob','pin_code'),'identity_and_account':('name','dob','pin_code','payout_account_hash'),'shared_device_and_sim':('device_id','sim_hash'),'branch_burst':('pin_code','ifsc','amount')}[family]
        burst=dt.datetime.fromisoformat(anchor['ts']).replace(hour=12,minute=0,second=0)
        for a in rows:
            for key in keys:a[key]=anchor[key]
            if family=='branch_burst':a['ts']=(burst+dt.timedelta(seconds=self.r.randrange(1800))).isoformat()
            a.update(ring_id=ring_id,family=family,segment='labelled_ring')
        return rows

def sizes(total,count,mode,r):
    out=[3]*count; remaining=total-sum(out)
    if remaining<0: raise ValueError('Too few members')
    weights=[1]*count if mode=='equal' else ([9,3,1] if mode=='skew' and count==3 else [r.uniform(.45,1.6) for _ in out])
    if mode=='equal':
        for i in range(remaining):out[i%count]+=1
    else:
        for i in r.choices(range(count),weights,k=remaining):out[i]+=1
    return out

def build(profile,seed,rep):
    name,desc,total,count,cfg=profile; w=World(seed,cfg);r=w.r
    rows=[w.row() for _ in range(N-total)];w.legitimate_groups(rows)
    families=list(FAMILIES);r.shuffle(families)
    for i,k in enumerate(sizes(total,count,cfg.get('size','varied'),r)):
        rows.extend(w.ring(k,f'R{i+1:03}',families[i%len(families)]))
    # Avoid identical complete records in repeated-customer timestamp ties.
    seen=set()
    for a in rows:
        key=tuple(a[k] for k in FIELDS[1:])
        while key in seen:
            a["ts"]=(dt.datetime.fromisoformat(a["ts"])+dt.timedelta(seconds=1)).isoformat()
            key=tuple(a[k] for k in FIELDS[1:])
        seen.add(key)
    # Opaque application IDs independent of fraud label and output ordering.
    r.shuffle(rows)
    for a in rows:a['application_id']='APP-'+f'{r.getrandbits(96):024x}'
    # Conventional timestamp ordering, including tied timestamps.
    rows.sort(key=lambda a:a['ts'])
    return rows

def validate(rows):
    assert len(rows)==N
    assert len({a['application_id'] for a in rows})==N
    assert len({tuple(a[k] for k in FIELDS[1:]) for a in rows})==N, 'Duplicate applications'
    fraud=[a for a in rows if a['ring_id']];rings=Counter(a['ring_id'] for a in fraud); families=Counter(a['family'] for a in fraud)
    assert 100<=len(fraud)<=500 and len(rings)>=3 and len(families)>=2 and min(rings.values())>=3
    times=[]
    for a in rows:
        assert all(a[k]!='' for k in FIELDS)
        assert a['channel'] in ('android','ios','web') and 1000<=int(a['amount'])<=50000
        assert len(a['pin_code'])==6 and a['pin_code'].isdigit()
        assert len(a['ifsc'])==11 and a['ifsc'][:4].isalpha() and a['ifsc'][4]=='0' and a['ifsc'][5:].isdigit()
        t=dt.datetime.fromisoformat(a['ts'].replace('Z','+00:00'));times.append(t.replace(tzinfo=dt.timezone.utc) if t.tzinfo is None else t.astimezone(dt.timezone.utc))
        assert dt.date.fromisoformat(a['dob'])<t.date()
        assert bool(a['ring_id'])==bool(a['family'])
    assert max(times)-min(times)<dt.timedelta(days=90)
    return fraud,rings,families

def save_case(root,case_id,rows,seed,desc,tier,base=None):
    fraud,rings,families=validate(rows);p=root/'cases'/case_id;p.mkdir(parents=True,exist_ok=True)
    write_csv(p/'applications.csv',FIELDS,rows);write_csv(p/'labels.csv',['application_id','ring_id'],fraud)
    write_csv(p/'ring_metadata.csv',['ring_id','family','size'],[dict(ring_id=k,family=next(a['family'] for a in fraud if a['ring_id']==k),size=v) for k,v in sorted(rings.items())])
    write_csv(p/'diagnostics.csv',['application_id','segment','family'],rows)
    segments=Counter(a['segment'] for a in rows if not a['ring_id'])
    return dict(case=case_id,tier=tier,base=base,seed=seed,description=desc,rows=N,fraud_rows=len(fraud),fraud_pct=len(fraud)/50,rings=len(rings),min_ring=min(rings.values()),max_ring=max(rings.values()),families=dict(families),honest_segments=dict(segments),input_sha256=hashlib.sha256((p/'applications.csv').read_bytes()).hexdigest())

def generate(root):
    root.mkdir(parents=True,exist_ok=True);manifest=[];bases={}
    for i,profile in enumerate(PROFILES):
        for rep in (1,2):
            seed=2026121500+100*i+rep;case_id=profile[0]+f'_s{rep}';rows=build(profile,seed,rep)
            manifest.append(save_case(root,case_id,rows,seed,profile[1],'core'))
            if case_id in ('01_reference_s1','10_campaign_shocks_s1','12_multilingual_s1'):bases[case_id]=rows
    # These preserve ground truth and exact application-level semantics, except the
    # synthetic namespace length changes, which are intentionally format stress tests.
    variants=[('P01_shuffled','01_reference_s1','shuffle','Input row permutation'),('P02_renamed','01_reference_s1','rename','Opaque application ID bijection; use row mapping to compare'),('P03_token_reencoded','01_reference_s1','tokens','Lossless bijective opaque identifier re-encoding'),('P04_utc_z','10_campaign_shocks_s1','z','Explicit UTC timestamps instead of naive UTC'),('S01_mixed_offsets','10_campaign_shocks_s1','offset','Same UTC instants represented with mixed ISO offsets'),('S02_long_ids','01_reference_s1','long','Uniform 256-character opaque identifiers'),('S03_unicode_ids','12_multilingual_s1','unicode','Unicode opaque identifier namespace')]
    for i,(case_id,base,mode,desc) in enumerate(variants):
        seed=2026129900+i;r=random.Random(seed);rows=[a.copy() for a in bases[base]];mapping=[];maps={k:{} for k in ID_FIELDS}
        for a in rows:
            old=a['application_id']
            if mode=='rename': a['application_id']='ID-'+f'{r.getrandbits(128):032x}'
            if mode in ('tokens','long','unicode'):
                for k in ID_FIELDS:
                    s=a[k];m=maps[k]
                    if s not in m:
                        h=hashlib.sha256((k+'|'+s).encode()).hexdigest()
                        m[s]= ('T-'+h[:40]) if mode=='tokens' else (h+hashlib.sha512(s.encode()).hexdigest()+h) if mode=='long' else ('識別-'+h[:32]+'-α')
                    a[k]=m[s]
            if mode in ('z','offset'):
                t=dt.datetime.fromisoformat(a['ts']).replace(tzinfo=dt.timezone.utc)
                a['ts']=t.isoformat().replace('+00:00','Z') if mode=='z' else t.astimezone(dt.timezone(dt.timedelta(minutes=r.choice([-300,0,330,480])))).isoformat()
            mapping.append(dict(base_application_id=old,application_id=a['application_id']))
        if mode=='shuffle':r.shuffle(rows)
        tier='paired' if case_id.startswith('P') else 'stress'
        manifest.append(save_case(root,case_id,rows,seed,desc,tier,base));write_csv(root/'cases'/case_id/'mapping.csv',['base_application_id','application_id'],mapping)
    (root/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    write_csv(root/'manifest.csv',['case','tier','base','seed','description','rows','fraud_rows','fraud_pct','rings','min_ring','max_ring','input_sha256'],manifest)
    print(f'Generated and validated {len(manifest)} cases, {len(manifest)*N:,} rows')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=Path(__file__).resolve().parent);a=p.parse_args();generate(a.out)
