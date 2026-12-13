#!/usr/bin/env python3
"""Generate the historical 128-position X3.4-1963 three-column catalogue."""
import csv
from pathlib import Path

# Reproduced from the X3.4-1963 chart in Burroughs B 2500/B 3500
# Systems Reference Manual, Appendix D, Table D-1; control names
# cross-checked against its Table D-3.
CONTROLS = [
    ("NUL", "Null; all-zero code, used for time or media fill."),
    ("SOM", "Start of Message; begins a message in the 1963 tape protocol."),
    ("EOA", "End of Address; delimits the address portion of a tape message."),
    ("EOM", "End of Message; separates successive messages."),
    ("EOT", "End of Transmission; marks completion of transmission."),
    ("WRU", "Who Are You; requests identification from the receiving station."),
    ("RU", "Are You Ready; readiness enquiry."),
    ("BELL", "Bell; calls for human attention."),
    ("FE", "Format Effector; historical format-control function."),
    ("HT/SK", "Horizontal Tabulation / Skip; advances to a tabulation position."),
    ("LF", "Line Feed; advances the printing position to the next line."),
    ("VT", "Vertical Tabulation; advances to a vertical tabulation position."),
    ("FF", "Form Feed; advances to the next form or page."),
    ("CR", "Carriage Return; returns to the first print position on the line."),
    ("SO", "Shift Out; selects an alternate interpretation of following data."),
    ("SI", "Shift In; restores the normal interpretation of following data."),
    ("DC0", "Device Control 0; device-control function."),
    ("DC1", "Device Control 1; device-control function."),
    ("DC2", "Device Control 2; device-control function."),
    ("DC3", "Device Control 3; device-control function."),
    ("DC4", "Device Control 4; device-control function."),
    ("ERR", "Error; historical error-indication control."),
    ("SYNC", "Synchronous Idle; maintains synchronization."),
    ("LEM", "Logical End of Medium; historical medium-control function."),
    ("S0", "Separator 0; information-separator function."),
    ("S1", "Separator 1; information-separator function."),
    ("S2", "Separator 2; information-separator function."),
    ("S3", "Separator 3; information-separator function."),
    ("S4", "Separator 4; information-separator function."),
    ("S5", "Separator 5; information-separator function."),
    ("S6", "Separator 6; information-separator function."),
    ("S7", "Separator 7; information-separator function."),
]
GRAPHICS = list(' !"#$%&\'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]')
GRAPHICS += ["↑", "←"]
# Graphics occupy code positions 0x20..0x5F inclusive.
assert len(GRAPHICS) == 64, len(GRAPHICS)
GRAPHIC_DEFINITIONS = {
    " ": "Space; separates words and advances the print position.",
    "↑": "Up Arrow; graphic character at historical position 5/14.",
    "←": "Left Arrow; graphic character at historical position 5/15.",
}
def rows():
    for cp, (name, definition) in enumerate(CONTROLS):
        yield f"[{name}]", f"\\x{cp:02X}", definition
    for cp in range(0x20):
        name, definition = CONTROLS[cp]
        yield f"[{name}]", f"\\x{cp:02X}", definition
    for cp, glyph in enumerate(GRAPHICS, start=0x20):
        definition = GRAPHIC_DEFINITIONS.get(glyph, f"Graphic character {glyph!r} at historical code position {cp:02X}.")
        yield glyph, f"\\x{cp:02X}", definition
    for cp in range(0x60, 0x7C):
        yield f"[UNASSIGNED 0x{cp:02X}]", f"\\x{cp:02X}", "Unassigned code position in X3.4-1963."
    yield "[ACK]", r"\x7C", "Acknowledge; affirmative response from a receiver."
    yield "[UNASSIGNED CONTROL 0x7D]", r"\x7D", "Unassigned control position in the reproduced X3.4-1963 chart."
    yield "[ESC]", r"\x7E", "Escape; indicates departure from the basic character set for code extension."
    yield "[DEL]", r"\x7F", "Delete; used to erase or obliterate erroneous or unwanted characters on perforated tape."

def main():
    output = Path("data/ascii_x3_4_1963.csv")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["Character", "ASCII Re-encoding", "Definition"])
        writer.writerows(rows())
    print(f"Wrote {sum(1 for _ in rows())} code-position rows to {output}")

if __name__ == "__main__":
    main()
