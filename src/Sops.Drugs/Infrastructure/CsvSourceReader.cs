using System.Collections.ObjectModel;
using System.Text;

namespace Sops.Drugs;

/// <summary>A source row with case-insensitive header lookup.</summary>
public sealed class CsvSourceRow
{
    private readonly IReadOnlyDictionary<string, string> values;
    internal CsvSourceRow(IReadOnlyDictionary<string, string> values, int lineNumber) { this.values = values; LineNumber = lineNumber; }
    public int LineNumber { get; }
    public string? Get(params string[] headers)
    {
        foreach (var header in headers)
            if (values.TryGetValue(header, out var value) && !string.IsNullOrWhiteSpace(value)) return value.Trim();
        return null;
    }
    public IReadOnlyDictionary<string, string> Values => values;
}

/// <summary>Tolerant RFC 4180 reader for the currently published drug source snapshots.</summary>
public sealed class CsvSourceReader
{
    private static readonly string[][] RequiredHeaderGroups =
    [
        ["name", "commercial_name_en"],
        ["arabic", "commercial_name_ar"],
        ["active", "scientific_name"]
    ];

    public IEnumerable<CsvSourceRow> Read(string path, CancellationToken cancellationToken = default)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(path);
        if (!File.Exists(path)) throw new SourceReadException($"CSV source does not exist: {path}");
        try
        {
            using var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read, 64 * 1024, FileOptions.SequentialScan);
            using var reader = new StreamReader(stream, Encoding.UTF8, detectEncodingFromByteOrderMarks: true);
            return Read(reader, cancellationToken).ToList();
        }
        catch (SourceSchemaException) { throw; }
        catch (SourceReadException) { throw; }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or DecoderFallbackException)
        { throw new SourceReadException($"Unable to read CSV source: {path}", ex); }
    }

    public IEnumerable<CsvSourceRow> Read(TextReader reader, CancellationToken cancellationToken = default)
    {
        ArgumentNullException.ThrowIfNull(reader);
        using var enumerator = Records(reader, cancellationToken).GetEnumerator();
        if (!enumerator.MoveNext()) throw new SourceSchemaException("CSV source is empty.");
        var headers = enumerator.Current.Select((header, index) => (Key: NormalizeHeader(header), Index: index)).ToArray();
        if (headers.Any(h => h.Key.Length == 0)) throw new SourceSchemaException("CSV source contains an empty header.");
        if (headers.GroupBy(h => h.Key, StringComparer.Ordinal).Any(g => g.Count() > 1)) throw new SourceSchemaException("CSV source contains duplicate headers.");
        foreach (var group in RequiredHeaderGroups)
            if (!group.Any(candidate => headers.Any(h => h.Key == candidate))) throw new SourceSchemaException($"CSV source is missing one of: {string.Join(", ", group)}.");
        while (enumerator.MoveNext())
        {
            cancellationToken.ThrowIfCancellationRequested();
            var fields = enumerator.Current;
            if (fields.Count == 1 && string.IsNullOrWhiteSpace(fields[0])) continue;
            var values = new Dictionary<string, string>(StringComparer.Ordinal);
            foreach (var header in headers) values[header.Key] = header.Index < fields.Count ? fields[header.Index] : string.Empty;
            yield return new CsvSourceRow(new ReadOnlyDictionary<string, string>(values), enumerator.Current.CurrentLineNumber);
        }
    }

    private static IEnumerable<CsvRecord> Records(TextReader reader, CancellationToken cancellationToken)
    {
        var fields = new List<string>();
        var field = new StringBuilder();
        var inQuotes = false;
        var line = 1;
        var recordLine = 1;
        while (true)
        {
            cancellationToken.ThrowIfCancellationRequested();
            var next = reader.Read();
            if (next < 0)
            {
                if (inQuotes) throw new SourceSchemaException($"CSV source has an unterminated quoted field starting on line {recordLine}.");
                if (field.Length > 0 || fields.Count > 0) { fields.Add(field.ToString()); yield return new CsvRecord(fields, recordLine); }
                yield break;
            }
            var c = (char)next;
            if (inQuotes)
            {
                if (c == '"')
                {
                    if (reader.Peek() == '"') { reader.Read(); field.Append('"'); }
                    else inQuotes = false;
                }
                else { field.Append(c); if (c == '\n') line++; }
                continue;
            }
            if (c == '"' && field.Length == 0) { inQuotes = true; continue; }
            if (c == ',') { fields.Add(field.ToString()); field.Clear(); continue; }
            if (c == '\r' || c == '\n')
            {
                if (c == '\r' && reader.Peek() == '\n') reader.Read();
                fields.Add(field.ToString()); field.Clear(); yield return new CsvRecord(fields, recordLine); fields = new List<string>(); line++; recordLine = line; continue;
            }
            field.Append(c);
        }
    }

    private static string NormalizeHeader(string value) => PharmaceuticalParser.Normalize(value).Replace(" ", "_", StringComparison.Ordinal);
    private sealed class CsvRecord : List<string>
    {
        internal CsvRecord(IEnumerable<string> fields, int lineNumber) : base(fields) => CurrentLineNumber = lineNumber;
        internal int CurrentLineNumber { get; }
    }
}
