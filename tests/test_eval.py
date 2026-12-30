from eval.run_eval import precision


def test_precision():
    assert (
        precision(["Repo/A", "repo/a", "b", "c", "d", "e"], ["repo/a", "b", "e"]) == 0.4
    )
    assert precision([], ["a"]) == 0
