using System.Text.Json.Nodes;
using NexORIS.Core;

namespace NexORIS.Prototype.Tests;

public class SchemaCheckTests
{
    /// <summary>tools/config/tests runs the same cases with a full JSON Schema implementation.</summary>
    [Fact]
    public void Shared_cases_give_the_expected_result()
    {
        foreach (var item in JsonNode.Parse(File.ReadAllText(Path.Combine(Repo.Root, "tools/config/tests/schema-cases.json")))!.AsArray())
            foreach (var expected in new[] { true, false })
                foreach (var document in item![expected ? "valid" : "invalid"]!.AsArray())
                    Assert.True(SchemaCheck.Check((JsonObject)item["schema"]!, document).Count == 0 == expected, $"{item["name"]}: {document?.ToJsonString() ?? "null"}");
    }

    [Theory]
    [InlineData("""{"format":"email"}""")]
    [InlineData("""{"properties":{"a":{"oneOf":[]}}}""")]
    [InlineData("""{"$defs":{"unused":{"items":{"multipleOf":2}}}}""")]
    public void Unsupported_rule_is_reported_even_when_the_document_does_not_reach_it(string schema) =>
        Assert.Throws<NotSupportedException>(() => SchemaCheck.Check((JsonObject)JsonNode.Parse(schema)!, new JsonObject()));
}
