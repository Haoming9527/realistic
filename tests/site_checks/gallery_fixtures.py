"""Local Pages routing and expected scene data shared by the browser and file checks."""

from pathlib import Path
from urllib.parse import urlsplit

SITE = Path(__file__).resolve().parents[2] / "web"
BENCHMARKS = SITE.parent / "benchmarks"
URL = "https://example.invalid/realistic/"
DATE = "2026-12-26"
SCENES = {
    "pier": ("threejs", "pier", "Harbor", "Three.js"),
    "demo": ("blender", "station", "Departure", "Blender"),
    "hangar": ("unreal", "night-shift", "Night Shift", "Unreal Engine"),
    "iss": ("godot", "iss", "ISS", "Godot 4.5"),
}


def scene_fragment(scene):
    return "#" + SCENES[scene][2].lower().replace(" ", "-")


def optimized_base(scene):
    return "media/optimized/" + ("flight" if scene == "hangar" else scene)


def decoded_size(image):
    # naturalWidth is density-corrected for srcset. Read the decoded pixels.
    return image.evaluate("""async img => {
        const bitmap = await createImageBitmap(img);
        const size = [bitmap.width, bitmap.height];
        bitmap.close();
        return size;
    }""")


def serve(route):
    if not route.request.url.startswith(URL):
        return route.abort()
    file = SITE / urlsplit(route.request.url).path.removeprefix("/realistic/")
    if file.is_dir():
        file /= "index.html"
    if file.resolve().is_relative_to(SITE) and file.is_file():
        return route.fulfill(path=file)
    return route.fulfill(status=404)
