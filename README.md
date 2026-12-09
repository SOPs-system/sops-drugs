# Sops.Drugs

`Sops.Drugs` is a standalone .NET 10 library and CLI for extracting Egyptian pharmaceutical product data from source snapshots, normalizing product descriptions, validating GTINs, building deterministic catalogue identities, and exporting the Sop.Server `sop-database-export` v1 contract.

## Build

```powershell
dotnet build src/Sops.Drugs/Sops.Drugs.csproj -c Release
dotnet pack src/Sops.Drugs/Sops.Drugs.csproj -c Release -o artifacts/packages
```

The package does not bundle source datasets. The current implementation uses caller-provided CSV snapshots and never downloads data during library initialization. Restore uses the repository-local `NuGet.Config`, which intentionally allows only nuget.org; private feeds must be configured by the consuming environment rather than committed to this repository.

## Library usage

```csharp
using Sops.Drugs;

var generator = new DrugCatalogueGenerator();
var result = await generator.GenerateAsync(new DrugGenerationRequest
{
    PrimaryCsvPath = "data/eg_drugs.csv",
    SecondaryCsvPath = "data/egyptian-drugs.csv",
    ClockUtc = DateTime.Parse("2026-01-01T00:00:00Z")
});

Console.WriteLine(result.Statistics.Drugs);
await generator.ExportAsync(result, new DrugExportOptions
{
    OutputDirectory = "output",
    Formats = ExportFormats.Both,
    SampleSize = 50
});
```

## CLI

```powershell
dotnet run --project src/Sops.Drugs.Cli -- build `
  --primary data/eg_drugs.csv `
  --secondary data/egyptian-drugs.csv `
  --output output `
  --format both `
  --sample-size 50
```

## Data quality

The generated catalogue preserves review issues for missing prices, unknown strengths, invalid GTINs, duplicate barcodes, inferred dosage forms, and inferred storage. Heuristic results are not clinical verification. The package exports only the exact v1 fields accepted by the stated Sop.Server contract; provenance and review data stay in separate reports.

## Current fixture run

Using the checked-out source snapshots on 2026-12-09, the implementation generated 40,005 deduplicated records and 3,097 categories. It generated a valid v1 envelope, 40,005 unique IDs, and 10,430 unique non-empty barcodes. These counts are source-version-dependent and are not production-quality claims.
