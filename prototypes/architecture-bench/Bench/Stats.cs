using System.Data.Common;
using System.Diagnostics;
using System.Globalization;
using System.Security.Cryptography;
using System.Text;

namespace Bench;

/// <summary>Collects samples and appends one summary line and one raw line per measurement.</summary>
public sealed class Recorder(string directory, string run)
{
    readonly Lock gate = new();
    const string Header = "run,engine,data,design,operation,variant,n,min_ms,p50_ms,p95_ms,p99_ms,max_ms,note";

    public void Add(string engine, string data, string design, string operation, string variant,
        IReadOnlyList<double> ms, string note = "")
    {
        var sorted = ms.Order().ToArray();
        string F(double v) => v.ToString("0.###", CultureInfo.InvariantCulture);
        string key = string.Join(',', run, engine, data, design, operation, variant);
        string line = string.Join(',', key, sorted.Length, F(sorted[0]), F(Percentile(sorted, 50)),
            F(Percentile(sorted, 95)), F(Percentile(sorted, 99)), F(sorted[^1]), note.Replace(',', ';'));
        lock (gate)
        {
            Append("summary.csv", Header, line);
            Append("raw.csv", "run,engine,data,design,operation,variant,ms", key + "," + string.Join(' ', ms.Select(F)));
            Console.WriteLine(line);
        }
    }

    void Append(string file, string header, string line)
    {
        Directory.CreateDirectory(directory);
        string path = Path.Combine(directory, file);
        if (!File.Exists(path)) File.WriteAllText(path, header + "\n");
        File.AppendAllText(path, line + "\n");
    }

    /// <summary>Within a run, every engine and both designs must have returned the same rows for the same question.</summary>
    public static bool SameAnswers(string directory)
    {
        var groups = File.ReadLines(Path.Combine(directory, "summary.csv")).Skip(1).Select(l => l.Split(','))
            .Where(f => f[12].Contains("digest=")).GroupBy(f => (Run: f[0], Data: f[2], Operation: f[4])).ToArray();
        var different = groups.Where(g => g.Select(f => f[12]).Distinct().Count() > 1).ToArray();
        foreach (var g in different) Console.WriteLine($"DIFFERENT {g.Key}: {string.Join(" / ", g.Select(f => $"{f[1]} {f[3]} {f[12]}"))}");
        Console.WriteLine($"{groups.Length} questions compared over {groups.Sum(g => g.Count())} measurements, {different.Length} with different answers");
        return different.Length == 0;
    }

    /// <summary>Nearest-rank percentile.</summary>
    public static double Percentile(double[] sorted, double p) =>
        sorted[Math.Clamp((int)Math.Ceiling(p / 100 * sorted.Length) - 1, 0, sorted.Length - 1)];

    public static double Time(Action action)
    {
        long start = Stopwatch.GetTimestamp();
        action();
        return Stopwatch.GetElapsedTime(start).TotalMilliseconds;
    }
}

/// <summary>Order-sensitive digest of result rows, so that engines can be compared value by value.</summary>
public static class Digest
{
    public static string Of(IEnumerable<object[]> rows)
    {
        using var hash = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
        foreach (var row in rows)
            hash.AppendData(Encoding.UTF8.GetBytes(string.Join('|', row.Select(Text)) + "\n"));
        return Convert.ToHexString(hash.GetHashAndReset())[..12];
    }

    static string Text(object value) => value switch
    {
        null or DBNull => "",
        DateTime d => d.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture),
        DateOnly d => d.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture),
        decimal or int or long or short => Convert.ToDecimal(value).ToString("0.############", CultureInfo.InvariantCulture),
        string s => s.TrimEnd(),
        _ => Convert.ToString(value, CultureInfo.InvariantCulture)!,
    };
}

/// <summary>SplitMix64: the same seed gives the same data on every machine and .NET version.</summary>
public sealed class Rng(ulong seed)
{
    ulong state = seed;

    public ulong Next()
    {
        ulong z = state += 0x9E3779B97F4A7C15;
        z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9;
        z = (z ^ (z >> 27)) * 0x94D049BB133111EB;
        return z ^ (z >> 31);
    }

    public double Unit() => (Next() >> 11) / (double)(1UL << 53);
    public int Below(int n) => (int)(Next() % (ulong)n);
    public int Between(int low, int high) => low + Below(high - low + 1);
    /// <summary>1..n with small numbers favoured; a higher power means a stronger skew.</summary>
    public int Skewed(int n, double power) => 1 + (int)(n * Math.Pow(Unit(), power));
}
