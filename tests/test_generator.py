from contextcollapse import CONDITIONS
from contextcollapse.generate.documents import CORRECTION_PREFIX, DocumentGenerator, load_probes
from contextcollapse.score.matching import answer_in_text, count_answer
from contextcollapse.tokens import count_tokens

PROBES = {p.id: p for p in load_probes()}


def test_generate_cell_token_budget():
    gen = DocumentGenerator(seed=1, trials_per_cell=3)
    for length in (1024, 4096):
        for condition in CONDITIONS:
            for trial in gen.generate_cell(condition, length):
                assert trial.actual_tokens <= length
                assert trial.actual_tokens >= length * 0.75
                assert count_tokens(trial.document) == trial.actual_tokens


def test_suite_size():
    gen = DocumentGenerator(seed=0, trials_per_cell=2)
    trials = gen.generate_suite([1024, 2048])
    assert len(trials) == len(CONDITIONS) * 2 * 2


def test_cells_are_deterministic_and_independent():
    a = DocumentGenerator(seed=3, trials_per_cell=2).generate_cell("middle", 2048)
    b = DocumentGenerator(seed=3, trials_per_cell=2, conditions=("middle",)).generate_cell(
        "middle", 2048
    )
    assert [t.document for t in a] == [t.document for t in b]


def test_documents_contain_exactly_the_intended_evidence():
    gen = DocumentGenerator(seed=5, trials_per_cell=10)
    for condition in CONDITIONS:
        for trial in gen.generate_cell(condition, 2048):
            probe = PROBES[trial.probe_id]
            doc = trial.document
            gold_count = count_answer(doc, probe.value)
            if condition == "repeated":
                assert doc.count(probe.statement) == 3
                assert gold_count == 3
            elif condition == "contradiction":
                assert doc.count(probe.statement) == 1
                assert doc.count(CORRECTION_PREFIX) == 1
                assert doc.index(probe.statement) < doc.index(CORRECTION_PREFIX)
                assert trial.expected == probe.alt_value
                assert count_answer(doc, probe.alt_value) == 1
            else:
                assert doc.count(probe.statement) == 1
                assert gold_count == 1
            if condition == "near_miss":
                for m in probe.near_misses:
                    assert answer_in_text(doc, m.entity)
                    assert count_answer(doc, m.value) == 1
            else:
                for m in probe.near_misses:
                    assert not answer_in_text(doc, m.entity)


def test_probe_position_matches_condition():
    gen = DocumentGenerator(seed=9, trials_per_cell=5)
    expected = {"early": (0.0, 0.15), "middle": (0.4, 0.6), "late": (0.85, 1.0)}
    for condition, (lo, hi) in expected.items():
        for trial in gen.generate_cell(condition, 4096):
            probe = PROBES[trial.probe_id]
            rel = trial.document.index(probe.statement) / len(trial.document)
            assert lo <= rel <= hi, (condition, rel)
