// reference_candidate.dfy

method MinimumLoad(loads: seq<int>) returns (value: int)
{
  value := loads[0];
  for i: int := 1 to |loads|
  {
    if loads[i] < value {
      value := loads[i];
    }
  }
}

method SelectLeast(loads: seq<int>) returns (chosen: int)
{
  var value: int := MinimumLoad(loads);
  chosen := 0;
  while loads[chosen] != value
  {
    
    chosen := chosen + 1;
  }
}

method IncrementLoad(loads: seq<int>, chosen: int) returns (updated: seq<int>)
{
  updated := loads[chosen := loads[chosen] + 1];
}

method AssignTwo(loads: seq<int>)
    returns (updated: seq<int>, first: int, second: int)
{
  first := SelectLeast(loads);
  var intermediate: seq<int> := IncrementLoad(loads, first);
  second := SelectLeast(intermediate);
  updated := IncrementLoad(intermediate, second);
}
