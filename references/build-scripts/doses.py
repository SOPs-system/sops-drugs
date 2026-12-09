"""Typical per-unit strength ranges (in mg unless the product name uses mcg) for ingredients that
commonly appear in fixed-dose combinations. Used to decide which number in "10/160 mg" belongs to
which ingredient, since the source lists ingredients alphabetically (order in the name is lost).
Key = start of the ingredient name (salt suffixes like 'hydrochloride' are ignored by prefix match)."""

MG = {
    "hydrochlorothiazide": (6.25, 25), "chlorthalidone": (6.25, 25), "indapamide": (0.625, 2.5),
    "amlodipine": (2.5, 10), "valsartan": (40, 320), "losartan": (25, 100), "irbesartan": (75, 300),
    "telmisartan": (20, 80), "olmesartan": (10, 40), "candesartan": (4, 32), "azilsartan": (20, 80),
    "perindopril": (2, 10), "ramipril": (1.25, 10), "enalapril": (5, 20), "lisinopril": (5, 40),
    "benazepril": (5, 40), "captopril": (25, 50), "fosinopril": (10, 20), "quinapril": (10, 40),
    "bisoprolol": (1.25, 10), "atenolol": (25, 100), "nebivolol": (2.5, 10), "metoprolol": (25, 200),
    "carvedilol": (6.25, 25), "spironolactone": (20, 100), "furosemide": (20, 40), "amiloride": (2.5, 5),
    "triamterene": (25, 50), "eplerenone": (25, 50), "sacubitril": (24, 97), "aliskiren": (150, 300),
    "atorvastatin": (10, 80), "rosuvastatin": (5, 40), "simvastatin": (5, 80), "pravastatin": (10, 40),
    "ezetimibe": (10, 10), "fenofibrate": (145, 200), "aspirin": (75, 150), "acetylsalicylic": (75, 150),
    "clopidogrel": (75, 75),
    "metformin": (250, 1000), "sitagliptin": (25, 100), "vildagliptin": (50, 50), "linagliptin": (2.5, 5),
    "saxagliptin": (2.5, 5), "alogliptin": (12.5, 25), "empagliflozin": (5, 25), "dapagliflozin": (5, 10),
    "canagliflozin": (100, 300), "ertugliflozin": (5, 15), "pioglitazone": (15, 45), "glimepiride": (1, 4),
    "glibenclamide": (1.25, 5), "gliclazide": (30, 80), "glipizide": (2.5, 5),
    "omeprazole": (10, 40), "esomeprazole": (20, 40), "pantoprazole": (20, 40), "lansoprazole": (15, 30),
    "sodium bicarbonate": (500, 1100), "domperidone": (10, 30), "simethicone": (25, 125), "magaldrate": (400, 800),
    "carbidopa": (10, 50), "levodopa": (50, 250), "entacapone": (200, 200), "benserazide": (12.5, 50),
    "olanzapine": (2.5, 20), "fluoxetine": (20, 60), "netupitant": (300, 300), "palonosetron": (0.5, 0.5),
    "trimethoprim": (20, 160), "sulphamethoxazole": (100, 800), "sulfamethoxazole": (100, 800),
    "amoxicillin": (125, 1000), "clavulanic": (28.5, 125), "flucloxacillin": (125, 500), "ampicillin": (250, 1000),
    "cloxacillin": (250, 500), "sulbactam": (250, 1000), "cilastatin": (250, 500), "imipenem": (250, 500),
    "piperacillin": (2000, 4000), "tazobactam": (250, 500), "cefoperazone": (500, 2000),
    "sofosbuvir": (400, 400), "ledipasvir": (90, 90), "velpatasvir": (100, 100), "daclatasvir": (30, 60),
    "emtricitabine": (200, 200), "tenofovir": (245, 300), "lamivudine": (150, 300), "zidovudine": (300, 300),
    "abacavir": (600, 600), "dolutegravir": (50, 50), "efavirenz": (600, 600),
    "tinidazole": (300, 600), "metronidazole": (200, 500), "diloxanide": (250, 500), "ciprofloxacin": (250, 500),
    "norfloxacin": (400, 400), "ornidazole": (500, 500), "ofloxacin": (200, 200),
    "paracetamol": (300, 1000), "acetaminophen": (300, 1000), "caffeine": (25, 65), "ibuprofen": (200, 800),
    "codeine": (8, 30), "tramadol": (37.5, 100), "diclofenac": (25, 100), "misoprostol": (0.2, 0.2),
    "naproxen": (250, 500), "orphenadrine": (35, 50), "chlorzoxazone": (250, 500), "methocarbamol": (400, 750),
    "pseudoephedrine": (30, 120), "phenylephrine": (5, 12.2), "chlorpheniramine": (2, 4), "chlorphenamine": (2, 4),
    "dextromethorphan": (10, 30), "guaifenesin": (100, 400), "brompheniramine": (2, 4), "loratadine": (5, 10),
    "cetirizine": (5, 10), "fexofenadine": (60, 180), "montelukast": (4, 10), "levocetirizine": (2.5, 5),
    "dapoxetine": (30, 60), "sildenafil": (25, 100), "tadalafil": (2.5, 20), "tamsulosin": (0.4, 0.4),
    "dutasteride": (0.5, 0.5), "finasteride": (1, 5), "solifenacin": (5, 10), "mirabegron": (25, 50),
    "drospirenone": (2, 3), "ethinyl estradiol": (0.015, 0.05), "ethinylestradiol": (0.015, 0.05),
    "levonorgestrel": (0.1, 0.25), "desogestrel": (0.075, 0.15), "cyproterone": (2, 2), "dienogest": (2, 2),
    "gestodene": (0.06, 0.075), "norgestimate": (0.18, 0.25), "estradiol": (1, 2), "norethisterone": (0.5, 5),
    "dydrogesterone": (5, 10), "cyclobenzaprine": (5, 10), "hyoscine": (10, 20), "mebeverine": (135, 200),
    "sumatriptan": (50, 100), "naratriptan": (2.5, 2.5), "ergotamine": (1, 1),
    "artemether": (20, 80), "lumefantrine": (120, 480), "pyrimethamine": (25, 25), "sulfadoxine": (500, 500),
}
# ingredients that are dosed in micrograms when the name says mcg
MCG = {
    "fluticasone": (25, 500), "salmeterol": (25, 50), "formoterol": (4.5, 12), "budesonide": (80, 400),
    "beclomethasone": (50, 250), "vilanterol": (22, 25), "umeclidinium": (55, 62.5), "indacaterol": (27.5, 150),
    "glycopyrronium": (12.5, 50), "tiotropium": (2.5, 18), "olodaterol": (2.5, 5), "mometasone": (50, 200),
    "ipratropium": (20, 40), "salbutamol": (100, 200), "fenoterol": (50, 100), "aclidinium": (340, 400),
    "ethinyl estradiol": (15, 50), "ethinylestradiol": (15, 50), "levonorgestrel": (100, 250),
    "desogestrel": (75, 150), "gestodene": (60, 75), "drospirenone": (2000, 3000),
}

# exact typical strengths where ranges overlap too much between combo partners
SETS = {
    "hydrochlorothiazide": {6.25, 12.5, 25}, "chlorthalidone": {6.25, 12.5, 25}, "indapamide": {0.625, 1.25, 1.5, 2.5},
    "amlodipine": {2.5, 5, 10}, "valsartan": {40, 80, 160, 320}, "losartan": {25, 50, 100}, "irbesartan": {75, 150, 300},
    "telmisartan": {20, 40, 80}, "olmesartan": {10, 20, 40}, "candesartan": {4, 8, 16, 32}, "azilsartan": {20, 40, 80},
    "lisinopril": {5, 10, 20, 40}, "enalapril": {5, 10, 20}, "ramipril": {1.25, 2.5, 5, 10}, "benazepril": {5, 10, 20, 40},
    "perindopril": {2, 2.5, 3.5, 4, 5, 7, 8, 10}, "bisoprolol": {1.25, 2.5, 5, 10}, "atenolol": {25, 50, 100},
    "nebivolol": {2.5, 5, 10}, "metformin": {250, 500, 750, 850, 1000}, "sitagliptin": {25, 50, 100},
    "linagliptin": {2.5, 5}, "empagliflozin": {5, 10, 12.5, 25}, "dapagliflozin": {5, 10}, "pioglitazone": {15, 30, 45},
    "glimepiride": {1, 2, 3, 4}, "glibenclamide": {1.25, 2.5, 5}, "ezetimibe": {10}, "atorvastatin": {10, 20, 40, 80},
    "rosuvastatin": {5, 10, 20, 40}, "simvastatin": {10, 20, 40, 80}, "spironolactone": {20, 25, 50, 100},
    "furosemide": {20, 40}, "sacubitril": {24, 49, 97}, "olanzapine": {2.5, 3, 5, 6, 7.5, 10, 12, 15, 20},
    "fluoxetine": {20, 25, 50, 60}, "paracetamol": {300, 325, 500, 650, 1000}, "caffeine": {25, 30, 50, 65},
    "vildagliptin": {50}, "saxagliptin": {2.5, 5}, "alogliptin": {12.5, 25}, "clopidogrel": {75},
    "aspirin": {75, 81, 100, 150, 300, 325, 500}, "acetylsalicylic": {75, 81, 100, 150, 300, 325, 500},
    "caffeine": {10, 15, 25, 30, 50, 65}, "dapoxetine": {30, 60}, "sildenafil": {25, 50, 100},
    "cinnarizine": {20, 25, 75}, "diphenhydramine": {25, 40, 50}, "dimenhydrinate": {40, 50},
    "betamethasone": {0.25, 0.5}, "dexchlorpheniramine": {2, 6}, "articaine": {40}, "adrenaline": {0.005, 0.01, 0.02},
    "epinephrine": {0.005, 0.01, 0.02}, "lidocaine": {20, 40}, "chlorpheniramine": {2, 4}, "phenylephrine": {5, 10, 12.2},
    "pseudoephedrine": {30, 60, 120}, "ibuprofen": {200, 400, 600, 800}, "tramadol": {37.5, 50, 100},
    "codeine": {8, 10, 15, 30}, "diclofenac": {25, 50, 75, 100}, "misoprostol": {0.2}, "orphenadrine": {35, 50},
}
MCG_SETS = {
    "azelastine": {125, 137}, "fluticasone": {50, 100, 125, 250, 500}, "salmeterol": {25, 50},
    "indacaterol": {27.5, 55, 110, 150}, "mometasone": {50, 80, 100, 160, 200, 320}, "budesonide": {80, 100, 160, 200, 320, 400},
    "glycopyrronium": {7.2, 9, 12.5, 25, 50}, "formoterol": {4.5, 4.8, 6, 9, 12}, "vilanterol": {22, 25},
    "umeclidinium": {55, 62.5}, "tiotropium": {2.5, 5, 18}, "olodaterol": {2.5, 5}, "beclomethasone": {50, 100, 200, 250},
    "ipratropium": {20, 40}, "salbutamol": {100, 200}, "fenoterol": {50, 100}, "aclidinium": {340, 400},
}
# amoxicillin + clavulanic acid: the name carries the total per tablet / per 5 ml; split by the known ratios
AMOX_CLAV = {156: (125, 31.25), 156.25: (125, 31.25), 228: (200, 28.5), 228.5: (200, 28.5), 312: (250, 62.5), 312.5: (250, 62.5),
             375: (250, 125), 457: (400, 57), 600: (500, 100), 625: (500, 125), 642.9: (600, 42.9), 643: (600, 42.9),
             1000: (875, 125), 1200: (1000, 200), 2200: (2000, 200)}

def range_for(ingredient: str, unit: str):
    for key, st in (MCG_SETS if unit == "MCG" else SETS).items():
        if ingredient.lower().startswith(key):
            return st
    table = MCG if unit == "MCG" else MG
    ing = ingredient.lower()
    for key, rng in table.items():
        if ing.startswith(key):
            return rng
    return None

def split_total(total, ingredients, unit):
    """Combos whose name gives only a total (e.g. augmentin 457mg/5ml): split by known ratio, else None."""
    ings = [i.lower() for i in ingredients]
    if unit in ("MG", "G") and len(ings) == 2 and any(i.startswith("amoxicillin") for i in ings) and any(i.startswith("clavulanic") for i in ings):
        t = total * 1000 if unit == "G" else total
        if t in AMOX_CLAV:
            a, c = AMOX_CLAV[t]
            return [a if i.startswith("amoxicillin") else c for i in ings], "MG"
    return None

def assign(values, ingredients, unit):
    """Return a list of concentrations aligned to `ingredients`, or None if the mapping is not unique.
    Unknown ingredients act as wildcards; the mapping is accepted only if exactly one permutation fits."""
    from itertools import permutations
    if len(values) != len(ingredients):
        return None
    ranges = [range_for(i, unit) for i in ingredients]
    fits = []
    for perm in set(permutations(values)):
        if all(r is None or (v in r if isinstance(r, set) else r[0] <= v <= r[1]) for v, r in zip(perm, ranges)):
            fits.append(perm)
    if len(fits) == 1:
        return list(fits[0])
    # several permutations fit but they may all give the same multiset per ingredient (e.g. 500/500)
    if fits and all(f == fits[0] for f in fits):
        return list(fits[0])
    return None
