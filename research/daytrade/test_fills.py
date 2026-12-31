"""Hand-computed checks of fills.py. Run: python research/daytrade/test_fills.py"""
import numpy as np

import fills
import multi

N = 390


def bars(price=100.0, volume=1e9):
    b = np.full((5, N), float(price))
    b[4] = volume
    return b


def extra(*steps):
    x = np.zeros(N)
    for start, value in steps:
        x[start - 1:] = value              # filled from minute `start`
    return x


def run(b, x, **kw):
    return fills.day(b, x, 1e5, 0.0, 1e12, b[0, 0], **kw)[0] * b[0, 0]


FEES = lambda sold: sold * multi.SEC + multi.TAF


def test_flat_price_costs_two_sides():
    assert np.isclose(run(bars(), extra((15, 1.0))), -(2 * multi.TICKS + FEES(100)))


def test_the_move_is_earned():
    b = bars()
    b[:4, 20:] = 110
    assert np.isclose(run(b, extra((15, 1.0))), 10 - 2 * multi.TICKS - FEES(110))


def test_a_halt_delays_the_fill():
    b = bars()
    b[4, 15:30], b[:4, 30:] = 0, 105       # halted 15 minutes, then opens higher: the buyer misses the jump
    assert np.isclose(run(b, extra((15, 1.0))), -(2 * multi.TICKS + FEES(105)))


def test_the_spread_widens_with_the_range():
    b = bars()
    b[1], b[2] = 100.1, 99.9               # range 0.2%, usual 0.05%: four times the half-spread and slippage
    assert np.isclose(run(b, extra((15, 1.0)), usual=0.0005), -(8 * multi.TICKS + FEES(100)))
    assert np.isclose(run(b, extra((15, 1.0)), usual=0.01), -(2 * multi.TICKS + FEES(100)))


def test_buying_power_caps_the_position():
    b = bars()
    b[:4, 20:] = 110
    assert np.isclose(run(b, extra((15, 1.0)), power=1.5), 0.5 * (10 - 2 * multi.TICKS - FEES(110)))


def test_lost_orders_and_the_close():
    class Lost:
        random = staticmethod(lambda: 0.0)

    class Late:
        random = staticmethod(lambda: 0.01)

    b = bars()
    assert run(b, extra((15, 1.0)), rng=Lost) == 0
    b[:4, 16:] = 110
    assert np.isclose(run(b, extra((15, 1.0)), rng=Late), -(2 * multi.TICKS + FEES(110)))
    assert np.isclose(run(bars(), extra((1, -1.0))), -(2 * multi.TICKS + FEES(100)))


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
