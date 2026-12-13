import gc
import secrets
import sys
import time

from machine import Pin, I2C

from lib import clock, sun
from lib.ahtx0 import AHT20
from lib.connect import Connect
from lib.lighting import Lighting
from lib.requester import Requester
from lib.stemma_soil_sensor import StemmaSoilSensor
from lib.germination import (
    phases,
    color,
    SUN_BASE,
    SUN_WIDTH_MIN,
    SUN_WIDTH_MAX,
    SUN_RAMP_MIN,
)

LIGHT_TICK = 60  # seconds between light updates
REPORT_EVERY = 3600  # seconds between sensor POSTs / phase checks
NTP_EVERY = 86400  # seconds between clock re-syncs


def cfg(name: str, default):
    """Settings added with the sun cycle have defaults, so an older secrets.py still boots."""
    return getattr(secrets, name, default)


SUN_REVERSE: bool = cfg("SUN_REVERSE", False)

wifi = Connect(
    ssid=secrets.SSID,
    password=secrets.PASSWORD,
    hostname=secrets.HOSTNAME,
)
wifi.connect()

lights = Lighting(
    cols=cfg("PANEL_COLS", 32),
    rows=cfg("PANEL_ROWS", 8),
    pin=secrets.LIGHT_PIN,
    profile=color,
    max_brightness=cfg("MAX_BRIGHTNESS", 240),
    max_amps=cfg("MAX_AMPS", 4.0),
    serpentine=cfg("PANEL_SERPENTINE", True),
)
i2c = I2C(secrets.I2C_ID, sda=Pin(secrets.SDA_PIN), scl=Pin(secrets.SCL_PIN), freq=20000)
phase_key: str = "germination"
requester = Requester()

gc.enable()


def c_to_f(c_temp: float) -> float:
    return (c_temp * 9 / 5) + 32


def air() -> dict:
    temp_target = phases[phase_key]["temperature"]
    try:
        air_sensor = AHT20(i2c)
        return {
            "temperature": {
                "actual": c_to_f(air_sensor.temperature),
                "target": (c_to_f(temp_target[0]), c_to_f(temp_target[1])),
            },
            "humidity": {
                "actual": air_sensor.relative_humidity,
                "target": phases[phase_key]["humidity"],
            },
        }
    except Exception as er:  # OSError (I2C), RuntimeError (init), ValueError
        return {"error": str(er)}


def soil() -> dict:
    try:
        soil_sensor = StemmaSoilSensor(i2c)
        return {
            "moisture": soil_sensor.get_moisture(),
            "soil_temp": c_to_f(soil_sensor.get_temp()),
        }
    except Exception as er:
        return {"error": str(er)}


def update_lights():
    if not clock.is_synced():
        # No real time yet: don't run the schedule against a 2021 RTC.
        lights.render([0.0] * lights.cols)
        return
    levels = sun.column_levels(
        clock.minute_of_day(),
        phases[phase_key]["duration"],
        lights.cols,
        base=SUN_BASE,
        width_min=SUN_WIDTH_MIN,
        width_max=SUN_WIDTH_MAX,
        ramp_min=SUN_RAMP_MIN,
        reverse=SUN_REVERSE,
    )
    lights.render(levels)


def next_phase(response: dict, current: str) -> str:
    """Phase from the device's notes, or ``current`` if the request failed or the name is unknown."""
    status = response.get("status") or 0
    if not 200 <= status < 300:
        return current
    data = response.get("data")
    notes = data.get("notes") if isinstance(data, dict) else None
    phase = notes.get("phase") if isinstance(notes, dict) else None
    if phase in phases:
        return phase
    if phase is not None:
        print("Ignoring unknown phase:", phase)
    return current


def report():
    global phase_key
    data: dict = {
        "air": air(),
        "soil": soil(),
        "lights": lights.status,
    }
    requester.post(path="data/", data=data)
    response = requester.get(path=f"devices/{secrets.DEVICE_ID}")
    phase_key = next_phase(response, phase_key)


next_report = time.time()
next_ntp = time.time() + NTP_EVERY

while True:
    try:
        now = time.time()
        if now >= next_ntp or not clock.is_synced():
            if wifi.sync_time():
                next_ntp = time.time() + NTP_EVERY
            now = time.time()

        try:
            update_lights()
        except Exception as exc:
            print("Light update failed:", exc)

        if now >= next_report:
            next_report = now + REPORT_EVERY
            try:
                report()
            except Exception as exc:
                print("Report failed:", exc)

        gc.collect()
        time.sleep(LIGHT_TICK)
    except KeyboardInterrupt:
        print("Interrupted")
        lights.turn_off()
        sys.exit(0)
