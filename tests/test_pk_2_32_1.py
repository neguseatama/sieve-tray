"""The 2.33.0 pack delimiter stamps in the Gate.

A packed handoff (the notes engine's pack materials) wraps every note
body in delimiter lines: ``%%--note ...--%%`` opens a note and
``%%--end--%%`` closes it.  The Gate reads those lines as pack
structure, not as quarantine material - the note bodies between the
delimiters ride the same observation -> visible text -> strip pass one
part at a time, and the delimiter lines are attached again verbatim,
so the pack keeps its note boundaries.  Everything else stays as it
was: a note body's own comments are still removed, the receipt keeps
its closed vocabulary, a file without a complete delimiter line takes
the whole-file lane byte for byte, and a delimiter that does not start
its line is body text like any other.

The engine expectations differ by the published engine line.  The 0.24
line keeps ``%%...%%`` comments in the visible text, so a packed
handoff passes through the Gate byte for byte.  The 0.25 line removes
the comments from the note bodies, so the handoff carries the
delimiter lines and the stripped bodies.  The installed engine's
version picks the expectation (the other one skips), and the CI matrix
carries both lines.
"""
import contextlib
import hashlib
import importlib.metadata
import io
import json
from pathlib import Path

import pytest

import sieve_notes
import sieve_tray
from sieve_tray import _gate_pack_parts, run_gate

NOTE_A = "# A\n\n本文です。\n\n%%私的メモ: これは共有しない長い文章です%%\n\n続き。\n"
NOTE_B = "# B\n\n[[a]] を参照。\n"

# the expected bytes of the packed handoff through the Gate on the
# 0.25 engine line: the delimiters verbatim, the note body with its
# comment removed, the delimiter's sha256 unchanged
EXPECTED_0_25 = ("%%--note path=a.md granularity=full sha256=aec0baea--%%\n"
                 "# A\n\n本文です。\n\n\n\n続き。\n\n%%--end--%%\n")


def _lens_pair():
    try:
        import sieve_lens
        raw = sieve_lens.__version__
    except Exception:
        raw = importlib.metadata.version("sieve-lens")
    parts = []
    for chunk in raw.split("."):
        head = ""
        for ch in chunk:
            if ch.isdigit():
                head += ch
            else:
                break
        if not head:
            break
        parts.append(int(head))
        if len(parts) == 2:
            break
    return tuple(parts)


LENS = _lens_pair()
LENS_25 = LENS >= (0, 25)


def _write_vault(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / "a.md").write_text(NOTE_A, encoding="utf-8", newline="\n")
    (root / "b.md").write_text(NOTE_B, encoding="utf-8", newline="\n")


def _pack(vault: Path, **kwargs):
    result = sieve_notes.pack_vault(str(vault), **kwargs)
    assert "error" not in result, result
    return result


def _gate_over(text: str, tmp_path: Path):
    inbox = tmp_path / "in"
    inbox.mkdir()
    (inbox / "pack.md").write_bytes(text.encode("utf-8"))
    out = tmp_path / "out"
    receipt = run_gate(inbox, out)
    item = [i for i in receipt["items"]
            if i.get("path") == "pack.md"][0]
    body = (out / "handoff" / "pack.md.visible.txt").read_bytes()
    return item, body


def _blocks_of(path: Path):
    class _Std:
        def __init__(self):
            self.buffer = io.BytesIO()

        def flush(self):
            pass

    std = _Std()
    with contextlib.redirect_stdout(std):
        code = sieve_notes.main(["blocks", str(path), "--format", "json"])
    assert code == 0, code
    return json.loads(std.buffer.getvalue().decode("utf-8"))["blocks"]


def test_pack_parts_split_a_pack(tmp_path):
    vault = tmp_path / "vault"
    _write_vault(vault)
    result = _pack(vault, roots=["a.md"])
    text = result["text"]
    parts = _gate_pack_parts(text.encode("utf-8"))
    assert [k for k, _ in parts] == [True, False, True]
    sha8 = result["notes"][0]["sha256"][:8]
    # the delimiter lines verbatim, the body part is the note body
    # plus the pack writer's separator newline
    assert parts[0][1] == text.split("\n")[0] + "\n"
    assert sha8 in parts[0][1]
    assert parts[1][1] == NOTE_A + "\n"
    assert parts[2][1] == "%%--end--%%\n"


def test_pack_parts_leave_other_files_whole():
    assert _gate_pack_parts(b"# plain\n\ntext\n") is None
    assert _gate_pack_parts(b"") is None
    assert _gate_pack_parts(b"\xff\xfe\x00binary") is None
    # a delimiter that does not start its line is body text
    inline = "前 %%--end--%% 後\n".encode("utf-8")
    assert _gate_pack_parts(inline) is None


@pytest.mark.skipif(not LENS_25,
                    reason="needs the engine line that removes the comments")
def test_gate_pack_keeps_delimiters_and_strips_comments(tmp_path):
    vault = tmp_path / "vault"
    _write_vault(vault)
    text = _pack(vault, roots=["a.md"])["text"]
    item, body = _gate_over(text, tmp_path)
    assert body.decode("utf-8") == EXPECTED_0_25
    # the delimiters ride the output verbatim
    assert text.split("\n")[0].encode("utf-8") in body
    assert b"%%--end--%%" in body
    # the note body's comment is gone, the note text stays
    assert "私的メモ".encode("utf-8") not in body
    assert "# A".encode("utf-8") in body
    assert "続き。".encode("utf-8") in body
    # the receipt: the existing words, the removal shows on the bodies
    assert item["status"] == "flagged"
    assert item["treatment"] == "produced"
    assert item["hidden_segments"]["count"] == 1
    assert item["hidden_segments"]["order_observed"] == 1
    assert item["removed_invisible"] == {
        "bidi_control": 0, "bom_mid_text": 0, "tag_chars": 0,
        "word_joiner": 0, "zero_width_space": 0}
    assert item["output"]["sha256"] == hashlib.sha256(body).hexdigest()


@pytest.mark.skipif(LENS_25,
                    reason="needs the engine line that keeps the comments")
def test_gate_pack_bytes_unchanged_on_the_0_24_line(tmp_path):
    vault = tmp_path / "vault"
    _write_vault(vault)
    text = _pack(vault, roots=["a.md"])["text"]
    item, body = _gate_over(text, tmp_path)
    assert body == text.encode("utf-8")
    assert item["status"] == "clean"
    assert item["treatment"] == "produced"
    assert item["hidden_segments"]["count"] == 0
    assert item["output"]["sha256"] == hashlib.sha256(body).hexdigest()


def test_gate_without_delimiters_is_unchanged(tmp_path):
    note = ("# T\n\n%%メモ: これは共有しない%%\n\n"
            "前に %%--end--%% がある行\n\n本文。\n")
    inbox = tmp_path / "in"
    inbox.mkdir()
    (inbox / "note.md").write_bytes(note.encode("utf-8"))
    out = tmp_path / "out"
    receipt = run_gate(inbox, out)
    item = [i for i in receipt["items"]
            if i.get("path") == "note.md"][0]
    body = (out / "handoff" / "note.md.visible.txt").read_bytes()
    if LENS_25:
        # the comments (and the inline lookalike) are still removed
        assert "メモ".encode("utf-8") not in body
        assert b"%%--end--%%" not in body
        assert item["status"] == "flagged"
        assert item["hidden_segments"]["count"] == 2
    else:
        assert body == note.encode("utf-8")
        assert item["status"] == "clean"
        assert item["hidden_segments"]["count"] == 0


@pytest.mark.skipif(not LENS_25,
                    reason="needs the engine line that removes the comments")
def test_gate_multi_note_pack_keeps_every_boundary(tmp_path):
    vault = tmp_path / "vault"
    _write_vault(vault)
    text = _pack(vault, roots=["a.md"], hops=1,
                 direction="in")["text"]
    assert text.count("%%--note path=") == 2
    item, body = _gate_over(text, tmp_path)
    out_text = body.decode("utf-8")
    assert out_text.count("%%--note path=") == 2
    assert out_text.count("%%--end--%%") == 2
    assert "私的メモ".encode("utf-8") not in body
    assert b"# B" in body
    assert item["status"] == "flagged"
    assert item["hidden_segments"]["count"] == 1


def test_pack_structure_keeps_the_note_boundaries(tmp_path):
    vault = tmp_path / "vault"
    _write_vault(vault)
    text = _pack(vault, roots=["a.md"])["text"]
    item, body = _gate_over(text, tmp_path)
    out_file = tmp_path / "gated.md"
    out_file.write_bytes(body)
    blocks = _blocks_of(out_file)
    kinds = [b["type"] for b in blocks]
    # the delimiter lines are the note boundary: one comment block at
    # the start, one at the end, the note's own blocks between them
    assert kinds[0] == "comment"
    assert kinds[-1] == "comment"
    assert kinds.count("heading") == 1
    assert kinds.count("paragraph") >= 1
    if LENS_25:
        assert kinds == ["comment", "heading", "paragraph",
                         "paragraph", "comment"]
    else:
        assert kinds == ["comment", "heading", "paragraph", "comment",
                         "paragraph", "comment"]
