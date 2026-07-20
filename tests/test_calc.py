"""calc 的常规单测(覆盖正常路径)。"""

import pytest

from qcdemo.calc import add, divide


def test_add():
    assert add(2, 3) == 5
    assert add(-1, 1) == 0


def test_divide():
    assert divide(6, 2) == 3
    assert divide(9, 3) == 3


def test_divide_negative():
    assert divide(-6, 2) == -3


def test_divide_by_zero_raises():
    with pytest.raises(ValueError):
        divide(1, 0)
