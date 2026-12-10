method IB_CheckIntent(nodes: set<int>, edges: set<(int,int)>, start: int) returns (seen: set<int>)
  requires start in nodes
  requires forall e :: e in edges ==> e.0 in nodes && e.1 in nodes
  ensures start in seen && seen <= nodes
  ensures forall e :: e in edges && e.0 in seen ==> e.1 in seen
  ensures forall closed: set<int> :: start in closed && (forall e :: e in edges && e.0 in closed ==> e.1 in closed) ==> seen <= closed
{ seen := Reachable(nodes,edges,start); }
