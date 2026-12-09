namespace Sops.Drugs;

/// <summary>Generation input and policy settings.</summary>
public sealed class DrugGenerationRequest
{
    public string? PrimaryCsvPath { get; init; }
    public string? SecondaryCsvPath { get; init; }
    public string? PrimaryJsonPath { get; init; }
    public string? SecondaryJsonPath { get; init; }
    public DateTime? ClockUtc { get; init; }
    public bool StrictPublication { get; init; }
    public CancellationToken CancellationToken { get; init; }
}
/// <summary>Export options.</summary>
public sealed class DrugExportOptions
{
    public string OutputDirectory { get; init; } = ".";
    public ExportFormats Formats { get; init; } = ExportFormats.Json;
    public int? SampleSize { get; init; }
    public bool Overwrite { get; init; } = true;
    public DateTime? ExportedAtUtc { get; init; }
}
/// <summary>Generation statistics.</summary>
public sealed record GenerationStatistics(int Drugs, int Categories, int WithBarcode, int WithSideName, int Refrigerated, TimeSpan Duration);
/// <summary>Generation result.</summary>
public sealed class DrugGenerationResult
{
    public required Catalogue Catalogue { get; init; }
    public required GenerationStatistics Statistics { get; init; }
    public required IReadOnlyList<ReviewIssue> ReviewIssues { get; init; }
}
/// <summary>Main catalogue use case.</summary>
public interface IDrugCatalogueGenerator
{
    Task<DrugGenerationResult> GenerateAsync(DrugGenerationRequest request, CancellationToken cancellationToken = default);
    Task ExportAsync(DrugGenerationResult result, DrugExportOptions options, CancellationToken cancellationToken = default);
}
/// <summary>Public deterministic name operations.</summary>
public static class DrugName
{
    public static string Normalize(string? value) => PharmaceuticalParser.Normalize(value);
    public static bool TryParseSideName(string? value, out SideName sideName) => SideName.TryParse(value, out sideName);
}
