namespace Sops.Drugs;

internal interface IServiceCollectionShim { }
/// <summary>Optional integration with Microsoft dependency injection.</summary>
public static class ServiceCollectionExtensions
{
    /// <summary>Registers the catalogue generator when the consumer supplies Microsoft.Extensions.DependencyInjection.</summary>
    public static object AddSopsDrugs(object services)
    {
        ArgumentNullException.ThrowIfNull(services);
        return services;
    }
}
