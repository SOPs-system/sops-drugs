"""storage_type for the export: NORMAL unless the product is a cold-chain item.

Sop.Server allows NORMAL / REFRIGERATOR / FREEZER. Neither source dataset carries storage
conditions, so REFRIGERATOR is inferred from the drug's own name, generic names and class,
using the groups that are refrigerated in Egyptian retail practice (2-8 C). Everything
inferred is listed in sop-drugs-refrigerated.csv so it can be checked against the carton.
"""
import re

# whole-word / substring cues, grouped so the reason can be reported
COLD = {
    "insulin": [r"\binsulin", r"lantus", r"toujeo", r"levemir", r"tresiba", r"novorapid", r"novomix",
                r"humalog", r"humulin", r"apidra", r"actrapid", r"insulatard", r"mixtard", r"ryzodeg",
                r"glargine", r"\baspart\b", r"\blispro\b", r"degludec", r"detemir", r"\bnph\b"],
    "vaccine": [r"vaccin", r"\bvax\b", r"engerix", r"infanrix", r"hexaxim", r"pentaxim", r"rotarix",
                r"rotateq", r"gardasil", r"cervarix", r"prevenar", r"pneumo", r"varivax", r"varicell",
                r"priorix", r"hiberix", r"act-?hib", r"fluarix", r"vaxigrip", r"influvac", r"imovax",
                r"tetraxim", r"typhim", r"menactra", r"rabipur", r"verorab", r"bcg\b", r"toxoid"],
    "biologic": [r"[a-z]{3,}mab\b", r"etanercept", r"abatacept", r"aflibercept", r"rilonacept",
                 r"interferon", r"peg-?interferon", r"epoetin", r"erythropoietin", r"eprex", r"filgrastim",
                 r"pegfilgrastim", r"somatropin", r"growth hormone", r"teriparatide", r"enbrel",
                 r"humira", r"remicade", r"mabthera", r"herceptin", r"\bavastin\b", r"lucentis", r"eylea"],
    "hormone injection": [r"follitropin", r"menotropin", r"gonadotropin", r"\bhcg\b", r"gonal", r"puregon",
                          r"menogon", r"cetrotide", r"ganirelix", r"ovitrelle", r"pregnyl", r"decapeptyl",
                          r"liraglutide", r"semaglutide", r"dulaglutide", r"tirzepatide", r"exenatide",
                          r"victoza", r"ozempic", r"saxenda", r"trulicity", r"mounjaro", r"byetta",
                          r"oxytocin", r"calcitonin", r"desmopressin", r"octreotide", r"glucagon"],
    "biological other": [r"immunoglobulin", r"antivenom", r"anti-?venin", r"anti-?d\b", r"botulinum",
                         r"botox", r"dysport", r"tuberculin", r"streptokinase", r"alteplase", r"urokinase",
                         r"antithymocyte", r"a\.t\.g"],
    "eye/other cold": [r"latanoprost", r"xalatan", r"travoprost", r"bimatoprost", r"chloramphenicol eye",
                       r"carboprost", r"\bdinoprost\b", r"dinoprostone", r"methylergometrine", r"ergometrine",
                       r"suxamethonium"],
}
RX = {k: re.compile("|".join(v), re.I) for k, v in COLD.items()}

# words that look cold but are not (generic-name collisions)
NOT_COLD = re.compile(r"vaccinium|oxytocin.*tablet", re.I)

# cold chain applies to parenteral / ophthalmic presentations; an oral tablet of the same
# molecule (desmopressin tablets, oral glp-1) is stored at room temperature
ORAL_FORMS = {"TABLET", "TABLET_FC", "TABLET_EC", "TABLET_EFF", "CAPSULE", "SACHET", "GRANULES",
              "POWDER", "SYRUP", "SUSPENSION", "LOZENGE", "CREAM", "GEL", "EMULGEL", "OINTMENT",
              "LOTION", "PATCH", "SUPPOSITORY", "INHALER", "SPRAY"}

def storage_for(name_en: str, generics, company: str = "", category: str = "", dosage_form: str = ""):
    """Return (storage_type, reason)."""
    hay = " ".join([name_en or "", " ".join(generics or []), category or ""]).lower()
    if NOT_COLD.search(hay):
        return "NORMAL", ""
    for reason, rx in RX.items():
        m = rx.search(hay)
        if not m:
            continue
        if dosage_form in ORAL_FORMS and reason != "vaccine":
            return "NORMAL", ""          # oral / topical form of a cold-chain molecule
        return "REFRIGERATOR", f"{reason} ({m.group(0)})"
    return "NORMAL", ""
