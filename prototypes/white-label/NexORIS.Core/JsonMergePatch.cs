using System.Text.Json.Nodes;

namespace NexORIS.Core;

/// <summary>JSON Merge Patch, RFC 7396: null removes a value, an object is merged, anything else replaces.</summary>
public static class JsonMergePatch
{
    public static JsonObject Apply(JsonObject target, JsonObject? patch)
    {
        var result = (JsonObject)target.DeepClone();
        foreach (var (name, value) in patch ?? [])
        {
            if (value is null)
                result.Remove(name);
            else if (value is JsonObject child)
                result[name] = Apply(result[name] as JsonObject ?? [], child);
            else
                result[name] = value.DeepClone();
        }
        return result;
    }
}
