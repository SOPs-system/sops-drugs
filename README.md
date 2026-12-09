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

## Public GitHub repository and package

The source repository is intended to be public at:

- Repository: `https://github.com/SOPs-system/SOPs.Drugs`
- Releases: `https://github.com/SOPs-system/SOPs.Drugs/releases`
- GitHub Packages feed: `https://nuget.pkg.github.com/SOPs-system/index.json`

A version tag such as `v0.1.0` triggers the publishing workflow. After the first successful publish, the repository administrator must set both packages to **Public** in GitHub **Package settings**:

- `Sops.Drugs`
- `Sops.Drugs.Cli`

Once public, import the library from the GitHub NuGet feed:

```xml
<configuration>
  <packageSources>
    <add key="github-sops" value="https://nuget.pkg.github.com/SOPs-system/index.json" />
  </packageSources>
</configuration>
```

```powershell
dotnet add package Sops.Drugs --source github-sops --version 0.1.0
```

Install the public CLI tool with:

```powershell
dotnet tool install --global Sops.Drugs.Cli `
  --add-source "https://nuget.pkg.github.com/SOPs-system/index.json" `
  --version 0.1.0
```

GitHub Packages may still request authentication depending on account and organization policy. If prompted, use a GitHub token with package read access. Never commit that token or a credential-bearing `NuGet.Config`.

## Source repositories and websites used

This implementation was developed against and compared with the following sources:

### Pharmaceutical datasets

- [`mahmoudfalous/eg-drugs`](https://github.com/mahmoudfalous/eg-drugs) — Egyptian drug catalogue source. Its dataset is documented as CC BY 4.0 and requires attribution; its code/tooling is MIT-licensed. The project also documents its public API at [`eg-drugs-api.mahmoudfalous.workers.dev`](https://eg-drugs-api.mahmoudfalous.workers.dev/).
- [`karem505/egyptian-drug-database`](https://github.com/karem505/egyptian-drug-database) — Egyptian drug CSV/JSON source. Its README states that the data is released under CC0-1.0. The project documents the raw data URLs and EDA verification warning.

### Contract and standards references

- [`Sop.Server`](https://github.com/SOPs-system/Sop.Server) — target server ecosystem and export contract context.
- [`JSON Schema`](https://json-schema.org/) — schema vocabulary used by the embedded Sop.Server export schema.
- [`NuGet.org`](https://www.nuget.org/) — public .NET package ecosystem and package conventions.
- [`GitHub Packages`](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-nuget-registry) — public/private NuGet package hosting and publishing workflow.
- [Microsoft .NET documentation](https://learn.microsoft.com/dotnet/) — SDK, class-library, packaging, and CI guidance.

## Data quality

The generated catalogue preserves review issues for missing prices, unknown strengths, invalid GTINs, duplicate barcodes, inferred dosage forms, and inferred storage. Heuristic results are not clinical verification. The package exports only the exact v1 fields accepted by the stated Sop.Server contract; provenance and review data stay in separate reports.

## Current fixture run

Using the checked-out source snapshots on 2026-12-09, the implementation generated 40,005 deduplicated records and 3,097 categories. It generated a valid v1 envelope, 40,005 unique IDs, and 10,430 unique non-empty barcodes. These counts are source-version-dependent and are not production-quality claims.
