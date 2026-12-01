import sys; sys.path.insert(0, ".")
import dataclasses
from datetime import date
from ics_parse import Event, parse_events

ICS = "\r\n".join([
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "BEGIN:VEVENT",
    "UID:abc-1",
    "SUMMARY:認知症学会 発表",
    "DTSTART;VALUE=DATE:20261121",
    "DTEND;VALUE=DATE:20261122",
    "LOCATION:東湊",
    "END:VEVENT",
    "BEGIN:VEVENT",
    "UID:abc-2",
    "SUMMARY:休診",
    "DTSTART;VALUE=DATE:20261231",
    "END:VEVENT",
    "END:VCALENDAR",
    "",
])


def test_parse_values():
    ev = parse_events(ICS)
    assert len(ev) == 2
    assert ev[0].uid == "abc-1"
    assert ev[0].summary == "認知症学会 発表"
    assert ev[0].start == date(2026, 11, 21)
    assert ev[0].end == date(2026, 11, 22)
    assert ev[0].location == "東湊"
    assert ev[1].uid == "abc-2"
    assert ev[1].end is None
    assert ev[1].location is None
    assert ev[1].start == date(2026, 12, 31)


def test_parse_lf_and_empty():
    assert parse_events("") == []
    ev = parse_events("BEGIN:VEVENT\nSUMMARY:x\nDTSTART;VALUE=DATE:20260101\nLOCATION:\nEND:VEVENT\n")
    assert ev[0].summary == "x" and ev[0].uid == "" and ev[0].location is None


def test_equality():
    a = parse_events(ICS)
    b = parse_events(ICS)
    assert a == b
    assert a[0] != a[1]


def test_struct_dataclass():
    assert dataclasses.is_dataclass(Event)
    names = [f.name for f in dataclasses.fields(Event)]
    assert names == ["uid", "summary", "start", "end", "location"]


def test_struct_direct_construction_and_defaults():
    e = Event("u", "s", date(2026, 1, 1))
    assert (e.uid, e.summary, e.start, e.end, e.location) == ("u", "s", date(2026, 1, 1), None, None)
    assert e == Event(uid="u", summary="s", start=date(2026, 1, 1))
    assert "Event(" in repr(e) and "uid='u'" in repr(e)


def test_struct_generated_init_signature():
    import inspect
    assert "__dataclass_fields__" in Event.__dict__
    params = list(inspect.signature(Event.__init__).parameters)
    assert params == ["self", "uid", "summary", "start", "end", "location"]
    assert Event.__eq__ is not object.__eq__
