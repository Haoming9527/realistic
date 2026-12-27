"""Survey tools shared by the central rock face and the eastern saddle."""

# Blender loads range.py with the mountains directory on sys.path.
if "." in __package__:
    from .. import escarpment, spurs
    from ..erosion import planar
    from ..escarpment import fetch
else:
    import escarpment
    import spurs
    from erosion import planar
    from escarpment import fetch
