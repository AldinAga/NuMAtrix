using System.Text.Json.Nodes;
using NexORIS.Branding;

namespace NexORIS.Reports;

/// <summary>Reads brands, fonts and schedules that lie next to the program.</summary>
public static class Setup
{
    public const string Sample = "PRIMER, izmišljeni podaci";
    public static string Assets => Path.Combine(AppContext.BaseDirectory, "assets");

    public static BrandProfile Brand(string profile)
    {
        JsonObject Json(string path) => (JsonObject)JsonNode.Parse(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "config", path)))!;
        return BrandProfile.Compose(Json("defaults/branding.json"), profile == "nexoris" ? null : Json($"company-profiles/{profile}/branding.json"));
    }

    public static ScheduleBook DemoBook => ScheduleBook.Parse(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "demo.schedules.json")));
}
