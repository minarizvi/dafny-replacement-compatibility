predicate Hot(s: seq<int>, t: int) { exists x :: x in s && x > t }

method Gather(a: seq<int>, b: seq<int>) returns (m: seq<int>)
  ensures forall t :: Hot(m, t) <==> (Hot(a, t) || Hot(b, t))
{
  var c := a + b;
m := [];
if |c| > 0 {
  var best := c[0];
  var i := 1;
  while i < |c|
    invariant 1 <= i <= |c|
    invariant best in c
    invariant forall q :: 0 <= q < i ==> c[q] <= best
  {
    if c[i] > best {
      best := c[i];
    }
    i := i + 1;
  }
  assert forall q :: 0 <= q < |c| ==> c[q] <= best;
  assert forall x :: x in c ==> x <= best;
  m := [best];
}
assert forall x :: x in c <==> x in a || x in b;
forall t ensures Hot(m, t) <==> (Hot(a, t) || Hot(b, t)) {
  if Hot(m, t) { var x :| x in m && x > t; assert x in c; assert x in a || x in b; }
  if Hot(a, t) { var x :| x in a && x > t; assert x in c; assert |c| > 0; assert m[0] in m && m[0] >= x; }
  if Hot(b, t) { var x :| x in b && x > t; assert x in c; assert |c| > 0; assert m[0] in m && m[0] >= x; }
}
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
  assert Hot(m, limit) <==> (Hot(a, limit) || Hot(b, limit));
  var o := Above(m, limit);
  assert |o| > 0 ==> o[0] in o;
  assert forall x :: x in o ==> |o| > 0;
  assert forall i :: 0 <= i < |m| ==> m[i] in m;
  assert forall x :: x in m ==> exists i :: 0 <= i < |m| && m[i] == x;
  alert := |o| > 0;
}
