// reference_candidate.dfy

method SelectVertex(frontier: set<int>) returns (vertex: int)
{
  vertex :| vertex in frontier;
  var remaining: set<int> := frontier;
  while remaining != {}
  {
    var item: int :| item in remaining;
    
    
    remaining := remaining - {item};
    if item < vertex {
      vertex := item;
    }
    
  }
  
}

method Outgoing(edges: set<(int, int)>, vertex: int) returns (neighbors: set<int>)
{
  neighbors := set e: (int, int) | e in edges && e.0 == vertex :: e.1;
}

method ExtendFrontier(seen: set<int>, frontier: set<int>, vertex: int, neighbors: set<int>)
    returns (nextSeen: set<int>, nextFrontier: set<int>)
{
  nextSeen := seen + neighbors;
  nextFrontier := frontier - {vertex} + (neighbors - seen);
}

method Reachable(nodes: set<int>, edges: set<(int, int)>, start: int)
    returns (seen: set<int>)
{
  seen := {start};
  var frontier: set<int> := {start};
  while frontier != {}
  {
    var vertex: int := SelectVertex(frontier);
    var neighbors: set<int> := Outgoing(edges, vertex);
    
    var nextSeen: set<int>, nextFrontier: set<int> := ExtendFrontier(seen, frontier, vertex, neighbors);
    
    
    seen, frontier := nextSeen, nextFrontier;
  }
}
