#!/usr/bin/env python3
"""Build the SOPs raw-import JSON from the merged eg-drugs + karem505 datasets."""
import json, re, csv, sys, collections
import pandas as pd
import doses
import barcode_owner
import sidename
from merge import M, clean  # merged frame (both datasets) and status-suffix cleaner

NOW = "2026-08-25T09:00:00.000Z"
UNKNOWN_CONC = 0          # concentration when the name gives none
UNKNOWN_UNIT = "OTHER"

# ---------- helpers -------------------------------------------------------
def ean13(prefix12: str) -> str:
    d = [int(c) for c in prefix12]
    s = sum(d[i] * (1 if i % 2 == 0 else 3) for i in range(12))
    return prefix12 + str((10 - s % 10) % 10)

def sku(kind: str, seq: int) -> str:
    return ean13(kind + f"{seq:010d}")

import hashlib, uuid
def uid(key: str) -> str:
    """Deterministic RFC-4122 v4-format UUID derived from the record key (stable across rebuilds)."""
    h = hashlib.sha256(("sops:" + key).encode()).digest()[:16]
    return str(uuid.UUID(bytes=h, version=4))

def slug(s: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s or "x"

def lc(s):  # lower-case + trim, collapse spaces
    return " ".join(str(s or "").lower().split())

# ---------- dosage form ---------------------------------------------------
# (regex, form, countable unit name)  -- order matters: first match wins
FORM_RULES = [
    (r"emulgel", "EMULGEL", None),
    (r"\bf\.?\s?c\.?\s?(tabs?|tablets?)|film\s*coated|\bf\.c\.|\bfct\b", "TABLET_FC", "tablet"),
    (r"\be\.?\s?c\.?\s?(tabs?|tablets?)|enteric", "TABLET_EC", "tablet"),
    (r"\bsachets?\b|\bsachet", "SACHET", "sachet"),          # a sachet product, whatever is inside it
    (r"\beff\.?\b|effervescent", "TABLET_EFF", "tablet"),
    (r"(?<![a-z])(tabs?|taps|tablets?|caplets?|pills?|lozenges?|orodispersible|discmelt|chew\.?|chewable)\b", "TABLET", "tablet"),
    (r"(?<![a-z])(caps?|capsules?|softgels?|soft\s*gel|hgc)\b", "CAPSULE", "capsule"),
    (r"\bgranules?\b", "GRANULES", None),
    (r"\b(supp\.?|suppositor(y|ies)|rectal\s*supp)\b", "SUPPOSITORY", "suppository"),
    (r"\b(amps?\.?|ampoules?|ampules?)\b", "AMPOULE", "ampoule"),
    (r"\b(vials?|inf\.?|infusion|i\.v\.?\s*inf)\b", "VIAL", "vial"),
    (r"\bpatch(es)?\b", "PATCH", "patch"),
    (r"\b(inhaler|inh\.|mdi|diskus|turbuhaler|evohaler)\b", "INHALER", None),
    (r"(?<![a-z])sprays?(?![a-z])", "SPRAY", None),
    (r"\bdrops?\b", "DROPS", None),
    (r"\bsyrup\b", "SYRUP", None),
    (r"\b(susp\.?|suspension)\b", "SUSPENSION", None),
    (r"\b(oint\.?|ointment)\b", "OINTMENT", None),
    (r"\b(cream|creme|cr\.?)\b", "CREAM", None),
    (r"\blotion\b", "LOTION", None),
    (r"\bgel\b", "GEL", None),
    (r"\b(powder|pd\.?|pwd)\b", "POWDER", None),
    (r"\b(sol\.?|soln\.?|solution|elixir|mouth\s*wash|wash|shampoo|serum|liquid|toner|oil)\b", "SOLUTION", None),
    (r"\bgummies\b", "OTHER", "gummy"),
    (r"\b(douche|cleanser|foam)\b", "SOLUTION", None),
    (r"\b(cartridges?|pens?|pref\.?\s*syringes?|syringes?)\b", "OTHER", "syringe"),
    (r"\b(pref\.?\s*syringes?|syringes?|pens?|inj\.?|injection|s\.c\.|i\.m\.|i\.v\.)\b", "OTHER", "syringe"),
]
FORM_RX = [(re.compile(re.sub(r"^\\b", "(?<![a-z])", p), re.I), f, u) for p, f, u in FORM_RULES]

ROUTE_FALLBACK = {  # karem505 route -> form when name has no keyword
    "ORAL.SOLID": "TABLET", "ORAL.LIQUID": "SYRUP", "EFF": "TABLET_EFF",
    "SPRAY": "SPRAY", "EYE": "DROPS", "EAR": "DROPS", "RECTAL": "SUPPOSITORY",
    "TOPICAL": "CREAM", "INJECTION": "OTHER", "VAGINAL": "OTHER",
    "MOUTH": "SOLUTION", "SOAP": "OTHER", "UNKNOWN": "OTHER",
}

COUNTABLE = r"(tabs?|taps|fct|hgc|pills?|tablets?|caplets?|lozenges?|caps?|capsules?|softgels?|sachets?|supp\.?|suppositor(?:y|ies)|amps?\.?|ampoules?|vials?|patch(?:es)?|syringes?|pens?|cartridges?|pieces?|pcs|gummies|doses?|films?|bags?|strips?|pads?|wipes|units?)"
COUNT_RX = re.compile(r"(?<![\d./%])(\d{1,4})\s*(?:[a-z][a-z./%]*\s*){0,5}?" + COUNTABLE + r"(?![a-z])", re.I)
STRIPS_RX = re.compile(
    r"(?:(?P<n>\d{1,3})\s*(?:strips?\s*[x*]|[x*])\s*(?P<m>\d{1,3})\s*(?:[a-z][a-z./]*\s*){0,2}?" + COUNTABLE + r"(?![a-z]))"
    r"|(?:(?P<m2>\d{1,3})\s*(?:[a-z][a-z./]*\s*){0,2}?" + COUNTABLE + r"\s*[x*]\s*(?P<n2>\d{1,3})\s*strips?)", re.I)
VOL_RX = re.compile(r"(\d+(?:\.\d+)?)\s*(ml|gm|g|l|kg)\b", re.I)

SLASH_RX = re.compile(r"(?<![\d.])(\d+(?:[.,]\d+)?(?:\s*/\s*\d+(?:[.,]\d+)?)+)\s*(mg|mcg|µg|ug|gm|g|iu|i\.u\.?|%)(?![a-z/])", re.I)
STRENGTH_RX = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*(mg|mcg|µg|ug|gm|g|iu|i\.u\.?|u|%|ml|meq|mmol)(?![a-z])"
    r"(?:\s*/\s*(\d+(?:[.,]\d+)?)?\s*(ml|gm|g|dose|act|puff|tab|cap|sachet|vial|amp|ampoule)\b)?", re.I)
UNIT_MAP = {"mg": "MG", "mcg": "MCG", "µg": "MCG", "ug": "MCG", "gm": "G", "g": "G",
            "iu": "IU", "i.u": "IU", "i.u.": "IU", "u": "IU", "%": "PERCENT", "ml": "ML",
            "meq": "OTHER", "mmol": "OTHER"}

# side_name units must be ones Sop.Server's SideName regex accepts (the ConcentrationUnit enum):
# kg is folded into g, and meq/mmol keep the number but drop the word.
SIDE_UNIT = {"gm": "g", "g": "g", "mg": "mg", "mcg": "mcg", "µg": "mcg", "ug": "mcg", "iu": "iu", "i.u": "iu",
             "u": "iu", "%": "%", "ml": "ml", "l": "l"}
def fmt_num(v: float) -> str:
    return str(int(v)) if float(v).is_integer() else f"{v:g}"
def fmt_term(v: float, unit: str) -> str:
    u = unit.lower().rstrip(".")
    if u == "kg":
        v, u = v * 1000, "g"
    u = SIDE_UNIT.get(u, "")
    if not u or not sidename.unit_ok(u):
        return fmt_num(v)          # unit the server would reject -> keep the number alone
    return f"{fmt_num(v)} {u}"

def parse_name(name: str, route: str, alt_name: str = ""):
    n = re.sub(r"\([^)]*\)", " ", name.lower())
    alt_name = re.sub(r"\([^)]*\)", " ", alt_name)
    form, unit = None, None
    for src in (n, alt_name.lower()):
        for rx, f, u in FORM_RX:
            if rx.search(src):
                form, unit = f, u
                break
        if form:
            break
    form_guessed = False
    if form is None:
        form = ROUTE_FALLBACK.get(route, "OTHER"); form_guessed = True
        unit = {"TABLET": "tablet", "TABLET_FC": "tablet", "TABLET_EC": "tablet", "TABLET_EFF": "tablet",
                "CAPSULE": "capsule", "SACHET": "sachet", "SUPPOSITORY": "suppository"}.get(form)
    # pack count
    spans = []
    qty = None
    m = None; strip_hint = None
    for cm in COUNT_RX.finditer(n):
        if cm.group(2).lower().startswith("strip"):
            strip_hint = int(cm.group(1))
        else:
            m = cm  # keep the last non-strip match
    if m is None and strip_hint:
        m = next(cm for cm in COUNT_RX.finditer(n) if cm.group(2).lower().startswith("strip")); strip_hint = None
    if m:
        spans.append(m.start())
        qty = int(m.group(1))
        if unit is None:
            unit = re.sub(r"[^a-z]", "", m.group(2).lower())
            unit = {"tabs": "tablet", "tab": "tablet", "tablets": "tablet", "caps": "capsule", "cap": "capsule",
                    "capsules": "capsule", "amps": "ampoule", "amp": "ampoule", "supp": "suppository",
                    "sachets": "sachet", "vials": "vial", "patches": "patch", "pens": "pen", "syringes": "syringe",
                    "pieces": "piece", "doses": "dose", "films": "film", "bags": "bag", "strips": "strip",
                    "pads": "pad", "units": "unit", "pcs": "piece", "cartridges": "cartridge", "lozenges": "lozenge",
                    "taps": "tablet", "fct": "tablet", "hgc": "capsule", "pills": "tablet", "pill": "tablet"}.get(unit, unit)
    # strengths (exclude the pack-count region and pure volumes handled below)
    strengths = []
    count_m = COUNT_RX.search(n)
    vol = None; vol_span = None
    vm = list(VOL_RX.finditer(n))
    if vm and not count_m:
        vol = vm[-1].group(0); vol_span = vm[-1].span(); spans.append(vol_span[0])
    slash_vals = None
    sl = SLASH_RX.search(n)
    if sl:
        u0 = sl.group(2).lower().rstrip(".")
        if re.fullmatch(r"\d{1,3}\.\d{3}", sl.group(1).split("/")[0].strip()) and u0 in ("mcg", "iu", "u"):
            pass  # thousands separator, not a ratio -> handled by the normal loop
        else:
            spans.append(sl.start())
            slash_vals = [float(v.strip().replace(",", ".")) for v in sl.group(1).split("/")]
            for v in slash_vals:
                strengths.append((v, UNIT_MAP.get(u0, "OTHER"), [fmt_term(v, u0)]))
            n = n[:sl.start()] + " " * (sl.end() - sl.start()) + n[sl.end():]
    for sm in STRENGTH_RX.finditer(n):
        raw = sm.group(1); u = sm.group(2).lower().rstrip(".")
        if re.fullmatch(r"\d{1,3}\.\d{3}", raw) and u in ("mcg", "iu", "i.u", "u"):
            raw = raw.replace(".", "")  # 10.000 iu -> 10000
        val = float(raw.replace(",", "."))
        if u == "ml" and not sm.group(3):
            continue  # a bare "120 ml" is a pack volume, not a strength
        if vol_span and sm.start() >= vol_span[0] and not sm.group(3):
            continue  # trailing "20 gm" is the tube size, not a strength
        spans.append(sm.start())
        # sideName terms: "number unit" only; a ratio like 20mg/2ml becomes two terms; "/dose" style parts are dropped
        terms = [fmt_term(val, u)]
        if sm.group(3) and sm.group(4) and sm.group(4).lower() in ("ml", "gm", "g"):
            terms.append(fmt_term(float(sm.group(3).replace(",", ".")), sm.group(4).lower()))
        strengths.append((val, UNIT_MAP.get(u, UNIT_MAP.get(u + ".", "OTHER")), terms))
    base = n[:min(spans)] if spans else n
    base = re.sub(r"[^a-z0-9)]+$", "", base.strip())
    return form, form_guessed, qty, unit, strengths, vol, strip_hint, base

# ---------- Rx heuristic ---------------------------------------------------
RX_KEYS = ["antibiotic", "penicillin", "cephalosporin", "quinolone", "macrolide", "aminoglycoside",
           "antineoplastic", "psychiatric", "antipsychotic", "antidepress", "epilep", "anticoagul",
           "hypertens", "diabet", "insulin", "hormone", "glucocorticoid", "corticosteroid", "immunosuppress",
           "antiviral", "opioid", "narcotic", "anesthe", "anaesthe", "vaccine", "arrhythm", "ischemic",
           "antiplatelet", "thyroid", "contracept", "sedative", "hypnotic", "anxiolytic", "benzodiazep",
           "parkinson", "alzheimer", "antiglaucoma", "hyperlipid", "diuretic", "chemother", "tubercul",
           "muscle relaxant", "antimalarial", "heart failure", "angina", "cns stimulant", "antimigraine",
           "prostat", "erectile", "dmard", "biolog"]

def requires_rx(cls: str, form: str) -> bool:
    c = cls.lower()
    if any(k in c for k in RX_KEYS):
        return True
    return form in ("VIAL", "AMPOULE")

# ---------- build ------------------------------------------------------------
def main():
    rows = M.fillna("").to_dict("records")
    categories, cat_index = [], {}
    cat_seq = 0

    def get_cat(cls: str):
        nonlocal cat_seq
        cls = lc(cls).strip(". ")
        if not cls:
            return None
        parts = [p.strip() for p in cls.split(".") if p.strip()]
        if not parts:
            return None
        parent_name = parts[0]
        parent_id = uid("cat-" + slug(parent_name))
        if parent_id not in cat_index:
            cat_seq += 1
            categories.append({"id": parent_id, "sku": sku("03", cat_seq), "createdAt": NOW, "updatedAt": NOW,
                               "nameEn": parent_name, "nameAr": parent_name, "parentId": None, "isActive": True})
            cat_index[parent_id] = True
        if len(parts) == 1:
            return parent_id
        child_name = " ".join(parts)
        child_id = uid("cat-" + slug(child_name))
        if child_id == parent_id:
            return parent_id
        if child_id not in cat_index:
            cat_seq += 1
            categories.append({"id": child_id, "sku": sku("03", cat_seq), "createdAt": NOW, "updatedAt": NOW,
                               "nameEn": child_name, "nameAr": child_name, "parentId": parent_id, "isActive": True})
            cat_index[child_id] = True
        return child_id

    drugs, review = [], []
    used_ids = set()
    seq = 0
    stats = {"form_guessed": 0, "no_price": 0, "no_barcode": 0, "no_conc": 0, "combo_conc": 0,
             "no_pack": 0, "cancelled": 0, "price_conflict": 0}
    for r in rows:
        raw_name = r["name"] or clean(r["commercial_name_en"])
        name_en = lc(clean(raw_name))
        if not name_en or len(re.sub(r"[^a-z\u0600-\u06ff]", "", name_en)) < 3:
            continue  # junk rows like "9999999999rr"
        status = r.get("status", "")
        route = r.get("route", "")
        alt = lc(clean(r["commercial_name_en"])) if r["name"] else ""
        form, guessed, qty, unit, strengths, vol, strip_hint, base = parse_name(name_en, route, alt)
        if not qty and alt:  # pack count / volume may only be in the other source's name
            _, _, qty2, unit2, strengths2, vol2, _, _ = parse_name(alt, route)
            if qty2:
                qty, unit = qty2, unit or unit2
            strengths = strengths or strengths2
            vol = vol or vol2
        flags = []
        if guessed:
            stats["form_guessed"] += 1; flags.append(f"form guessed from route={route or 'none'}")

        # names: show the base (brand) name only; strengths/pack live in sideName
        full_name_en = name_en
        if base and re.search(r"[a-z\u0600-\u06ff)]", base):
            name_en = lc(base)
        name_ar_full = lc(r["arabic"]) or lc(r["commercial_name_ar"]) or name_en
        m_ar = re.search(r"[0-9\u0660-\u0669]", name_ar_full)
        name_ar = name_ar_full[:m_ar.start()].strip(" -–—.,/؍،") if m_ar and m_ar.start() > 0 else name_ar_full
        if not name_ar:
            name_ar = name_en
        # ingredients
        active = lc(r["active"] or r["scientific_name"])
        ingredients = [lc(re.sub(r"\([^)]*\)", "", x)) for x in re.split(r"\s*\+\s*", active) if x.strip()]
        ingredients = [i for i in ingredients if i]
        ai = []
        if ingredients:
            if len(ingredients) == 1 and len(strengths) == 1:
                ai.append({"ingredient": ingredients[0], "concentration": strengths[0][0], "unit": strengths[0][1]})
            elif len(strengths) == len(ingredients) and len({st[1] for st in strengths}) == 1:
                unit_ = strengths[0][1]
                assigned = doses.assign([st[0] for st in strengths], ingredients, unit_)
                if assigned:
                    for ing, v in zip(ingredients, assigned):
                        ai.append({"ingredient": ing, "concentration": v, "unit": unit_})
                    stats["combo_conc"] += 1
                else:
                    for ing in ingredients:
                        ai.append({"ingredient": ing, "concentration": UNKNOWN_CONC, "unit": UNKNOWN_UNIT})
                    stats["no_conc"] += 1
                    flags.append("combo: could not map strengths " + "/".join(fmt_num(st[0]) for st in strengths) + " to ingredients unambiguously")
            elif len(strengths) >= 1 and len(ingredients) > 1 and doses.split_total(strengths[0][0], ingredients, strengths[0][1]):
                vals, u_ = doses.split_total(strengths[0][0], ingredients, strengths[0][1])
                for ing, v in zip(ingredients, vals):
                    ai.append({"ingredient": ing, "concentration": v, "unit": u_})
                stats["combo_conc"] += 1; flags.append("combo total split by known amoxicillin:clavulanate ratio")
            elif len(strengths) == 1 and len(ingredients) > 1:
                # total strength for a combo (e.g. augmentin 1 gm) -> unknown per ingredient
                for ing in ingredients:
                    ai.append({"ingredient": ing, "concentration": UNKNOWN_CONC, "unit": UNKNOWN_UNIT})
                stats["no_conc"] += 1; flags.append("combo with single strength in name; per-ingredient conc unknown")
            else:
                for ing in ingredients:
                    ai.append({"ingredient": ing, "concentration": UNKNOWN_CONC, "unit": UNKNOWN_UNIT})
                stats["no_conc"] += 1; flags.append("concentration not in name")
        # side name
        side = ""  # assembled after packages (needs the pack count and dose word)
        side_parts = [t for st in strengths for t in st[2]]
        if not side_parts and vol:
            vm_ = VOL_RX.search(vol); side_parts = [fmt_term(float(vm_.group(1)), vm_.group(2).lower())]
        # packages
        packages = []
        strips = None
        sm_ = STRIPS_RX.search(name_en) or STRIPS_RX.search(alt)
        if sm_:  # "25 strips x 10 tab" / "20*10 tabs" / "8 cap * 30 strips"
            if sm_.group("n"):
                strips, per = int(sm_.group("n")), int(sm_.group("m"))
            else:
                strips, per = int(sm_.group("n2")), int(sm_.group("m2"))
            qty = strips * per
            flags.append("pack = strips x units parsed from name")
        elif qty and strip_hint and strip_hint > 1 and qty % strip_hint == 0 and qty // strip_hint > 1:
            strips = strip_hint
        elif qty and str(r.get("units", "")).strip() not in ("", "1", "1.0"):
            try:
                u_ = int(float(r["units"]))
                if u_ > 1 and qty % u_ == 0 and qty // u_ > 1:
                    strips = u_
                else:
                    flags.append(f"strips={u_} in eg-drugs does not divide pack of {qty}; strip level omitted")
            except ValueError:
                pass
        COUNTABLE_FORMS = ("TABLET", "TABLET_FC", "TABLET_EC", "TABLET_EFF", "CAPSULE", "SACHET", "SUPPOSITORY", "AMPOULE", "VIAL")
        if qty and unit and qty > 1:
            if strips:
                packages.append({"quantity": strips, "type": "SUBPACKAGE", "name": "strip"})
            packages.append({"quantity": qty, "type": "UNIT", "name": unit})
        elif qty == 1 and unit:
            packages.append({"quantity": 1, "type": "UNIT", "name": unit})
        elif form in COUNTABLE_FORMS and unit:
            packages.append({"quantity": 1, "type": "UNIT", "name": unit})
            stats["no_pack"] += 1; flags.append("pack count not in name; assumed 1 " + unit)
        allow_unit = False  # per user: unit/sub-unit sale off for every drug; enable per item in the app
        tail = ""
        if packages:
            p = packages[-1]
            # the package word only goes in when SideName's dosage-form pattern accepts it
            tail = f"{p['quantity']} {p['name']}" if sidename.form_ok(p["name"]) else f"{p['quantity']}"
        parts = side_parts + ([tail] if tail else [])   # every piece is its own " / " segment
        side = " / ".join(parts)
        if not parts:
            flags.append("no sideName: no strength and no countable package")
        # price
        p_new = r["price"]; p_old = r["oldprice"]; p_b = r["price_egp"]
        def num(x):
            try:
                v = float(str(x).replace(",", "")); return v if v > 0 else None
            except ValueError:
                return None
        pv = num(p_new) or num(p_b) or num(p_old)
        if pv is None:
            pv = 0.0; stats["no_price"] += 1; flags.append("no price in any source")
        elif num(p_new) and num(p_b) and abs(num(p_new) - num(p_b)) > 0.005:
            stats["price_conflict"] += 1; flags.append(f"price differs: eg-drugs {p_new} vs karem505 {p_b}")
        price = int(round(pv * 100))
        # barcode
        barcode = str(r["barcode"]).strip()
        if barcode.endswith(".0"):
            barcode = barcode[:-2]
        if not barcode:
            stats["no_barcode"] += 1; flags.append("no barcode")
        # company
        company = lc(r["company"] or r["manufacturer"])
        if ">" in company:
            company = company.split(">")[-1].strip()
        # category
        cls = r["description"] or r["drug_class"]
        cat_id = get_cat(cls)
        # id
        base = "drug-" + slug(name_en)
        key, k = base, 2
        while key in used_ids:
            key = f"{base}-{k}"; k += 1
        used_ids.add(key)
        did = uid(key)
        seq += 1
        is_active = status != "cancelled"
        if not is_active:
            stats["cancelled"] += 1; flags.append("marked cancelled on Drugeye -> archived")
        if status.startswith("n/a"):
            flags.append("marked n/a (not available) on Drugeye")
        rx = requires_rx(cls, form)
        d = {"id": did, "sku": sku("01", seq), "createdAt": NOW, "updatedAt": NOW,
             "nameEn": name_en, "nameAr": name_ar}
        if active:
            d["genericName"] = active
        if side:
            d["sideName"] = side
        if company:
            d["company"] = company
        if barcode:
            d["barcode"] = barcode
        d.update({"dosageForm": form, "categoryId": cat_id, "activeIngredients": ai, "packages": packages,
                  "requiresRx": rx, "price": price, "allowUnitSale": allow_unit, "taxRate": None,
                  "lowStockThreshold": 5, "isActive": is_active})
        drugs.append(d)
        review.append({"sku": d["sku"], "id": did, "nameEn": name_en, "fullName": full_name_en, "price_egp": pv, "barcode": barcode,
                       "dosageForm": form, "packages": json.dumps(packages), "sideName": side,
                       "requiresRx": rx, "category": cat_id or "", "flags": "; ".join(flags)})

    # duplicated barcodes: keep the one record the evidence points to, blank the rest
    bstats, bflags = barcode_owner.apply(drugs)
    for row in review:
        if row["sku"] in bflags:
            row["flags"] = (row["flags"] + "; " if row["flags"] else "") + bflags[row["sku"]]
            if bflags[row["sku"]].startswith("barcode blanked"):
                row["barcode"] = ""

    # default selling package per drug: the whole pack, except where the pack is split into
    # strips -> then one strip (units per strip). Value = how many units the default package holds.
    package_defaults, pd_stats = {}, collections.Counter()
    for d in drugs:
        pk = d["packages"]
        sub = next((p for p in pk if p["type"] == "SUBPACKAGE"), None)
        unit = next((p for p in pk if p["type"] == "UNIT"), None)
        if sub and unit:
            pd_stats["no default (has sub-package)"] += 1     # left for the pharmacy to choose
            continue
        if unit:
            package_defaults[d["id"]] = unit["quantity"]                      # whole pack
            pd_stats["whole pack"] += 1
        else:
            package_defaults[d["id"]] = 1                                     # pack is the only unit
            pd_stats["whole pack (single item)"] += 1

    out = {"version": 1, "collections": {"categories": categories, "drugs": drugs},
           "kv": {"seq.sku.DRG": seq, "seq.sku.CAT": cat_seq,
                  "packageDefaults": package_defaults}}
    with open("sops-drugs-import.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    with open("sops-drugs-review.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(review[0].keys())); w.writeheader(); w.writerows(review)
    print(json.dumps({"drugs": len(drugs), "categories": len(categories), **stats}, indent=1))
    print(json.dumps(dict(sorted(bstats.items())), indent=1))
    print(json.dumps(dict(sorted(pd_stats.items())), indent=1))

if __name__ == "__main__":
    main()
