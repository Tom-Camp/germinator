# 🌱 The Germinator 🦾

The Germinator is a smart plant germination station designed to optimize the growth of seedlings. It 
combines photobiology, temperature control, and temperature, humidity, and soil moisture monitoring.

## Hardware

- [Raspberry Pi Pico W 2](https://vilros.com/products/raspberry-pi-pico-2w)
- [AHT20 Temperature and Humidity Sensor](https://www.adafruit.com/product/4566)
- [I2C Soil Moisture Sensor](https://www.adafruit.com/product/4026)
- [WS2812 8x32 Module Matrix Screen 5V](https://www.aliexpress.us/item/3256803715519232.html)
- [iPower Seedling Heat Mat](https://www.growsupplystore.org/ipower-seedling-heat-mat-heating-pad-48x20-with-digital-thermostat/)

## Sun cycle

The WS2812 panel is driven as 32 columns. During each growth phase's light window a "sun" rises at one end of the
panel, sweeps across, nearly fills the panel at noon, and sets at the other end, over a dimmer base fill of the
whole panel. Dawn and dusk fade in and out over 45 minutes. Times are US Eastern with daylight saving time.

Setup:

- Mount the panel with its long (32-LED) axis along the tray, east to west, 5–15 cm above the plants. Closer gives
  more light and a stronger angle for the seedlings to follow.
- Power the panel from a 5 V supply of at least 5 A, with power fed in at more than one point on the panel. Set
  `MAX_AMPS` in `secrets.py` to about 80% of the supply's rating; frames are dimmed to stay under it.
- After mounting, run `lights.identify()` from the REPL. Column 0 lights red (sunrise end), the far column blue, and
  pixel (0, 0) green. Set `SUN_REVERSE = True` if red is at the west end, and `PANEL_SERPENTINE` if the columns don't
  line up.
- Tune the sun's shape with the `SUN_*` constants in `lib/germination.py`.

A moving light keeps seedlings upright on average. For sturdier stems, a small fan helps more than anything else, along
with enough light. The panel is dim by grow-light standards. A stronger upgrade that keeps the moving sun is 3–6
dimmable full-spectrum + 660 nm LED grow bars, each PWM-switched from the Pico through a logic-level MOSFET or a
constant-current driver with a PWM dim input. The lighting code is written against light "zones" so the bars can
replace the panel.

## Author

- [Tom Camp](https://github.com/Tom-Camp)

## License

This Project is licensed under the AGPL-3.0 License - see the [LICENSE](LICENSE) file for details.