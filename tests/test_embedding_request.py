"""Temporary verification for the Qwen embedding request fix."""

from app.services.rag import _embeddings


def test_embed_request_sends_strings(monkeypatch) -> None:
    embeddings = _embeddings()
    captured: dict = {}

    class FakeClient:
        def create(self, **kwargs):
            captured["input"] = kwargs.get("input")
            inputs = kwargs["input"]
            return {"data": [{"embedding": [0.1] * 4} for _ in inputs]}

    monkeypatch.setattr(embeddings, "client", FakeClient())

    result = embeddings.embed_documents(["hello", "world"])
    assert len(result) == 2
    assert captured["input"] == ["hello", "world"], captured["input"]

    embeddings.embed_query("how to apply?")
    assert captured["input"] == ["how to apply?"], captured["input"]
