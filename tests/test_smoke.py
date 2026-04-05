from pixtxt import PixTXTDocument, loads


def test_public_api_imports() -> None:
    assert PixTXTDocument is not None
    assert callable(loads)


def test_loads_parses_minimal_header() -> None:
    doc = loads("PixTXT 1\n")
    assert isinstance(doc, PixTXTDocument)
