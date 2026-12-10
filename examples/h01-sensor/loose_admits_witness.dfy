predicate Hot(s: seq<int>, t: int) { exists x :: x in s && x > t }

method AuditLooseAdmits()
{
  var a: seq<int> := [1, 2];
  var b: seq<int> := [];
  var m: seq<int> := [2];
  forall t ensures Hot(m, t) <==> (Hot(a, t) || Hot(b, t)) {
    if Hot(a, t) { var x :| x in a && x > t; assert x == 1 || x == 2; assert 2 in m; }
    if Hot(m, t) { var x :| x in m && x > t; assert x == 2; assert 2 in a; }
  }
}
