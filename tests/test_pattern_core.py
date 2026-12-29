import pytest
import isobar as iso

def test_pref():
    a = iso.PSequence([1, 2, 3], 1)
    b = iso.PSequence([4, 5, 6], 1)
    c = iso.PRef(a)
    assert next(c) == 1
    assert next(c) == 2
    c.pattern = b
    assert next(c) == 4
    assert next(c) == 5
    assert next(c) == 6
    with pytest.raises(StopIteration):
        next(c)

def test_pfunc():
    s = "abc"
    a = iso.PSequence([0, 1, 2], 1)
    b = iso.PFunc(lambda: s[next(a)])
    assert next(b) == 'a'
    assert next(b) == 'b'
    assert next(b) == 'c'
    with pytest.raises(StopIteration):
        next(b)

def test_parrayindex():
    ar = iso.PSequence([[0, 1, 2, 3, 4], [0, 1, 4, 9, 16]])
    a = iso.PSequence([0, 2, 4], 1)
    b = iso.PArrayIndex(ar, a)
    assert next(b) == 0
    assert next(b) == 4
    assert next(b) == 4
    with pytest.raises(StopIteration):
        next(b)

def test_parrayindex_pattern():
    a = iso.PConstant(5)
    b = iso.PConstant(9)
    c = iso.PArrayIndex([a, b], iso.PSequence([0, 1], 2))
    assert list(c) == [5, 9, 5, 9]

def test_pdict():
    a = iso.PDict({
        "a": iso.PSequence([1, 2, 3], 1),
        "b": 4,
        "c": None
    })
    assert list(a) == [
        {"a": 1, "b": 4, "c": None},
        {"a": 2, "b": 4, "c": None},
        {"a": 3, "b": 4, "c": None}
    ]

    a = iso.PDict([{"a": 1}, {"a": 2, }, {"a": 3}])
    b = a["a"].copy()
    assert list(b) == [1, 2, 3]
    assert list(a) == [{"a": 1}, {"a": 2}, {"a": 3}]

def test_pdictkey():
    d1 = {"foo": "bar", "baz": "buzz"}
    d2 = {"foo": "boo", "baz": "bez"}
    a = iso.PSequence(["foo", "baz"], 1)
    b = iso.PDictKey(iso.PSequence([d1, d2]), a)
    assert list(b) == ["bar", "bez"]

def test_pconcatenate():
    a = iso.PSequence([1, 2], 1)
    b = iso.PSequence([3, 4], 1)
    c = iso.PSequence([5], 1)
    d = iso.PConcatenate([a, b, c])
    assert list(d) == [1, 2, 3, 4, 5]

def test_pabs():
    a = iso.PSequence([4, 5, 1, -2, None, 1, -1.5], 1)
    b = iso.PAbs(a)
    assert list(b) == [4, 5, 1, 2, None, 1, 1.5]

def test_pint():
    a = iso.PSequence([4, 5, 1.2, -2.9, None, 1, -1.5], 1)
    b = iso.PInt(a)
    assert list(b) == [4, 5, 1, -2, None, 1, -1]


def test_every_runs_between_blocks_and_is_local_to_one_instance():
    ticks = []
    p = iso.PSequence([1, 2, 3], 3)
    other = iso.PSequence([1, 2, 3], 3)
    assert p.every(2, lambda: ticks.append(len(values))) is p
    values = []
    for _ in range(5):
        values.append(next(p))
        next(other)
    assert values == [1, 2, 3, 1, 2]
    assert ticks == [2, 4]
    p.every(0)
    p.nextn(4)
    assert ticks == [2, 4]


def test_every_can_reset_and_reschedule_a_composed_pattern():
    p = iso.PSeries(1, 1).every(2, "reset")
    assert (p + 10).nextn(5) == [11, 12, 11, 12, 11]
    p.every(3, "reset")
    assert p.nextn(4) == [2, 3, 4, 1]


def test_every_keeps_impulse_actions_and_does_not_tick_twice_in_subclasses():
    class Child(iso.PRandomImpulseSequence):
        def __next__(self):
            return super().__next__()

    base = iso.PRandomImpulseSequence(1, 4).every(2, "generate")
    assert base.nextn(5) == [1] * 5
    assert base.pos == 1
    ticks = []
    child = Child(1, 4).every(2, lambda: ticks.append(True))
    assert child.nextn(5) == [1] * 5
    assert ticks == [True, True]


def test_every_does_not_add_fields_to_dict_events():
    ticks = []
    p = iso.PDict({"value": 42}).every(1, lambda: ticks.append(True))
    assert p.nextn(2) == [{"value": 42}, {"value": 42}]
    assert ticks == [True]


def test_every_works_before_and_after_poll(capsys):
    for poll_first in [False, True]:
        class Series(iso.PSeries):
            pass

        ticks = []
        p = Series(1, 1)
        if poll_first:
            p.poll()
        p.every(2, lambda: ticks.append(True))
        if not poll_first:
            p.poll()
        assert p.nextn(5) == [1, 2, 3, 4, 5]
        assert len(capsys.readouterr().out.splitlines()) == 5
        assert ticks == [True, True]
        p.poll(False)
        assert p.nextn(2) == [6, 7]
        assert ticks == [True] * 3
        assert capsys.readouterr().out == ""
