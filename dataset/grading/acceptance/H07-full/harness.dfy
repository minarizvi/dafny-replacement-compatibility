method IB_CheckIntent(amount: int) returns (total: int)
  ensures total == 3 * amount
{ total := Bill(amount); }
