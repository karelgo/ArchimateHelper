"""Deterministic layout. No physics, no randomness, all geometry explicit.

Two algorithms, as SPEC.md section 11 asks for:

  banded  horizontal bands per layer in fixed order, elements left to right
          within a band on a 210 by 118 grid with a 170 by 70 element box.
  chain   a left-to-right sequence with wrapping for the elements that form the
          sequence, with anything else banded underneath it.

Running the same model through either twice produces identical coordinates,
which is what makes the exported file byte-stable.
"""

import math

from ..model import element_types as et

PAGE_WIDTH = 1600
PAGE_HEIGHT = 1200

BOX_WIDTH = 170
BOX_HEIGHT = 70
PITCH_X = 210  # 40px horizontal gap
PITCH_Y = 118  # 48px vertical gap

MARGIN_X = 40
COLUMNS = (PAGE_WIDTH - 2 * MARGIN_X + (PITCH_X - BOX_WIDTH)) // PITCH_X  # 7

TITLE_X = MARGIN_X
TITLE_Y = 20
TITLE_WIDTH = PAGE_WIDTH - 2 * MARGIN_X
TITLE_HEIGHT = 60
SCOPE_HEIGHT = 40
CONTENT_TOP = TITLE_Y + TITLE_HEIGHT + SCOPE_HEIGHT + 30

BAND_LABEL_HEIGHT = 22
BAND_LABEL_GAP = 4
BAND_GAP = 20

LEGEND_GAP = 40
LEGEND_HEIGHT = 108
NOTE_HEIGHT = 46

# A page taller than this means the layout has gone wrong; the validator fails
# rather than emitting something nobody can read. Four printed pages deep.
MAX_CANVAS_HEIGHT = 4800

BAND_ORDER = ("motivation", "strategy", "business", "application", "technology", "implementation")


class Box(object):
    def __init__(self, x, y, width, height):
        self.x = int(x)
        self.y = int(y)
        self.width = int(width)
        self.height = int(height)

    @property
    def right(self):
        return self.x + self.width

    @property
    def bottom(self):
        return self.y + self.height

    def overlaps(self, other):
        return not (
            self.right <= other.x
            or other.right <= self.x
            or self.bottom <= other.y
            or other.bottom <= self.y
        )

    def as_tuple(self):
        return (self.x, self.y, self.width, self.height)


class LayoutResult(object):
    def __init__(self):
        self.positions = {}       # element id -> Box
        self.band_labels = []     # (text, Box)
        self.title = None         # Box
        self.scope = None         # Box
        self.legend = None        # Box
        self.note = None          # Box
        self.canvas_height = PAGE_HEIGHT

    def box_for(self, element_id):
        return self.positions[element_id]


def _lay_out_sequence(elements, top, result):
    """Place elements left to right, wrapping. Returns the y below the block."""
    for index, element in enumerate(elements):
        row, column = divmod(index, COLUMNS)
        result.positions[element.id] = Box(
            MARGIN_X + column * PITCH_X,
            top + row * PITCH_Y,
            BOX_WIDTH,
            BOX_HEIGHT,
        )
    rows = int(math.ceil(len(elements) / float(COLUMNS))) if elements else 0
    return top + rows * PITCH_Y


def _lay_out_bands(elements, top, result, skip_ids=None):
    skip_ids = skip_ids or set()
    y = top
    for layer in BAND_ORDER:
        in_band = [
            element
            for element in elements
            if element.layer == layer and element.id not in skip_ids
        ]
        if not in_band:
            continue
        result.band_labels.append(
            (et.LAYER_LABELS[layer], Box(MARGIN_X, y, TITLE_WIDTH, BAND_LABEL_HEIGHT))
        )
        y = _lay_out_sequence(in_band, y + BAND_LABEL_HEIGHT + BAND_LABEL_GAP, result)
        y += BAND_GAP
    return y


def _finish(result, bottom, has_note):
    y = bottom + LEGEND_GAP
    if has_note:
        result.note = Box(MARGIN_X, y, TITLE_WIDTH, NOTE_HEIGHT)
        y += NOTE_HEIGHT + 20
    result.legend = Box(MARGIN_X, y, TITLE_WIDTH, LEGEND_HEIGHT)
    result.canvas_height = max(PAGE_HEIGHT, result.legend.bottom + 40)
    return result


def _start(has_note):
    result = LayoutResult()
    result.title = Box(TITLE_X, TITLE_Y, TITLE_WIDTH, TITLE_HEIGHT)
    result.scope = Box(TITLE_X, TITLE_Y + TITLE_HEIGHT, TITLE_WIDTH, SCOPE_HEIGHT)
    return result


def banded(page):
    """Bands per layer, in the fixed ArchiMate order."""
    result = _start(bool(page.note))
    bottom = _lay_out_bands(page.elements, CONTENT_TOP, result)
    return _finish(result, bottom, bool(page.note))


def chain(page):
    """The sequence types run left to right; everything else is banded below."""
    result = _start(bool(page.note))
    chain_types = set(page.viewpoint.get("chain_types") or [])
    sequence = [element for element in page.elements if element.type in chain_types]
    if not sequence:
        # Nothing to chain: fall back to bands rather than emitting an empty page.
        bottom = _lay_out_bands(page.elements, CONTENT_TOP, result)
        return _finish(result, bottom, bool(page.note))

    label = "Sequence: %s" % ", ".join(
        sorted(set(et.get(element.type).label for element in sequence))
    )
    result.band_labels.append(
        (label, Box(MARGIN_X, CONTENT_TOP, TITLE_WIDTH, BAND_LABEL_HEIGHT))
    )
    bottom = _lay_out_sequence(
        sequence, CONTENT_TOP + BAND_LABEL_HEIGHT + BAND_LABEL_GAP, result
    )
    bottom += BAND_GAP
    bottom = _lay_out_bands(
        page.elements, bottom, result, skip_ids=set(e.id for e in sequence)
    )
    return _finish(result, bottom, bool(page.note))


ALGORITHMS = {"banded": banded, "chain": chain}


def lay_out(page):
    """Run the algorithm named by the viewpoint and check the result is sane."""
    algorithm = ALGORITHMS.get(page.layout)
    if algorithm is None:
        raise ValueError(
            "Unknown layout %r for viewpoint %s; expected one of %s"
            % (page.layout, page.viewpoint_id, ", ".join(sorted(ALGORITHMS)))
        )
    result = algorithm(page)
    _assert_sane(page, result)
    return result


def _assert_sane(page, result):
    missing = [e.id for e in page.elements if e.id not in result.positions]
    if missing:
        raise RuntimeError(
            "layout for %s left %d element(s) unplaced: %s"
            % (page.name, len(missing), ", ".join(missing))
        )
    if result.canvas_height > MAX_CANVAS_HEIGHT:
        raise RuntimeError(
            "layout for %s is %dpx tall, over the %dpx limit; the split rule "
            "should have divided this page" % (page.name, result.canvas_height, MAX_CANVAS_HEIGHT)
        )
    boxes = list(result.positions.values())
    for index, box in enumerate(boxes):
        if box.x < 0 or box.y < 0:
            raise RuntimeError("layout for %s produced a negative coordinate" % page.name)
        if box.right > PAGE_WIDTH:
            raise RuntimeError(
                "layout for %s put an element past the right edge (%d > %d)"
                % (page.name, box.right, PAGE_WIDTH)
            )
        for other in boxes[index + 1 :]:
            if box.overlaps(other):
                raise RuntimeError(
                    "layout for %s overlapped two elements at %s and %s"
                    % (page.name, box.as_tuple(), other.as_tuple())
                )
