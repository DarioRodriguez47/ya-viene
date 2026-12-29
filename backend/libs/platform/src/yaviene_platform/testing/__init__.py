"""Test doubles and fixtures shared by the services.

The fixtures live in `yaviene_platform.testing.fixtures`, registered for the whole workspace
by backend/conftest.py.
"""

from yaviene_platform.testing.clock import FakeClock

__all__ = ["FakeClock"]
