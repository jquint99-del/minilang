// Fibonacci, two ways.

// Recursive definition.
fn fib(n) {
  if (n < 2) return n;
  return fib(n - 1) + fib(n - 2);
}

print "recursive fib(0..9):";
let i = 0;
while (i < 10) {
  print fib(i);
  i = i + 1;
}

// Iterative version: returns the nth Fibonacci number.
fn fib_iter(n) {
  let a = 0;
  let b = 1;
  let k = 0;
  while (k < n) {
    let next = a + b;
    a = b;
    b = next;
    k = k + 1;
  }
  return a;
}

print "iterative fib(20):";
print fib_iter(20);            // 6765
