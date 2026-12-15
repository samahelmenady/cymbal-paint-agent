import socket
import pytest
from types import SimpleNamespace
from paint_agent.tools import select_paint


@pytest.fixture
def context():
    state = {}
    select_paint(SimpleNamespace(state=state), {
        "product_id": "test-product", "name": "Sample", "coverage_rate": 10,
        "container_litres": 2.5, "price": 20, "currency": "TEST",
        "source_id": "test-fixture:sample",
    })
    return SimpleNamespace(state=state)

@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    original = socket.socket.connect
    def blocked(sock, address):
        # Windows asyncio uses a loopback socket pair for its wakeup pipe.
        if isinstance(address, tuple) and address[0] in ("127.0.0.1", "::1"):
            return original(sock, address)
        raise AssertionError("External network access forbidden in tests")
    monkeypatch.setattr(socket.socket, "connect", blocked)
