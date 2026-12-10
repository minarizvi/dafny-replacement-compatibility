method AddOne(m: map<int, int>, k: int) returns (m2: map<int, int>)
  ensures forall j :: (if j in m2 then m2[j] else 0) == (if j in m then m[j] else 0) + (if j == k then 1 else 0)
{
  var prior := if k in m then m[k] else 0;
  m2 := m[k := prior + 1];
}

method Tally(items: seq<int>) returns (counts: map<int, int>)
  ensures forall j :: (if j in counts then counts[j] else 0) == multiset(items)[j]
{
  counts := map[];
  var i := 0;
  while i < |items|
    invariant 0 <= i <= |items|
    invariant forall j :: (if j in counts then counts[j] else 0) == multiset(items[..i])[j]

  {
    assert items[..i+1] == items[..i] + [items[i]];
    counts := AddOne(counts, items[i]);
    i := i + 1;
  }
  assert items[..|items|] == items;
}

method CountOf(items: seq<int>, k: int) returns (n: int)
  ensures n == multiset(items)[k]
{
  var counts := Tally(items);
  n := if k in counts then counts[k] else 0;
}
