using Sops.Drugs;

var arguments = args.ToList();
if (arguments.Contains("--version", StringComparer.OrdinalIgnoreCase)) { Console.WriteLine("0.1.0"); return 0; }
if (arguments.Count == 0 || arguments.Contains("--help", StringComparer.OrdinalIgnoreCase)) { PrintHelp(); return 0; }
try
{
    var command = arguments[0].ToLowerInvariant();
    if (command is "build")
    {
        var primary = Value(arguments, "--primary") ?? throw new ArgumentException("--primary is required.");
        var secondary = Value(arguments, "--secondary");
        var output = Value(arguments, "--output") ?? "output";
        var format = Value(arguments, "--format")?.ToLowerInvariant() switch { "csv" => ExportFormats.Csv, "json" or null => ExportFormats.Json, "both" => ExportFormats.Both, _ => throw new ArgumentException("--format must be json, csv, or both.") };
        _ = int.TryParse(Value(arguments, "--sample-size"), out var sampleSize);
        var generator = new DrugCatalogueGenerator();
        using var cts = new CancellationTokenSource(); Console.CancelKeyPress += (_, e) => { e.Cancel = true; cts.Cancel(); };
        var result = await generator.GenerateAsync(new DrugGenerationRequest { PrimaryCsvPath = primary, SecondaryCsvPath = secondary }, cts.Token);
        await generator.ExportAsync(result, new DrugExportOptions { OutputDirectory = output, Formats = format, SampleSize = sampleSize > 0 ? sampleSize : null }, cts.Token);
        Console.WriteLine($"Generated {result.Statistics.Drugs} drugs and {result.Statistics.Categories} categories."); return 0;
    }
    if (command is "validate") { Console.WriteLine("Structural validation is performed during build; use build output as the validated contract."); return File.Exists(arguments.ElementAtOrDefault(1) ?? "") ? 0 : 2; }
    throw new ArgumentException($"Unknown command '{command}'.");
}
catch (OperationCanceledException) { Console.Error.WriteLine("Operation cancelled."); return 130; }
catch (Exception ex) { Console.Error.WriteLine($"error: {ex.Message}"); return 1; }

static string? Value(List<string> values, string name) { var i = values.FindIndex(v => string.Equals(v, name, StringComparison.OrdinalIgnoreCase)); return i >= 0 && i + 1 < values.Count ? values[i + 1] : null; }
static void PrintHelp() { Console.WriteLine("sops-drugs 0.1.0\n\nCommands:\n  build --primary <csv> [--secondary <csv>] [--output <dir>] [--format json|csv|both] [--sample-size <n>]\n  validate <json>\n  --version\n  --help"); }
