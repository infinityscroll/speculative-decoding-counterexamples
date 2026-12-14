/**
 * Exact four-token proposal laws and maximum hit rates.
 * Bit i represents token i, counting from zero. All comparisons use BigInt
 * fractions. Only the display field "rate" is rounded to a JS Number.
 */
function solve(p, q, k) {
  "use strict";

  function weights(input) {
    if (!Array.isArray(input) || input.length !== 4) {
      throw new TypeError("Each distribution needs exactly four weights.");
    }
    return Array.from(input, x => {
      if (!Number.isInteger(x) || x < 1 || x > 99) {
        throw new RangeError("Weights must be integers from 1 to 99.");
      }
      return BigInt(x);
    });
  }

  if (!Number.isInteger(k) || k < 1 || k > 3) {
    throw new RangeError("Use one, two or three drafts.");
  }
  const target = weights(p);
  const draft = weights(q);
  const sum = xs => xs.reduce((a, b) => a + b, 0n);
  const pTotal = sum(target);
  const qTotal = sum(draft);

  // Denominators are always positive. Normalize zero and negative differences too.
  function rational(n, d = 1n) {
    let a = n < 0n ? -n : n;
    let b = d;
    while (b !== 0n) [a, b] = [b, a % b];
    return { n: n / a, d: d / a };
  }
  const zero = rational(0n);
  const one = rational(1n);
  const add = (a, b) => rational(a.n * b.d + a.d * b.n, a.d * b.d);
  const sub = (a, b) => rational(a.n * b.d - a.d * b.n, a.d * b.d);
  const compare = (a, b) => a.n * b.d - b.n * a.d;
  const display = a => ({
    fraction: String(a.n) + "/" + String(a.d),
    rate: Number(a.n) / Number(a.d)
  });

  const successive = Array(16).fill(zero);
  const products = Array(16).fill(0n);

  // The same ordered tuples contribute to both laws. The successive law
  // renormalizes at each step. Independent draws conditioned on distinctness
  // share one denominator across all completed paths.
  function visit(depth, mask, remaining, mass, product) {
    if (depth === k) {
      successive[mask] = add(successive[mask], mass);
      products[mask] += product;
      return;
    }
    for (let i = 0; i < 4; i++) {
      const bit = 1 << i;
      if (mask & bit) continue;
      visit(depth + 1, mask | bit, remaining - draft[i],
            rational(mass.n * draft[i], mass.d * remaining),
            product * draft[i]);
    }
  }
  visit(0, 0, qTotal, one, 1n);
  const totalProduct = sum(products);
  const conditioned = products.map(x => rational(x, totalProduct));

  function evaluate(masses) {
    const sets = [];
    for (let mask = 1; mask < 16; mask++) {
      if (masses[mask].n) sets.push({ mask, ...display(masses[mask]) });
    }
    // A draft set wholly inside H can hit only if the output is in H.
    // The maximum unavoidable miss is max_H [Pr(set contained in H) - p(H)].
    let best = null;
    for (let mask = 0; mask < 16; mask++) {
      let count = 0;
      let amount = 0n;
      for (let i = 0; i < 4; i++) {
        if (mask & (1 << i)) {
          count++;
          amount += target[i];
        }
      }
      const targetMass = rational(amount, pTotal);
      let proposalMass = zero;
      for (let s = 1; s < 16; s++) {
        if ((s & mask) === s) proposalMass = add(proposalMass, masses[s]);
      }
      const deficit = sub(proposalMass, targetMass);
      // Favor the largest proper subset, then the smallest mask.
      const rank = mask === 15 ? -1 : count;
      const ordering = best ? compare(deficit, best.deficit) : 1n;
      if (ordering > 0n || (ordering === 0n && rank > best.rank)) {
        best = { mask, rank, deficit, targetMass, proposalMass };
      }
    }
    return {
      ...display(sub(one, best.deficit)),
      cut: best.mask,
      targetMass: display(best.targetMass),
      proposalMass: display(best.proposalMass),
      deficit: display(best.deficit),
      sets
    };
  }
  return { ss: evaluate(successive), cps: evaluate(conditioned) };
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = solve;
  module.exports.solve = solve;
}
