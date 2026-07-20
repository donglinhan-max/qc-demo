"""回归测试(R6)。

历史 bug:divide(x, 0) 曾静默返回 None,污染下游计算。
根因修复后,这里永久守门:除零必须抛 ValueError,绝不能再回退成返回 None。
"""

import pytest

from qcdemo.calc import divide


def test_divide_by_zero_must_raise_not_return_none():
    # 曾经的 bug 行为是返回 None;现在必须抛异常。
    with pytest.raises(ValueError):
        divide(10, 0)

    # 反回退断言:确保没人把它改回"出错返回 None"。
    try:
        divide(10, 0)
    except ValueError:
        pass
    else:  # pragma: no cover
        raise AssertionError("divide by zero 必须抛 ValueError,不允许返回 None")
