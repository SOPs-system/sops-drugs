using System.Text.Json.Serialization;

namespace Sops.Drugs.Contracts.V1;
public sealed class SopExportDocument
{
    [JsonPropertyName("format")] public string Format { get; init; } = "sop-database-export";
    [JsonPropertyName("version")] public int Version { get; init; } = 1;
    [JsonPropertyName("exportedAtUtc")] public string ExportedAtUtc { get; init; } = "";
    [JsonPropertyName("exportedBy")] public string ExportedBy { get; init; } = "Sops.Drugs";
    [JsonPropertyName("tables")] public SopExportTables Tables { get; init; } = new();
}
public sealed class SopExportTables { [JsonPropertyName("categories")] public List<CategoryExportDto> Categories { get; init; } = []; [JsonPropertyName("drugs")] public List<DrugExportDto> Drugs { get; init; } = []; }
public sealed class CategoryExportDto
{
    [JsonPropertyName("id")] public Guid Id { get; init; }
    [JsonPropertyName("name_en")] public string NameEn { get; init; } = "";
    [JsonPropertyName("name_ar")] public string NameAr { get; init; } = "";
    [JsonPropertyName("parent_id")] public Guid? ParentId { get; init; }
    [JsonPropertyName("created_at_utc")] public string CreatedAtUtc { get; init; } = "";
    [JsonPropertyName("updated_at_utc")] public string UpdatedAtUtc { get; init; } = "";
}
public sealed class ActiveIngredientExportDto { [JsonPropertyName("name")] public string Name { get; init; } = ""; [JsonPropertyName("concentration")] public decimal Concentration { get; init; } [JsonPropertyName("unit")] public string Unit { get; init; } = "OTHER"; }
public sealed class DrugPackageExportDto { [JsonPropertyName("name")] public string Name { get; init; } = ""; [JsonPropertyName("type")] public string Type { get; init; } = ""; [JsonPropertyName("amountInPack")] public int AmountInPack { get; init; } }
public sealed class DrugExportDto
{
    [JsonPropertyName("id")] public Guid Id { get; init; }
    [JsonPropertyName("name_en")] public string NameEn { get; init; } = "";
    [JsonPropertyName("name_ar")] public string NameAr { get; init; } = "";
    [JsonPropertyName("generic_names_json")] public List<string> GenericNamesJson { get; init; } = [];
    [JsonPropertyName("side_name")] [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)] public string? SideName { get; init; }
    [JsonPropertyName("company")] [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)] public string? Company { get; init; }
    [JsonPropertyName("barcode")] [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)] public string? Barcode { get; init; }
    [JsonPropertyName("dosage_form")] public string DosageForm { get; init; } = "OTHER";
    [JsonPropertyName("storage_type")] public string StorageType { get; init; } = "NORMAL";
    [JsonPropertyName("category_id")] public Guid? CategoryId { get; init; }
    [JsonPropertyName("active_ingredients_json")] public List<ActiveIngredientExportDto> ActiveIngredientsJson { get; init; } = [];
    [JsonPropertyName("packages_json")] public List<DrugPackageExportDto> PackagesJson { get; init; } = [];
    [JsonPropertyName("requires_rx")] public bool RequiresRx { get; init; }
    [JsonPropertyName("price")] public long Price { get; init; }
    [JsonPropertyName("created_at_utc")] public string CreatedAtUtc { get; init; } = "";
    [JsonPropertyName("updated_at_utc")] public string UpdatedAtUtc { get; init; } = "";
}
