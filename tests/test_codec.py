import pytest

from pixtxt.codec import decode_rle, decode_rows, encode_rle, encode_rows


def test_decode_rows_exact_dimensions() -> None:
    matrix = decode_rows(["..AA", ".A.A"], width=4, height=2)
    assert matrix == [[".", ".", "A", "A"], [".", "A", ".", "A"]]


def test_decode_rows_rejects_height_or_width_mismatch() -> None:
    with pytest.raises(ValueError, match="height"):
        decode_rows(["AA"], width=2, height=2)
    with pytest.raises(ValueError, match="width"):
        decode_rows(["A"], width=2, height=1)


def test_decode_rle_matches_rows_payload() -> None:
    rows_matrix = decode_rows(["..AA.."], width=6, height=1)
    rle_matrix = decode_rle(["2*. 2*A 2*."], width=6, height=1)
    assert rle_matrix == rows_matrix


def test_decode_rle_rejects_height_or_width_mismatch() -> None:
    with pytest.raises(ValueError, match="height"):
        decode_rle(["2*A"], width=2, height=2)
    with pytest.raises(ValueError, match="width"):
        decode_rle(["1*A"], width=2, height=1)


def test_encode_rows_and_decode_rows_roundtrip() -> None:
    matrix = [[".", "A", "."], ["B", "B", "."]]
    assert decode_rows(encode_rows(matrix), width=3, height=2) == matrix


def test_encode_rle_is_deterministic() -> None:
    matrix = [[".", ".", ".", "A", "A", "."]]
    assert encode_rle(matrix) == ["3*. 2*A 1*."]


def test_decode_rle_rejects_invalid_token_format() -> None:
    with pytest.raises(ValueError, match="invalid rle token"):
        decode_rle(["A*2"], width=2, height=1)


def test_decode_rle_rejects_zero_or_leading_zero_counts() -> None:
    with pytest.raises(ValueError, match="invalid rle token"):
        decode_rle(["0*A"], width=1, height=1)
    with pytest.raises(ValueError, match="invalid rle token"):
        decode_rle(["01*A"], width=1, height=1)


def test_encode_rejects_non_single_char_cells() -> None:
    with pytest.raises(ValueError, match="one character"):
        encode_rows([["AA"]])
    with pytest.raises(ValueError, match="one character"):
        encode_rle([["AA"]])
