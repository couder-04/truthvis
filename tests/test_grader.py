import pytest

from truthvis.grader import grade


def _task(answer, answer_type, aliases=None, atol=0.51, rtol=0.0):
    return {
        "answer": answer,
        "answer_type": answer_type,
        "aliases": aliases or [answer],
        "tolerance": {"atol": atol, "rtol": rtol},
    }


@pytest.mark.parametrize(
    "prediction",
    ["C", "c", "bar C", "Bar C", "category C", "Category C", "The answer is C", "C."],
)
def test_category_aliases(prediction):
    task = _task("C", "category", ["C", "bar C", "category C"])
    assert grade(prediction, task)


def test_category_rejects_other_label():
    task = _task("C", "category", ["C", "bar C", "category C"])
    assert not grade("A", task)
    assert not grade("The tallest bars are A and B", task)


def test_long_category_name():
    task = _task("North", "category", ["North", "slice North"])
    assert grade("slice North", task)
    assert grade("The largest slice is North", task)
    assert not grade("South", task)


def test_numeric_tolerance_and_formatting():
    task = _task("42", "number", atol=0.51)
    assert grade("42", task)
    assert grade("42.0", task)
    assert grade("The value is 42.", task)
    assert not grade("40", task)
    assert not grade("no number here", task)


def test_gauge_tolerance():
    task = _task("37", "number", atol=2.0)
    assert grade("38", task)
    assert grade("about 36", task)
    assert not grade("50", task)


def test_boolean():
    yes = _task("yes", "boolean")
    no = _task("no", "boolean")
    assert grade("Yes", yes)
    assert grade("true", yes)
    assert grade("No, it is not", no)
    assert not grade("yes", no)
    assert not grade("maybe", yes)
