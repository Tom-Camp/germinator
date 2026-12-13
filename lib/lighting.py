from lib.neopixel import Neopixel

# WS2812: roughly 20 mA per color channel at full (255) drive.
_MA_PER_UNIT = 20 / 255


class Lighting:
    """WS2812 matrix driven as columns ("light zones").

    Zones contract (what main.py relies on): ``cols``, ``status``,
    ``render(levels)`` with one 0.0-1.0 level per column, and ``turn_off()``.
    A future PWM grow-bar driver can implement the same contract with
    ``cols`` = number of bars.
    """

    def __init__(
        self,
        cols: int,
        rows: int,
        pin: int,
        profile: list,
        max_brightness: int = 255,
        max_amps: float | None = None,
        serpentine: bool = True,
    ):
        self.cols = cols
        self.rows = rows
        self.serpentine = serpentine
        self.profile = profile if isinstance(profile, list) and profile else [(255, 0, 0)]
        self.max_brightness = max(0, min(255, max_brightness))
        self.max_ma = max_amps * 1000 if max_amps else None
        self.status: bool = False
        self._last: list | None = None
        self.pixels = Neopixel(
            num_leds=cols * rows,
            state_machine=0,
            pin=pin,
            mode="GRB",
        )

        # Estimated current of each column at level 1.0, for the limiter.
        scale = _MA_PER_UNIT * self.max_brightness / 255
        self._col_ma = []
        for col in range(cols):
            units = 0
            for row in range(rows):
                rgb = self._color(self.index(col, row))
                units += rgb[0] + rgb[1] + rgb[2]
            self._col_ma.append(units * scale)

        self.turn_off()

    def _color(self, index: int) -> tuple:
        return self.profile[index % len(self.profile)]

    def index(self, col: int, row: int) -> int:
        """Column-major layout; odd columns run backwards on zig-zag panels."""
        if self.serpentine and col % 2:
            row = self.rows - 1 - row
        return col * self.rows + row

    def render(self, levels: list):
        scale = 1.0
        if self.max_ma:
            total = sum(level * ma for level, ma in zip(levels, self._col_ma))
            if total > self.max_ma:
                scale = self.max_ma / total
        bright = [int(max(0.0, min(1.0, level)) * scale * self.max_brightness) for level in levels]
        if bright == self._last:
            return
        for col in range(self.cols):
            b = bright[col]
            for row in range(self.rows):
                i = self.index(col, row)
                self.pixels.set_pixel(i, self._color(i), how_bright=b)
        self.pixels.show()
        self._last = bright
        self.status = any(bright)

    def turn_off(self):
        self.pixels.fill((0, 0, 0))
        self.pixels.show()
        self._last = [0] * self.cols
        self.status = False

    def identify(self):
        """Orientation test: column 0 red (sunrise end), last column blue, pixel (0, 0) green."""
        self.pixels.fill((0, 0, 0))
        for row in range(self.rows):
            self.pixels.set_pixel(self.index(0, row), (255, 0, 0), how_bright=40)
            self.pixels.set_pixel(self.index(self.cols - 1, row), (0, 0, 255), how_bright=40)
        self.pixels.set_pixel(self.index(0, 0), (0, 255, 0), how_bright=40)
        self.pixels.show()
        self._last = None
        self.status = True
