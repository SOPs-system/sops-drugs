namespace Sops.Drugs;
public class SopsDrugsException : Exception { public SopsDrugsException(string message, Exception? inner = null) : base(message, inner) { } }
public sealed class DrugConfigurationException : SopsDrugsException { public DrugConfigurationException(string message) : base(message) { } }
public sealed class SourceReadException : SopsDrugsException { public SourceReadException(string message, Exception? inner = null) : base(message, inner) { } }
public sealed class SourceSchemaException : SopsDrugsException { public SourceSchemaException(string message) : base(message) { } }
public sealed class CatalogueValidationException : SopsDrugsException { public CatalogueValidationException(string message) : base(message) { } }
public sealed class DrugExportException : SopsDrugsException { public DrugExportException(string message, Exception? inner = null) : base(message, inner) { } }
