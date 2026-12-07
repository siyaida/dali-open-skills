"""Motion strip: every Nth frame of a range in one image, to read motion without playing video.

  python scripts/strip.py renders/animatic_frames renders/qc/m1.jpg 0 300 6
  python scripts/strip.py renders/animatic_frames renders/qc/m1.jpg 0 300 6 --cols 8
Missing or empty frames are skipped. Needs Pillow (pip install Pillow).
"""
import argparse, os, sys


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", help="folder with f0000.png frames")
    ap.add_argument("out", help="output image")
    ap.add_argument("start", type=int)
    ap.add_argument("end", type=int)
    ap.add_argument("step", type=int)
    ap.add_argument("--cols", type=int, default=6)
    a = ap.parse_args()
    from PIL import Image, ImageDraw
    path = lambda f: os.path.join(a.folder, "f%04d.png" % f)
    fs = [f for f in range(a.start, a.end + 1, a.step) if os.path.exists(path(f)) and os.path.getsize(path(f)) > 0]
    if not fs:
        sys.exit("no frames %d-%d in %s" % (a.start, a.end, a.folder))
    w, h = 400, 225
    sheet = Image.new("RGB", (a.cols * w, ((len(fs) + a.cols - 1) // a.cols) * h))
    for i, f in enumerate(fs):
        im = Image.open(path(f)).convert("RGB").resize((w, h), Image.LANCZOS)
        ImageDraw.Draw(im).text((6, 4), str(f), fill=(255, 255, 0))
        sheet.paste(im, ((i % a.cols) * w, (i // a.cols) * h))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    sheet.save(a.out, quality=88)
    print("wrote", a.out, "(%d frames)" % len(fs))


if __name__ == "__main__":
    main()
