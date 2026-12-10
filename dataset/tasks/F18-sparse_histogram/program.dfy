// reference_candidate.dfy


method Tally(values: seq<int>) returns (counts: map<int, int>)
{
  counts := map[];
  for i: int := 0 to |values|
  {
    var key: int := values[i];
    var prior: int := if key in counts then counts[key] else 0;
    counts := counts[key := prior + 1];
    
  }
  
}

method MergeTallies(left: map<int, int>, right: map<int, int>) returns (merged: map<int, int>)
{
  merged := left;
  var remaining: set<int> := right.Keys;
  while remaining != {}
  {
    var key: int :| key in remaining;
    var prior: int := if key in merged then merged[key] else 0;
    merged := merged[key := prior + right[key]];
    remaining := remaining - {key};
  }
}

method PruneZeros(raw: map<int, int>) returns (clean: map<int, int>)
{
  clean := map[];
  var remaining: set<int> := raw.Keys;
  while remaining != {}
  {
    var key: int :| key in remaining;
    if raw[key] != 0 {
      clean := clean[key := raw[key]];
    }
    remaining := remaining - {key};
  }
}

method Histogram(left: seq<int>, right: seq<int>) returns (counts: map<int, int>)
{
  var a: map<int, int> := Tally(left);
  var b: map<int, int> := Tally(right);
  var merged: map<int, int> := MergeTallies(a, b);
  
  
  counts := PruneZeros(merged);
  
}
