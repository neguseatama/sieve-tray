"""The 2.37.0 self-check vocabulary lane: the office kinds, the docx
receipt words and the matching findings keys resolve against the
engine modules that own them, and a distribution whose engine cannot
answer one of them prints its name and exits 1.

The real tree answers with nothing missing, the CLI run prints its
ok line and exits 0, and a monkeypatched engine that lost a word makes
the lane report exactly that name - the office lane from the Lens
vocabulary, the receipt lane from the Redact constants and the
matching lane from the Crowd link's own answer.
"""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import sieve_tray  # noqa: E402


def test_sc37_vocabulary_words_resolve_on_the_real_tree():
    assert sieve_tray.self_check_vocabulary_words() == []
    assert sieve_tray.distribution_self_check() == []
    assert sieve_tray._gate_main(["--self-check"]) == 0


def test_sc37_a_lost_office_word_prints_its_name(monkeypatch):
    import sieve_lens
    kinds = tuple(k for k in sieve_lens.OFFICE_EVIDENCE_KINDS
                  if k != "xlsx_hidden_sheet")
    monkeypatch.setattr(sieve_lens, "OFFICE_EVIDENCE_KINDS", kinds)
    missing = sieve_tray.self_check_vocabulary_words()
    assert missing == ["office: xlsx_hidden_sheet"]
    assert sieve_tray.distribution_self_check() == \
        ["office: xlsx_hidden_sheet"]


def test_sc37_a_lost_receipt_word_prints_its_name(monkeypatch):
    import sieve_redact
    original_keys = sieve_redact.DOCX_RECEIPT_KEYS
    original_parts = sieve_redact.DOCX_PART_TYPES
    keys = tuple(k for k in original_keys if k != "emptied_properties")
    monkeypatch.setattr(sieve_redact, "DOCX_RECEIPT_KEYS", keys)
    missing = sieve_tray.self_check_vocabulary_words()
    assert missing == ["receipt: emptied_properties"]
    monkeypatch.setattr(sieve_redact, "DOCX_RECEIPT_KEYS", original_keys)
    monkeypatch.setattr(sieve_redact, "DOCX_PART_TYPES", ())
    assert sieve_tray.self_check_vocabulary_words() == \
        ["receipt: DOCX_PART_TYPES"]


def test_sc37_a_broken_link_answer_prints_its_name(monkeypatch):
    import sieve_crowd
    from sieve_crowd import link as crowd_link

    def broken_link_table(*_args, **_kwargs):
        return {"public_records": 1}

    monkeypatch.setattr(crowd_link, "link_table", broken_link_table)
    missing = sieve_tray.self_check_vocabulary_words()
    assert "matching: external_records" in missing
    assert "matching: matches.zero" in missing
    assert "matching: one_match_permille" in missing


def test_sc37_the_cli_exits_1_when_a_word_is_missing(monkeypatch):
    import sieve_lens
    kinds = tuple(k for k in sieve_lens.OFFICE_EVIDENCE_KINDS
                  if k != "pptx_note")
    monkeypatch.setattr(sieve_lens, "OFFICE_EVIDENCE_KINDS", kinds)
    assert sieve_tray._gate_main(["--self-check"]) == 1
