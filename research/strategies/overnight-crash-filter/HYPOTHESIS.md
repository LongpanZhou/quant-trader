# Slow overnight average: fixed on 2027-01-01, before this rule's first run

**Why it was replaced.** The first version traded on yesterday's sign. Its main source uses a 7-year average of
monthly overnight returns. The first version is in `research/archive/replaced/overnight-crash-filter/`.

**Rule.** The investment rule of Lou, Polk & Skouras, [The Day Destroys the Night](https://www.carloalberto.org/wp-content/uploads/2023/01/Day-Destroys-The-Night-Night-Extends-The-Day.pdf),
section 5.2 and Table V, Panel B: exposure is minus the standardised average; lambda 1/121, past data only, four-year
burn-in, quarterly, signal from SPY. A positive exposure is long, a negative one short.

**What differs.** It trades QQQ, not the whole US market. At most 3 long and 2 short. Costs are charged. The paper does not say
where its average starts; zero comes closest to its Table I. Yahoo's first SPY opens repeat the last close on 33
days in 1993 and 24 in 1994; the paper used TAQ prices.

**Does the paper reproduce?** Its own period (1997Q3 to 2019Q4), SPY opens and Ken French's market return, before costs:

| | Paper | Here |
|---|---:|---:|
| Next quarter's market return per standard deviation of the average | -3.2% (t -5.53) | -2.9% (t -4.90) |
| Same, intraday part | -2.2% (t -5.67) | -1.9% (t -3.51) |
| Alpha a quarter of the rule, past data only (Table V, Panel B) | 1.6% (t 2.68) | 1.0% (t 1.50) |

The main finding reproduces; the rule's alpha has the right sign but is weaker. It was also 1.6% (t 1.53) in the 27 quarters after the paper.
Alpha is not return: the rule is short on average, so it can have alpha and still lose money while the market rises.

**One version, one run.** No other value will be tried. The result is published whichever way it comes out.
