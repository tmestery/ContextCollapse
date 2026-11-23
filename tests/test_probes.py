import random

from contextcollapse.generate import load_probes, validate_probes
from contextcollapse.generate.haystack import iter_filler
from contextcollapse.score.matching import answer_in_text


def test_probe_set_is_valid():
    errors = validate_probes(load_probes())
    assert errors == [], "\n".join(errors)


def test_probe_set_size():
    assert len(load_probes()) >= 60


def test_filler_never_mentions_probe_entities_or_values():
    probes = load_probes()
    rng = random.Random(0)
    topics = sorted({p.topic for p in probes})
    paragraphs = []
    for topic in topics:
        stream = iter_filler(rng, topic=topic, topic_ratio=0.7)
        paragraphs.extend(next(stream) for _ in range(40))
    text = "\n".join(paragraphs)
    assert not any(ch.isdigit() for ch in text)
    for probe in probes:
        assert not answer_in_text(text, probe.entity), probe.entity
        for m in probe.near_misses:
            assert not answer_in_text(text, m.entity), m.entity


def test_filler_is_not_repetitive():
    stream = iter_filler(random.Random(1))
    paragraphs = [next(stream) for _ in range(500)]
    assert len(set(paragraphs)) > 490
