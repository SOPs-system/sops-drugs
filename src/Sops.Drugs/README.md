# Sops.Drugs

Reusable .NET 10 library for building Egyptian pharmaceutical catalogues from CSV/JSON source snapshots and exporting the Sop.Server `sop-database-export` v1 contract.

```csharp
using Sops.Drugs;

var generator = new DrugCatalogueGenerator();
var result = await generator.GenerateAsync(new DrugGenerationRequest {
    PrimaryCsvPath = "data/eg_drugs.csv",
    SecondaryCsvPath = "data/egyptian-drugs.csv"
});
await generator.ExportAsync(result, new DrugExportOptions { OutputDirectory = "output", Formats = ExportFormats.Both });
```

Source data is not bundled. Inferred pharmaceutical fields are reported as review issues and must not be treated as clinical verification.
