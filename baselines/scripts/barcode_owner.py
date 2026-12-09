"""Resolve duplicated barcodes: decide which drug really owns each one, blank the rest.

Evidence used (all internal to the catalogue, GS1 numbering rules):
  A. brand block   - other records of the SAME brand hold unique barcodes in the same GS1 prefix
  B. neighbour     - a same-brand/company unique barcode is numerically adjacent (GS1 item refs are
                     assigned sequentially inside a company prefix, so pack variants sit next to each other)
  C. company block - the prefix block is dominated by this record's manufacturer
  D. counter-evid. - the record's brand is anchored in a DIFFERENT prefix block (so this code isn't its)
"""
import json, collections

LS = (11, 10, 9, 8, 7, 6)

# company names in the sources vary ("hikma" / "hikma pharma", "borg" / "borg pharmaceutical
# industry"), so compare on a canonical key: drop the corporate boilerplate words.
NOISE = {"pharma", "pharms", "pharmac", "pharmaceutical", "pharmaceuticals", "pharmaceutics",
         "industries", "industry", "ind", "co", "company", "corp", "group", "holding", "egypt",
         "egyptian", "international", "trading", "import", "importing", "marketing", "for", "and",
         "the", "ltd", "llc", "inc", "gmbh", "sae", "s a e", "plc", "lab", "labs", "laboratories",
         "healthcare", "health", "care", "med", "medical", "products", "manufacturing", "invest",
         "investment", "advanced", "adv", "modern", "misr"}

def ckey(name):
    if not name:
        return ""
    toks = [t for t in "".join(ch if ch.isalnum() else " " for ch in name.lower()).split()
            if t not in NOISE]
    return toks[0] if toks else ""

def load(path='sops-drugs-import.json'):
    return json.load(open(path, encoding='utf-8'))

def build(D):
    bc = collections.Counter(x['barcode'] for x in D if 'barcode' in x)
    dups = {k for k, v in bc.items() if v > 1}
    uniq = [x for x in D if x.get('barcode') and x['barcode'] not in dups]
    ev = {
        'brand':   {L: collections.defaultdict(collections.Counter) for L in LS},
        'company': {L: collections.defaultdict(collections.Counter) for L in LS},
    }
    by_brand = collections.defaultdict(list)      # brand -> [codes]
    by_company = collections.defaultdict(list)
    for x in uniq:
        code = x['barcode']
        by_brand[x['nameEn']].append(code)
        if x.get('company'):
            by_company[ckey(x['company'])].append(code)
        for L in LS:
            if len(code) >= L:
                ev['brand'][L][code[:L]][x['nameEn']] += 1
                if x.get('company'):
                    ev['company'][L][code[:L]][ckey(x['company'])] += 1
    return dups, uniq, ev, by_brand, by_company

def evidence(x, code, ev, by_brand, by_company):
    """Return (score, [reasons]) for this record owning `code`."""
    score, why = 0, []
    # A. brand attested in the same prefix block
    for L in LS:
        n = ev['brand'][L][code[:L]][x['nameEn']] if len(code) >= L else 0
        if n:
            score += 40 + (L - 6) * 6
            why.append(f"brand in same {L}-digit block ({n})")
            break
    # B. numeric neighbour of a same-brand / same-company code
    if code.isdigit():
        v = int(code)
        for label, codes, pts in (("brand", by_brand.get(x['nameEn'], []), 45),
                                  ("company", by_company.get(ckey(x.get('company', '')), []), 20)):
            near = [abs(v - int(c)) for c in codes if c.isdigit() and len(c) == len(code)]
            if near:
                d = min(near)
                if d <= 20:
                    score += pts; why.append(f"{label} barcode {d} away"); break
                if d <= 300:
                    score += pts // 2; why.append(f"{label} barcode {d} away"); break
    # C. company owns the block
    for L in LS:
        c = ev['company'][L][code[:L]] if len(code) >= L else None
        k = ckey(x.get('company'))
        if c and k and c[k]:
            share = c[k] / sum(c.values())
            score += int(25 * share) + (L - 6) * 3
            why.append(f"maker holds {c[k]}/{sum(c.values())} of the {L}-digit block")
            break
    # D. counter-evidence: brand anchored elsewhere
    own = by_brand.get(x['nameEn'], [])
    if own and not any(c[:8] == code[:8] for c in own):
        score -= 25; why.append("brand's other barcodes sit in a different block")
    return score, why

BLOCK_MIN, BLOCK_SHARE = 5, 0.5

def block_owner(code, ev):
    """The company that clearly owns this GS1 prefix block, if any."""
    for L in (9, 8, 7):
        c = ev['company'][L][code[:L]] if len(code) >= L else None
        if c and sum(c.values()) >= BLOCK_MIN:
            top, n = c.most_common(1)[0]
            if n / sum(c.values()) >= BLOCK_SHARE:
                return top, n, sum(c.values()), L
    return None


def resolve(D):
    dups, uniq, ev, by_brand, by_company = build(D)
    groups = collections.defaultdict(list)
    for x in D:
        if x.get('barcode') in dups:
            groups[x['barcode']].append(x)
    out = {}
    groups_all = {c: list(g) for c, g in groups.items()}
    for code, g in groups.items():
        scored = [(evidence(x, code, ev, by_brand, by_company), x) for x in g]
        scored.sort(key=lambda t: -t[0][0])
        best, second = scored[0], scored[1]
        # the same product listed twice in the sources: keep the first row, blank its twin
        if len({(x['nameEn'], x.get('sideName'), ckey(x.get('company'))) for _, x in scored}) == 1:
            out[code] = {'verdict': 'identical-record', 'ranked': scored,
                         'note': 'same product listed twice in the source data'}
            continue
        # GS1 block ownership: a member whose maker does not own the block cannot own the code
        bo_ = block_owner(code, ev)
        note = ''
        if bo_:
            owner, n, tot, L = bo_
            keep = [t for t in scored if ckey(t[1].get('company')) == owner]
            note = f"block {code[:L]} is licensed to {owner} ({n}/{tot})"
            if not keep:
                out[code] = {'verdict': 'none-owns', 'ranked': scored,
                             'note': note + " - no candidate belongs to it"}
                continue
            if len(keep) < len(scored):
                scored = keep + [t for t in scored if t not in keep]
                if len(keep) == 1:
                    out[code] = {'verdict': 'resolved', 'ranked': scored,
                                 'note': note, 'by': 'gs1 block'}
                    continue
                # narrowed but still several: judge only among the survivors
                scored = keep
                best, second = (scored[0], scored[1]) if len(scored) > 1 else (scored[0], ((0, []), None))
        # identical record duplicated in the sources -> keep the first, drop the twin
        same = len({(x['nameEn'], x.get('sideName'), ckey(x.get('company'))) for _, x in scored}) == 1
        if same:
            verdict = 'identical-record'
        elif best[0][0] >= 30 and best[0][0] - second[0][0] >= 20:
            verdict = 'resolved'
        elif best[0][0] >= 15 and best[0][0] - second[0][0] >= 10:
            verdict = 'probable'
        else:
            verdict = 'undecided'
        out[code] = {'verdict': verdict, 'ranked': scored, 'note': note,
                     'dropped': [t for t in groups_all[code] if t not in [x for _, x in scored]]}
    return out


KEEP_VERDICTS = {'resolved', 'probable', 'identical-record'}

def apply(D, report_path='sops-drugs-barcode-conflicts.csv'):
    """Blank every duplicated barcode except the one record that evidence says owns it.
    Returns (stats, rows_by_sku) so the caller can add flags to its own review file."""
    import csv
    res = resolve(D)
    stats = collections.Counter()
    rows, by_sku = [], {}
    for code, v in sorted(res.items()):
        verdict = v['verdict']
        ranked = v['ranked'] + [((0, ['duplicate row']), x) for x in v.get('dropped', [])]
        for i, ((sc, why), x) in enumerate(ranked):
            kept = (i == 0 and verdict in KEEP_VERDICTS)
            if not kept:
                x.pop('barcode', None)
            stats[verdict + (' / kept' if kept else ' / blanked')] += 1
            flag = ('barcode kept: ' if kept else 'barcode blanked: ') + verdict
            by_sku[x['sku']] = flag
            rows.append({'barcode': code, 'verdict': verdict, 'action': 'KEPT' if kept else 'blanked',
                         'nameEn': x['nameEn'], 'sideName': x.get('sideName', ''),
                         'company': x.get('company', ''), 'sku': x['sku'],
                         'evidence': '; '.join(why), 'score': sc, 'note': v.get('note', '')})
        stats['groups: ' + verdict] += 1
    with open(report_path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    return stats, by_sku
