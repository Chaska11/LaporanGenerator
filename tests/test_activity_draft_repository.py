from datetime import date

from services.activity_draft_repository import ActivityDraftRepository


def test_set_and_get_counts_roundtrip(db):
    repository = ActivityDraftRepository()
    repository.set_count(date(2026, 2, 3), "template_a", "resep_individual", 5)

    saved = repository.get_counts(date(2026, 2, 1), date(2026, 2, 28), "template_a")

    assert saved == {(date(2026, 2, 3), "resep_individual"): 5}


def test_zero_count_removes_the_row(db):
    repository = ActivityDraftRepository()
    repository.set_count(date(2026, 2, 3), "template_a", "resep_individual", 5)
    repository.set_count(date(2026, 2, 3), "template_a", "resep_individual", 0)

    assert repository.get_counts(date(2026, 2, 1), date(2026, 2, 28), "template_a") == {}


def test_counts_are_isolated_by_template_and_period(db):
    repository = ActivityDraftRepository()
    repository.set_count(date(2026, 2, 3), "template_a", "resep_individual", 5)
    repository.set_count(date(2026, 2, 3), "template_b", "resep_individual", 7)
    repository.set_count(date(2026, 3, 3), "template_a", "resep_individual", 9)

    assert repository.get_counts(date(2026, 2, 1), date(2026, 2, 28), "template_a") == {
        (date(2026, 2, 3), "resep_individual"): 5
    }
    assert repository.get_counts(date(2026, 2, 1), date(2026, 2, 28), "template_b") == {
        (date(2026, 2, 3), "resep_individual"): 7
    }
