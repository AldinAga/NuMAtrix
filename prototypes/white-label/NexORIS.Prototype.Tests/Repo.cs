using System.Text.Json.Nodes;
using NexORIS.Core;

namespace NexORIS.Prototype.Tests;

internal static class Repo
{
    public static readonly string Root = Find();
    public static string Assets => Path.Combine(Root, "assets/branding");

    public static JsonObject Json(string path) => (JsonObject)JsonNode.Parse(File.ReadAllText(Path.Combine(Root, path)))!;
    public static PermissionCatalog Permissions => PermissionCatalog.Load(Path.Combine(Root, "config/defaults/permissions.json"));
    public static JsonObject BrandDefaults => Json("config/defaults/branding.json");
    public static JsonObject Numatrix => Json("config/company-profiles/numanovic/branding.json");

    private static string Find()
    {
        var folder = new DirectoryInfo(AppContext.BaseDirectory);
        while (!File.Exists(Path.Combine(folder.FullName, "AGENTS.md")))
            folder = folder.Parent ?? throw new InvalidOperationException("Repository root not found");
        return folder.FullName;
    }
}

public sealed class TempFolder : IDisposable
{
    public string Path { get; } = Directory.CreateTempSubdirectory("nexoris-").FullName;
    public string File(string name) => System.IO.Path.Combine(Path, name);
    public void Dispose() => Directory.Delete(Path, recursive: true);
}
