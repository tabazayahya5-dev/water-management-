import pytest
from rest_framework.throttling import ScopedRateThrottle


@pytest.fixture(autouse=True)
def _disable_throttling_in_tests(monkeypatch):
    monkeypatch.setattr(ScopedRateThrottle, "allow_request", lambda self, request, view: True)