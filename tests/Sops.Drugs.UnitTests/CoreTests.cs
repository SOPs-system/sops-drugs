using Sops.Drugs;
using Xunit;

namespace Sops.Drugs.UnitTests;
public sealed class CoreTests
{
    [Fact]
    public void Normalization_IsDeterministic()
    {
        Assert.Equal(
            "panadol extra 24 f.c. tabs.",
            DrugName.Normalize("PANADOL EXTRA 24 F.C. TABS."));
        Assert.Equal(
            DrugName.Normalize("panadol extra 24 f.c. tabs."),
            DrugName.Normalize("Panadol EXTRA 24 F.C. TABS."));
    }
    [Fact] public void Barcode_ValidatesCheckDigit() => Assert.True(Barcode.IsValid("6222010610640"));
    [Fact] public void SideName_AcceptsHistoricalGrammar() => Assert.True(DrugName.TryParseSideName("10 mg / 160 mg / 20 tablet", out _));
    [Fact] public void Money_UsesPiastres() => Assert.Equal(10550, Money.FromEgyptianPounds(105.50m).Piastres);
}
