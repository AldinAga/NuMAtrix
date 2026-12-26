namespace NexORIS.Core;

public static class SafePath
{
    /// <summary>The full path of a file inside the folder, or null when the name leaves it, is empty, or goes through a link.</summary>
    public static string? Inside(string folder, string name)
    {
        var home = Path.TrimEndingDirectorySeparator(Path.GetFullPath(folder)) + Path.DirectorySeparatorChar;
        // A colon starts a drive or an alternate data stream on Windows.
        if (string.IsNullOrWhiteSpace(name) || name.IndexOfAny(['\\', ':', '\0']) >= 0)
            return null;
        var path = Path.GetFullPath(Path.Combine(home, name));
        if (!path.StartsWith(home, StringComparison.Ordinal) || path.Length == home.Length)
            return null;
        for (var part = path; part.Length > home.Length; part = Path.GetDirectoryName(part)!)
            if (new FileInfo(part).LinkTarget is not null)
                return null;
        return path;
    }
}
