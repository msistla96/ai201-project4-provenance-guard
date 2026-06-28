import pytest
from unittest.mock import patch, MagicMock
from rate_limiter import limiter

def test_limiter_is_configured():
    assert limiter is not None

def test_limiter_storage_uri():
    assert limiter._storage_uri == "memory://"
