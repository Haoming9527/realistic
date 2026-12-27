"""Connect and arrange Cycles shader nodes for the mountain materials."""

import bpy


def connect(tree, kind, **values):
    n = tree.nodes.new("ShaderNode" + kind)
    for key, value in values.items():
        socket = n.inputs[int(key) if key.isdigit() else key]
        if isinstance(value, bpy.types.NodeSocket):
            tree.links.new(value, socket)
        else:
            socket.default_value = value
    return n


def op(tree, operation, a, b):
    n = connect(tree, "Math", **{"0": a, "1": b})
    n.operation = operation
    return n.outputs[0]


def operations(tree, connect, op):
    """Bind scalar and colour operations to one material's node tree."""

    def add(a, b):
        return op(tree, "ADD", a, b)

    def mul(a, b):
        return op(tree, "MULTIPLY", a, b)

    def remap(value, lo, hi, start=0, end=1):
        node = connect(
            tree,
            "MapRange",
            Value=value,
            **{
                "From Min": lo,
                "From Max": hi,
                "To Min": start,
                "To Max": end,
            },
        )
        node.clamp = True
        return node.outputs[0]

    def mix(a, b, factor):
        return connect(tree, "MixRGB", Fac=factor, **{"1": a, "2": b}).outputs[0]

    return add, mul, remap, mix


def arrange(tree):
    # Leave the saved material legible in Blender's shader editor.
    columns = {}
    rows = {}

    def column(node):
        if node not in columns:
            sources = (
                column(link.from_node)
                for socket in node.inputs
                for link in socket.links
            )
            columns[node] = 1 + max(sources, default=-1)
        return columns[node]

    for node in tree.nodes:
        col = column(node)
        node.location = ((col - 9) * 225, rows.get(col, 0))
        rows[col] = node.location.y - (
            520 if node.type in {"MAPPING", "TEX_NOISE"} else 370
        )
