method Start(xs: seq<int>) returns (i: int)
  requires |xs| > 0
  ensures 0 <= i < |xs|
{
  i := 0;
}

method Better(xs: seq<int>, i: int, j: int) returns (k: int)
  requires 0 <= i < |xs| && 0 <= j < |xs|
  ensures k == i || k == j
  ensures xs[k] >= xs[i] && xs[k] >= xs[j]
{
  if xs[j] > xs[i] {
    k := j;
  } else {
    k := i;
  }
}

method Leader(xs: seq<int>) returns (best: int)
  requires |xs| > 0
  ensures 0 <= best < |xs|
  ensures forall j :: 0 <= j < |xs| ==> xs[j] <= xs[best]
{
  best := Start(xs);
  var j := 0;
  while j < |xs|
    invariant 0 <= j <= |xs|
    invariant 0 <= best < |xs|
    invariant forall q :: 0 <= q < j ==> xs[q] <= xs[best]
  {
    best := Better(xs, best, j);
    j := j + 1;
  }
}
