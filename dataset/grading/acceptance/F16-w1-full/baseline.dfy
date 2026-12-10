// reference_candidate.dfy

method InvalidPositions(values: seq<int>, limit: int) returns (bad: set<int>)
{
  bad := {};
  for i: int := 0 to |values|
  {
    if values[i] < 0 || values[i] > limit {
      bad := bad + {i};
    }
  }
}

method PickDiagnostic(bad: set<int>) returns (position: int)
{
  position :| position in bad;
  var remaining: set<int> := bad;
  while remaining != {}
  {
    var item: int :| item in remaining;
    
    
    remaining := remaining - {item};
    if item < position {
      position := item;
    }
    
  }
  
}

method ValidateBatch(left: seq<int>, right: seq<int>, limit: int)
    returns (valid: bool, position: int)
{
  var values: seq<int> := left + right;
  var bad: set<int> := InvalidPositions(values, limit);
  valid := bad == {};
  if valid {
    
    position := -1;
  } else {
    position := PickDiagnostic(bad);
  }
}
