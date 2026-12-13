using System;
using Microsoft.AnalysisServices.Tabular;
class P {
  static int Main(string[] a) {
    try {
      var db = TmdlSerializer.DeserializeDatabaseFromFolder(a[0]);
      var m = db.Model;
      Console.WriteLine($"PARSED OK: database={db.Name} compat={db.CompatibilityLevel} culture={m.Culture}");
      foreach (var t in m.Tables) {
        Console.WriteLine($"  table {t.Name}: {t.Columns.Count} columns, {t.Measures.Count} measures, {t.Partitions.Count} partition(s)");
        foreach (var me in t.Measures) Console.WriteLine($"     measure [{me.Name}] fmt={me.FormatString} :: {me.Expression.Replace("\n"," ").Replace("\r","").Substring(0, Math.Min(70, me.Expression.Replace("\n"," ").Length))}");
      }
      foreach (var r in m.Relationships) { var sr = (SingleColumnRelationship)r; Console.WriteLine($"  relationship {sr.FromTable.Name}[{sr.FromColumn.Name}] -> {sr.ToTable.Name}[{sr.ToColumn.Name}] card={sr.FromCardinality}:{sr.ToCardinality} dir={sr.CrossFilteringBehavior} active={sr.IsActive}"); }
      foreach (var e in m.Expressions) Console.WriteLine($"  expression {e.Name} = {e.Expression.Substring(0, Math.Min(60, e.Expression.Length))}...");
      var vr = m.Tables.Find("dim_date");
      Console.WriteLine($"  dim_date dataCategory={vr.DataCategory}");
      return 0;
    } catch (Exception ex) { Console.WriteLine("PARSE FAILED: " + ex.GetType().Name + ": " + ex.Message); return 1; }
  }
}
