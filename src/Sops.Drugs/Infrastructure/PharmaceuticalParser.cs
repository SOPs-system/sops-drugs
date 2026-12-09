using System.Globalization;
using System.Text;
using System.Text.RegularExpressions;

namespace Sops.Drugs;

/// <summary>Deterministic parsing rules for the free-text fields in drug sources.</summary>
public static partial class PharmaceuticalParser
{
    private static readonly Regex Whitespace = new(@"\s+", RegexOptions.Compiled, TimeSpan.FromMilliseconds(100));
    private static readonly Regex StrengthPattern = new(@"(?<![\p{L}\d])(?<number>\d+(?:[.,]\d+)?)\s*(?<unit>mg|mcg|μg|ug|µg|g|gm|kg|ml|l|iu|%|percent)(?![\p{L}])", RegexOptions.IgnoreCase | RegexOptions.Compiled, TimeSpan.FromMilliseconds(100));
    private static readonly Regex CountPattern = new(@"(?<![\p{L}\d])(?<count>\d+)\s*(?<unit>tablets?|tabs?\.?|capsules?|caps?\.?|sachets?|sache?ts?\.?|suppositories?|supps?\.?|vials?|ampoules?|amps?\.?|patch(?:es)?|drops?|granules?|inhalers?|sprays?)(?![\p{L}])", RegexOptions.IgnoreCase | RegexOptions.Compiled, TimeSpan.FromMilliseconds(100));

    /// <summary>Normalizes source text without culture-dependent casing or whitespace behavior.</summary>
    public static string Normalize(string? value)
    {
        if (string.IsNullOrWhiteSpace(value)) return string.Empty;
        var normalized = value.Normalize(NormalizationForm.FormKC)
            .Replace(' ', ' ')
            .Replace(' ', ' ')
            .Replace('μ', 'µ');
        normalized = Whitespace.Replace(normalized.Trim(), " ");
        normalized = Regex.Replace(normalized, @"\s*([,/+])\s*", " $1 ", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(100));
        return Whitespace.Replace(normalized, " ").Trim().ToLowerInvariant();
    }

    /// <summary>Parses a dosage form using the most specific form before its general form.</summary>
    public static DosageForm ParseDosageForm(string? name, string? route = null)
    {
        var text = Normalize(string.Join(' ', new[] { name, route }.Where(x => !string.IsNullOrWhiteSpace(x))));
        if (text.Length == 0) return DosageForm.OTHER;
        if (Contains(text, "emulgel", "emul gel")) return DosageForm.EMULGEL;
        if (Contains(text, "effervescent", "eff", "e f f")) return DosageForm.TABLET_EFF;
        if (Contains(text, "enteric", " e c ", "ec tablet", "e.c")) return DosageForm.TABLET_EC;
        if (Contains(text, "film coated", "film-coated", "f.c", "fc tablet", "fct", "f c t")) return DosageForm.TABLET_FC;
        if (Contains(text, "tablet", " tab", "tabs", "قرص")) return DosageForm.TABLET;
        if (Contains(text, "capsule", " cap", "caps", "كبسول")) return DosageForm.CAPSULE;
        if (Contains(text, "suppository", "suppositories", "supp", "لبوس", "تحاميل")) return DosageForm.SUPPOSITORY;
        if (Contains(text, "suspension", "susp", "معلق")) return DosageForm.SUSPENSION;
        if (Contains(text, "syrup", "شراب")) return DosageForm.SYRUP;
        if (Contains(text, "solution", "soln", "محلول")) return DosageForm.SOLUTION;
        if (Contains(text, "ointment", "مرهم")) return DosageForm.OINTMENT;
        if (Contains(text, "cream", "كريم")) return DosageForm.CREAM;
        if (Contains(text, "lotion", "لوشن")) return DosageForm.LOTION;
        if (Contains(text, "drops", "drop", "قطرة", "نقط")) return DosageForm.DROPS;
        if (Contains(text, "powder", "pwd", "بودرة")) return DosageForm.POWDER;
        if (Contains(text, "sachet", "sachets", "كيس", "اكياس")) return DosageForm.SACHET;
        if (Contains(text, "granule", "granules")) return DosageForm.GRANULES;
        if (Contains(text, "patch", "لاصقة")) return DosageForm.PATCH;
        if (Contains(text, "inhaler", "inhalation")) return DosageForm.INHALER;
        if (Contains(text, "spray", "nasal spray", "بخاخ")) return DosageForm.SPRAY;
        if (Contains(text, "gel", "جل")) return DosageForm.GEL;
        if (Contains(text, "vial", "فيال")) return DosageForm.VIAL;
        if (Contains(text, "ampoule", "amp", "أمبول", "امبول")) return DosageForm.AMPOULE;
        return DosageForm.OTHER;
    }

    /// <summary>Extracts every explicit concentration, including both sides of a ratio such as 250 mg/5 ml.</summary>
    public static IReadOnlyList<ParsedStrength> ParseStrengths(string? value)
    {
        if (string.IsNullOrWhiteSpace(value)) return Array.Empty<ParsedStrength>();
        var text = NormalizeDigits(value);
        var matches = StrengthPattern.Matches(text);
        if (matches.Count == 0) return Array.Empty<ParsedStrength>();
        var result = new List<ParsedStrength>(matches.Count);
        foreach (Match match in matches)
        {
            if (!decimal.TryParse(match.Groups["number"].Value.Replace(',', '.'), NumberStyles.AllowDecimalPoint, CultureInfo.InvariantCulture, out var amount)) continue;
            result.Add(new ParsedStrength(amount, ParseUnit(match.Groups["unit"].Value)));
        }
        return result;
    }

    /// <summary>Extracts countable package units and the outer strip or box count when present.</summary>
    public static IReadOnlyList<DrugPackage> ParsePackages(string? value, string? units = null)
    {
        var text = NormalizeDigits(value);
        var result = new List<DrugPackage>();
        foreach (Match match in CountPattern.Matches(text))
        {
            var amount = int.Parse(match.Groups["count"].Value, CultureInfo.InvariantCulture);
            result.Add(new DrugPackage(PackageName(match.Groups["unit"].Value), PackageType.UNIT, amount));
        }
        if (result.Count == 0 && int.TryParse(NormalizeDigits(units), NumberStyles.Integer, CultureInfo.InvariantCulture, out var sourceUnits) && sourceUnits > 1)
            result.Add(new DrugPackage("unit", PackageType.UNIT, sourceUnits));
        var multiplier = Regex.Match(text, @"(?<![\d])(?<outer>\d+)\s*[x*]\s*\d+\s*(?:tablets?|tabs?\.?|capsules?|caps?\.?)", RegexOptions.IgnoreCase, TimeSpan.FromMilliseconds(100));
        if (multiplier.Success && int.TryParse(multiplier.Groups["outer"].Value, out var outer) && outer > 1)
            result.Insert(0, new DrugPackage("strip", PackageType.SUBPACKAGE, outer));
        return result;
    }

    /// <summary>Parses an Egyptian-pound price and returns integer piastres.</summary>
    public static bool TryParsePrice(string? value, out Money price)
    {
        price = default;
        if (string.IsNullOrWhiteSpace(value)) return false;
        var text = NormalizeDigits(value).Trim().Replace("جنيه", string.Empty, StringComparison.OrdinalIgnoreCase).Replace("egp", string.Empty, StringComparison.OrdinalIgnoreCase).Replace("le", string.Empty, StringComparison.OrdinalIgnoreCase).Replace("£", string.Empty).Trim();
        text = Regex.Replace(text, @"[^0-9,.\-]", string.Empty, RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(100));
        if (text.Length == 0 || text.Contains('-')) return false;
        var lastDot = text.LastIndexOf('.');
        var lastComma = text.LastIndexOf(',');
        if (lastComma >= 0 && lastDot >= 0) text = lastComma > lastDot ? text.Replace(".", string.Empty).Replace(',', '.') : text.Replace(",", string.Empty);
        else if (lastComma >= 0 && text.Length - lastComma - 1 is not (1 or 2)) text = text.Replace(",", string.Empty);
        else text = text.Replace(',', '.');
        if (!decimal.TryParse(text, NumberStyles.AllowDecimalPoint, CultureInfo.InvariantCulture, out var pounds) || pounds < 0) return false;
        price = Money.FromEgyptianPounds(pounds);
        return true;
    }

    /// <summary>Extracts normalized active ingredients, assigning matching strengths in source order.</summary>
    public static IReadOnlyList<ActiveIngredient> ExtractIngredients(string? value, IReadOnlyList<ParsedStrength>? strengths = null)
    {
        if (string.IsNullOrWhiteSpace(value)) return Array.Empty<ActiveIngredient>();
        var names = Regex.Split(value, @"\s*(?:\+|;|\||\band\b)\s*", RegexOptions.IgnoreCase, TimeSpan.FromMilliseconds(100))
            .Select(Normalize).Where(x => x.Length > 0).Distinct(StringComparer.Ordinal).ToList();
        strengths ??= Array.Empty<ParsedStrength>();
        return names.Select((name, index) => index < strengths.Count
            ? new ActiveIngredient(name, strengths[index].Value, strengths[index].Unit, VerificationStatus.SourceReported)
            : new ActiveIngredient(name, 0, ConcentrationUnit.OTHER, VerificationStatus.SourceReported)).ToList();
    }

    private static string NormalizeDigits(string? value)
    {
        if (string.IsNullOrEmpty(value)) return string.Empty;
        var builder = new StringBuilder(value.Length);
        foreach (var c in value.Normalize(NormalizationForm.FormKC)) builder.Append(c switch { >= '٠' and <= '٩' => (char)('0' + c - '٠'), >= '۰' and <= '۹' => (char)('0' + c - '۰'), _ => c });
        return builder.ToString();
    }

    private static bool Contains(string text, params string[] values) => values.Any(value => text.Contains(value, StringComparison.OrdinalIgnoreCase));
    private static ConcentrationUnit ParseUnit(string value) => Normalize(value) switch { "mg" => ConcentrationUnit.MG, "mcg" or "ug" or "µg" => ConcentrationUnit.MCG, "g" or "gm" or "kg" => ConcentrationUnit.G, "ml" => ConcentrationUnit.ML, "l" => ConcentrationUnit.L, "iu" => ConcentrationUnit.IU, "%" or "percent" => ConcentrationUnit.PERCENT, _ => ConcentrationUnit.OTHER };
    private static string PackageName(string value) => Normalize(value).TrimEnd('.').TrimEnd('s') switch { "tab" or "tablet" => "tablet", "cap" or "capsule" => "capsule", "sachet" => "sachet", "vial" => "vial", "amp" or "ampoule" => "ampoule", "supp" or "suppositorie" => "suppository", "patch" => "patch", "drop" => "drop", "granule" => "granule", "inhaler" => "inhaler", "spray" => "spray", var other => other };
}

/// <summary>An explicitly parsed numeric strength and unit.</summary>
public readonly record struct ParsedStrength(decimal Value, ConcentrationUnit Unit);
