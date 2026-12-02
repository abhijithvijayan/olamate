"""
Vehicle command definitions for the Ola S1 Pro Gen 1.

CommandFromHMI enum extracted from HVDP's MasterCommander. Each command is
a single byte written to CAN ID 0x6BC byte 0 via `cansend vcan0 6BC#XX00...`.

The HMI enum tables are loaded from the adjacent JSON source artifact.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import re
from pathlib import Path

COMMAND_CAN_ID = 0x6BC
CAN_INTERFACE = "vcan0"

# ---------------------------------------------------------------------------
# CommandFromHMI enum — ordinal IS the byte on CAN 0x6BC byte 0
# ---------------------------------------------------------------------------

# Raw enum values are sourced from the decompiled HMI server APKs. See
# hmi_command_enums.json for APK versions and source provenance.
_HMI_ENUM_FILE = Path(__file__).with_name("hmi_command_enums.json")
_HMI_ENUM_DATA = json.loads(_HMI_ENUM_FILE.read_text())
HMI_COMMANDS_BY_PROFILE: dict[str, dict[str, int]] = {
    profile: {entry["name"]: entry["value"] for entry in data["commands"]}
    for profile, data in _HMI_ENUM_DATA["entries"].items()
}

# Keep the most complete Gen 1 map as the compatibility alias used by the CLI.
COMMAND_FROM_HMI: dict[str, int] = HMI_COMMANDS_BY_PROFILE["gen1-moveos5"]
VALUE_TO_NAME: dict[int, str] = {v: k for k, v in COMMAND_FROM_HMI.items()}

HMI_PROFILE_INFO = {
    "gen1-moveos4": {"generation": 1, "label": "Gen 1 · MoveOS 4", "version": "4.6.14"},
    "gen1-moveos5": {"generation": 1, "label": "Gen 1 · MoveOS 5", "version": "5.0.2"},
    "gen2-moveos5": {"generation": 2, "label": "Gen 2 · MoveOS 5", "version": "5.0.4"},
    "gen3-moveos5": {"generation": 3, "label": "Gen 3 · MoveOS 5", "version": "7.1.30"},
}


def hmi_profile_for_version(sw_version: str | None, aosp_version: str | None = None) -> str | None:
    """Match reported scooter versions to an inspected HMI enum profile.

    AOSP/MoveOS version is checked first when available; GetSwVersion reports
    a separate base-software string on some scooters.
    """
    aosp = (aosp_version or "").lower()
    sw = (sw_version or "").lower()
    if "4.66.0.4" in aosp:
        return "gen1-moveos4"
    if "7.1.30" in sw or "7.1.30" in aosp:
        return "gen3-moveos5"
    if "5.0.4" in sw:
        return "gen2-moveos5"
    if "5.0.2" in sw:
        return "gen1-moveos5"
    if "4.0.4" in sw or "4.6.14" in sw:
        return "gen1-moveos4"
    return None

# These can reboot/update the vehicle or alter safety-critical brake behavior.
BLOCKED_COMMAND_NAMES = {
    "Scooter_Reboot", "OTA_Installation_Started", "OTA_Installation_in_Progress",
    "OTA_Installation_Complete", "MCU_Reboot", "HU_Reboot", "DELETE_PROFILE",
    "OTA_MCU_Reset", "Brake_Switch_Fault_Deactivate", "Brake_Switch_Fault_Activate",
    "Brk_Snsr_Fail_detect_AI", "Brk_Snsr_Fail_clear_AI", "USER_CALIBRATION_REQUEST",
    "HILL_HOLD_CALIBRATION_REQ", "SIDE_STAND_DISABLE",
}
BLOCKED_COMMANDS: dict[int, str] = {
    COMMAND_FROM_HMI[name]: name
    for name in BLOCKED_COMMAND_NAMES
    if name in COMMAND_FROM_HMI
}

# These enum values are protocol markers, not rider actions.
NON_ACTION_COMMAND_NAMES = {"No_Command", "Auto_Head_Light_Reserved", "Version_Mismatched"}



# ---------------------------------------------------------------------------
# CLI-friendly command definitions with categories for the dashboard
# ---------------------------------------------------------------------------

@dataclass
class CommandDef:
    slug: str
    byte: int
    label: str
    category: str
    confirm: bool = False


COMMANDS: list[CommandDef] = [
    # Lock / Unlock
    CommandDef("unlock", 0x19, "Unlock (Passcode Auth)", "lock-unlock", confirm=True),
    CommandDef("lock", 0x54, "Lock Now", "lock-unlock"),
    CommandDef("lock-steering", 0x01, "Lock with Steering", "lock-unlock"),
    CommandDef("lock-no-steering", 0x02, "Lock without Steering", "lock-unlock"),
    CommandDef("seat-unlock", 0x03, "Seat Unlock", "lock-unlock", confirm=True),

    # Indicators
    CommandDef("indicator-left-on", 0x20, "Left Indicator ON", "indicators"),
    CommandDef("indicator-left-off", 0x21, "Left Indicator OFF", "indicators"),
    CommandDef("indicator-right-on", 0x22, "Right Indicator ON", "indicators"),
    CommandDef("indicator-right-off", 0x23, "Right Indicator OFF", "indicators"),
    CommandDef("hazard-on", 0x4A, "Hazard ON", "indicators"),
    CommandDef("hazard-off", 0x4B, "Hazard OFF", "indicators"),

    # Lights
    CommandDef("highbeam-on", 0x1A, "High Beam ON", "lights"),
    CommandDef("highbeam-off", 0x1B, "High Beam OFF", "lights"),
    CommandDef("lowbeam-on", 0x1C, "Low Beam ON", "lights"),
    CommandDef("lowbeam-off", 0x1D, "Low Beam OFF", "lights"),
    CommandDef("rear-light-on", 0x1E, "Rear Light ON", "lights"),
    CommandDef("rear-light-off", 0x1F, "Rear Light OFF", "lights"),
    CommandDef("drl-on", 0x24, "DRL ON", "lights"),
    CommandDef("drl-off", 0x25, "DRL OFF", "lights"),
    CommandDef("headlight-on", 0x05, "Headlight ON", "lights"),
    CommandDef("headlight-off", 0x0A, "Headlight OFF", "lights"),
    CommandDef("tmh-lights-on", 0x55, "Take Me Home Lights ON", "lights"),
    CommandDef("tmh-lights-off", 0x56, "Take Me Home Lights OFF", "lights"),

    # Smart Lights
    CommandDef("smart-light-default", 0x2C, "Default", "smart-lights"),
    CommandDef("smart-light-low", 0x2D, "Low Beam", "smart-lights"),
    CommandDef("smart-light-high", 0x2E, "High Beam", "smart-lights"),
    CommandDef("smart-light-smart", 0x2F, "Smart Light", "smart-lights"),
    CommandDef("smart-drl-on", 0x38, "Smart DRL ON", "smart-lights"),
    CommandDef("smart-drl-off", 0x39, "Smart DRL OFF", "smart-lights"),
    CommandDef("auto-headlight-on", 0x3A, "Auto Headlight ON", "smart-lights"),
    CommandDef("auto-headlight-off", 0x3B, "Auto Headlight OFF", "smart-lights"),

    # Drive Modes
    CommandDef("eco-accept", 0x07, "Accept ECO Mode", "drive"),
    CommandDef("eco-reject", 0x06, "Reject ECO Mode", "drive"),
    CommandDef("boost-on", 0x30, "Boost Mode ON", "drive"),
    CommandDef("boost-off", 0x31, "Boost Mode OFF", "drive"),
    CommandDef("reverse", 0x04, "Reverse Mode", "drive", confirm=True),
    CommandDef("ride-now", 0x53, "Ride Now", "drive"),

    # Regen
    CommandDef("regen-default", 0x29, "Default Regen", "regen"),
    CommandDef("regen-city", 0x2A, "City Ride Regen", "regen"),
    CommandDef("regen-highway", 0x2B, "Highway Glide Regen", "regen"),

    # Safety
    CommandDef("hill-hold-on", 0x42, "Hill Hold ON", "safety"),
    CommandDef("hill-hold-off", 0x43, "Hill Hold OFF", "safety"),
    CommandDef("motor-cutoff-on", 0x40, "Motor Cutoff Delay ON", "safety"),
    CommandDef("motor-cutoff-off", 0x41, "Motor Cutoff Delay OFF", "safety"),
    CommandDef("accident-detect-on", 0x32, "Accident Detection ON", "safety"),
    CommandDef("accident-detect-off", 0x33, "Accident Detection OFF", "safety"),
    CommandDef("tow-tamper-on", 0x34, "Tow/Tamper Detection ON", "safety"),
    CommandDef("tow-tamper-off", 0x35, "Tow/Tamper Detection OFF", "safety"),
    CommandDef("tow-tamper-low", 0x4D, "Tow/Tamper Low Sensitivity", "safety"),
    CommandDef("tow-tamper-high", 0x4E, "Tow/Tamper High Sensitivity", "safety"),
    CommandDef("proximity-on", 0x36, "Proximity Unlock ON", "safety"),
    CommandDef("proximity-off", 0x37, "Proximity Unlock OFF", "safety"),
    CommandDef("hazard-brake-on", 0x3C, "Hazard on Hard Brake ON", "safety"),
    CommandDef("hazard-brake-off", 0x3D, "Hazard on Hard Brake OFF", "safety"),
    CommandDef("auto-indicator-on", 0x3E, "Auto Indicator OFF ON", "safety"),
    CommandDef("auto-indicator-off", 0x3F, "Auto Indicator OFF OFF", "safety"),

    # Alarm
    CommandDef("alarm-off", 0x09, "Alarm OFF", "alarm"),
    CommandDef("alarm-unlock", 0x57, "Alarm Unlock", "alarm"),

    # Misc
    CommandDef("vacation-on", 0x44, "Vacation Mode ON", "misc"),
    CommandDef("vacation-off", 0x45, "Vacation Mode OFF", "misc"),
    CommandDef("sidestand-disable", 0x5A, "Side Stand Disable", "misc", confirm=True),
    CommandDef("sidestand-enable", 0x5B, "Side Stand Enable", "misc"),
    CommandDef("trip-reset", 0x15, "Trip Reset", "misc"),
    CommandDef("stop-charge", 0x0D, "Stop Charge", "misc", confirm=True),
    CommandDef("wakeup", 0x62, "HMI Wakeup", "misc"),
    CommandDef("drive-revoke-on", 0x58, "Revoke Drive Access", "misc", confirm=True),
    CommandDef("drive-revoke-off", 0x59, "Restore Drive Access", "misc"),
    CommandDef("passcode-ack", 0x14, "Passcode ACK", "misc"),
]


# Fill in every actionable, non-blocked command from the HMI enum. Existing
# definitions retain their familiar slugs and labels; newly surfaced enum
# entries get a stable slug and a readable label.
_existing_bytes = {command.byte for command in COMMANDS}

def _command_category(name: str) -> str:
    lower = name.lower()
    if "indicator" in lower:
        return "indicators"
    if "alarm" in lower:
        return "alarm"
    if "regen" in lower:
        return "regen"
    if any(token in lower for token in ("beam", "light", "drl", "head_light")):
        return "smart-lights" if "smart" in lower or "auto" in lower else "lights"
    if any(token in lower for token in ("lock", "unlock", "passcode", "cta")):
        return "lock-unlock"
    if any(token in lower for token in ("mode", "drive", "ride", "boost")):
        return "drive"
    if any(token in lower for token in (
        "fault", "brk", "brake", "hill", "safety", "tow", "proximity",
        "sos", "help", "safe", "calibration",
    )):
        return "safety"
    return "misc"

for _name, _byte in COMMAND_FROM_HMI.items():
    if _byte in _existing_bytes or _name in BLOCKED_COMMAND_NAMES or _name in NON_ACTION_COMMAND_NAMES:
        continue
    _slug = re.sub(r"[^a-z0-9]+", "-", _name.lower()).strip("-")
    _label = _name.replace("_", " ").title()
    for _abbr in ("Ai", "Drl", "Hmi", "Cta", "Sos", "Brk", "Bd"):
        _label = _label.replace(_abbr, _abbr.upper())
    COMMANDS.append(CommandDef(_slug, _byte, _label, _command_category(_name), confirm=True))
    _existing_bytes.add(_byte)


COMMAND_BY_SLUG: dict[str, CommandDef] = {c.slug: c for c in COMMANDS}

CATEGORY_LABELS: dict[str, str] = {
    "lock-unlock": "Lock / Unlock",
    "indicators": "Indicators",
    "lights": "Lights",
    "smart-lights": "Smart Lights",
    "drive": "Drive Modes",
    "regen": "Regen",
    "safety": "Safety Features",
    "alarm": "Alarm",
    "misc": "Misc",
}

UNLOCK_REPEAT = 30
UNLOCK_INTERVAL_MS = 100


# ---------------------------------------------------------------------------
# cansend frame building
# ---------------------------------------------------------------------------

def build_command_cansend(command_byte: int) -> str:
    """Build the cansend command string for a CommandFromHMI byte."""
    data_hex = f"{command_byte:02X}" + "00" * 7
    return f"cansend {CAN_INTERFACE} {COMMAND_CAN_ID:03X}#{data_hex}"


def commands_for_profile(profile: str | None) -> list[CommandDef]:
    """Return safe UI actions present in the connected scooter's HMI enum."""
    enum = HMI_COMMANDS_BY_PROFILE.get(profile or "", {})
    if not enum:
        return []
    return [
        cmd for cmd in COMMANDS
        if cmd.byte not in BLOCKED_COMMANDS
        and enum.get(VALUE_TO_NAME.get(cmd.byte, "")) == cmd.byte
    ]


def validate_command(slug: str) -> CommandDef:
    """Look up a command by slug and check it's not blocked."""
    cmd = COMMAND_BY_SLUG.get(slug)
    if cmd is None:
        raise ValueError(f"Unknown command: {slug}")
    if cmd.byte in BLOCKED_COMMANDS:
        raise ValueError(f"Blocked command: {slug} ({BLOCKED_COMMANDS[cmd.byte]})")
    return cmd


# ---------------------------------------------------------------------------
# Serialization for the API
# ---------------------------------------------------------------------------

def commands_info() -> list[dict]:
    categories: dict[str, list[dict]] = {}
    for cmd in COMMANDS:
        if cmd.byte in BLOCKED_COMMANDS:
            continue
        cat = categories.setdefault(cmd.category, [])
        cat.append({
            "slug": cmd.slug,
            "byte": f"0x{cmd.byte:02X}",
            "label": cmd.label,
            "confirm": cmd.confirm,
        })
    return [
        {
            "id": cat_id,
            "label": CATEGORY_LABELS.get(cat_id, cat_id),
            "commands": cmds,
        }
        for cat_id, cmds in categories.items()
    ]
