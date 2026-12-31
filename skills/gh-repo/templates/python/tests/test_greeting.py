from @module@ import greeting


def test_greets() -> None:
    assert greeting("you") == "Hello, you!"
