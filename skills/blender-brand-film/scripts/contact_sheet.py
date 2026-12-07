"""Tile PNG frames into one contact sheet, each labelled with its frame number.

  python scripts/contact_sheet.py renders/stills renders/qc/sheet.jpg
  python scripts/contact_sheet.py renders/stills renders/qc/sheet.jpg --frames 40,130,300 --cols 3
Needs Pillow (pip install Pillow).
"""
import argparse, os, re, sys


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", help="folder with f0000.png-style frames")
    ap.add_argument("out", help="output image (.jpg or .png)")
    ap.add_argument("--frames", help="comma-separated frame numbers to include (default all)")
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--width", type=int, default=640, help="tile width in pixels (16:9 tiles)")
    a = ap.parse_args()
    from PIL import Image, ImageDraw
    num = lambda f: int(re.search(r"(\d+)", f).group(1))
    fs = sorted((f for f in os.listdir(a.folder) if f.lower().endswith(".png") and re.search(r"\d", f)), key=num)
    if a.frames:
        want = {int(x) for x in a.frames.split(",")}
        fs = [f for f in fs if num(f) in want]
    if not fs:
        sys.exit("no frames found in %s" % a.folder)
    w = a.width; h = w * 9 // 16
    sheet = Image.new("RGB", (a.cols * w, ((len(fs) + a.cols - 1) // a.cols) * h))
    for i, f in enumerate(fs):
        im = Image.open(os.path.join(a.folder, f)).convert("RGB").resize((w, h), Image.LANCZOS)
        ImageDraw.Draw(im).text((8, 6), str(num(f)), fill=(255, 255, 0))
        sheet.paste(im, ((i % a.cols) * w, (i // a.cols) * h))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    sheet.save(a.out, quality=90)
    print("wrote", a.out, "(%d frames)" % len(fs))


if __name__ == "__main__":
    main()
