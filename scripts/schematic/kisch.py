"""Small writer for KiCad 10 schematics (s-expression), used by build.py.

Parts come from the KiCad 10 standard symbol libraries and are embedded in
`lib_symbols` (derived symbols flattened). Every pin gets a short wire stub
and, at its end, a net label, a hierarchical label, a power symbol or a
no-connect flag; pins of one net on one side of a part are joined by a wire.
Coordinates are millimetres on the 1.27 mm grid, y pointing down.
"""

import math
import os
import uuid

from sexp import Q, dump, find, find1, parse

SYMBOL_DIR = os.environ.get("KICAD10_SYMBOL_DIR", "/usr/share/kicad/symbols")
PROJECT = "drais"
NAMESPACE = uuid.UUID("5b0a2f6e-6a3e-4d8e-9a43-1f1b6c0d7a10")
STUB = 2.54
GRID = 1.27

# Power symbols: the net name is the symbol name; the body points down (ground) or up.
GROUND_SYMBOLS = {"GND"}
SUPPLY_SYMBOLS = {"+3V3", "+12V", "+3.3VA", "VBUS"}

_lib_cache = {}


def uid(*parts):
    """Stable UUID from a name, so a rebuild keeps every UUID."""
    return Q(str(uuid.uuid5(NAMESPACE, "/".join(str(p) for p in parts))))


def snap(v):
    return round(round(v / GRID) * GRID, 4)


def _library(lib):
    if lib not in _lib_cache:
        with open(os.path.join(SYMBOL_DIR, lib + ".kicad_sym"), encoding="utf-8") as f:
            tree = parse(f.read())
        _lib_cache[lib] = {s[1]: s for s in find(tree, "symbol")}
    return _lib_cache[lib]


def load_symbol(lib_id):
    """The symbol as embedded in a schematic: named `Lib:Name`, derived symbols flattened."""
    lib, name = lib_id.split(":")
    syms = _library(lib)
    child = syms[name]
    ext = find1(child, "extends")
    if not ext:
        sym = [x for x in child]
        sym[1] = Q(lib_id)
        return sym
    parent = syms[ext[1]]
    child_props = {p[1]: p for p in find(child, "property")}
    out = ["symbol", Q(lib_id)]
    for item in parent[2:]:
        if isinstance(item, list) and item[0] == "property" and item[1] in child_props:
            out.append(child_props.pop(item[1]))
        elif isinstance(item, list) and item[0] == "symbol":
            sub = [x for x in item]
            sub[1] = Q(sub[1].replace(parent[1], name, 1))
            out.append(sub)
        else:
            out.append(item)
    # Child-only properties (e.g. a description) go after the parent's.
    idx = max(i for i, x in enumerate(out) if isinstance(x, list) and x[0] == "property")
    for p in child_props.values():
        idx += 1
        out.insert(idx, p)
    return out


def symbol_pins(sym):
    """Pins of unit 1 / body style 1: number -> (x, y, angle, name, type) in library coordinates."""
    pins = {}
    for sub in find(sym, "symbol"):
        tail = sub[1].rsplit("_", 2)
        if len(tail) == 3 and (tail[1] not in ("0", "1") or tail[2] not in ("0", "1")):
            continue
        for p in find(sub, "pin"):
            at = find1(p, "at")
            num = find1(p, "number")[1]
            pins.setdefault(num, (float(at[1]), float(at[2]), float(at[3]), find1(p, "name")[1], p[1]))
    return pins


def rotate(x, y, rot):
    """Screen coordinates (y down) rotated counter-clockwise on screen by `rot` degrees."""
    r = math.radians(rot)
    c, s = round(math.cos(r)), round(math.sin(r))
    return x * c + y * s, -x * s + y * c


def direction_angle(dx, dy):
    if dx > 0.5:
        return 0
    if dy < -0.5:
        return 90
    if dx < -0.5:
        return 180
    return 270


def font(size=1.27, bold=False, italic=False):
    f = ["font", ["size", size, size]]
    if bold:
        f.append(["bold", "yes"])
    if italic:
        f.append(["italic", "yes"])
    return f


def effects(size=1.27, justify=None, hide=False, bold=False):
    e = ["effects", font(size, bold)]
    if justify:
        e.append(["justify"] + justify.split())
    if hide:
        e.append(["hide", "yes"])
    return e


class Sheet:
    """One schematic file; instances are (path, reference offset) pairs set by the project."""

    def __init__(self, file, title, comment="", ref_base=0):
        self.file = file
        self.title = title
        self.comment = comment
        self.uuid = uid("file", file)
        self.items = []
        self.lib = {}
        self.parts = []  # (lib_id, refs list per instance index, element)
        self.instances = []  # (path, ref_offset)
        self.power_count = 0
        self.ref_base = ref_base
        self.pin_at = {}
        self.wires = set()

    # --- primitives -------------------------------------------------------------------------
    def wire(self, x1, y1, x2, y2):
        a, b = (snap(x1), snap(y1)), (snap(x2), snap(y2))
        if a == b or (a, b) in self.wires or (b, a) in self.wires:
            return
        self.wires.add((a, b))
        self.items.append(["wire", ["pts", ["xy", a[0], a[1]], ["xy", b[0], b[1]]],
                           ["stroke", ["width", 0], ["type", "default"]], ["uuid", uid(self.file, "w", a, b)]])

    def p(self, ref_pin):
        """Coordinates of a placed pin, 'R101.2'."""
        ref, num = ref_pin.split(".")
        return self.pin_at[(ref, num)]

    def path(self, *points, junctions=()):
        """A wire through points: 'REF.PIN' strings or (x, y); junctions at the given points."""
        pts = [self.p(q) if isinstance(q, str) else q for q in points]
        for a, b in zip(pts, pts[1:]):
            self.wire(a[0], a[1], b[0], b[1])
        for q in junctions:
            self.junction(*(self.p(q) if isinstance(q, str) else q))
        return pts

    def junction(self, x, y):
        self.items.append(["junction", ["at", snap(x), snap(y)], ["diameter", 0], ["color", 0, 0, 0, 0],
                           ["uuid", uid(self.file, "j", snap(x), snap(y))]])

    def no_connect(self, x, y):
        self.items.append(["no_connect", ["at", snap(x), snap(y)], ["uuid", uid(self.file, "nc", snap(x), snap(y))]])

    def label(self, name, x, y, angle):
        just = "left bottom" if angle in (0, 90) else "right bottom"
        self.items.append(["label", Q(name), ["at", snap(x), snap(y), angle], ["fields_autoplaced", "yes"],
                           effects(justify=just), ["uuid", uid(self.file, "l", name, snap(x), snap(y))]])

    def hlabel(self, name, x, y, angle, shape="bidirectional"):
        just = "left" if angle in (0, 90) else "right"
        self.items.append(["hierarchical_label", Q(name), ["shape", shape], ["at", snap(x), snap(y), angle],
                           ["fields_autoplaced", "yes"], effects(justify=just),
                           ["uuid", uid(self.file, "h", name, snap(x), snap(y))]])

    def text(self, x, y, body, size=1.27, bold=False):
        self.items.append(["text", Q(body), ["exclude_from_sim", "no"], ["at", snap(x), snap(y), 0],
                           effects(size, "left top", bold=bold), ["uuid", uid(self.file, "t", body[:40], x, y)]])

    def note(self, x, y, heading, lines):
        """A bold heading and plain lines below it."""
        self.text(x, y, heading, 2.0, bold=True)
        self.text(x, y + 3.81, "\n".join(lines))

    # --- symbols ------------------------------------------------------------------------------
    def _embed(self, lib_id):
        if lib_id not in self.lib:
            self.lib[lib_id] = load_symbol(lib_id)
        return self.lib[lib_id]

    def symbol(self, lib_id, ref, value, x, y, rot=0, footprint=None, fields=None, extra=None, mirror=False):
        """Place a symbol; `ref` is a prefix plus number (e.g. R101) or #PWR/#FLG (numbered here)."""
        sym = self._embed(lib_id)
        x, y = snap(x), snap(y)
        is_power = bool(find1(sym, "power"))
        props = []
        for p in find(sym, "property"):
            name = p[1]
            if name.startswith("ki_"):
                continue
            val = p[2]
            if name == "Reference":
                val = ref
            elif name == "Value" and value is not None:
                val = value
            elif name == "Footprint" and footprint is not None:
                val = footprint
            eff = find1(p, "effects")
            hidden = bool(eff and find1(eff, "hide")) or (is_power and name == "Reference")
            fx, fy, just = self._field_pos(name, x, y, rot, sym, fields)
            fang = 90 if rot in (90, 270) else 0
            props.append(["property", Q(name), Q(val), ["at", fx, fy, fang], ["show_name", "no"],
                          ["do_not_autoplace", "no"],
                          effects(justify=just, hide=hidden or name not in ("Reference", "Value"))])
        for k, v in (extra or {}).items():
            props.append(["property", Q(k), Q(v), ["at", x, y, 0], ["show_name", "no"], ["do_not_autoplace", "no"],
                          effects(hide=True)])
        flags = {f: (find1(sym, f) or [f, "yes"])[1] for f in ("exclude_from_sim", "in_bom", "on_board")}
        pins = symbol_pins(sym)
        el = ["symbol", ["lib_id", Q(lib_id)], ["at", x, y, rot]] + ([["mirror", "y"]] if mirror else []) + [
              ["unit", 1],
              ["exclude_from_sim", flags["exclude_from_sim"]], ["in_bom", flags["in_bom"]],
              ["on_board", flags["on_board"]], ["dnp", "no"], ["fields_autoplaced", "yes"],
              ["uuid", uid(self.file, "sym", ref, x, y)]] + props
        for num in pins:
            el.append(["pin", Q(num), ["uuid", uid(self.file, "pin", ref, x, y, num)]])
        self.items.append(el)
        self.parts.append((ref, el))
        return pins

    @staticmethod
    def _horizontal(pins, rot):
        pts = [rotate(px, -py, rot) for px, py, *_ in pins.values()]
        return abs(pts[0][0] - pts[-1][0]) > abs(pts[0][1] - pts[-1][1])

    def _field_pos(self, name, x, y, rot, sym, fields):
        """Field position (absolute) and justification as shown on the sheet."""
        flip = rot in (90, 180)  # KiCad shows these fields turned by 180 degrees: swap the justification
        if fields and name in fields:
            dx, dy, just = fields[name]
        else:
            dx, dy, just = self._default_field(name, rot, sym)
        if just and flip:
            just = {"left": "right", "right": "left"}.get(just, just)
        return snap(x + dx), snap(y + dy), just

    def _default_field(self, name, rot, sym):
        pins = symbol_pins(sym)
        if name not in ("Reference", "Value"):
            return 0, 0, None
        if len(pins) <= 2:
            if pins and self._horizontal(pins, rot):
                return 0, (-2.54 if name == "Reference" else 2.54), None
            return 2.54, (-1.27 if name == "Reference" else 1.27), "left"
        pts = [rotate(px, -py, rot) for px, py, *_ in pins.values()]
        top = min(p[1] for p in pts)
        bottom = max(p[1] for p in pts)
        left = min(p[0] for p in pts)
        if name == "Reference":
            return left, top - 1.27, "left"
        return left, bottom + 2.54, "left"

    def power(self, net, x, y, direction):
        """A power symbol with its pin at (x, y): ground points down, supplies up, unless the stub
        points the other way (then the symbol continues the stub)."""
        lib_id = "power:" + net
        if net in GROUND_SYMBOLS:
            rot = 180 if direction == 90 else 0
            vx, vy = 0, 3.81
        else:
            rot = 180 if direction == 270 else 0
            vx, vy = 0, -3.81
        if rot == 180:
            vy = -vy
        self.power_count += 1
        prefix = "#FLG" if net == "PWR_FLAG" else "#PWR"
        ref = f"{prefix}{self.ref_base + self.power_count}"
        self.symbol(lib_id, ref, None, x, y, rot, fields={"Value": (vx, vy, None), "Reference": (0, 0, None)})

    def flag(self, net, x, y):
        """A PWR_FLAG at (x, y), wired to the right to the net (power symbol or label)."""
        self.power("PWR_FLAG", x, y, 90)
        self.wire(x, y, x + 4 * STUB, y)
        self.attach(net, x + 4 * STUB, y, 0)

    def attach(self, net, x, y, direction):
        """Net name at a stub end: power symbol, hierarchical label (H:NAME[:shape]) or label."""
        if net in GROUND_SYMBOLS or net in SUPPLY_SYMBOLS:
            self.power(net, x, y, direction)
        elif net.startswith("H:"):
            parts = net.split(":")
            self.hlabel(parts[1], x, y, direction, parts[2] if len(parts) > 2 else "bidirectional")
        else:
            self.label(net, x, y, direction)

    def part(self, lib_id, ref, value, x, y, rot=0, nets=None, footprint=None, fields=None, stub=STUB,
             extra=None, mirror=False):
        """Place a part and connect its pins: nets maps pin number -> net, '~' for no-connect.

        Pins without an entry stay open (they must be connected by explicit wires).
        """
        pins = self.symbol(lib_id, ref, value, x, y, rot, footprint, fields, extra, mirror)
        if len(pins) == 2 and self._horizontal(pins, rot) and stub == STUB:
            stub = 2 * STUB  # room for the names on both sides of a horizontal two-pin part
        nets = nets or {}
        groups = {}
        seen = set()
        for num, (px, py, ang, _name, _type) in pins.items():
            sx, sy = rotate(px, -py, rot)
            dx, dy = rotate(math.cos(math.radians(ang)), -math.sin(math.radians(ang)), rot)
            if mirror:
                sx, dx = -sx, -dx
            cx, cy = snap(x + sx), snap(y + sy)
            self.pin_at[(ref, num)] = (cx, cy)
            if num not in nets:
                continue
            if (cx, cy) in seen:
                continue
            seen.add((cx, cy))
            out = direction_angle(-dx, -dy)
            net = nets[num]
            if net == "~":
                self.no_connect(cx, cy)
                continue
            if net == "-":  # wired by hand
                continue
            groups.setdefault((net, out), []).append((cx, cy))
        for (net, out), pts in groups.items():
            ox, oy = [1, 0, -1, 0][out // 90], [0, -1, 0, 1][out // 90]
            ends = []
            for cx, cy in pts:
                ex, ey = cx + ox * stub, cy + oy * stub
                self.wire(cx, cy, ex, ey)
                ends.append((snap(ex), snap(ey)))
            if len(ends) == 1:
                self.attach(net, ends[0][0], ends[0][1], out)
                continue
            # Join the stub ends of one side; the name goes on a stub past the first end.
            horizontal = out in (90, 270)
            ends.sort(key=lambda e: e[0] if horizontal else e[1])
            for a, b in zip(ends, ends[1:]):
                self.wire(a[0], a[1], b[0], b[1])
            for e in ends[1:-1]:
                self.junction(*e)
            first = ends[0]
            tx, ty = first[0] + ox * stub, first[1] + oy * stub
            self.junction(*first)
            self.wire(first[0], first[1], tx, ty)
            self.attach(net, tx, ty, out)
        return pins

    # --- file -----------------------------------------------------------------------------------
    def render(self, date, rev, page_paths, root_uuid=None):
        """The file; `page_paths` maps each part to per-instance (path, reference) lists."""
        out = ["kicad_sch", ["version", 20260306], ["generator", Q("eeschema")], ["generator_version", Q("10.0")],
               ["uuid", root_uuid or self.uuid], ["paper", Q("A4")],
               ["title_block", ["title", Q(self.title)], ["date", Q(date)], ["rev", Q(rev)],
                ["company", Q("UNIMOC")], ["comment", 1, Q(self.comment)]],
               ["lib_symbols"] + list(self.lib.values())]
        for item in self.items:
            if item[0] == "symbol":
                ref = item[find_index(item, "property")][2]
                inst = ["instances", ["project", Q(PROJECT)] + [
                    ["path", Q(path), ["reference", Q(renumber(ref, offset))], ["unit", 1]]
                    for path, offset in self.instances]]
                out.append(item + [inst])
            else:
                out.append(item)
        if root_uuid:
            out.append(["sheet_instances", ["path", Q("/"), ["page", Q("1")]]])
        out.append(["embedded_fonts", "no"])
        return dump(out) + "\n"


def find_index(el, key):
    for i, x in enumerate(el):
        if isinstance(x, list) and x and x[0] == key:
            return i
    raise KeyError(key)


def renumber(ref, offset):
    """R501 with offset 100 -> R601; power references get the offset as a suffix block."""
    if not offset:
        return ref
    head = ref.rstrip("0123456789")
    num = int(ref[len(head):])
    return f"{head}{num + offset}"
