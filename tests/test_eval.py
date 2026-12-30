from eval.run_eval import precision


def test_precision():
    assert (
        precision(["Repo/A", "repo/a", "b", "c", "d", "e"], ["repo/a", "b", "e"]) == 0.4
    )
    assert precision([], ["a"]) == 0


def test_saved_evaluation_evidence():
    import yaml

    from eval.compare import HERE, load_run

    cases = yaml.safe_load((HERE / "workloads.yaml").read_text())
    for directory in (HERE, HERE / "before"):
        run = load_run(directory, cases)
        assert len(run["scores"]) == len(cases)
        counts = run["totals"]
        assert counts["hits"] <= counts["shortlist"] <= counts["pool"]
