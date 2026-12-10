method NextStop(pos: int, n: int) returns (stop: int)
  requires pos < n
  ensures pos < stop <= n
{
  stop := if pos + 3 <= n then pos + 3 else n;
}

method KeepPositive(xs: seq<int>, start: int, stop: int) returns (part: seq<int>)
  requires 0 <= start <= stop <= |xs|
  ensures forall v :: multiset(part)[v] == (if v > 0 then multiset(xs[start..stop])[v] else 0)
{
  part := [];
  var i := start;
  while i < stop
    invariant start <= i <= stop
    invariant forall v :: multiset(part)[v] == (if v > 0 then multiset(xs[start..i])[v] else 0)

  {
    assert xs[start..i+1] == xs[start..i] + [xs[i]];

    if xs[i] > 0 {
      part := part + [xs[i]];
    }
    i := i + 1;
  }
}

method Positives(xs: seq<int>) returns (out: seq<int>)
  ensures forall v :: multiset(out)[v] == (if v > 0 then multiset(xs)[v] else 0)
{
  out := [];
  var pos := 0;
  while pos < |xs|
    invariant 0 <= pos <= |xs|
    invariant forall v :: multiset(out)[v] == (if v > 0 then multiset(xs[..pos])[v] else 0)
    decreases |xs| - pos
  {
    var stop := NextStop(pos, |xs|);
    var part := KeepPositive(xs, pos, stop);
    assert xs[..stop] == xs[..pos] + xs[pos..stop];
    out := out + part;
    pos := stop;
  }
  assert xs[..|xs|] == xs;
}
