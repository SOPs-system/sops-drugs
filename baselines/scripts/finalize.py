import json, csv, collections
d=json.load(open('sops-drugs-import.json')); D=d['collections']['drugs']; C=d['collections']['categories']
def ok(s):
    dg=[int(c) for c in s]; body=dg[:-1][::-1]
    return (sum(x*3 for x in body[0::2])+sum(body[1::2])+dg[-1])%10==0
assert all(ok(x['sku']) for x in D) and all(ok(c['sku']) for c in C)
assert len({x['sku'] for x in D})==len(D) and len({x['id'] for x in D})==len(D)
cids={c['id'] for c in C}; assert all((x['categoryId'] in cids) for x in D if x['categoryId'])
bc=collections.Counter(x['barcode'] for x in D if 'barcode' in x); dups={k for k,v in bc.items() if v>1}
rows=list(csv.DictReader(open('sops-drugs-review.csv',encoding='utf-8-sig')))
for r in rows:
    if r['barcode'] in dups: r['flags']=(r['flags']+'; ' if r['flags'] else '')+'barcode shared with another product'
with open('sops-drugs-review.csv','w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
sample=D[:50]; need=set()
for x in sample:
    c=x['categoryId']
    while c: need.add(c); c=next(k['parentId'] for k in C if k['id']==c)
sc=[c for c in C if c['id'] in need]
json.dump({"version":1,"collections":{"categories":sc,"drugs":sample},"kv":{"seq.sku.DRG":max(int(x['sku'][2:12]) for x in sample),"seq.sku.CAT":max(int(c['sku'][2:12]) for c in sc)}},open('sops-drugs-import-SAMPLE-50.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print("ok", len(D), len(C))
