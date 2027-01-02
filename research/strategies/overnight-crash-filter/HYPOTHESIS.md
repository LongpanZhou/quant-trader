# Slow overnight average: written before the first run, 2027-01-01

**Why it was replaced.** The first version traded on yesterday's sign. Its main source uses a 7-year average of
monthly overnight returns. The first version is in `research/archive/replaced/overnight-crash-filter/`.

**Rule.** The investment rule of Lou, Polk & Skouras, [The Day Destroys the Night](https://www.carloalberto.org/wp-content/uploads/2023/01/Day-Destroys-The-Night-Night-Extends-The-Day.pdf),
section 5.2 and Table V, Panel B: lambda 1/121, past data only, four-year burn-in, quarterly, signal from SPY.

**Own choices.** Exposure is 1 - z between 0 and 3 because the book cannot short. The paper does not say where its
average starts. Starting at zero was chosen because it comes closest to the paper's Table I (mean 0.0066 and
standard deviation 0.0012 here, 0.005 and 0.001 there); no strategy return was looked at. Yahoo's first SPY opens repeat the
last close on 33 days in 1993 and 24 in 1994; the paper used TAQ prices.

**Test.** Next quarter's SPY return less bills on z, 1997 to 2023: negative slope, Newey-West t (12 lags) of -2 or lower.
Most of that period is the paper's own sample (to 2019), so a pass repeats the paper and is not new evidence.

**One version, one run.** No other value will be tried. The result is published whichever way it comes out.
