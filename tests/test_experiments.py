from experimentation.ab_test import lift


def test_lift():
    assert lift(100, 110) == 0.1

