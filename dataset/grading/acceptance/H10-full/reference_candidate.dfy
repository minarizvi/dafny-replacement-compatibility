method FindPos(xs: seq<int>, v: int) returns (i: int)
  requires forall a, b :: 0 <= a < b < |xs| ==> xs[a] <= xs[b]
  ensures 0 <= i <= |xs|
  ensures forall j :: 0 <= j < i ==> xs[j] <= v
  ensures forall j :: i <= j < |xs| ==> v <= xs[j]
{
  i := 0;
  while i < |xs| && xs[i] < v
    invariant 0 <= i <= |xs|
    invariant forall j :: 0 <= j < i ==> xs[j] < v
  {
    i := i + 1;
  }
}

method Place(xs: seq<int>, i: int, v: int) returns (ys: seq<int>)
  requires 0 <= i <= |xs|
  ensures ys == xs[..i] + [v] + xs[i..]
{
  ys := xs[..i] + [v] + xs[i..];
}

method Insert(xs: seq<int>, v: int) returns (ys: seq<int>)
  requires forall a, b :: 0 <= a < b < |xs| ==> xs[a] <= xs[b]
  ensures forall a, b :: 0 <= a < b < |ys| ==> ys[a] <= ys[b]
  ensures multiset(ys) == multiset(xs) + multiset{v}
{
  var i := FindPos(xs, v);
  ys := Place(xs, i, v);
  assert forall a :: i <= a < |xs| ==> xs[i] <= xs[a];
  assert forall a :: i <= a < |xs| ==> v <= xs[a];
  assert xs == xs[..i] + xs[i..];
  assert forall a :: 0 <= a < i ==> ys[a] == xs[a] && xs[a] <= v;
  assert ys[i] == v;
  assert forall a :: i < a < |ys| ==> ys[a] == xs[a-1] && v <= xs[a-1];
}
