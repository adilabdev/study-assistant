import io

import pytest

from app.ai_engine.local import generate_local
from app.ai_engine.provider import generate


def test_reads_local_reply():
    def fake_opener(request, timeout):
        return io.BytesIO(b'{"response": "hello"}')

    assert generate_local("hi", model="fake", opener=fake_opener) == "hello"


def test_rejects_unknown_provider():
    with pytest.raises(ValueError):
        generate("hi", provider="other")