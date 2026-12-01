import sys; sys.path.insert(0, ".")
import pytest
from windows import sliding_windows, chunk_with_overlap


def test_tail_covered():
    assert sliding_windows([1, 2, 3, 4, 5], 3, 2) == [[1, 2, 3], [3, 4, 5]]
    assert sliding_windows([1, 2, 3, 4, 5, 6], 3, 2) == [[1, 2, 3], [3, 4, 5], [5, 6]]
    assert sliding_windows([1, 2, 3, 4], 3, 2) == [[1, 2, 3], [3, 4]]


def test_step_equals_size():
    assert sliding_windows(list("abcdefg"), 3, 3) == [list("abc"), list("def"), list("g")]


def test_small_inputs():
    assert sliding_windows([], 3, 1) == []
    assert sliding_windows([1], 3, 1) == [[1]]
    assert sliding_windows([1, 2, 3], 3, 1) == [[1, 2, 3]]


def test_all_items_present_and_order():
    items = list(range(23))
    out = sliding_windows(items, 5, 3)
    flat = sorted({x for w in out for x in w})
    assert flat == items
    assert [w[0] for w in out] == [0, 3, 6, 9, 12, 15, 18]


def test_errors():
    with pytest.raises(ValueError):
        sliding_windows([1], 0, 1)
    with pytest.raises(ValueError):
        sliding_windows([1], 1, 0)
    with pytest.raises(ValueError):
        chunk_with_overlap(["a"], 2, 2)


def test_chunk_with_overlap():
    s = [f"s{i}" for i in range(7)]
    assert chunk_with_overlap(s, 3, 1) == [["s0", "s1", "s2"], ["s2", "s3", "s4"], ["s4", "s5", "s6"]]
    assert chunk_with_overlap(s, 4, 1) == [["s0", "s1", "s2", "s3"], ["s3", "s4", "s5", "s6"]]
