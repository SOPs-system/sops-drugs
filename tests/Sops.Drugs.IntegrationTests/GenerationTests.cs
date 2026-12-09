using Sops.Drugs;
using Xunit;

namespace Sops.Drugs.IntegrationTests;
public sealed class GenerationTests
{
    [Fact]
    public async Task Generator_RejectsMissingInput()
    {
        var generator = new DrugCatalogueGenerator();

        await Assert.ThrowsAsync<SourceReadException>(() => generator.GenerateAsync(
            new DrugGenerationRequest { PrimaryCsvPath = "missing.csv" },
            TestContext.Current.CancellationToken));
    }
}
