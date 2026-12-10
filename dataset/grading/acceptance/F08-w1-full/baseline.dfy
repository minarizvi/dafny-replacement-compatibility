// reference_candidate.dfy


method Choose(xs: seq<int>) returns (v: int)
{
  v := xs[0];
}

method RemoveValue(xs: seq<int>, v: int) returns (rest: seq<int>)
{
  rest := [];
  var i: int := 0;
  while i < |xs|
  {
    if xs[i] != v {
      rest := rest + [xs[i]];
    }
    i := i + 1;
  }
}

method Unique(xs: seq<int>) returns (out: seq<int>)
{
  if |xs| == 0 {
    out := [];
  } else {
    var v: int := Choose(xs);
    var rest: seq<int> := RemoveValue(xs, v);
    var tail: seq<int> := Unique(rest);
    out := [v] + tail;
  }
}

method CombineUnique(left: seq<int>, right: seq<int>) returns (out: seq<int>)
{
  out := Unique(left + right);
}
