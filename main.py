from pixtxt import dumps, loads, optimize, validate


def main() -> None:
    demo_text = """PixTXT 1

@meta
title: CLI Demo

@palette global
A:#111111
B:#22AAFF

@image hero 3x2 rows
ABA
B.B
"""

    doc = loads(demo_text)
    issues = validate(doc, strict=True)
    optimized = optimize(doc)
    encoded = dumps(optimized)

    print("PixTXT demo summary")
    print(f"- images: {len(doc.images)}")
    print(f"- palettes: {len(doc.palettes)}")
    print(f"- validation issues: {len(issues)}")
    print(f"- optimized encoding: {optimized.images[0].encoding}")
    print(f"- serialized bytes: {len(encoded.encode('ascii'))}")


if __name__ == "__main__":
    main()
