ghost function Lookup(counts: map<int,int>, key: int): int
{ if key in counts then counts[key] else 0 }

method Tally(values: seq<int>) returns (counts: map<int,int>)
  ensures forall key :: Lookup(counts,key) == multiset(values)[key]
  ensures counts.Keys == set i: int | 0 <= i < |values| :: values[i]
{
  counts := map[];
  for i := 0 to |values|
    invariant forall key :: Lookup(counts,key) == multiset(values[..i])[key]
    invariant counts.Keys == set j: int | 0 <= j < i :: values[j]
  {
    var key := values[i];
    var prior := if key in counts then counts[key] else 0;
    counts := counts[key := prior+1];
    assert values[..i+1] == values[..i]+[values[i]];
  }
  assert values[..|values|] == values;
}

method MergeTallies(left: map<int,int>, right: map<int,int>) returns (merged: map<int,int>)
  ensures forall key :: Lookup(merged,key) == Lookup(left,key)+Lookup(right,key)
{
  merged := left;
  var remaining := right.Keys;
  while remaining != {}
    invariant remaining <= right.Keys
    invariant forall key :: Lookup(merged,key) == Lookup(left,key)+(if key in remaining then 0 else Lookup(right,key))
    decreases |remaining|
  {
    var key :| key in remaining;
    var prior := if key in merged then merged[key] else 0;
    merged := merged[key := prior+right[key]];
    remaining := remaining-{key};
  }
}

method PruneZeros(raw: map<int,int>) returns (clean: map<int,int>)
  requires forall key :: key in raw ==> 0 <= raw[key]
  ensures forall key :: Lookup(clean,key) == Lookup(raw,key)
  ensures forall key :: key in clean ==> 0 < clean[key]
{
  clean := map[];
  var remaining := raw.Keys;
  while remaining != {}
    invariant remaining <= raw.Keys
    invariant forall key :: Lookup(clean,key) == (if key in remaining then 0 else Lookup(raw,key))
    invariant forall key :: key in clean ==> 0 < clean[key]
    decreases |remaining|
  {
    var key :| key in remaining;
    if raw[key] != 0 { clean := clean[key := raw[key]]; }
    remaining := remaining-{key};
  }
}

method Histogram(left: seq<int>, right: seq<int>) returns (counts: map<int,int>)
  ensures counts.Keys == set i: int | 0 <= i < |left+right| :: (left+right)[i]
  ensures forall key :: key in counts ==> counts[key] == multiset(left+right)[key]
{
  var a := Tally(left);
  var b := Tally(right);
  var merged := MergeTallies(a,b);
  assert forall key :: Lookup(merged,key) == multiset(left+right)[key];
  forall key | key in merged
    ensures 0 <= merged[key]
  { assert Lookup(merged,key) == multiset(left+right)[key]; }
  counts := PruneZeros(merged);
  forall key
    ensures (key in counts <==> key in left+right)
  {
    assert Lookup(counts,key) == multiset(left+right)[key];
  }
}
