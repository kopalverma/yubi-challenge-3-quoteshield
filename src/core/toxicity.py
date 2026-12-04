class ToxicityDetector:
    """Looks at the trades that hit us and scores how suspicious they are.

    Idea: a customer who knows something does not trade like a normal
    shopper. They push a LARGE order in one direction. So we compare the
    size of each trade against the usual trade size, and remember the
    direction of the large ones.

    score     : 0 means normal flow, bigger means more suspicious
    direction : +1 customers are buying from us, -1 selling to us
    """

    def __init__(self, decay=0.6, size_decay=0.99, big_ratio=1.4):
        self.decay = decay
        self.size_decay = size_decay
        self.big_ratio = big_ratio
        self.typical_size = 2.0   # running average trade size
        self.score = 0.0
        self.lean = 0.0           # signed memory of large trades

    def update(self, fills):
        big_sum, lean_sum = 0.0, 0.0
        for signed_size, _price in fills:
            size = abs(signed_size)
            ratio = size / self.typical_size
            if ratio > self.big_ratio:
                excess = ratio - self.big_ratio
                big_sum += excess
                customer_dir = -1 if signed_size > 0 else 1   # we bought -> customer sold
                lean_sum += customer_dir * excess
            # update the normal trade size slowly
            self.typical_size = (self.size_decay * self.typical_size
                                 + (1 - self.size_decay) * size)
        self.score = self.decay * self.score + big_sum
        self.lean = self.decay * self.lean + lean_sum

    @property
    def direction(self):
        return 1 if self.lean > 0 else -1 if self.lean < 0 else 0