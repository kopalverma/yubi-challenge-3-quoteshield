import numpy as np


def generate_fair_value_path(n_steps, seed, start=10_000, sigma=1.0,
                            jump_prob=0.01, jump_size=15):
    """Hidden true price for every time step, in integer ticks.

    Each step the price moves a little (normal noise). Now and then it
    jumps up or down by jump_size. 10_000 ticks means 100.00 with a
    tick size of 0.01.
    """
    rng = np.random.default_rng(seed)
    moves = rng.normal(0.0, sigma, n_steps)
    has_jump = rng.random(n_steps) < jump_prob
    direction = rng.choice([-1, 1], n_steps)
    moves = moves + has_jump * direction * jump_size
    path = start + np.cumsum(moves)
    return np.maximum(np.rint(path), 1).astype(int)