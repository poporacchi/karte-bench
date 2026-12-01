import sys; sys.path.insert(0, ".")
from ics import make_ics
def test_timed():
    s = make_ics("研究会", "2026-11-14 15:00", "2026-11-14 17:30", "東湊")
    assert "DTSTART;TZID=Asia/Tokyo:20261114T150000" in s and "\r\n" in s and "LOCATION:東湊" in s
def test_allday():
    s = make_ics("学会", "2026-12-31", "2026-12-31")
    assert "DTSTART;VALUE=DATE:20261231" in s and "DTEND;VALUE=DATE:20270101" in s
