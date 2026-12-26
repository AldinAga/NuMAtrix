using System.Data.Common;

namespace Bench;

/// <summary>ADR-0010: what each layer does with money. Compares rounding results, not only speed.</summary>
public static class Money
{
    public static void Run(Recorder recorder)
    {
        foreach (var engine in Engine.All)
        {
            using var con = engine.Open("s1");
            string from = engine.IsFirebird ? " from rdb$database" : "";
            string Ask(string expression)
            {
                try { return Convert.ToString(Sql.Scalar(con, $"select cast({expression} as varchar(60)){from}"), System.Globalization.CultureInfo.InvariantCulture)!; }
                catch (DbException e) { return "ERROR " + e.Message.Split('\n')[0]; }
            }
            Console.WriteLine($"-- {engine.Name}");
            foreach (string e in new[]
            {
                "cast(2.345 as numeric(18,2))", "cast(-2.345 as numeric(18,2))", "cast(2.335 as numeric(18,2))",
                "cast(10 as numeric(18,4)) / cast(3 as numeric(18,4))", "cast(20 as numeric(18,4)) / cast(3 as numeric(18,4))",
                "cast(2 as numeric(18,2)) / cast(3 as numeric(18,2))", "1 / 3",
                "cast(1234567.8912 as numeric(18,4)) * cast(1.2345 as numeric(18,4))",
                "cast(12345678.1234 as numeric(18,4)) * cast(9876.5432 as numeric(18,4))",
            }) Console.WriteLine($"{engine.Name} | {e} | {Ask(e)}");
        }

        var rng = new Rng(42);
        const int count = 1_000_000;
        int bankers = 0, binary = 0, direction = 0, documents = 0;
        decimal lineSum = 0, exactSum = 0;
        for (int i = 1; i <= count; i++)
        {
            decimal qty = rng.Between(1, 12), price = rng.Between(1000, 9_999_999) / 100m, discount = rng.Between(0, 30);
            decimal exact = qty * price * (100 - discount) / 100;
            decimal net = Generator.Round(exact, 2);
            if (net != Math.Round(exact, 2)) bankers++;
            double d = Math.Round((double)qty * (double)price * (100 - (double)discount) / 100, 2, MidpointRounding.AwayFromZero);
            if (net != (decimal)d) binary++;
            // Same line entered by its price with VAT instead of without.
            decimal gross = Generator.Round(price * 1.2m, 2);
            if (net != Generator.Round(qty * gross * (100 - discount) / 100 / 1.2m, 2)) direction++;
            lineSum += Generator.Round(net * 0.2m, 2);
            exactSum += net;
            if (i % 20 == 0)
            {
                if (lineSum != Generator.Round(exactSum * 0.2m, 2)) documents++;
                lineSum = exactSum = 0;
            }
        }
        Console.WriteLine($"lines={count} half_even_differs={bankers} double_differs={binary} entered_with_vat_differs={direction}");
        Console.WriteLine($"documents_of_20_lines={count / 20} vat_per_line_differs_from_vat_on_total={documents}");

        var values = Enumerable.Range(0, count).Select(_ => (Q: (decimal)rng.Between(1, 12), P: rng.Between(1000, 9_999_999) / 100m)).ToArray();
        var doubles = values.Select(v => (Q: (double)v.Q, P: (double)v.P)).ToArray();
        decimal sink = 0; double sinkD = 0;
        recorder.Add("none", "none", "decimal", "compute-1M-lines", "net-and-vat", [.. Enumerable.Range(0, 30).Select(_ => Recorder.Time(() =>
            { foreach (var (q, p) in values) { decimal n = Generator.Round(q * p * 0.9m, 2); sink += n + Generator.Round(n * 0.2m, 2); } }))]);
        recorder.Add("none", "none", "double", "compute-1M-lines", "net-and-vat", [.. Enumerable.Range(0, 30).Select(_ => Recorder.Time(() =>
            { foreach (var (q, p) in doubles) { double n = Math.Round(q * p * 0.9, 2, MidpointRounding.AwayFromZero); sinkD += n + Math.Round(n * 0.2, 2, MidpointRounding.AwayFromZero); } }))]);
        Console.WriteLine($"30 totals: decimal {sink} double {sinkD:R}");
    }
}
