import csv
import os
import stat
import zipfile

import numpy as np
import pytest

from dash_app.core import paths, store
from dash_app.engine import documents
from dash_app.engine.history import History, Memory
from dash_app.engine.library import Library, Removed


class WordEmbedder:
    """Stands in for the real model: texts that share words point the same way."""

    def sentences(self, texts):
        rows = np.zeros((len(texts), 384), np.float32)
        for row, text in zip(rows, texts):
            for word in text.lower().split():
                row[sum(map(ord, word.strip(".,?"))) % 384] += 1
            row /= max(np.linalg.norm(row), 1e-6)
        return rows


@pytest.fixture
def library():
    return Library(WordEmbedder())


def write(folder, name, text):
    file = folder / name
    file.write_text(text, encoding="utf-8")
    return file


def test_adds_searches_and_removes(library, tmp_path):
    steps = []
    notes = write(tmp_path, "net.md", "TCP resends lost packets. " * 25 + "\n\n" + "Filler text. " * 60)
    resume = write(tmp_path, "me.txt", "Built a flight booking service used by many teams.")
    added = library.add(notes, "notes", steps.append)
    library.add(resume, "resume")
    assert steps[-1] == 1.0 and added.passages >= 2
    assert "TCP" in library.search("lost packets TCP", 1)[0]
    assert "flight" in library.search("tell me about yourself", 2, "resume")[0]
    library.remove(added.id)
    assert [doc.name for doc in library.list()] == ["me.txt"]
    assert len(list(paths.documents_dir().iterdir())) == 1
    # Nothing of a deleted document may linger in the file.
    assert b"resends lost packets" not in paths.database_file().read_bytes()


def test_dash_sees_what_a_file_is_and_the_person_can_say_otherwise(library, tmp_path):
    from dash_app.engine.documents import kind_of

    page = "Sam Example\nWork Experience\nRan a shop for six years.\nEducation:\nCollege\nSKILLS\nPlanning"
    assert kind_of("sam.pdf", page) == "resume"
    assert [kind_of(name, "") for name in ("My CV 2026.docx", "Résumé.pdf", "cv_final.txt")] == ["resume"] * 3
    assert kind_of("discovery.md", "# Skills\nOnly one such heading.") == "notes"
    assert kind_of("shop.py", page) == "code"
    added = library.add(write(tmp_path, "sam.txt", page))
    assert added.kind == "resume" and library.search("ran a shop", 2, "resume")
    library.set_kind(added.id, "notes")
    assert library.list()[0].kind == "notes" and not library.search("ran a shop", 2, "resume")
    with pytest.raises(ValueError):
        library.set_kind(added.id, "poem")


def test_the_same_file_is_not_added_twice(library, tmp_path):
    file = write(tmp_path, "a.txt", "Indexes speed up reads and slow down writes.")
    library.add(file, "notes")
    library.add(file, "notes")
    assert len(library.list()) == 1 and library.reindex() == 1


def test_word_files_and_problem_files(tmp_path):
    word = tmp_path / "cv.docx"
    ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    with zipfile.ZipFile(word, "w") as archive:
        archive.writestr("word/document.xml", f'<w:document xmlns:w="{ns}"><w:body><w:p><w:r>'
                         "<w:t>Led the payments team for two years.</w:t></w:r></w:p></w:body>"
                         "</w:document>")
    assert documents.read_text(word) == "Led the payments team for two years."
    for name, text in (("a.exe", "x" * 40), ("empty.txt", "  "), ("bad.pdf", "not a pdf" * 9)):
        with pytest.raises(documents.DocumentError):
            documents.read_text(write(tmp_path, name, text))
    with pytest.raises(documents.DocumentError, match="older Word file"):
        documents.check(write(tmp_path, "cv.doc", "x" * 40))


def test_passages_keep_all_the_words():
    text = "\n\n".join(f"Paragraph {n} " + "word " * 60 for n in range(12))
    passages = documents.split(text)
    assert all(len(p) <= 800 for p in passages)
    assert all(any(f"Paragraph {n} " in p for p in passages) for n in range(12))


def test_history_finds_saves_exports_and_clears(tmp_path):
    history = History()
    first = history.add("voice", "What is 100% uptime?", "Rare.", "groq", 1.2)
    history.add("text", "Explain indexes", "=Sorted copy", "gemini", 2.0)
    assert [e.question for e in history.find("100%")] == ["What is 100% uptime?"]
    assert history.find("100_") == []
    history.set_saved(first, True)
    assert len(history.find(saved=True)) == 1 and len(history.find(source="text")) == 1
    out = tmp_path / "out.csv"
    assert history.export(out) == 2
    rows = list(csv.reader(out.open(encoding="utf-8-sig")))
    assert rows[1][3] == "'=Sorted copy" and [row[1] for row in rows[1:]] == ["Selected text", "Heard"]
    history.add("text", "Marks?", "**Best:** `a**2 + b**2` and **one more thing**.", "groq", 1.0)
    history.export(out)
    rows = list(csv.reader(out.open(encoding="utf-8-sig")))
    assert rows[1][3] == "Best: `a**2 + b**2` and one more thing."
    history.clear()
    assert history.find() == [] and b"Sorted copy" not in paths.database_file().read_bytes()


def test_memory_is_limited_and_resumes(tmp_path):
    history = History()
    for number in range(4):
        history.add("voice", f"q{number}", f"a{number}", "groq", 1)
    memory = Memory(2, 1)
    assert memory.resume(history, 60) == 2
    assert [m.text for m in memory.messages()] == ["q2", "a2", "q3", "a3"]
    memory.add_image("image/png", "one", "x")
    memory.add_image("image/png", "two", "y")
    assert [m.image[1] for m in memory.messages(images=True) if m.image] == ["two"]
    memory.clear()
    assert len(memory) == 0


def test_deleting_wins_over_reading(library, tmp_path):
    file = write(tmp_path, "slow.txt", "Rooms are held for two minutes. " * 200)

    def clear_midway(part):
        if part > 0.1:
            library.clear()

    with pytest.raises(Removed):
        library.add(file, "notes", clear_midway)
    assert library.list() == [] and not list(paths.documents_dir().iterdir())
    kept = library.add(file, "notes")
    library.reindex(lambda part: library.remove(kept.id) if part < 1 else None)
    assert library.list() == [] and not list(paths.documents_dir().iterdir())


def test_a_stopped_file_leaves_no_copy(library, tmp_path):
    def stop(_part):
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        library.add(write(tmp_path, "a.txt", "Indexes speed up reads. " * 40), "notes", stop)
    assert not list(paths.documents_dir().iterdir())


def test_one_endless_line_is_still_cut_into_passages():
    pieces = documents.split("x" * 50_000)
    assert len(pieces) > 20 and max(map(len, pieces)) < 3_000


def test_memory_stays_small_whatever_was_asked():
    memory = Memory(12, 0)
    for number in range(8):
        memory.add(f"{number} " + "long " * 20_000, "short")
    assert sum(len(m.text) for m in memory.messages()) < 20_000
    assert memory.messages()[-2].text.startswith("7 ")


def test_a_database_that_cannot_be_written_does_not_stop_dash(tmp_path):
    file = tmp_path / "dash.db"
    History(file).add("typed", "Q", "A", "groq", 1.0)
    os.chmod(file, stat.S_IREAD)
    try:
        store.closed.clear()
        history = History(file)
        assert store.closed and history.find() == [] and history.add("typed", "Q", "A", "groq", 1.0)
    finally:
        os.chmod(file, stat.S_IREAD | stat.S_IWRITE)
        store.closed.clear()
    assert len(History(file).find()) == 1  # nothing was lost
