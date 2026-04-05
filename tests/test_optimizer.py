from pixtxt import optimize
from pixtxt.codec import decode_rle, decode_rows
from pixtxt.models import ImageDef, PixTXTDocument


def _decode_image(image: ImageDef) -> list[list[str]]:
    if image.encoding == "rows":
        return decode_rows(image.payload, width=image.width, height=image.height)
    return decode_rle(image.payload, width=image.width, height=image.height)


def test_optimizer_prefers_rle_for_long_runs() -> None:
    doc = PixTXTDocument(
        images=[
            ImageDef(image_id="x", width=8, height=1, encoding="rows", payload=["........"]),
        ]
    )

    out = optimize(doc, mode="token")

    assert out.images[0].encoding == "rle"
    assert out.images[0].payload == ["8*."]


def test_optimizer_keeps_rows_when_shorter_or_equal() -> None:
    doc = PixTXTDocument(
        images=[
            ImageDef(image_id="x", width=1, height=1, encoding="rle", payload=["1*A"]),
        ]
    )

    out = optimize(doc, mode="token")

    assert out.images[0].encoding == "rows"
    assert out.images[0].payload == ["A"]


def test_optimizer_preserves_matrix_and_does_not_mutate_input() -> None:
    doc = PixTXTDocument(
        images=[
            ImageDef(image_id="a", width=6, height=2, encoding="rows", payload=["..AA..", "A....A"]),
            ImageDef(image_id="b", width=6, height=1, encoding="rle", payload=["2*. 2*A 2*."]),
        ]
    )

    before = [_decode_image(image) for image in doc.images]
    out = optimize(doc, mode="token")
    after = [_decode_image(image) for image in out.images]

    assert before == after
    assert out is not doc
    assert doc.images[0].encoding == "rows"
    assert doc.images[0].payload == ["..AA..", "A....A"]
    assert doc.images[1].encoding == "rle"
    assert doc.images[1].payload == ["2*. 2*A 2*."]


def test_optimizer_tie_prefers_rows_deterministically() -> None:
    doc = PixTXTDocument(
        images=[
            ImageDef(image_id="t", width=0, height=1, encoding="rows", payload=[""]),
        ]
    )

    out = optimize(doc, mode="token")

    assert out.images[0].encoding == "rows"
    assert out.images[0].payload == [""]


def test_optimizer_rejects_non_token_mode() -> None:
    import pytest

    with pytest.raises(ValueError, match="mode must be 'token'"):
        optimize(PixTXTDocument(), mode="size")
