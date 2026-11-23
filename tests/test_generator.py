from contextcollapse import CONDITIONS
from contextcollapse.generate.documents import DocumentGenerator
from contextcollapse.tokens import count_tokens


def test_generate_cell_token_budget():
    gen = DocumentGenerator(seed=1, trials_per_cell=3)
    for condition in CONDITIONS:
        trials = gen.generate_cell(condition, 1024)
        assert len(trials) == 3
        for trial in trials:
            # Document fits under target; prompt scaffolding uses the remainder.
            assert trial.actual_tokens <= 1024
            assert trial.actual_tokens >= 200
            assert trial.expected
            assert trial.question
            assert count_tokens(trial.document) == trial.actual_tokens


def test_suite_size():
    gen = DocumentGenerator(seed=0, trials_per_cell=2)
    trials = gen.generate_suite([1024, 2048])
    assert len(trials) == len(CONDITIONS) * 2 * 2


def test_contradiction_metadata():
    gen = DocumentGenerator(seed=7, trials_per_cell=5)
    trials = gen.generate_cell("contradiction", 1024)
    for trial in trials:
        assert "first_value" in trial.metadata
        assert "second_value" in trial.metadata
        assert trial.metadata["first_value"] != trial.metadata["second_value"]
