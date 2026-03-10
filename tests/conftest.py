"""
Pytest configuration for Hypothesis property-based testing.
"""

from hypothesis import settings

# Configure Hypothesis with minimum 100 iterations per test as required
settings.register_profile("property_testing", max_examples=100, deadline=10000)
settings.load_profile("property_testing")