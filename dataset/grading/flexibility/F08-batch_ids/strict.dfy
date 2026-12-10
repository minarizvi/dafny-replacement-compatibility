// Authored benchmark fixture: combine two batches of IDs without duplicates.
ghost predicate Distinct(xs: seq<int>) {
  forall i,j :: 0 <= i < j < |xs| ==> xs[i] != xs[j]
}

method Choose(xs: seq<int>) returns (v: int)
  requires |xs| > 0
  ensures v in xs
  ensures v == xs[0]
{
  v := xs[0];
}

method RemoveValue(xs: seq<int>, v: int) returns (rest: seq<int>)
  requires v in xs
  ensures forall x :: x in rest <==> x in xs && x != v
  ensures |rest| < |xs|
{
  rest := [];
  var i := 0;
  while i < |xs|
    invariant 0 <= i <= |xs|
    invariant |rest| <= i
    invariant v in xs[..i] ==> |rest| < i
    invariant forall x :: x in rest <==> x in xs[..i] && x != v
    decreases |xs| - i
  {
    if xs[i] != v { rest := rest + [xs[i]]; }
    i := i + 1;
  }
}

method Unique(xs: seq<int>) returns (out: seq<int>)
  ensures forall x :: x in out <==> x in xs
  ensures Distinct(out)
  decreases |xs|
{
  if |xs| == 0 { out := []; }
  else {
    var v := Choose(xs);
    var rest := RemoveValue(xs, v);
    var tail := Unique(rest);
    out := [v] + tail;
  }
}

method CombineUnique(left: seq<int>, right: seq<int>) returns (out: seq<int>)
  ensures forall x :: x in out <==> x in left || x in right
  ensures Distinct(out)
{
  out := Unique(left + right);
}
