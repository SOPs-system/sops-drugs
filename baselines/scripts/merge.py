import pandas as pd, re
A=pd.read_csv('C:/Users/Youss\Desktop\SOPs.Drugs\data\sources\eg-drugs\data\eg_drugs.csv', dtype=str).fillna('')
B=pd.read_csv('C:/Users/Youss\Desktop\SOPs.Drugs\data\sources\egyptian-drug-database\data\egyptian-drugs.csv', dtype=str).fillna('')
STATUS=re.compile(r'\s*\((n/a( yet)?|cancelled)\)\s*$', re.I)
def status_of(n):
    m=STATUS.search(n); return m.group(1).lower() if m else ''
def clean(n): return STATUS.sub('', n).strip()
def norm(s):
    s=clean(s).lower()
    s=re.sub(r'[^a-z0-9%]+',' ',s)
    s=re.sub(r'\b(tabs?|tablets?)\b','tab',s)
    s=re.sub(r'\bf c\b','fc',s)
    s=re.sub(r'\bcaps?\b|\bcapsules?\b','cap',s)
    s=re.sub(r'\bamps?\b|\bampoules?\b','amp',s)
    s=re.sub(r'\bsachets?\b','sachet',s)
    s=re.sub(r'\bsupp\b|\bsuppositories\b|\bsuppository\b','supp',s)
    s=re.sub(r'(\d)\s*(mg|ml|gm|g|mcg|iu)\b',r'\1\2',s)
    return ' '.join(s.split())
A['key']=A['name'].map(norm); B['key']=B['commercial_name_en'].map(norm)
B['status']=B['commercial_name_en'].map(status_of)
A=A[A['name'].str.strip()!=''].drop_duplicates('key',keep='first')
B=B.drop_duplicates('key',keep='first')

# second pass: fuzzy-match leftover B rows to leftover A rows (same brand token, same actives, same numbers, token jaccard>=0.5)
ka=set(A['key']); kb=set(B['key'])
L=A[~A['key'].isin(kb)]; R=B[~B['key'].isin(ka)]
def toks(k): return set(k.split())
def nums(k): return set(re.findall(r'\d+(?:\.\d+)?[a-z%]*',k))
def act(s): return re.sub(r'[^a-z+]','',s.lower())
Lg=L.assign(first=L['key'].str.split().str[0], a=L['active'].map(act)).groupby(['first','a'])
remap={}; taken=set()
for _,r in R.iterrows():
    try: cand=Lg.get_group((r['key'].split()[0], act(r['scientific_name'])))
    except KeyError: continue
    best=None
    for _,l in cand.iterrows():
        if l['key'] in taken or nums(l['key'])!=nums(r['key']): continue
        t1,t2=toks(l['key']),toks(r['key']); j=len(t1&t2)/len(t1|t2)
        if j>=0.5 and (best is None or j>best[0]): best=(j,l['key'])
    if best: remap[r['key']]=best[1]; taken.add(best[1])
B['key']=B['key'].map(lambda k: remap.get(k,k))
FUZZY=len(remap)
M=A.merge(B, on='key', how='outer', indicator=True)
if __name__=='__main__':
    print("fuzzy matched:", FUZZY)
    print(M['_merge'].value_counts())
