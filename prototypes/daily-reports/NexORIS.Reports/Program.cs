using NexORIS.Reports;

if (args is not [("pdf" or "demo") and var command, var folder, .. var rest] || rest.Length > 1)
{
    Console.Error.WriteLine("Use: pdf <folder> [profile]   writes one PDF of every report\n     demo <folder> [profile]  plays four days of sending to a test mailbox on this computer");
    return 2;
}
Directory.CreateDirectory(folder);
var brand = Setup.Brand(rest is [var profile] ? profile : "numanovic");
using var paper = new Paper(brand, Setup.Assets);
if (command == "demo")
{
    Demo.Play(folder, brand, paper);
    return 0;
}
var day = new DateOnly(2026, 12, 23);
var shops = new DemoSource().Read(day);
foreach (var report in Enum.GetValues<ReportKind>().SelectMany(kind => Reports.Create(kind, day, shops)))
    File.WriteAllBytes(Path.Combine(folder, report.FileName + ".pdf"), paper.Pdf(report, new(2026, 12, 23, 20, 30, 0, TimeSpan.FromHours(1)), Setup.Sample));
return 0;
