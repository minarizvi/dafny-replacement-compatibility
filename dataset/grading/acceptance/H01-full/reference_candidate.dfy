method Gather(a: seq<int>, b: seq<int>) returns (m: seq<int>)
  ensures forall x :: x in m <==> x in a || x in b
{
  m := a + b;
}

method Above(m: seq<int>, limit: int) returns (o: seq<int>)
  ensures |o| > 0 <==> exists x :: x in m && x > limit
{
  o := [];
  var i := 0;
  while i < |m|
    invariant 0 <= i <= |m|
    invariant forall x :: x in o <==> x in m[..i] && x > limit
  {
    assert m[..i+1] == m[..i] + [m[i]];
    if m[i] > limit {
      o := o + [m[i]];
    }
    i := i + 1;
  }
  assert m[..|m|] == m;
  assert forall x :: x in o <==> x in m && x > limit;
  assert |o| > 0 ==> o[0] in o;
  assert forall i :: 0 <= i < |o| ==> o[i] in o;
  assert forall i :: 0 <= i < |m| ==> m[i] in m;
  assert forall x :: x in m ==> exists i :: 0 <= i < |m| && m[i] == x;
}

method HasAlert(a: seq<int>, b: seq<int>, limit: int) returns (alert: bool)
  ensures alert == (exists x :: (x in a || x in b) && x > limit)
{
  var m := Gather(a, b);
  assert forall x :: x in m <==> x in a || x in b;
  var o := Above(m, limit);
  assert |o| > 0 ==> o[0] in o;
  assert forall x :: x in o ==> |o| > 0;
  assert forall i :: 0 <= i < |m| ==> m[i] in m;
  assert forall x :: x in m ==> exists i :: 0 <= i < |m| && m[i] == x;
  alert := |o| > 0;
}
