"""Answers show every character they contain, and nothing in them is fetched."""

import os
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtGui import QTextDocument
from PySide6.QtWidgets import QApplication

from dash_app.ui.bridge.live import pieces
from dash_app.ui.prose import safe


@pytest.fixture(scope="module", autouse=True)
def app():
    return QApplication.instance() or QApplication([])


def shown(text: str) -> str:
    """What a person reads once Qt has drawn it."""
    document = QTextDocument()
    document.setMarkdown(safe(text))
    assert "<img" not in document.toHtml()
    return document.toPlainText().strip()


@pytest.mark.parametrize("text", [
    "Use a List<String> and a Map<K, V>, then stop.",
    "The <div> element, a <br> and <!-- a remark -->.",
    "2*3*4 is 24, 2**3**4 is not, and a_b_c is a name.",
    "def f(*args, **kwargs) and (*p)*2",
    "Fish &amp; chips, &lt;b&gt; and a & b",
    "C:\\temp\\new and \\(x + y\\)",
    "`never closed <img src='http://127.0.0.1/x'>",
    "<img src='//server/share/x.png'>",
    "[note]: http://127.0.0.1/x",
    "a | b | c",
    "__init__ and ~~old~~",
    "#hashtag", "-5 degrees", "+3 points", ">= 5",
])
def test_everything_that_was_written_can_be_read(text):
    assert shown(text) == text


@pytest.mark.parametrize("text, read", [
    ("![our plan](http://127.0.0.1:9/p?private=words)", "our plan (http://127.0.0.1:9/p?private=words)"),
    ("![](file://server/share/x.png)", "file://server/share/x.png"),
    ("See [the page](https://example.com/a_(b)).", "See the page (https://example.com/a_(b))."),
    ("The `<div>` and `a|b` and ``x`y``", "The <div> and a|b and x`y"),
    ("**Bold `a<b`**, *slanted*, ***both*** and _this_", "Bold a<b, slanted, both and this"),
    ("2\\*3", "2*3"),
    ("# Title <i>", "Title <i>"),
    ("- one <b>\n- two", "one <b>\ntwo"),
    ("| a | b |\n|---|---|\n| `x|y` | 1 < 2 | 3 |", "a\nb\nx|y\n1 < 2 | 3"),
    ("words\n---\nmore", "words\n\nmore"),
])
def test_the_marks_that_mean_something(text, read):
    assert shown(text) == read


def test_bold_words_stay_bold():
    document = QTextDocument()
    document.setMarkdown(safe("Plain **strong** plain"))
    assert "font-weight" in document.toHtml()


@pytest.mark.parametrize("part", ["**a ", "*a ", "`a ", "[a](", "_a ", "a <b> ", "\\*", "> ", "a | ", "***"])
def test_a_flood_of_marks_does_not_hold_up_the_window(part):
    began = time.monotonic()
    safe(part * 15_000)
    assert time.monotonic() - began < 2


def test_code_is_left_alone():
    prose, code = pieces("Try List<int>:\n```java\nList<int> a = b*c*d;\n```")
    assert code == {"code": True, "text": "List<int> a = b*c*d;", "language": "java"}
    assert prose["text"] == "Try List\\<int\\>:"
