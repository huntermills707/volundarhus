+++
draft = false
math = true
date = 2027-01-01T12:15:23-08:00
title = "From 57 Seconds to 0.2: Dynamic Programming for Exact Dice Distributions"
seoTitle = "Faster Exact Dice Distributions with Dynamic Programming"
description = "How sorted-value dynamic programming replaced exhaustive dice rolls and stat-array enumeration in a TTRPG probability app, with exact results and much better scaling."
abstract = "A follow-up to the exact dice math behind my TTRPG stat-generation app. The naive algorithm enumerates every ordered outcome, the previous version collapses stat arrays into combinations with replacement, and the new version uses dynamic programming over sorted values, remaining draws, and running sums. I compare their big-O costs, explain the binomial transition and order-statistic calculation, and show why constant factors still matter alongside asymptotic complexity."
slug = ""
authors = ["Hunter Mills"]
tags = ["probability", "python", "algorithms"]
categories = ["TTRPG"]
externalLink = ""
series = ["TTRPG Dice Math"]
+++

## Introduction

My [last dice post](/posts/exact_dice_math) ended with a trick: when the order of ability scores does not matter, enumerate multisets instead of ordered arrays. Rolling seven stats over 16 possible values meant visiting 170,544 combinations rather than 268,435,456 ordered outcomes.

That was a large improvement, but it still enumerated every combination. It also left the original dice calculation untouched, which listed every ordered dice roll. As pools and stat counts grew, the app slowed down exactly where an interactive tool should feel immediate.

The app was updated to replace both enumeration steps with dynamic programming. The measured in-browser results were:

| Setup | Previous version | New version |
|:---|---:|---:|
| 4d6, 6 stats | 1.0 s | 0.2 s |
| 7d6, 6 stats | 57 s | 0.2 s |

The probabilities remain exact in the same sense as before: every outcome is accounted for analytically, with no simulation or sampling. Floating-point arithmetic still introduces the usual tiny rounding errors.

{{< app_demo url="https://dice.volundarhus.com/" description="Explore the faster dice and stat distributions in your browser" >}}

## Three Ways to Compute the Same Distribution

It helps to separate the two stages of the app:

1. **One ability score:** roll $n$ dice, possibly drop some low or high dice, and sum the rest.
2. **A whole character:** repeat that process for $r$ stats, possibly drop or replace stats, and sum the final array.

For notation, let $m$ be the number of faces on a die, $s$ the number of possible values of one ability score, and $v$ the number of distinct face values in a dice group. Duplicate faces and duplicate dice matter to the new algorithm.

The three versions make different tradeoffs:

| Stage | Naive enumeration | Previous version | Sorted-value DP |
|:---|:---|:---|:---|
| One dice pool | $\Theta(m^n)$ ordered rolls | $\Theta(m^n)$ ordered rolls | $O(vn^2S)$ transitions for identical dice |
| $r$ ability scores | $\Theta(s^r)$ ordered arrays | $\Theta\left(\binom{s+r-1}{r}\right)$ multisets | $O(sr^2T)$ transitions |
| Main live state | Current roll or array | Current multiset | Remaining counts and running sums |

Here $S$ is the number of reachable kept sums for one dice pool, and $T$ is the number of reachable character-sum values. These are upper bounds on work, not claims that every state is reached. The per-multiset work in the previous version also included sorting, probability products, and factorial calculations.

## The Naive Way: Visit Every Outcome

For one stat, the naive outcome space is the Cartesian product of all dice faces. Four d6s have

$$6^4 = 1{,}296$$

ordered rolls. Seven have

$$6^7 = 279{,}936.$$

The old `get_rolls` implementation used `itertools.product`, applied the drop rule, and passed the results to a `Counter`. A generator avoided storing every roll simultaneously, but the runtime still grew exponentially with the number of dice.

The first ability score can be reduced to a probability distribution before considering the rest of the character. That collapse is essential: six independent 4d6-drop-lowest stats do not require enumerating $1296^6$ underlying dice outcomes. They require only the 16 possible stat totals from 3 through 18.

Even after that collapse, naively enumerating six ordered stats costs $16^6 = 16{,}777{,}216$ visits. Add a seventh stat before dropping one and the cost becomes $16^7 = 268{,}435{,}456$.

## The Previous Way: Combinations with Replacement

Dropping and replacing stats depend on sorted values, not on which stat was rolled first. Therefore every permutation of the same multiset can be processed together.

For $s$ possible stat values and $r$ stats, combinations with replacement reduce the loop count to

$$\binom{s+r-1}{r}.$$

Each multiset needs a multinomial weight. If value $x$ appears $c_x$ times, its probability is

$$P(S)=\frac{r!}{\prod_x c_x!}\prod_x p(x)^{c_x}.$$

That weight accounts for all the ordered arrays represented by the multiset. Without it, repeated values receive the wrong probabilities.

The improvement was substantial:

| Stat setup | Ordered arrays | Multisets |
|:---|---:|---:|
| Six stats, 16 possible values | 16,777,216 | 54,264 |
| Six stats, 31 possible values | 887,503,681 | 1,947,792 |
| Seven stats, 31 possible values | 27,512,614,111 | 10,295,472 |

The last case corresponds to rolling 7d6-drop-lowest for each stat, then rolling one extra stat to drop. Ten million multisets are much better than 27.5 billion ordered arrays, but still enough to make a browser calculation feel slow.

There were also scalar costs hidden inside each iteration. The code constructed and sorted tuples, multiplied probabilities, counted duplicates, and computed factorials. Big-O captures the vanishing loop count; it does not capture the cost of each loop body.

## The DP Insight: Sorted Values Reveal Every Position

The new algorithm never builds a roll or a stat array. It walks possible values from smallest to largest and decides how many draws land on each value.

Suppose four identical dice are being placed, and the next three dice in sorted order have value 5. Those three dice occupy three known sorted positions. If the rule keeps positions 1 through 3 and drops position 0, the algorithm can immediately tell which of those 5s contribute to the sum. There is no need to know the order in which the physical dice produced them.

For identical draws, a DP state contains:

* how many draws remain;
* the running sum of the kept positions;
* the probability of reaching that state.

With several kinds of dice, the remaining count becomes one count per die type. The total number already placed, and therefore the next sorted position, follows from the remaining counts.

If $m$ draws remain in the current group and $c$ of them take the current value, whose single-draw probability is $p$, the transition contributes

$$\binom{m}{c}p^c.$$

The binomial coefficient accounts for which $c$ of the remaining draws receive this value. There is deliberately no factor of $(1-p)^{m-c}$: the other draws are not rejected. Their values and probabilities are handled by later transitions.

For a current sorted position $q$, placing $c$ copies of value $x$ keeps

$$\max\left(0,\min(q+c,e)-\max(q,b)\right)$$

of them, where $[b,e)$ is the interval of sorted positions retained by the rule. Multiply that count by $x$, add it to the running sum, and merge transitions that reach the same state.

The core of the implementation is compact:

```python
for (left, kept_sum), prob in states.items():
    pos = total - sum(left)
    for n in range(left[g] + 1):
        kept = max(0, min(pos + n, end) - max(pos, start))
        state = (left[:g] + (left[g] - n,) + left[g+1:],
                 kept_sum + kept * val)
        updated[state] += prob * comb(left[g], n) * p**n
```

Two different partial outcomes with the same remaining counts and kept sum are interchangeable from that point onward. Combining their probabilities is what prevents the state space from becoming the full outcome tree.

## Reusing the Same DP for Whole Characters

Once one stat's distribution $p(x)$ is known, the stat-generation problem has the same shape as the dice problem. The only difference is that a draw now represents an entire ability score instead of one die.

The app calls `kept_sum_probs` again with $r$ independent draws from $p(x)$. Sorted positions determine which stats are dropped. A replacement is represented by excluding the replaced position from the DP and adding its fixed value to every resulting character sum.

This reuse removed the separate `modifiers.py` path. Dice drops, stat drops, and stat replacements all reduce to selecting sorted positions and, for replacements, adding constants.

The app also plots the distribution of an individual stat after modifications. For that chart, it uses order statistics directly. Let $F(x)=P(X\le x)$, and let $X_{(j)}$ be sorted position $j$, starting at zero. Then

$$P(X_{(j)}\le x)=\sum_{k=j+1}^{r}\binom{r}{k}F(x)^k(1-F(x))^{r-k},$$

because the position is at most $x$ exactly when more than $j$ draws are at most $x$. Subtracting consecutive values of this CDF gives the probability mass at each stat value. Repeating that calculation for each retained position supplies the individual-stat plot without reconstructing any full arrays.

## Big-O, Including the Caveats

For one group of $n$ identical dice, a value-by-value pass has at most $O(nS)$ states. Each state tries $O(n)$ choices for how many remaining dice take the current value. Across $v$ distinct values, that gives the bound

$$O(vn^2S).$$

The live DP table uses $O(nS)$ states, in addition to the final distribution. For the stat pass, replace $n$ with $r$, $v$ with $s$, and $S$ with $T$ to get $O(sr^2T)$. The order-statistic calculations add at most $O(sr^2)$ work when $O(r)$ positions are retained.

For ordinary numeric dice, $S$ and $T$ stay small, so this is an enormous improvement over exponential roll enumeration and rapidly growing multiset enumeration. The bound deliberately includes the sum dimension: arbitrary face values can create many distinct sums, and an algorithm cannot ignore a large output distribution.

Mixed dice add state dimensions. With $G$ die types and $n_g$ dice of type $g$, a loose transition bound is

$$O\left(vS\sum_{g=1}^{G}(n_g+1)^2\prod_{h>g}(n_h+1)\right),$$

with $O\left(S\prod_g(n_g+1)\right)$ live states. In the common case of identical d6s, $G=1$ and all those extra factors disappear. The stat pass also has only one group because every stat uses the same roll distribution.

## Scalar Factors Still Matter

The asymptotic improvement is the main story, but several practical details affect the timings:

* **Identical dice are grouped.** Seven d6s become one group of seven draws, rather than seven separate dimensions.
* **Duplicate faces reduce $v$.** A custom six-sided die with only three distinct values has three value transitions, not six.
* **Equal sums merge.** Many partial outcomes collapse into one dictionary entry.
* **No tuples of rolls or stats are built.** The new loop avoids repeatedly sorting arrays and computing permutation weights.
* **DP has its own overhead.** Dictionary hashing, tuple updates, exponentiation, and binomial coefficients cost more per transition than a simple loop counter. The win comes from doing far fewer transitions.
* **The browser has a fixed floor.** Plotting, the Python-in-the-browser runtime, and the rest of the app still take time. The 0.2-second timings include this overhead as well as the probability calculation.

So the 57-to-0.2-second result is about a **285× end-to-end speedup**, while 1.0-to-0.2 seconds is **5×**. Those ratios measure the whole browser interaction, not an isolated microbenchmark of `stats.py`.

## Final Word

The first optimization exploited symmetry: permutations of a stat array did not need separate visits. The new optimization exploits something stronger. Once draws are placed in sorted order, their positions reveal whether they are kept, and partial outcomes with the same remaining counts and kept sum can be merged.

That changes the question from “how many complete rolls are there?” to “how many useful partial states are there?” For this app, the answer is small enough that exact character-generation distributions feel interactive again.

The implementation is in [`stats.py`](https://github.com/huntermills707/DandDandD_StatRolls/blob/master/stats.py).
