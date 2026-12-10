method SelectVertex(frontier: set<int>) returns (vertex: int)
  requires frontier != {}
  ensures vertex in frontier
  ensures forall x :: x in frontier ==> vertex <= x
{
  vertex :| vertex in frontier;
  var remaining := frontier;
  while remaining != {}
    invariant remaining <= frontier
    invariant vertex in frontier
    invariant forall x :: x in frontier-remaining ==> vertex <= x
    decreases |remaining|
  {
    var item :| item in remaining;
    ghost var previous := remaining;
    ghost var oldBest := vertex;
    remaining := remaining-{item};
    if item < vertex { vertex := item; }
    forall x | x in frontier-remaining
      ensures vertex <= x
    {
      if x != item {
        assert x in frontier-previous;
        assert oldBest <= x;
      }
    }
  }
  forall x | x in frontier
    ensures vertex <= x
  { assert x in frontier-remaining; }
}

method Outgoing(edges: set<(int,int)>, vertex: int) returns (neighbors: set<int>)
  ensures neighbors == set e | e in edges && e.0 == vertex :: e.1
{
  neighbors := set e | e in edges && e.0 == vertex :: e.1;
}

method ExtendFrontier(seen: set<int>, frontier: set<int>, vertex: int, neighbors: set<int>)
  returns (nextSeen: set<int>, nextFrontier: set<int>)
  requires vertex in frontier && frontier <= seen
  ensures nextSeen == seen+neighbors
  ensures nextFrontier == frontier-{vertex}+(neighbors-seen)
  ensures nextSeen-nextFrontier == (seen-frontier)+{vertex}
  ensures nextFrontier <= nextSeen
{
  nextSeen := seen+neighbors;
  nextFrontier := frontier-{vertex}+(neighbors-seen);
}

method Reachable(nodes: set<int>, edges: set<(int,int)>, start: int) returns (seen: set<int>)
  requires start in nodes
  requires forall e :: e in edges ==> e.0 in nodes && e.1 in nodes
  ensures start in seen && seen <= nodes
  ensures forall e :: e in edges && e.0 in seen ==> e.1 in seen
  ensures forall closed: set<int> :: start in closed && (forall e :: e in edges && e.0 in closed ==> e.1 in closed) ==> seen <= closed
{
  seen := {start};
  var frontier := {start};
  while frontier != {}
    invariant start in seen && seen <= nodes
    invariant frontier <= seen
    invariant forall e :: e in edges && e.0 in seen-frontier ==> e.1 in seen
    invariant forall closed: set<int> :: start in closed && (forall e :: e in edges && e.0 in closed ==> e.1 in closed) ==> seen <= closed
    decreases |nodes-(seen-frontier)|
  {
    var vertex := SelectVertex(frontier);
    var neighbors := Outgoing(edges,vertex);
    assert neighbors <= nodes;
    var nextSeen,nextFrontier := ExtendFrontier(seen,frontier,vertex,neighbors);
    assert nodes-(nextSeen-nextFrontier) < nodes-(seen-frontier);
    forall closed: set<int> | start in closed && (forall e :: e in edges && e.0 in closed ==> e.1 in closed)
      ensures nextSeen <= closed
    {
      assert seen <= closed;
      assert vertex in closed;
      forall n | n in neighbors
        ensures n in closed
      {
        var e :| e in edges && e.0 == vertex && e.1 == n;
      }
    }
    seen,frontier := nextSeen,nextFrontier;
  }
}
