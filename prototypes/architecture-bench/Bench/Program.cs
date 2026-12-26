using Bench;

string command = args.Length > 0 ? args[0] : "help";
var options = args.Skip(1).Chunk(2).ToDictionary(p => p[0].TrimStart('-'), p => p[1]);
string Option(string name, string fallback) => options.GetValueOrDefault(name, fallback);
int scale = int.Parse(Option("scale", "1"));
var recorder = new Recorder(Option("out", "/opt/bench/results"), Option("run", "trial"));
Engine Selected() => Engine.Get(Option("engine", "pg18"));

switch (command)
{
    case "generate": Loader.Generate(scale); break;
    case "load": Loader.Load(Selected(), scale, recorder); break;
    case "reads": Reads.Run(Selected(), scale, recorder, int.Parse(Option("n", "60")), Option("only", "")); break;
    case "date-index": Reads.DateIndex(Selected(), scale, recorder); break;
    case "cold": Reads.Cold(Selected(), scale, recorder, int.Parse(Option("n", "10")), Option("script", "./engines.sh")); break;
    case "fingerprint": Reads.Fingerprint(Selected(), Option("db", "s1")); break;
    case "documents": Writes.Documents(Selected(), scale, recorder, 30); break;
    case "stock": Writes.StockRefresh(Selected(), recorder); break;
    case "items": Writes.MasterData(Selected(), recorder); break;
    case "numbering": Writes.Numbering(Selected(), recorder, 50); break;
    case "mixed": Writes.Mixed(Selected(), scale, recorder, int.Parse(Option("seconds", "40"))); break;
    case "check":
        var (documents, problems) = Writes.Totals(Selected(), $"s{scale}");
        Console.WriteLine($"{Selected().Name} s{scale}: documents={documents} violated_invariants={problems}");
        return problems == 0 ? 0 : 1;
    case "plans": Reads.Plans(Selected(), scale); break;
    case "compare": return Recorder.SameAnswers(Option("out", "/opt/bench/results")) ? 0 : 1;
    case "calibrate": Arch.CalibrateProxy(recorder); break;
    case "arch": Arch.Run(Selected(), recorder); break;
    case "lost-reply": return Arch.LostReply(Selected()) ? 0 : 1;
    case "backend": Backend.Run(Selected(), Option("db", "s1"), int.Parse(Option("port", "5080"))); break;
    case "money": Money.Run(recorder); break;
    case "feed": Feed.Run(recorder); break;
    default: Console.WriteLine("commands: generate load reads date-index cold fingerprint documents stock items numbering mixed check plans compare calibrate arch lost-reply backend money feed"); break;
}
return 0;
