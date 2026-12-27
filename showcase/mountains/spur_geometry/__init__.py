"""Survey relief, weathered rock faces and debris for the foreground spurs."""

# Blender's range.py imports directly from the mountains directory. In that
# case spur_geometry has no parent package for the other mountain modules.
IN_MOUNTAINS_PACKAGE = "." in __package__
