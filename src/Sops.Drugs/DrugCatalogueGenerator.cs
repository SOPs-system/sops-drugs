using System.Diagnostics;
using System.Globalization;
using System.Security.Cryptography;
using System.Text;

namespace Sops.Drugs;

/// <summary>Builds and exports deterministic pharmaceutical catalogues from source snapshots.</summary>
public sealed class DrugCatalogueGenerator : IDrugCatalogueGenerator
{
    private readonly CatalogueExporter exporter = new();

    /// <summary>Creates a generator without requiring a dependency-injection container.</summary>
    public DrugCatalogueGenerator() { }

    /// <inheritdoc />
    public async Task<DrugGenerationResult> GenerateAsync(DrugGenerationRequest request, CancellationToken cancellationToken = default)
    {
        ArgumentNullException.ThrowIfNull(request);
        using var linked = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken, request.CancellationToken);
        var token = linked.Token;
        token.ThrowIfCancellationRequested();
        var clock = (request.ClockUtc ?? DateTime.UtcNow).ToUniversalTime();
        var stopwatch = Stopwatch.StartNew();
        var sourceReader = new CsvSourceReader();
        var rows = new List<(CsvSourceRow Row, string Source)>();
        if (!string.IsNullOrWhiteSpace(request.PrimaryCsvPath))
            rows.AddRange(sourceReader.Read(request.PrimaryCsvPath, token).Select(row => (row, "primary")));
        if (!string.IsNullOrWhiteSpace(request.SecondaryCsvPath))
            rows.AddRange(sourceReader.Read(request.SecondaryCsvPath, token).Select(row => (row, "secondary")));
        if (rows.Count == 0) throw new DrugConfigurationException("At least one CSV source path is required.");

        var mergedRows = rows
            .GroupBy(x => PharmaceuticalParser.Normalize(x.Row.Get("name", "commercial_name_en")), StringComparer.Ordinal)
            .Where(group => group.Key.Length > 0)
            .Select(group => group.OrderBy(x => x.Source == "primary" ? 0 : 1).First())
            .ToList();
        var categories = BuildCategories(mergedRows.Select(x => x.Row.Get("description", "drug_class")));
        var categoryByName = categories.ToDictionary(x => x.NameEn, StringComparer.Ordinal);
        var drugs = new List<Drug>();
        var issues = new List<ReviewIssue>();
        var seen = new HashSet<Guid>();
        foreach (var item in mergedRows)
        {
            token.ThrowIfCancellationRequested();
            var row = item.Row;
            var originalName = row.Get("name", "commercial_name_en");
            var normalizedName = PharmaceuticalParser.Normalize(originalName);
            if (normalizedName.Length == 0)
            {
                issues.Add(new ReviewIssue("MISSING_NAME", ReviewSeverity.ERROR, null, "name_en", "Source row has no English trade name.", item.Source));
                continue;
            }
            var name = BaseName(normalizedName);
            var arabic = PharmaceuticalParser.Normalize(row.Get("arabic", "commercial_name_ar"));
            if (arabic.Length == 0) arabic = name;
            var route = row.Get("route");
            var strengths = PharmaceuticalParser.ParseStrengths(normalizedName);
            var form = PharmaceuticalParser.ParseDosageForm(normalizedName, route);
            var packages = PharmaceuticalParser.ParsePackages(normalizedName, row.Get("units"));
            var ingredients = PharmaceuticalParser.ExtractIngredients(row.Get("active", "scientific_name"), strengths);
            var company = PharmaceuticalParser.Normalize(row.Get("company", "manufacturer"));
            var categoryName = PharmaceuticalParser.Normalize(row.Get("description", "drug_class"));
            categoryByName.TryGetValue(categoryName, out var category);
            var id = StableGuid("sops:drug-" + Slug(normalizedName) + "\n" + company);
            while (!seen.Add(id)) id = StableGuid(id + "-duplicate");
            var barcodeText = row.Get("barcode");
            var barcode = Barcode.IsValid(barcodeText) ? barcodeText : null;
            var sideName = BuildSideName(strengths, packages);
            var price = PharmaceuticalParser.TryParsePrice(row.Get("price", "price_egp", "oldprice"), out var money) ? money.Piastres : 0;
            var requiresRx = RequiresPrescription(categoryName, form);
            var storage = ClassifyStorage(name, ingredients, form);
            var drug = new Drug
            {
                Id = id, NameEn = name, NameAr = arabic, GenericNames = ingredients.Select(x => x.Name).Distinct(StringComparer.Ordinal).ToArray(),
                SideName = sideName, Company = string.IsNullOrWhiteSpace(company) ? null : company, Barcode = barcode,
                DosageForm = form, StorageType = storage, CategoryId = category?.Id, ActiveIngredients = ingredients, Packages = packages,
                RequiresRx = requiresRx, Price = price, CreatedAtUtc = clock, UpdatedAtUtc = clock
            };
            drugs.Add(drug);
            if (strengths.Count == 0) issues.Add(new ReviewIssue("UNKNOWN_STRENGTH", ReviewSeverity.WARNING, id, "active_ingredients_json", "No explicit concentration was found in the trade name.", originalName));
            if (packages.Count == 0) issues.Add(new ReviewIssue("PACKAGE_COUNT_UNKNOWN", ReviewSeverity.WARNING, id, "packages_json", "No countable package quantity was found.", originalName));
            if (price == 0) issues.Add(new ReviewIssue("MISSING_PRICE", ReviewSeverity.WARNING, id, "price", "No positive source price was found.", row.Get("price", "price_egp", "oldprice")));
            if (barcodeText is not null && barcode is null) issues.Add(new ReviewIssue("INVALID_GTIN", ReviewSeverity.WARNING, id, "barcode", "Source barcode failed GTIN length or check-digit validation.", barcodeText));
            if (storage == StorageType.REFRIGERATOR) issues.Add(new ReviewIssue("STORAGE_TYPE_UNVERIFIED", ReviewSeverity.WARNING, id, "storage_type", "Refrigerator storage was inferred from product text, not product-specific approved evidence.", name, VerificationStatus: VerificationStatus.Inferred));
            if (form == DosageForm.OTHER) issues.Add(new ReviewIssue("DOSAGE_FORM_INFERRED", ReviewSeverity.INFO, id, "dosage_form", "Dosage form could not be identified from the supplied name and route.", originalName));
        }
        var duplicateBarcodes = drugs.Where(x => !string.IsNullOrWhiteSpace(x.Barcode)).GroupBy(x => x.Barcode!, StringComparer.Ordinal).Where(x => x.Count() > 1);
        foreach (var group in duplicateBarcodes)
        {
            var keep = group.OrderBy(x => x.Id).First();
            foreach (var duplicate in group.Where(x => x.Id != keep.Id))
            {
                var index = drugs.FindIndex(x => x.Id == duplicate.Id);
                drugs[index] = duplicate with { Barcode = null };
                issues.Add(new ReviewIssue("BARCODE_CONFLICT", ReviewSeverity.WARNING, duplicate.Id, "barcode", $"Barcode {group.Key} appeared on multiple products; retained only on the deterministic owner.", group.Key, VerificationStatus: VerificationStatus.Conflicting));
            }
        }
        drugs = drugs.OrderBy(x => x.NameEn, StringComparer.Ordinal).ThenBy(x => x.SideName, StringComparer.Ordinal).ThenBy(x => x.Id).ToList();
        stopwatch.Stop();
        var catalogue = new Catalogue(drugs, categories);
        var result = new DrugGenerationResult
        {
            Catalogue = catalogue,
            ReviewIssues = issues,
            Statistics = new GenerationStatistics(drugs.Count, categories.Count, drugs.Count(x => x.Barcode is not null), drugs.Count(x => x.SideName is not null), drugs.Count(x => x.StorageType == StorageType.REFRIGERATOR), stopwatch.Elapsed)
        };
        if (request.StrictPublication && issues.Any(x => x.Severity is ReviewSeverity.ERROR or ReviewSeverity.CRITICAL))
            throw new CatalogueValidationException("Strict publication rejected the catalogue because blocking review issues were found.");
        return await Task.FromResult(result).ConfigureAwait(false);
    }

    /// <inheritdoc />
    public Task ExportAsync(DrugGenerationResult result, DrugExportOptions options, CancellationToken cancellationToken = default) => exporter.ExportAsync(result, options, cancellationToken);

    private static List<DrugCategory> BuildCategories(IEnumerable<string?> sourceValues)
    {
        var categories = new List<DrugCategory>();
        var index = new Dictionary<string, Guid>(StringComparer.Ordinal);
        foreach (var value in sourceValues.Select(PharmaceuticalParser.Normalize).Where(x => x.Length > 0).Distinct(StringComparer.Ordinal).OrderBy(x => x, StringComparer.Ordinal))
        {
            var parts = value.Split('.', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries);
            if (parts.Length == 0) continue;
            var parentName = PharmaceuticalParser.Normalize(parts[0]);
            if (!index.TryGetValue(parentName, out var parentId))
            {
                parentId = StableGuid("sops:cat-" + Slug(parentName)); index[parentName] = parentId;
                categories.Add(new DrugCategory(parentId, parentName, parentName, null));
            }
            if (parts.Length > 1)
            {
                var childName = PharmaceuticalParser.Normalize(string.Join(' ', parts));
                if (!index.ContainsKey(childName)) { var childId = StableGuid("sops:cat-" + Slug(childName)); index[childName] = childId; categories.Add(new DrugCategory(childId, childName, childName, parentId)); }
            }
        }
        return categories.OrderBy(x => x.NameEn, StringComparer.Ordinal).ToList();
    }

    private static string? BuildSideName(IReadOnlyList<ParsedStrength> strengths, IReadOnlyList<DrugPackage> packages)
    {
        var parts = strengths.Select(x => FormatStrength(x)).Concat(packages.Select(x => $"{x.AmountInPack} {x.Name}"));
        var value = string.Join(" / ", parts);
        return value.Length > 0 && SideName.TryParse(value, out var side) ? side.Value : null;
    }

    private static string FormatStrength(ParsedStrength value) => $"{value.Value.ToString("0.####", CultureInfo.InvariantCulture)} {value.Unit.ToString().ToLowerInvariant()}";
    private static bool RequiresPrescription(string category, DosageForm form) => form is DosageForm.VIAL or DosageForm.AMPOULE || new[] { "antibiotic", "penicillin", "cephalosporin", "antidepress", "insulin", "hormone", "antiviral", "opioid", "vaccine", "anticoagul", "hypertens", "diabet" }.Any(category.Contains);
    private static StorageType ClassifyStorage(string name, IReadOnlyList<ActiveIngredient> ingredients, DosageForm form) => form is DosageForm.TABLET or DosageForm.TABLET_FC or DosageForm.CAPSULE or DosageForm.SYRUP or DosageForm.CREAM ? StorageType.NORMAL : new[] { name, string.Join(' ', ingredients.Select(x => x.Name)) }.Any(x => x.Contains("insulin", StringComparison.OrdinalIgnoreCase) || x.Contains("vaccine", StringComparison.OrdinalIgnoreCase) || x.Contains("interferon", StringComparison.OrdinalIgnoreCase)) ? StorageType.REFRIGERATOR : StorageType.NORMAL;
    private static string BaseName(string value) { var match = System.Text.RegularExpressions.Regex.Match(value, @"\d+(?:[.,/]\d+)?\s*(?:mg|mcg|µg|ug|gm|g|kg|ml|l|iu|%|tablet|tab|capsule|cap|sachet|vial|ampoule|amp|strip)", System.Text.RegularExpressions.RegexOptions.IgnoreCase, TimeSpan.FromMilliseconds(100)); return match.Success && match.Index > 0 ? value[..match.Index].Trim(' ', '-', '.', ',') : value; }
    private static string Slug(string value) => System.Text.RegularExpressions.Regex.Replace(value.ToLowerInvariant(), "[^a-z0-9]+", "-").Trim('-') is { Length: > 0 } slug ? slug : "x";
    private static Guid StableGuid(string value) { var hash = SHA256.HashData(Encoding.UTF8.GetBytes(value)); hash[6] = (byte)((hash[6] & 0x0F) | 0x40); hash[8] = (byte)((hash[8] & 0x3F) | 0x80); return new Guid(hash.AsSpan(0, 16)); }
}
