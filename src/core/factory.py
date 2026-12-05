from src.core.risk import RiskKernel, RiskLimits
from src.core.shield import QuoteShield


def build_agent(start_price=10_000, limits=RiskLimits()):
    """The robot we submit: QuoteShield wrapped in the risk kernel."""
    return RiskKernel(QuoteShield(start_price), limits)