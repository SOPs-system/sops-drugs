#!/usr/bin/env python3
"""Convert the built catalogue into a Sop.Server database export (format 1, tables: categories + drugs).

Column names are snake_case; JSON columns are written as real JSON (the import also accepts strings).
Skipped on request - drugs: stock_unit_amount, cost_price, allow_unit_sale, tax_rate,
low_stock_threshold, total_sales, total_purchases, is_active;  categories: is_active.
"""
import csv, json, re, sys
from datetime import datetime, timezone

import storage

SRC = sys.argv[1] if len(sys.argv) > 1 else "sops-drugs-import.json"
DST = sys.argv[2] if len(sys.argv) > 2 else "sop-db-export.json"
STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

def utc(iso):
    """2026-08-25T09:00:00.000Z -> 2026-08-25T09:00:00Z (the export format has no milliseconds)."""
    return re.sub(r"\.\d+(?=Z$)", "", iso)

def generics(d):
    """generic_names_json: one entry per active ingredient."""
    names = [a["ingredient"] for a in d.get("activeIngredients", []) if a.get("ingredient")]
    if not names and d.get("genericName"):
        names = [p.strip() for p in d["genericName"].split("+") if p.strip()]
    out = []
    for n in names:            # keep order, drop repeats
        if n not in out:
            out.append(n)
    return out

def main():
    src = json.load(open(SRC, encoding="utf-8"))
    cats, drugs = src["collections"]["categories"], src["collections"]["drugs"]

    out_cats = [{
        "id": c["id"],
        "name_en": c["nameEn"],
        "name_ar": c["nameAr"],
        "parent_id": c["parentId"],
        "created_at_utc": utc(c["createdAt"]),
        "updated_at_utc": utc(c["updatedAt"]),
    } for c in cats]

    cat_name = {c["id"]: (c.get("nameEn") or "") for c in cats}
    out_drugs, cold = [], []
    for d in drugs:
        row = {
            "id": d["id"],
            "name_en": d["nameEn"],
            "name_ar": d["nameAr"],
            "generic_names_json": generics(d),
            "side_name": d.get("sideName"),
            "company": d.get("company"),
            "barcode": d.get("barcode"),
            "dosage_form": d["dosageForm"],
            "storage_type": None,   # filled in just below
            "category_id": d["categoryId"],
            "active_ingredients_json": [
                {"name": a["ingredient"], "concentration": a["concentration"], "unit": a["unit"]}
                for a in d["activeIngredients"]
            ],
            "packages_json": [
                {"name": p["name"], "type": p["type"], "amountInPack": p["quantity"]}
                for p in d["packages"]
            ],
            "requires_rx": bool(d["requiresRx"]),
            "price": d["price"],
            "created_at_utc": utc(d["createdAt"]),
            "updated_at_utc": utc(d["updatedAt"]),
        }
        st, why = storage.storage_for(d["nameEn"], row["generic_names_json"], d.get("company", ""),
                                      cat_name.get(d["categoryId"], ""), d["dosageForm"])
        row["storage_type"] = st
        if st != "NORMAL":
            cold.append({"id": d["id"], "name_en": d["nameEn"], "side_name": d.get("sideName", ""),
                         "company": d.get("company", ""), "dosage_form": d["dosageForm"],
                         "storage_type": st, "reason": why})
        out_drugs.append({k: v for k, v in row.items() if v is not None or k in
                          ("name_en", "name_ar", "category_id")})

    with open("sop-drugs-refrigerated.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(cold[0].keys())); w.writeheader(); w.writerows(cold)

    doc = {
        "format": "sop-database-export",
        "version": 1,
        "exportedAtUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "exportedBy": "drugeye + eg-drugs + egyptian-drug-database import builder",
        "tables": {"categories": out_cats, "drugs": out_drugs},
    }
    assert all(STAMP.match(r["created_at_utc"]) for r in out_cats + out_drugs)
    with open(DST, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print(json.dumps({"categories": len(out_cats), "drugs": len(out_drugs),
                      "with_barcode": sum(1 for r in out_drugs if "barcode" in r),
                      "with_side_name": sum(1 for r in out_drugs if "side_name" in r),
                      "refrigerated": len(cold)}, indent=1))

if __name__ == "__main__":
    main()
