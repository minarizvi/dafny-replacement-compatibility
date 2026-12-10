method Split(amount: int) returns (a: int, b: int)
{
  a := amount / 2;
  b := amount - a;
}

method Price(a: int, b: int) returns (fee: int, tax: int)
{
  fee := 3 * a;
  tax := 3 * b;
}

method Bill(amount: int) returns (total: int)
{
  var a, b := Split(amount);
  var fee, tax := Price(a, b);
  total := fee + tax;
}
