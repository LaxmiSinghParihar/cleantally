import pytest

from app.services.splits import format_money, parse_money, split


def test_equal_leftover_goes_first():
    assert split("equal", 100, ["", "", ""]) == [34, 33, 33]


def test_percentage():
    assert split("percentage", 101, ["50", "50"]) == [51, 50]
    assert sum(split("percentage", 1000, ["33.33", "33.33", "33.34"])) == 1000


def test_exact():
    assert split("exact", 500, ["2", "3.00"]) == [200, 300]


@pytest.mark.parametrize("kind,total,values", [
    ("percentage", 100, ["50", "49.99"]),
    ("percentage", 100, ["150", "-50"]),
    ("exact", 500, ["2", "2.99"]),
    ("exact", 500, ["x", "5"]),
    ("equal", 0, [""]),
    ("equal", 100, []),
    ("bogus", 100, [""]),
])
def test_invalid(kind, total, values):
    with pytest.raises(ValueError):
        split(kind, total, values)


def test_money_edges():
    assert parse_money(" 12.5 ") == 1250
    assert format_money(-5) == "-0.05"
    for bad in ["1.005", "nan", "inf", "", "1e999"]:
        with pytest.raises(ValueError):
            parse_money(bad)
