namespace NexORIS.Core;

public enum RegulatoryCapability { Fiscalization, ElectronicInvoicing, Vat, StatutoryAccounting, Payroll, ConsumerProtection }

/// <summary>Everything that is true for one country only. Production adapters follow ADR-0009.</summary>
public interface IJurisdictionPack
{
    string Country { get; }
    IReadOnlySet<RegulatoryCapability> Capabilities { get; }
}

public sealed class JurisdictionNotSupportedException(string message) : Exception(message);

public sealed class Jurisdictions(IEnumerable<IJurisdictionPack> packs)
{
    private readonly Dictionary<string, IJurisdictionPack> _packs = packs.ToDictionary(p => p.Country);

    /// <summary>No fallback to another country: a missing rule stops the operation instead of applying a wrong law.</summary>
    public IJurisdictionPack Require(string country, RegulatoryCapability capability)
    {
        if (!_packs.TryGetValue(country, out var pack))
            throw new JurisdictionNotSupportedException($"No regulatory pack for {country}");
        return pack.Capabilities.Contains(capability)
            ? pack
            : throw new JurisdictionNotSupportedException($"The pack for {country} does not provide {capability}");
    }
}
