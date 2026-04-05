from copy import deepcopy

from .codec import decode_rle, decode_rows, encode_rle, encode_rows
from .models import ImageDef, PixTXTDocument


def optimize(doc: PixTXTDocument, mode: str = "token") -> PixTXTDocument:
    if mode != "token":
        raise ValueError("mode must be 'token'")

    out = deepcopy(doc)
    optimized_images: list[ImageDef] = []
    for image in out.images:
        matrix = _decode_image(image)
        rows_payload = encode_rows(matrix)
        rle_payload = encode_rle(matrix)

        rows_len = _payload_text_length(rows_payload)
        rle_len = _payload_text_length(rle_payload)

        if rle_len < rows_len:
            optimized_images.append(
                ImageDef(
                    image_id=image.image_id,
                    width=image.width,
                    height=image.height,
                    encoding="rle",
                    payload=rle_payload,
                    pixels=matrix,
                    palette_name=image.palette_name,
                )
            )
            continue

        optimized_images.append(
            ImageDef(
                image_id=image.image_id,
                width=image.width,
                height=image.height,
                encoding="rows",
                payload=rows_payload,
                pixels=matrix,
                palette_name=image.palette_name,
            )
        )

    out.images = optimized_images
    return out


def _decode_image(image: ImageDef) -> list[list[str]]:
    if image.pixels:
        return image.pixels
    if image.encoding == "rows":
        return decode_rows(image.payload, width=image.width, height=image.height)
    if image.encoding == "rle":
        return decode_rle(image.payload, width=image.width, height=image.height)
    raise ValueError(f"Unsupported image encoding: {image.encoding}")


def _payload_text_length(payload: list[str]) -> int:
    return sum(len(line) for line in payload)
