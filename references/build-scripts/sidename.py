"""Mirror of Sop.Server.Core.DataTypes.SideName's dynamic regex, so every side_name we emit is
guaranteed to satisfy SideName.IsValid() / survive SideName.Parse() on the server.

Grammar (from the C# type): segments joined by '/', '+' or ','; each segment is either
  number [x number] [unit] [dosage form]   or   a bare unit / dosage-form token,
and the whole string must contain at least one digit. Normalisation collapses whitespace and
writes ' / ' around slashes.
"""
import re

CONCENTRATION_UNITS = ["MG", "ML", "IU", "MCG", "G", "PERCENT", "L", "OTHER"]
DOSAGE_FORMS = ["TABLET", "TABLET_FC", "TABLET_EC", "TABLET_EFF", "CAPSULE", "SYRUP", "SUSPENSION",
                "SOLUTION", "OINTMENT", "CREAM", "LOTION", "DROPS", "POWDER", "SACHET", "GRANULES",
                "SUPPOSITORY", "PATCH", "INHALER", "SPRAY", "GEL", "EMULGEL", "VIAL", "AMPOULE", "OTHER"]

def build_pattern(names):
    """Port of BuildDynamicEnumPattern<TEnum>()."""
    tokens = set()
    for name in names:
        if name.upper() == "OTHER":
            continue
        if name.upper() == "PERCENT":
            tokens.update(("%", "percent"))
            continue
        low = name.lower()
        tokens.add(low)
        if "_" in low:
            tokens.update((low.replace("_", " "), low.replace("_", "-"), low.replace("_", "")))
        else:
            tokens.add(low + "s")
            if len(low) >= 4:
                tokens.add(low[:3]); tokens.add(low[:3] + "s")
            if low == "g":
                tokens.update(("gm", "gms"))
            if low == "mcg":
                tokens.update(("ug", "µg"))
            if low == "powder":
                tokens.add("pwd")
    ordered = sorted({t.strip() for t in tokens if t.strip()}, key=lambda t: (-len(t), t))
    return "(?i:" + "|".join(re.escape(t).replace(r"\ ", r"\s*") for t in ordered) + ")"

UNIT_PATTERN = build_pattern(CONCENTRATION_UNITS)
FORM_PATTERN = build_pattern(DOSAGE_FORMS)
SEGMENT = (r"(?:"
           r"(?:\d+(?:\.\d+)?(?:\s*[xX*]\s*\d+(?:\.\d+)?)?(?:\s*" + UNIT_PATTERN + r")?(?:\s*" + FORM_PATTERN + r")?)"
           r"|"
           r"(?:" + UNIT_PATTERN + r"|" + FORM_PATTERN + r")"
           r")")
SIDE_NAME_RE = re.compile(r"^(?=.*\d)" + SEGMENT + r"(?:\s*[/+,]\s*" + SEGMENT + r")*$")

_UNIT_ONLY = re.compile(r"^" + UNIT_PATTERN + r"$")
_FORM_ONLY = re.compile(r"^" + FORM_PATTERN + r"$")

def unit_ok(tok):  return bool(_UNIT_ONLY.match(tok))
def form_ok(tok):  return bool(_FORM_ONLY.match(tok))

def is_valid(value):
    return bool(value) and bool(SIDE_NAME_RE.match(" ".join(value.split())))

def normalize(value):
    """Port of SideName.Normalize()."""
    return re.sub(r"\s*/\s*", " / ", " ".join(value.split()))
