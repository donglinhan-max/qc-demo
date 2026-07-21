"""演示坏改动:eval 代码注入 —— CI 的编译/lint 门都查不出,但 AI Review 清单能抓。"""


def run_user_code(user_input: str):
    # 危险:直接 eval 用户输入(代码注入)。合规实现应白名单解析,而非 eval。
    return eval(user_input)
