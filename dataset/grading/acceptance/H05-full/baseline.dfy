method AddOne(m: map<int, int>, k: int) returns (m2: map<int, int>)
{
  var prior := if k in m then m[k] else 0;
  m2 := m[k := prior + 1];
}

method Tally(items: seq<int>) returns (counts: map<int, int>)
{
  counts := map[];
  var i := 0;
  while i < |items|
  {
    counts := AddOne(counts, items[i]);
    i := i + 1;
  }
}

method CountOf(items: seq<int>, k: int) returns (n: int)
{
  var counts := Tally(items);
  n := if k in counts then counts[k] else 0;
}
