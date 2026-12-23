using System.Data.Common;
using Microsoft.AspNetCore.ResponseCompression;

namespace Bench;

/// <summary>Throwaway central backend: plain HTTP/JSON, pooled database connections, one call per user action.</summary>
public static class Backend
{
    public static void Run(Engine engine, string db, int port)
    {
        var builder = WebApplication.CreateSlimBuilder();
        builder.Logging.ClearProviders();
        builder.WebHost.UseUrls($"http://127.0.0.1:{port}");
        builder.Services.AddResponseCompression(o => o.Providers.Add<GzipCompressionProvider>());
        var app = builder.Build();
        app.UseResponseCompression();

        T With<T>(Func<DbConnection, T> work)
        {
            using var con = engine.Open(db, pooling: true);
            return work(con);
        }
        object?[][] Table(string sql, params (string, object)[] args) => With(con =>
        {
            using var tx = Engine.Begin(con);
            object?[][] rows = [.. Sql.Rows(con, sql, tx, args)];
            tx.Commit();
            return rows;
        });

        app.MapGet("/ready", () => Results.Ok());
        app.MapGet("/documents", (int location, DateTime from, DateTime to) => Table(Arch.ListSql, ("loc", location), ("d1", from), ("d2", to)));
        app.MapGet("/documents/{id:long}", (long id) => new { Header = Table(Arch.HeaderSql, ("id", id)), Lines = Table(Arch.LinesSql, ("id", id)) });
        app.MapGet("/quote", (int item, int location) => With(con => Arch.Quote(con, item, location)));
        app.MapPost("/documents", (NewDocument doc) => With(con => Posting.Save(con, doc, engine.HasBatchApi)));
        app.Run();
    }
}
