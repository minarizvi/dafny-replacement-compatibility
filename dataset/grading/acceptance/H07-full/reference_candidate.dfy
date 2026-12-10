method Split(amount: int) returns (a: int, b: int)
  ensures a + b == amount
{
  a := amount / 2;
  b := amount - a;
}

method Price(a: int, b: int) returns (fee: int, tax: int)
  ensures fee + tax == 3 * (a + b)
{
  fee := 3 * a;
  tax := 3 * b;
}

method Bill(amount: int) returns (total: int)
  ensures total == 3 * amount
{
  var a, b := Split(amount);
  var fee, tax := Price(a, b);
  total := fee + tax;
}
