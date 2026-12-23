#!/usr/bin/env python3
"""Fills the home folder with ordinary sample folders for the website pictures
(SETUP=/ext/test/samples.py). The photos are drawn here, layered hills."""
import hashlib
import math
import os
import random
import shutil
import subprocess
import time
import urllib.parse

HOME = os.path.expanduser("~")
for name in ("Empty", "Documents", "Pictures", "Music"):
    shutil.rmtree(os.path.join(HOME, name), ignore_errors=True)


def touch(path, size, day):
    path = os.path.join(HOME, path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.exists(path):
        with open(path, "wb") as f:
            f.write(b" " * size)
    when = time.mktime((2026, 10, day, 10, 24, 0, 0, 0, -1))
    os.utime(path, (when, when))


def photo(path, sky, sun, hills, seed, day):
    rng = random.Random(seed)
    w, h = 1800, 1200
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d"><defs>'
             '<linearGradient id="s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="%s"/>'
             '<stop offset="0.7" stop-color="%s"/></linearGradient></defs>'
             '<rect width="%d" height="%d" fill="url(#s)"/>' % (w, h, sky[0], sky[1], w, h),
             '<circle cx="%d" cy="430" r="75" fill="%s"/>' % (rng.randint(500, 1300), sun)]
    for i, color in enumerate(hills):
        base, amp = 520 + i * 130, 130 - i * 18
        waves = [(rng.uniform(0.6, 1) / (k + 1), rng.uniform(1, 2.2) * (k + 1), rng.uniform(0, 6.3)) for k in range(5)]
        pts = ["%d,%d" % (x, base - amp * sum(a * math.sin(f * 2 * math.pi * x / w + p) for a, f, p in waves) / 1.4)
               for x in range(0, w + 10, 10)]
        parts.append('<polygon fill="%s" points="0,%d %s %d,%d"/>' % (color, h, " ".join(pts), w, h))
    svg = "/tmp/photo.svg"
    with open(svg, "w") as f:
        f.write("".join(parts) + "</svg>")
    path = os.path.join(HOME, path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    import gi
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf
    subprocess.run(["magick", svg, "-quality", "90", path], check=True)
    for version in ("0.16", "0.10"):
        try:
            gi.require_version("GExiv2", version)
            break
        except ValueError:
            pass
    from gi.repository import GExiv2
    meta = GExiv2.Metadata.new()
    meta.open_path(path)
    for tag, value in (("Exif.Photo.FocalLength", "35/1"), ("Exif.Photo.FNumber", "8/1"),
                       ("Exif.Photo.ExposureTime", "1/250"), ("Exif.Photo.ISOSpeedRatings", "200"),
                       ("Exif.Photo.DateTimeOriginal", "2026:10:%02d 10:24:00" % day)):
        meta.set_tag_string(tag, value)
    meta.save_file(path)
    touch(path, 0, day)
    # The thumbnails Files would make; its thumbnailer cannot run in here.
    uri = "file://" + urllib.parse.quote(path)
    for folder, size in (("normal", 128), ("large", 256), ("x-large", 512), ("xx-large", 1024)):
        folder = os.path.join(HOME, ".cache/thumbnails", folder)
        os.makedirs(folder, exist_ok=True)
        GdkPixbuf.Pixbuf.new_from_file_at_size(path, size, size).savev(
            os.path.join(folder, hashlib.md5(uri.encode()).hexdigest() + ".png"), "png",
            ["tEXt::Thumb::URI", "tEXt::Thumb::MTime"], [uri, str(int(os.stat(path).st_mtime))])


# Files only looks for thumbnails of types that some thumbnailer handles.
os.makedirs(os.path.join(HOME, ".local/share/thumbnailers"), exist_ok=True)
with open(os.path.join(HOME, ".local/share/thumbnailers/samples.thumbnailer"), "w") as f:
    f.write("[Thumbnailer Entry]\nExec=/bin/true %u %o\nMimeType=image/jpeg;\n")

dusk = (("#35528c", "#f6b48a"), "#fff0cf", ("#8d7fa8", "#63618f", "#40486f", "#26304d"))
noon = (("#4f9bd9", "#dcefF7"), "#fffbe6", ("#9dc0c9", "#6a9f95", "#3f7a62", "#24523f"))
dawn = (("#6d88b8", "#fbd9c5"), "#fff6e5", ("#b9a5b5", "#8c86a3", "#5d6b86", "#36495f"))
photo("Pictures/Mountains/Ridge at dusk.jpg", *dusk, 3, 17)
photo("Pictures/Mountains/Morning haze.jpg", *dawn, 8, 18)
photo("Pictures/Mountains/Valley trail.jpg", *noon, 5, 18)
photo("Pictures/Mountains/Lookout.jpg", *noon, 21, 18)
for name in ("Birthday", "Garden", "Lake"):
    touch("Pictures/%s/.keep" % name, 0, 4)
for path, size in (("Documents/Budget.ods", 18400), ("Documents/Letters/Cover letter.odt", 21000),
                   ("Documents/Packing list.txt", 640), ("Documents/Recipes/Bread.txt", 900),
                   ("Documents/Recipes/Soup.txt", 1200), ("Documents/Travel/Itinerary.odt", 24600),
                   ("Documents/Travel/Tickets.pdf", 88000), ("Music/Playlists/Road trip.m3u", 300),
                   ("Downloads/Trail map.pdf", 940000), ("Videos/Hike.mp4", 700), ("Projects/Bookshelf/Plan.txt", 800)):
    touch(path, size, 12)
