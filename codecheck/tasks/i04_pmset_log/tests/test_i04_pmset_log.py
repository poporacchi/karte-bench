import sys; sys.path.insert(0, ".")
from datetime import datetime, timedelta, timezone
from pmset_log import parse_pmset_log, last_wake

SAMPLE = """Time stamp                Domain                Message                                                                      Duration    Delay
==========                ======                =======                                                                      ========    =====
UUID: 1B2E3F4A-0000-4444-8888-ABCDEF012345
2026-10-05 22:58:10 +0900 Sleep               	Entering Sleep state due to 'Clamshell Sleep':TCPKeepAlive=active Using AC (Charge:100%)  839 secs
2026-10-05 23:12:01 +0900 DarkWake            	DarkWake from Deep Idle [CDNVA] : due to RTC/Maintenance Using AC (Charge:100%)  120 secs
2026-10-05 23:14:01 +0900 Kernel Client Acks   	Delivered Demand Sleep notifications to 20 kernel clients
2026-10-06 01:30:44 +0900 Wake                	Wake from Deep Idle [CDNVA] : due to EC.LidOpen/Lid Open
2026-10-06 01:30:45 +0900 Assertions          	PID 123(powerd) Created InternalPreventSleep "Lid Open" 00:00:00  id:0x0  [System: PrevIdle DeclUser kDisp]

Total Sleep/Wakes since boot at 2026-10-01 08:00:00 +0900 :2
"""


def test_parse_basic():
    entries = parse_pmset_log(SAMPLE)
    assert [e["domain"] for e in entries] == ["Sleep", "DarkWake", "Kernel Client Acks", "Wake", "Assertions"]
    assert entries[3]["message"].startswith("Wake from Deep Idle")
    assert entries[2]["message"] == "Delivered Demand Sleep notifications to 20 kernel clients"


def test_time_is_aware_jst():
    e = parse_pmset_log(SAMPLE)[0]
    assert e["time"].tzinfo is not None
    assert e["time"].utcoffset() == timedelta(hours=9)
    assert e["time"].replace(tzinfo=None) == datetime(2026, 10, 5, 22, 58, 10)


def test_message_stripped():
    e = parse_pmset_log(SAMPLE)[0]
    assert e["message"] == e["message"].strip()
    assert e["message"].endswith("839 secs")


def test_empty_and_garbage():
    assert parse_pmset_log("") == []
    assert parse_pmset_log("hello\n\nworld") == []


def test_last_wake_picks_latest_time_not_order():
    entries = parse_pmset_log(SAMPLE)
    entries.reverse()
    lw = last_wake(entries)
    assert lw == datetime(2026, 10, 6, 1, 30, 44, tzinfo=timezone(timedelta(hours=9)))


def test_last_wake_none():
    entries = [e for e in parse_pmset_log(SAMPLE) if e["domain"] == "Sleep"]
    assert last_wake(entries) is None
    assert last_wake([]) is None
