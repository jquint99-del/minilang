// Closures: a function remembers the scope it was defined in.

fn make_adder(n) {
  fn add(x) { return x + n; }  // 'add' closes over n
  return add;
}

let add10 = make_adder(10);
let add100 = make_adder(100);
print add10(5);                // 15
print add100(5);               // 105

// A counter with private state, captured by the inner function.
fn make_counter() {
  let count = 0;
  fn next() {
    count = count + 1;
    return count;
  }
  return next;
}

let c = make_counter();
print c();                     // 1
print c();                     // 2
print c();                     // 3
