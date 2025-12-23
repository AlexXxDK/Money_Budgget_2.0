import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

@pytest.fixture(scope="session")
def live_server():
    from django.test import LiveServerTestCase
    return LiveServerTestCase.live_server_url