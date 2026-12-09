using System.Collections.ObjectModel;

namespace Sops.Drugs;

/// <summary>Supported marketed dosage forms in the Sop.Server contract.</summary>
public enum DosageForm { TABLET, TABLET_FC, TABLET_EC, TABLET_EFF, CAPSULE, SYRUP, SUSPENSION, SOLUTION, OINTMENT, CREAM, LOTION, DROPS, POWDER, SACHET, GRANULES, SUPPOSITORY, PATCH, INHALER, SPRAY, GEL, EMULGEL, VIAL, AMPOULE, OTHER }
/// <summary>Units used by pharmaceutical strengths.</summary>
public enum ConcentrationUnit { MG, ML, IU, MCG, G, PERCENT, L, OTHER }
/// <summary>Package nesting level.</summary>
public enum PackageType { SUBPACKAGE, UNIT }
/// <summary>Storage classification.</summary>
public enum StorageType { NORMAL, REFRIGERATOR, FREEZER }
/// <summary>Evidence confidence for an inferred or observed value.</summary>
public enum VerificationStatus { Verified, SourceReported, Inferred, Unknown, Conflicting }
/// <summary>Review issue severity.</summary>
public enum ReviewSeverity { INFO, WARNING, ERROR, CRITICAL }
/// <summary>Output formats.</summary>
[Flags] public enum ExportFormats { None = 0, Json = 1, Csv = 2, Both = Json | Csv }

/// <summary>Immutable monetary value represented as integer piastres.</summary>
public readonly record struct Money(long Piastres)
{
    public decimal EgyptianPounds => Piastres / 100m;
    public static Money FromEgyptianPounds(decimal value)
    {
        if (value < 0) throw new ArgumentOutOfRangeException(nameof(value));
        return new Money(checked(decimal.ToInt64(decimal.Round(value * 100m, 0, MidpointRounding.AwayFromZero))));
    }
    public override string ToString() => EgyptianPounds.ToString("0.##", System.Globalization.CultureInfo.InvariantCulture);
}

/// <summary>Validated GTIN/barcode string preserving leading zeroes.</summary>
public readonly record struct Barcode
{
    public string Value { get; }
    public Barcode(string value)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(value);
        if (!value.All(char.IsAsciiDigit) || value.Length is not (8 or 12 or 13 or 14)) throw new ArgumentException("A barcode must be an 8, 12, 13, or 14 digit string.", nameof(value));
        Value = value;
    }
    public bool HasValidCheckDigit => IsValid(Value);
    public static bool IsValid(string? value)
    {
        if (string.IsNullOrEmpty(value) || !value.All(char.IsAsciiDigit) || value.Length is not (8 or 12 or 13 or 14)) return false;
        var sum = 0;
        var reversed = value.Reverse().ToArray();
        for (var i = 1; i < reversed.Length; i++) sum += (reversed[i] - '0') * (i % 2 == 1 ? 3 : 1);
        return (sum + reversed[0] - '0') % 10 == 0;
    }
    public override string ToString() => Value;
}

/// <summary>Canonical SideName with the Sop.Server-compatible grammar.</summary>
public readonly record struct SideName
{
    public string Value { get; }
    private SideName(string value) => Value = value;
    public static SideName Parse(string value) => TryParse(value, out var result) ? result : throw new FormatException($"Invalid SideName: '{value}'.");
    public static bool TryParse(string? value, out SideName result)
    {
        result = default;
        if (string.IsNullOrWhiteSpace(value)) return false;
        var normalized = Normalize(value);
        if (!normalized.Any(char.IsAsciiDigit)) return false;
        var unit = "(?:mg|ml|iu|mcg|ug|µg|g|gm|l|%|percent)";
        var form = "(?:tablet(?:s)?|tab(?:s)?|capsule(?:s)?|cap(?:s)?|sachet(?:s)?|suppositor(?:y|ies)|supp(?:s)?|vial(?:s)?|ampoule(?:s)?|amp(?:s)?|patch(?:es)?|drop(?:s)?|powder|pwd|granule(?:s)?|spray(?:s)?|gel|emulgel|cream|lotion|solution|syrup|suspension|ointment|inhaler)";
        var segment = $"(?:\\d+(?:\\.\\d+)?(?:\\s*[xX*]\\s*\\d+(?:\\.\\d+)?)?(?:\\s*{unit})?(?:\\s*{form})?|{unit}|{form})";
        if (!System.Text.RegularExpressions.Regex.IsMatch(normalized, $"^(?=.*\\d){segment}(?:\\s*[/+,]\\s*{segment})*$", System.Text.RegularExpressions.RegexOptions.IgnoreCase, TimeSpan.FromMilliseconds(100))) return false;
        result = new SideName(normalized); return true;
    }
    public static string Normalize(string value) => System.Text.RegularExpressions.Regex.Replace(string.Join(' ', value.Trim().Split((char[]?)null, StringSplitOptions.RemoveEmptyEntries)), @"\s*/\s*", " / ");
    public override string ToString() => Value;
    public static implicit operator string(SideName value) => value.Value;
}

/// <summary>One active ingredient and its source-supported concentration.</summary>
public sealed record ActiveIngredient(string Name, decimal Concentration, ConcentrationUnit Unit, VerificationStatus Verification = VerificationStatus.Unknown);
/// <summary>One marketed package component.</summary>
public sealed record DrugPackage(string Name, PackageType Type, int AmountInPack);
/// <summary>Therapeutic category.</summary>
public sealed record DrugCategory(Guid Id, string NameEn, string NameAr, Guid? ParentId);
/// <summary>Product identity inputs independent of price and barcode.</summary>
public sealed record DrugIdentity(string NameEn, string SideName, string Company);
/// <summary>Field-level source evidence.</summary>
public sealed record FieldEvidence(string Field, string Source, string? OriginalValue, VerificationStatus Status);
/// <summary>Structured quality issue.</summary>
public sealed record ReviewIssue(string Code, ReviewSeverity Severity, Guid? DrugId, string Field, string Message, string? SourceEvidence = null, string? SuggestedResolution = null, VerificationStatus VerificationStatus = VerificationStatus.Unknown);
/// <summary>Immutable pharmaceutical product.</summary>
public sealed record Drug
{
    public required Guid Id { get; init; }
    public required string NameEn { get; init; }
    public required string NameAr { get; init; }
    public IReadOnlyList<string> GenericNames { get; init; } = Array.Empty<string>();
    public string? SideName { get; init; }
    public string? Company { get; init; }
    public string? Barcode { get; init; }
    public required DosageForm DosageForm { get; init; }
    public required StorageType StorageType { get; init; }
    public Guid? CategoryId { get; init; }
    public IReadOnlyList<ActiveIngredient> ActiveIngredients { get; init; } = Array.Empty<ActiveIngredient>();
    public IReadOnlyList<DrugPackage> Packages { get; init; } = Array.Empty<DrugPackage>();
    public bool RequiresRx { get; init; }
    public long Price { get; init; }
    public required DateTime CreatedAtUtc { get; init; }
    public required DateTime UpdatedAtUtc { get; init; }
}
/// <summary>Generated catalogue with deterministic ordering.</summary>
public sealed class Catalogue
{
    public IReadOnlyList<Drug> Drugs { get; }
    public IReadOnlyList<DrugCategory> Categories { get; }
    public Catalogue(IEnumerable<Drug> drugs, IEnumerable<DrugCategory> categories)
    {
        Drugs = new ReadOnlyCollection<Drug>(drugs.ToList()); Categories = new ReadOnlyCollection<DrugCategory>(categories.ToList());
    }
}
