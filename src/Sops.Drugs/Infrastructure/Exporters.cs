using System.Globalization;
using System.Text;
using System.Text.Json;
using Sops.Drugs.Contracts.V1;

namespace Sops.Drugs;

internal static class SopExportMapper
{
    public static SopExportDocument Map(DrugGenerationResult result, DateTime exportedAtUtc)
    {
        var stamp = exportedAtUtc.ToUniversalTime().ToString("yyyy-MM-dd'T'HH:mm:ss'Z'", CultureInfo.InvariantCulture);
        return new SopExportDocument
        {
            ExportedAtUtc = stamp,
            Tables = new SopExportTables
            {
                Categories = result.Catalogue.Categories.Select(c => new CategoryExportDto { Id = c.Id, NameEn = c.NameEn, NameAr = c.NameAr, ParentId = c.ParentId, CreatedAtUtc = stamp, UpdatedAtUtc = stamp }).ToList(),
                Drugs = result.Catalogue.Drugs.Select(d => new DrugExportDto
                {
                    Id = d.Id, NameEn = d.NameEn, NameAr = d.NameAr, GenericNamesJson = d.GenericNames.ToList(), SideName = d.SideName,
                    Company = d.Company, Barcode = d.Barcode, DosageForm = d.DosageForm.ToString(), StorageType = d.StorageType.ToString(), CategoryId = d.CategoryId,
                    ActiveIngredientsJson = d.ActiveIngredients.Select(a => new ActiveIngredientExportDto { Name = a.Name, Concentration = a.Concentration, Unit = a.Unit.ToString() }).ToList(),
                    PackagesJson = d.Packages.Select(p => new DrugPackageExportDto { Name = p.Name, Type = p.Type.ToString(), AmountInPack = p.AmountInPack }).ToList(),
                    RequiresRx = d.RequiresRx, Price = d.Price, CreatedAtUtc = stamp, UpdatedAtUtc = stamp
                }).ToList()
            }
        };
    }
}

internal sealed class CatalogueExporter
{
    private static readonly JsonSerializerOptions JsonOptions = new() { WriteIndented = true, Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping };

    public async Task ExportAsync(DrugGenerationResult result, DrugExportOptions options, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(result); ArgumentNullException.ThrowIfNull(options);
        if (string.IsNullOrWhiteSpace(options.OutputDirectory)) throw new ArgumentException("Output directory is required.", nameof(options));
        if (options.Formats == ExportFormats.None) throw new ArgumentException("At least one export format is required.", nameof(options));
        Directory.CreateDirectory(options.OutputDirectory);
        var timestamp = options.ExportedAtUtc ?? DateTime.UtcNow;
        var document = SopExportMapper.Map(result, timestamp);
        var files = new List<(string Name, string Content)>();
        if (options.Formats.HasFlag(ExportFormats.Json))
        {
            files.Add(("sop-db-export.json", JsonSerializer.Serialize(document, JsonOptions)));
            if (options.SampleSize is > 0) files.Add(("sop-db-export-SAMPLE-" + options.SampleSize.Value + ".json", JsonSerializer.Serialize(Sample(document, options.SampleSize.Value), JsonOptions)));
        }
        if (options.Formats.HasFlag(ExportFormats.Csv))
        {
            files.Add(("categories.csv", CategoriesCsv(document.Tables.Categories)));
            files.Add(("drugs.csv", DrugsCsv(document.Tables.Drugs)));
            if (options.SampleSize is > 0)
            {
                var sample = Sample(document, options.SampleSize.Value);
                files.Add(("categories-SAMPLE-" + options.SampleSize.Value + ".csv", CategoriesCsv(sample.Tables.Categories)));
                files.Add(("drugs-SAMPLE-" + options.SampleSize.Value + ".csv", DrugsCsv(sample.Tables.Drugs)));
            }
        }
        files.Add(("sops-drugs-review.csv", ReviewCsv(result.ReviewIssues)));
        foreach (var file in files) await AtomicWriteAsync(Path.Combine(options.OutputDirectory, file.Name), file.Content, options.Overwrite, cancellationToken).ConfigureAwait(false);
    }

    private static SopExportDocument Sample(SopExportDocument document, int count)
    {
        var drugs = document.Tables.Drugs.Take(Math.Max(0, count)).ToList(); var ids = drugs.Select(d => d.CategoryId).Where(x => x.HasValue).Select(x => x!.Value).ToHashSet();
        var changed = true; while (changed) { changed = false; foreach (var category in document.Tables.Categories.Where(c => ids.Contains(c.Id)).ToList()) if (category.ParentId is Guid p && ids.Add(p)) changed = true; }
        return new SopExportDocument { ExportedAtUtc = document.ExportedAtUtc, ExportedBy = document.ExportedBy, Tables = new SopExportTables { Drugs = drugs, Categories = document.Tables.Categories.Where(c => ids.Contains(c.Id)).ToList() } };
    }

    private static string CategoriesCsv(IEnumerable<CategoryExportDto> rows) => Csv(new[] { "id", "name_en", "name_ar", "parent_id", "created_at_utc", "updated_at_utc" }, rows.Select(c => new[] { c.Id.ToString(), c.NameEn, c.NameAr, c.ParentId?.ToString() ?? "", c.CreatedAtUtc, c.UpdatedAtUtc }));
    private static string DrugsCsv(IEnumerable<DrugExportDto> rows) => Csv(new[] { "id", "name_en", "name_ar", "generic_names_json", "side_name", "company", "barcode", "dosage_form", "storage_type", "category_id", "active_ingredients_json", "packages_json", "requires_rx", "price", "created_at_utc", "updated_at_utc" }, rows.Select(d => new[] { d.Id.ToString(), d.NameEn, d.NameAr, JsonSerializer.Serialize(d.GenericNamesJson), d.SideName ?? "", d.Company ?? "", d.Barcode ?? "", d.DosageForm, d.StorageType, d.CategoryId?.ToString() ?? "", JsonSerializer.Serialize(d.ActiveIngredientsJson), JsonSerializer.Serialize(d.PackagesJson), d.RequiresRx ? "true" : "false", d.Price.ToString(CultureInfo.InvariantCulture), d.CreatedAtUtc, d.UpdatedAtUtc }));
    private static string ReviewCsv(IEnumerable<ReviewIssue> rows) => Csv(new[] { "code", "severity", "drug_id", "field", "message", "source_evidence", "suggested_resolution", "verification_status" }, rows.Select(i => new[] { i.Code, i.Severity.ToString(), i.DrugId?.ToString() ?? "", i.Field, i.Message, i.SourceEvidence ?? "", i.SuggestedResolution ?? "", i.VerificationStatus.ToString() }));
    private static string Csv(IEnumerable<string> headers, IEnumerable<IEnumerable<string>> rows) { var sb = new StringBuilder(); sb.AppendLine(string.Join(',', headers.Select(Escape))); foreach (var row in rows) sb.AppendLine(string.Join(',', row.Select(Escape))); return sb.ToString(); }
    private static string Escape(string value) => value.ContainsAny(',', '"', '\r', '\n') ? '"' + value.Replace("\"", "\"\"") + '"' : value;
    private static async Task AtomicWriteAsync(string path, string content, bool overwrite, CancellationToken cancellationToken) { if (!overwrite && File.Exists(path)) throw new IOException($"Output already exists: {path}"); var temp = path + ".tmp-" + Guid.NewGuid().ToString("N"); try { await File.WriteAllTextAsync(temp, content, new UTF8Encoding(false), cancellationToken).ConfigureAwait(false); File.Move(temp, path, true); } finally { if (File.Exists(temp)) File.Delete(temp); } }
}

internal static class StringExtensions { public static bool ContainsAny(this string value, params char[] chars) => value.IndexOfAny(chars) >= 0; }
