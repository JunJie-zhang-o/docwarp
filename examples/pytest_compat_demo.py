from docwarp import APILifeCycle

api = APILifeCycle()


class MockMark:
    @staticmethod
    def parametrize(argnames: str, argvalues: list[tuple[int, int]]):
        def decorator(func):
            func._parametrize_args = (argnames, argvalues)
            return func

        return decorator

    @staticmethod
    def skip(reason: str = ""):
        def decorator(func):
            func._skip_reason = reason
            return func

        return decorator


class MockPytest:
    mark = MockMark()


pytest = MockPytest()


@pytest.mark.skip(reason="temporary")
@pytest.mark.parametrize("x, expected", [(1, 2), (2, 4), (3, 6)])
@api.deprecated("2.0.0", "Use test_double_v2", warn=False)
def test_double(x: int, expected: int) -> bool:
    """Test double behavior.

    Parameters
    ----------
    x : int
        input
    expected : int
        expected output

    Returns
    -------
    bool
        pass/fail
    """
    return x * 2 == expected


if __name__ == "__main__":
    print(test_double.__doc__)
    print("skip:", getattr(test_double, "_skip_reason", None))
    print("parametrize:", getattr(test_double, "_parametrize_args", None))
