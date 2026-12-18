---
title: Monte Carlo uncertainty from independent streams
area: numerics
created: 2026-12-18
updated: 2026-12-18
prerequisites: []
related: []
projects: [partonforge]
tags: [monte-carlo, standard-error, histogram, independent-replicas, batch-means, random-numbers, counter-based-rng, philox, reproducibility]
---

# Monte Carlo uncertainty from independent streams

## TL;DR

- A Monte Carlo simulation builds a density out of **chains**: one chain is one simulated history. It adds one weighted entry per output scale to a histogram, so one chain is one point, not a histogram.

- Many chains fill the histogram. Divided by the number of chains and the bin width, it estimates the density, as the share of darts landing in a region estimates that region's share of the board.

- One big sum is one number. Its uncertainty needs several **independent** estimates: split the chains into **streams** (independent replicas, batches) that each fill their own histogram. The mean of the streams is the result. Their spread divided by $\sqrt{K}$ is its standard error.

- Streams are independent because they never share a random number. Separate seeds do not guarantee that. Neighbouring bins are no substitute for streams: they estimate different values, and they share chains.

- A **counter-based generator** such as Philox computes each random number as $f(\text{key}, \text{counter})$. With one seed as the key and the counter addressed by (stream, chain, draw), every chain gets the same numbers however the work is split across jobs, and no number is ever used twice.

## Key claims

- <a id="c1"></a>**C1.** One chain contributes one weighted entry $(x, w)$ to the histogram of each output scale. A single chain therefore gives one point per scale, never a density.

- <a id="c2"></a>**C2.** With $N$ independent chains, the bin estimate below is an unbiased estimate of the average of the density $f$ over the bin $b$ of width $\Delta_b$. Its standard deviation falls as $1/\sqrt{N}$.

  $`\displaystyle \hat f_b = \frac{1}{N \Delta_b} \sum_{i=1}^{N} w_i \, \mathbf{1}[x_i \in b], \qquad \mathbb{E}[\hat f_b] = \frac{1}{\Delta_b} \int_b f(x)\, dx`$

- <a id="c3"></a>**C3.** If $K$ streams give independent, identically distributed estimates $\hat f_1, \dots, \hat f_K$ of the same quantity, their mean $\bar f$ estimates it with standard error $s/\sqrt{K}$, where $s$ is the sample standard deviation of the $K$ estimates:

  $`\displaystyle s^2 = \frac{1}{K-1} \sum_{k=1}^{K} \bigl(\hat f_k - \bar f\bigr)^2`$

- <a id="c4"></a>**C4.** A single running sum per bin gives no error bar: it is one number, and a spread needs several. Stream estimates give the error bar of any quantity computed from the histograms (a ratio, a normalised shape, the difference between two scales): compute it per stream and take the spread.

- <a id="c5"></a>**C5.** The bins of one run are not independent samples of one quantity. Different bins estimate different values, so their spread measures the shape of the density. Bins that share chains are correlated, and the variance of a sum of correlated terms includes their covariances.

- <a id="c6"></a>**C6.** Streams are independent because no two of them use the same random number. Giving each stream its own seed of a stateful generator does not guarantee this: two seeds can lead to overlapping stretches of the same sequence.

- <a id="c7"></a>**C7.** With a stateful generator (seed → sequence, like .NET's `new Random(42)`), the numbers a chain receives depend on how many draws all earlier chains in the same job used. When chains use a random number of draws, splitting the work across jobs changes the events.

- <a id="c8"></a>**C8.** A counter-based generator computes the $n$-th random number directly as $b_k(n)$, where $b_k$ is a bijection of the counter space chosen by the key $k$ (Salmon et al., SC11). Any number can be computed without computing the ones before it.

- <a id="c9"></a>**C9.** If the run has one seed as the key and the counter is the address (stream, chain, draw), then a chain's random numbers depend only on its address. The events are the same for any split into jobs. Two draws never share a counter, so no number is used twice, as long as each field of the address stays within its bit range.

## Explanation

The note builds the estimate up in four layers, from one simulated history to a run split across many jobs.

```mermaid
flowchart TD
  chain["Layer 1: one chain<br/>one weighted entry per output scale"]
  histogram["Layer 2: many chains<br/>fill a histogram: the estimate, no error bar"]
  streams["Layer 3: K independent streams<br/>K histograms: mean and standard error"]
  split["Layer 4: the run split across jobs<br/>counter-based numbers: same events for any split"]
  chain -->|"repeat N times"| histogram
  histogram -->|"split chains into K groups<br/>that share no random number"| streams
  streams -->|"address every draw by<br/>(stream, chain, draw)"| split
```

The running example is made up and generic. A **walker** starts at $x = 0$ and takes random steps. At three checkpoints $t_1 < t_2 < t_3$ we record where it is. We want the density of positions at each checkpoint: three histograms, one per checkpoint. In a parton-shower or parton-branching Monte Carlo such as [PartonForge](https://github.com/thomaswening/PartonForge), the walker is the evolution of one parton, the position is the momentum fraction $x$, and the checkpoints are the output scales.

### Layer 1: one chain is one point

A **chain** is one simulated history: one walker, from the start to the last checkpoint. As it passes each checkpoint, it adds one entry to that checkpoint's histogram: its position $x$, with a **weight** $w$. In the simplest case every weight is $1$. Weights other than $1$ appear when the simulation samples from a convenient distribution and corrects for it ([C1](#c1)).

One chain adds exactly one entry to each histogram. A histogram with one entry is a single spike, not a density. It is one dart on the board.

### Layer 2: many chains fill the histogram

Throw many darts at a board without aiming. The share that lands in one region estimates that region's share of the board's area. A histogram does the same with chains: the share of chains that land in a bin estimates the probability of that bin.

**Definition (bin estimate).** Let $N$ chains give the entries $(x_i, w_i)$, $i = 1, \dots, N$, at one checkpoint. For a bin $b$ of width $\Delta_b$, the bin estimate is

```math
\hat f_b = \frac{1}{N \Delta_b} \sum_{i=1}^{N} w_i \, \mathbf{1}[x_i \in b].
```

In words: add up the weights of the entries in the bin, divide by the number of chains, and divide by the bin width. $\mathbf{1}[x_i \in b]$ is $1$ if entry $i$ lies in the bin and $0$ otherwise. Dividing by $N$ turns a count into a share. Dividing by $\Delta_b$ turns a share of the bin into a density per unit of $x$, so that wide and narrow bins can be compared. This is the **normalisation** of the histogram.

**Proposition (unbiased).** Let the entries $(x_i, w_i)$ be independent and identically distributed, and let $f$ be the weighted density they represent: $\mathbb{E}[w \, \mathbf{1}[x \in b]] = \int_b f(x)\,dx$ for every bin. Then $\mathbb{E}[\hat f_b]$ is the average of $f$ over the bin ([C2](#c2)).

*Proof idea.* Each term of the sum has the same expected value. The sum of $N$ of them has $N$ times that value. The factor $1/N$ undoes it.

<details><summary>Proof</summary>

By linearity of the expected value,

```math
\mathbb{E}[\hat f_b] = \frac{1}{N \Delta_b} \sum_{i=1}^{N} \mathbb{E}\bigl[w_i \, \mathbf{1}[x_i \in b]\bigr] = \frac{1}{N \Delta_b} \cdot N \int_b f(x)\,dx = \frac{1}{\Delta_b} \int_b f(x)\,dx.
```

The middle step uses that every entry has the same distribution, which is the definition of $f$.

</details>

A histogram estimates the bin *average* of $f$, not its value at one point. Narrow bins resolve the shape better but hold fewer entries.

How far is $\hat f_b$ from its expected value? The terms of the sum are independent. By the variance of the mean of independent terms (proved under Layer 3), the standard deviation of $\hat f_b$ is that of one term divided by $\sqrt{N}$ ([C2](#c2)). Four times the chains halve the error. That is the famous slow convergence of Monte Carlo (Owen, Chapter 2).

But the histogram hands us one number per bin: $\hat f_b$. A single number has no spread. The sum alone cannot tell us its own error ([C4](#c4)).

### Layer 3: independent streams give the error bar

The fix is to repeat the experiment. Split the $N$ chains into $K$ groups of $M = N / K$ chains each. Each group fills its own histograms. Such a group is called a **stream** here. The statistics literature calls the same idea **independent replicas** or **batches** (batch means).

Stream $k$ gives its own bin estimate $\hat f_{b,k}$ by the definition above, with $M$ in place of $N$. Now we have $K$ numbers for each bin.

**Proposition (variance of the mean).** Let $Y_1, \dots, Y_K$ be independent random variables with the same mean $\mu$ and the same variance $\sigma^2$. Then their mean $\bar Y = \frac1K \sum_k Y_k$ has expected value $\mu$ and variance $\sigma^2 / K$.

In words: averaging $K$ independent estimates does not change what they estimate. It shrinks their spread by $\sqrt{K}$. Here $Y_k = \hat f_{b,k}$, the estimate of stream $k$.

*Proof idea.* Variances of independent terms add up. The sum of $K$ terms has variance $K\sigma^2$. Dividing by $K$ divides the variance by $K^2$.

<details><summary>Proof</summary>

The expected value follows from linearity, as in the proof under Layer 2. For the variance, $\mathrm{Var}(cZ) = c^2 \mathrm{Var}(Z)$ for a constant $c$. The variance of a sum of independent random variables is the sum of their variances (Bienaymé's formula, *(cited)*: the general formula under [Why bins are not samples](#why-bins-are-not-samples), with every covariance zero). So

```math
\mathrm{Var}(\bar Y) = \frac{1}{K^2} \, \mathrm{Var}\Bigl(\sum_{k=1}^{K} Y_k\Bigr) = \frac{1}{K^2} \sum_{k=1}^{K} \sigma^2 = \frac{\sigma^2}{K}.
```

</details>

We do not know $\sigma$. We estimate it from the streams themselves with the sample variance $s^2$ of [C3](#c3). Its expected value is $\sigma^2$ for independent, identically distributed $Y_k$ (*(cited)*: the factor $K - 1$ instead of $K$ makes it unbiased; Owen, Chapter 2). So the result of the run is

```math
\bar f_b \pm \frac{s}{\sqrt{K}}.
```

By the central limit theorem *(cited)*, each stream estimate is close to normally distributed when $M$ is large, so the interval of one standard error covers the true value in about 68 % of runs. With few streams, $s$ itself is uncertain, by roughly $1/\sqrt{2(K-1)}$ of its value. That is why $K$ is usually 10 to 100, not 3.

The same recipe works for any quantity derived from the histograms ([C4](#c4)). To get the error of a ratio of two bins, compute the ratio in each stream and take the spread of the $K$ ratios. No formula for the propagation of errors is needed. Correlations between the two bins are included automatically, because each stream sees them.

*A note on the alternative.* If every chain is independent and contributes at most once to a bin, the chains themselves are independent replicas. Storing $\sum w_i^2$ next to $\sum w_i$ in each bin then gives that bin's error bar too. Histogramming libraries do this. It covers single bins only: for a derived quantity, the covariances between bins are missing. Streams cover both cases.

The snippet below does Layer 3 for darts. It throws $10 \times 100\,000$ darts at $x = u^2$, with $u$ uniform in $[0, 1)$, and estimates the density of $x$ in the bin $[0.25, 0.5)$. The exact bin average is $(\sqrt{0.5} - \sqrt{0.25}) / 0.25 \approx 0.8284$. Look at the spread of the ten stream lines and at the last line. The random numbers come from `uniform`, which Layer 4 explains; read it as "a fresh uniform number for this stream and chain".

```cpp
#include <cmath>
#include <cstdint>
#include <cstdio>

// A toy keyed bijection: for a fixed key, distinct counters give distinct outputs.
// (The mixing steps of SplitMix64. Real code uses a tested generator such as Philox.)
std::uint64_t keyed_bijection(std::uint64_t key, std::uint64_t counter)
{
    std::uint64_t z = counter + key * 0x9E3779B97F4A7C15ULL;
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    return z ^ (z >> 31);
}

// The counter is the address (stream, chain, draw), packed into one 64-bit integer.
double uniform(std::uint64_t seed, std::uint64_t stream, std::uint64_t chain, std::uint64_t draw)
{
    const std::uint64_t counter = (stream << 48) | (chain << 16) | draw;
    return (keyed_bijection(seed, counter) >> 11) * 0x1.0p-53;  // top 53 bits -> [0, 1)
}

int main()
{
    const std::uint64_t seed = 2026;
    const int stream_count = 10;
    const int chains_per_stream = 100000;
    const double bin_low = 0.25;
    const double bin_high = 0.50;
    const double bin_width = bin_high - bin_low;

    double sum = 0.0;
    double sum_of_squares = 0.0;
    for (int stream = 0; stream < stream_count; ++stream) {
        int hits = 0;
        for (int chain = 0; chain < chains_per_stream; ++chain) {
            const double u = uniform(seed, stream, chain, 0);
            const double x = u * u;  // one chain = one dart, landing at x
            if (bin_low <= x && x < bin_high) {
                ++hits;
            }
        }
        const double estimate = hits / (chains_per_stream * bin_width);  // this stream's density estimate
        std::printf("stream %d: %.4f\n", stream, estimate);
        sum += estimate;
        sum_of_squares += estimate * estimate;
    }

    const double mean = sum / stream_count;
    const double variance = (sum_of_squares - stream_count * mean * mean) / (stream_count - 1);
    const double standard_error = std::sqrt(variance / stream_count);
    const double exact = (std::sqrt(bin_high) - std::sqrt(bin_low)) / bin_width;
    std::printf("mean %.4f +- %.4f, exact %.4f\n", mean, standard_error, exact);
}
```

Expected output, printed to the console:

```text
stream 0: 0.8321
stream 1: 0.8258
stream 2: 0.8234
stream 3: 0.8342
stream 4: 0.8274
stream 5: 0.8318
stream 6: 0.8292
stream 7: 0.8367
stream 8: 0.8293
stream 9: 0.8301
mean 0.8300 +- 0.0012, exact 0.8284
```

Reading it:

- Each stream line is one histogram bin filled by its own $100\,000$ darts. They scatter by about $0.004$ around the exact value: that scatter is the noise of one stream.
- The last line is $\bar f \pm s/\sqrt{K}$. The exact value is $1.3$ standard errors away, which is unremarkable: about a third of runs land more than one standard error off.
- The variance line uses $\sum \hat f_k^2 - K \bar f^2$, which equals $\sum (\hat f_k - \bar f)^2$. For large values with small spread this form loses digits; Owen, Chapter 2, "Safely computing the standard error", gives a stable update.

### Why bins are not samples

Tempting shortcut: one run, one histogram with 50 bins. Why not take the spread of neighbouring bins as the noise? Two reasons ([C5](#c5)).

**Different bins estimate different values.** $\hat f_b$ estimates the average of $f$ over bin $b$. Its neighbour estimates the average over another bin. Where $f$ falls steeply, neighbouring bins differ even without any noise. Their spread mixes the shape of $f$ with the noise.

**Bins that share chains are correlated.** Every walker adds one entry to the histogram at $t_1$, at $t_2$ and at $t_3$. A walker that is far right at $t_1$ is likely to be far right at $t_2$. So the bins of different checkpoints move together from run to run. Even within one histogram, a chain that lands in bin 3 cannot land in bin 4: the counts of a fixed number of chains are slightly anticorrelated.

Correlation matters because variances only add up for independent terms. In general,

```math
\mathrm{Var}\Bigl(\sum_{j} Z_j\Bigr) = \sum_{j} \mathrm{Var}(Z_j) + 2 \sum_{j < l} \mathrm{Cov}(Z_j, Z_l).
```

Treating correlated terms as independent drops the covariance terms. With positive correlation, the error bar comes out too small.

Streams avoid both problems. Each stream estimates *the same* bin, so the spread is pure noise. Streams share no chains, so they are independent. Correlations inside a stream stay inside it.

### What makes streams independent

The proposition needs independent $Y_k$. Where does independence come from? The chains are driven by random numbers. Two streams are independent if they never use the same random number ([C6](#c6)): then nothing that happens in one stream can influence the other. (Strictly, pseudo-random numbers are deterministic. The working assumption, which tests such as TestU01's BigCrush check, is that they behave like independent uniform numbers.)

A separate seed per stream is the usual answer, and it is not enough. A stateful generator walks along one long cycle of states. A seed chooses a starting point on that cycle. Two seeds can start close together, so that one stream replays a stretch of the other's numbers. Salmon et al. list this as the danger of choosing starting points "at random": it needs a very long period to make overlap unlikely. Unlikely is not impossible.

### Layer 4: splitting the run without changing it

A large run is split across jobs: 1000 chains on one machine, or chains 0 to 499 on machine A and 500 to 999 on machine B. We want the same events either way. Then a result can be reproduced on any cluster, and a bug can be replayed by rerunning a single chain.

**A stateful generator** is what .NET's `Random` is: `new Random(42)` fixes a sequence, and each call to `NextDouble()` takes the next number from it. A chain does not use a fixed number of draws. A step may be rejected and retried, and a walker may take a random number of steps. Chain 500 starts wherever chain 499 left the sequence ([C7](#c7)).

```csharp
var rng = new Random(42);
for (int chain = 0; chain < 1000; chain++)
{
    RunChain(rng);  // takes 7 draws, or 31, or 12: unknown in advance
}
```

Split this loop into two jobs and machine B must start chain 500 somewhere. It cannot know where the one-job run would have been, because that depends on every draw of chains 0 to 499. Every choice breaks something:

| Machine B starts with | Result |
|---|---|
| the same seed, 42 | Chains 500 to 999 replay the numbers of chains 0 to 499. The two halves overlap: they are not independent. |
| another seed | Chains 500 to 999 get other numbers than in the one-job run. The result depends on the split, and the two seeds may still overlap ([C6](#c6)). |
| seed 42, skipped ahead | Impossible: the number of draws to skip is unknown until chains 0 to 499 have run. |

**A counter-based generator** drops the state. It computes the $n$-th number directly ([C8](#c8)):

```math
u_n = b_k(n).
```

Here $n$ is a counter, an integer of $p$ bits, and $k$ is a key. For each key, $b_k$ is a **bijection** of the $p$-bit integers: every counter maps to exactly one output, and every output comes from exactly one counter. So the generator runs through all $2^p$ counters before it repeats, which is its period. Salmon, Moraes, Dror and Shaw built such bijections from the ideas behind block ciphers, which are keyed bijections designed to look random. Their **Philox4x32-10** maps a 128-bit counter with a 64-bit key in 10 rounds, and passes TestU01's BigCrush battery. The paper calls a generator that passes all three batteries, also on split streams, "Crush-resistant".

The trick for Layer 4 is to choose the counter. Give the whole run one seed, used as the key. Build the counter from the address of the draw ([C9](#c9)):

```mermaid
flowchart LR
  seed["seed of the run<br/>(the key k)"] --> bijection
  address["address<br/>(stream, chain, draw)"] -->|"packed into<br/>one counter n"| bijection["keyed bijection b_k"]
  bijection --> number["random number u = b_k(n)"]
```

Now chain 742 of stream 3 gets its numbers from the counters $(3, 742, 0), (3, 742, 1), \dots$. Which machine runs it, and when, does not matter. Machine B can start at chain 500 without knowing anything about chains 0 to 499. And because no two draws in the run have the same address, no two draws read the same counter: overlap is impossible by construction, not merely unlikely. The streams of Layer 3 are independent because their counter ranges are disjoint, not because they have different seeds. In the snippet above, `uniform` packs the address as `(stream << 48) | (chain << 16) | draw` and feeds it to a toy bijection.

This last guarantee holds only while each field stays in its bits. In the snippet, `draw` has 16 bits. A chain that needs more than 65 536 draws would spill into the `chain` field and reuse the counters of the next chain. Real code checks the bounds or gives each field more room: Philox4x32 has 128 counter bits.

## Pitfalls

- Reading one chain's entries as a histogram. One chain is one point per scale ([C1](#c1)).

- Quoting $\hat f_b$ from one big run without an error bar, or with the spread of neighbouring bins as the error bar. Neighbours estimate different values and share chains ([C5](#c5)).

- Treating correlated bins or checkpoints as independent when adding them up. The covariance terms are dropped, so the error comes out too small with positive correlation ([C5](#c5)).

- Using per-bin $\sum w^2$ errors for a ratio or a normalised shape. They miss the covariances between bins. Compute the derived quantity per stream instead ([C4](#c4)).

- Believing that different seeds make streams independent. Independence needs disjoint random numbers ([C6](#c6)).

- Splitting a run of a stateful generator across jobs and expecting the same events ([C7](#c7)).

- Packing (stream, chain, draw) into a counter without checking that each field fits. An overflowing field reuses another chain's counters ([C9](#c9)).

- Computing an error bar from three streams. With few streams, $s$ itself is uncertain by roughly $1/\sqrt{2(K-1)}$ of its value ([C3](#c3)).

## Exercises

1. **Explain.** A colleague runs $10^6$ chains in one job and reports the histogram value $\hat f_b = 0.412$ for one bin. Why can't they give an error bar from what they stored? Name two ways to get one, and the limit of the cheaper way.

   <details><summary>Solution</summary>

   They stored one sum per bin, which is one number. A spread needs several ([C4](#c4)). Way one: split the chains into $K$ streams with their own histograms and use $s/\sqrt{K}$ ([C3](#c3)). Way two: also store $\sum w_i^2$ per bin, which works if each chain enters the bin at most once. Its limit: it gives single-bin errors only. A derived quantity such as a ratio of two bins misses their covariance ([C4](#c4), [C5](#c5)).

   </details>

2. **Predict.** Twenty streams give twenty estimates of one bin with mean $0.500$ and sample standard deviation $s = 0.020$. What is the result with its standard error? How many streams of the same size would halve the error?

   <details><summary>Solution</summary>

   $0.500 \pm 0.020/\sqrt{20} \approx 0.500 \pm 0.0045$ ([C3](#c3)). Halving the error needs four times the chains, so 80 streams ([C2](#c2), [C3](#c3)).

   </details>

3. **Explain.** A run of 1000 chains uses `new Random(7)`. It is split into two jobs of 500 chains, both seeded with 7. What goes wrong? What changes with a counter-based generator whose counter is (stream, chain, draw)?

   <details><summary>Solution</summary>

   Both jobs draw the same sequence, so chains 500 to 999 replay the numbers of chains 0 to 499: the halves are copies, not independent ([C6](#c6), [C7](#c7)). With the counter-based generator, chain 742 reads the counters $(s, 742, 0), (s, 742, 1), \dots$ in any job. The events equal those of the one-job run, and no counter is read twice ([C8](#c8), [C9](#c9)).

   </details>

## Sources

- John K. Salmon, Mark A. Moraes, Ron O. Dror, David E. Shaw, "Parallel random numbers: as easy as 1, 2, 3", *Proceedings of SC11* (ACM, 2011), [doi:10.1145/2063384.2063405](https://doi.org/10.1145/2063384.2063405). Section 1 for counter-based generators, $b_k(n)$ and the bijection; Section 2 for multistream and substream splitting and Crush-resistance; Section 4 for Philox. Free copy on the [Random123 page](https://www.thesalmons.org/john/random123/).
- Art B. Owen, *Monte Carlo theory, methods and examples* (2013), [online](https://artowen.su.domains/mc/). Chapter 2 (simple Monte Carlo: accuracy, error estimation, safely computing the standard error); Chapter 3 (uniform random numbers: states, periods, seeds and streams).
- Came up in the review of ADR-0003 (counter-based random numbers) in [PartonForge PR #4](https://github.com/thomaswening/PartonForge/pull/4). Claude session on PartonForge, 2026-12-18.
