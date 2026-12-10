method NextStop(pos: int, n: int) returns (stop: int)
{
  stop := if pos + 3 <= n then pos + 3 else n;
}

method KeepPositive(xs: seq<int>, start: int, stop: int) returns (part: seq<int>)
{
  part := [];
  var i := start;
  while i < stop
  {
    if xs[i] > 0 {
      part := part + [xs[i]];
    }
    i := i + 1;
  }
}

method Positives(xs: seq<int>) returns (out: seq<int>)
{
  out := [];
  var pos := 0;
  while pos < |xs|
  {
    var stop := NextStop(pos, |xs|);
    var part := KeepPositive(xs, pos, stop);
    out := out + part;
    pos := stop;
  }
}
