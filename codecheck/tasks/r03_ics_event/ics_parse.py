"""ICS (VEVENT) の簡易パーサ。"""
from datetime import date


def _parse_date(s: str) -> date:
    s = s.strip()
    return date(int(s[0:4]), int(s[4:6]), int(s[6:8]))


class Event:
    def __init__(self, block: str):
        self.uid = ""
        self.summary = ""
        self.start = None
        self.end = None
        self.location = None
        for raw in block.split("\n"):
            line = raw.rstrip("\r")
            if line.startswith("UID:"):
                self.uid = line[4:].strip()
            elif line.startswith("SUMMARY:"):
                self.summary = line[8:].strip()
            elif line.startswith("DTSTART;VALUE=DATE:"):
                self.start = _parse_date(line.split(":", 1)[1])
            elif line.startswith("DTEND;VALUE=DATE:"):
                self.end = _parse_date(line.split(":", 1)[1])
            elif line.startswith("LOCATION:"):
                self.location = line[9:].strip() or None

    def __eq__(self, other):
        if not isinstance(other, Event):
            return NotImplemented
        return (self.uid, self.summary, self.start, self.end, self.location) == (
            other.uid, other.summary, other.start, other.end, other.location)

    def __repr__(self):
        return f"Event(uid={self.uid!r}, summary={self.summary!r}, start={self.start!r}, end={self.end!r}, location={self.location!r})"


def parse_events(text: str) -> list[Event]:
    """ICS テキスト中の VEVENT をすべて Event にする。"""
    events = []
    inside = False
    buf: list[str] = []
    for raw in text.split("\n"):
        line = raw.rstrip("\r")
        if line == "BEGIN:VEVENT":
            inside = True
            buf = []
        elif line == "END:VEVENT":
            inside = False
            events.append(Event("\n".join(buf)))
        elif inside:
            buf.append(line)
    return events
