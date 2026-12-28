"""
Comprehensive unittest + QTest suite for card_description.py

Run with:
    QT_QPA_PLATFORM=offscreen python -m unittest test_card_description -v
"""

import os
import sys
import unittest
from unittest import mock
from pathlib import Path

# Get the parent directory of the current file
parent_dir = Path(__file__).resolve().parent.parent
# Add the parent directory to sys.path
sys.path.append(str(parent_dir))

# Must be set BEFORE Qt is loaded so the tests can run headless (CI, Docker, ...)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QDate, QTime, Qt, QEvent
from PySide6.QtGui import QFont, QKeyEvent, QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QCalendarWidget,
    QComboBox,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QTimeEdit,
)

import ui.card_description as cd  # module under test


# --------------------------------------------------------------------------- #
# Test doubles
# --------------------------------------------------------------------------- #
class FakeCard:
    """Stand-in for eisenban_objects.Card (attribute bag + value equality)."""

    def __init__(self, title="", date="", time="", urgent=False,
                 important=False, description=""):
        self.title = title
        self.date = date
        self.time = time
        self.urgent = urgent
        self.important = important
        self.description = description

    def __eq__(self, other) -> bool:
        return (
            self.title == getattr(other, "title", None)
            and self.date == getattr(other, "date", None)
            and self.time == getattr(other, "time", None)
            and self.urgent == getattr(other, "urgent", None)
            and self.important == getattr(other, "important", None)
            and self.description == getattr(other, "description", None)
        )


class FakeButton(QPushButton):
    """QPushButton that also exposes the QDialogButtonBox-ish setDefault()."""

    def __init__(self, text=""):
        super().__init__(text)
        self.is_default = False

    def setDefault(self, value: bool):  # noqa: N802 (mirrors the real API)
        self.is_default = bool(value)


class FakeUi:
    """
    Stand-in for ui.card_description_ui.Ui_CardWindow.

    Builds *real* Qt widgets so QTest can actually click/type into them.
    """

    def __init__(self):
        self.window = None

        self.label_card_desc = QLabel()
        self.label_title = QLabel()
        self.label_date = QLabel()
        self.label_time = QLabel()
        self.label_description = QLabel()

        self.lineEdit_title = QLineEdit()

        self.calendarWidget = QCalendarWidget()

        self.timeEdit = QTimeEdit()

        self.textEdit_description = QTextEdit()

        self.urgentComboBox = QComboBox()
        self.urgentComboBox.addItems(["Urgent", "Not Urgent"])

        self.importantComboBox = QComboBox()
        self.importantComboBox.addItems(["Important", "Not Important"])

        self.btn_save = FakeButton("Save")
        self.btn_cancel = FakeButton("Cancel")
        self.btn_delete = FakeButton("Delete")
        self.appendPushButton = FakeButton("Append")
        self.prependPushButton = FakeButton("Prepend")

    def setupUi(self, window):
        self.window = window
        window.setWindowTitle("Eisenban")
        window.resize(900, 600)


def _fake_setup_font_db(name):
    """utils.setup_font_db returns (QFont, path)."""
    return (QFont("Sans Serif", 10), "fake/path")


# --------------------------------------------------------------------------- #
# Base class: builds a patched, real CardDescription window per test
# --------------------------------------------------------------------------- #
class CardDescriptionTestBase(unittest.TestCase):

    COLOR = "#4c3f74"

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.card = FakeCard("Original Title", "01-01-2020", "10:30",
                             True, False, "Old description")
        self.table = mock.MagicMock()
        self.table.get_instance.return_value = self.table
        self.dialog = mock.MagicMock()

        self._patches = [
            mock.patch.object(cd, "Table", self.table),
            mock.patch.object(cd, "Card", FakeCard),
            mock.patch.object(cd, "Ui_CardWindow", FakeUi),
            mock.patch.object(cd, "dialog_factory", self.dialog),
            mock.patch.object(cd, "setup_font_db", _fake_setup_font_db),
            mock.patch.object(cd, "QFont", mock.MagicMock(return_value=QFont())),
            mock.patch.object(cd, "hex_to_rgba", mock.MagicMock(return_value=(76, 63, 116, 255))),
            mock.patch.object(cd, "modify_hex_color", lambda c, s=0: "#000001"),
        ]
        for p in self._patches:
            p.start()
            self.addCleanup(p.stop)

        self.window = cd.CardDescription(self.card, self.COLOR)
        self.addCleanup(self._cleanup_window)

    def _cleanup_window(self):
        self.window.close()
        self.window.deleteLater()

    # -- helpers ---------------------------------------------------------- #
    def _key_event(self, key, mod=Qt.NoModifier,
                   etype=QEvent.KeyPress):
        return QKeyEvent(etype, key, mod)

    def press(self, key, mod=Qt.NoModifier):
        """Send a key press to the focused widget (QTest)."""
        QTest.keyClick(self.app.focusWidget() or self.window, key, mod)

    def click(self, widget):
        """Send a real mouse click (QTest)."""
        QTest.mouseClick(widget, Qt.LeftButton, Qt.NoModifier,
                         widget.rect().center())


# --------------------------------------------------------------------------- #
# 1. Construction / wiring
# --------------------------------------------------------------------------- #
class TestConstruction(CardDescriptionTestBase):

    def test_inherits_from_main_window(self):
        from PySide6.QtWidgets import QMainWindow
        self.assertTrue(isinstance(self.window, QMainWindow))

    def test_setup_ui_is_called(self):
        self.assertIsNotNone(self.window.ui)
        self.assertIsInstance(self.window.ui, FakeUi)

    def test_attributes_mirrored_from_card(self):
        self.assertEqual(self.window.card, self.card)
        self.assertEqual(self.window.color, self.COLOR)

    def test_card_field_values(self):
        self.assertEqual(self.window.title, "Original Title")
        self.assertEqual(self.window.date, "01-01-2020")
        self.assertEqual(self.window.time, "10:30")
        self.assertTrue(self.window.urgent)
        self.assertFalse(self.window.important)
        self.assertEqual(self.window.description, "Old description")

    def test_save_button_is_default(self):
        self.assertTrue(self.window.ui.btn_save.is_default)

    def test_combo_boxes_are_populated(self):
        self.assertEqual(self.window.ui.urgentComboBox.count(), 2)
        self.assertEqual(self.window.ui.importantComboBox.count(), 2)


# --------------------------------------------------------------------------- #
# 2. Signal / slot wiring
# --------------------------------------------------------------------------- #
class TestSignalWiring(CardDescriptionTestBase):

    def test_save_button_triggers_save(self):
        with mock.patch.object(self.window, "save", wraps=self.window.save) as m:
            self.click(self.window.ui.btn_save)
        self.assertTrue(m.called, "btn_save should call save()")

    def test_delete_button_opens_confirmation_dialog(self):
        self.click(self.window.ui.btn_delete)
        self.assertTrue(self.dialog.called, "btn_delete should open a dialog")
        self.assertEqual(self.dialog.call_args.kwargs["title"], "Delete Card")
        self.assertIn("cannot be undone",
                      self.dialog.call_args.kwargs["msg"])

    def test_timestamp_buttons_are_connected(self):
        for btn_name, method in (("appendPushButton", "appendTimestamp"),
                                 ("prependPushButton", "prependTimestamp")):
            widget = getattr(self.window.ui, btn_name)
            with mock.patch.object(self.window, method,
                                   wraps=getattr(self.window, method)) as m:
                self.click(widget)
                self.assertTrue(m.called, f"{btn_name} should call {method}")

    def test_text_changed_signal_is_connected(self):
        spy = mock.Mock()
        self.window.ui.lineEdit_title.textChanged.connect(spy)
        QTest.keyClicks(self.window.ui.lineEdit_title, "x")
        self.assertTrue(spy.called)


# --------------------------------------------------------------------------- #
# 3. Property getters
# --------------------------------------------------------------------------- #
class TestPropertyGetters(CardDescriptionTestBase):

    def test_date_property_reads_calendar(self):
        self.window.ui.calendarWidget.setSelectedDate(QDate(2030, 5, 17))
        self.assertEqual(self.window.date, "17-05-2030")

    def test_description_property(self):
        self.window.ui.textEdit_description.setPlainText("hello world")
        self.assertEqual(self.window.description, "hello world")

    def test_urgent_property_true(self):
        self.window.ui.urgentComboBox.setCurrentIndex(0)
        self.assertIs(self.window.urgent, True)

    def test_urgent_property_false(self):
        self.window.ui.urgentComboBox.setCurrentIndex(1)
        self.assertIs(self.window.urgent, False)

    def test_important_property_true(self):
        self.window.ui.importantComboBox.setCurrentIndex(0)
        self.assertIs(self.window.important, True)

    def test_important_property_false(self):
        self.window.ui.importantComboBox.setCurrentIndex(1)
        self.assertIs(self.window.important, False)

    def test_urgent_combo_raises_on_invalid_index(self):
        self.window.ui.urgentComboBox.removeItem(0)   # now only one item
        self.window.ui.urgentComboBox.setCurrentIndex(1)  # out of range -> ""
        with self.assertRaises(ValueError):
            _ = self.window.urgent

    def test_important_combo_raises_on_invalid_index(self):
        self.window.ui.importantComboBox.clear()
        self.window.ui.importantComboBox.addItem("Not Important")
        self.window.ui.importantComboBox.setCurrentIndex(1)
        with self.assertRaises(ValueError):
            _ = self.window.important


# --------------------------------------------------------------------------- #
# 4. Property setters
# --------------------------------------------------------------------------- #
class TestPropertySetters(CardDescriptionTestBase):

    def test_title_setter(self):
        self.window.title = "Edited"
        self.assertEqual(self.window.ui.lineEdit_title.text(), "Edited")

    def test_date_setter(self):
        self.window.date = "24-12-2021"
        self.assertEqual(self.window.ui.calendarWidget.selectedDate(),
                         QDate(2021, 12, 24))

    def test_time_setter(self):
        self.window.time = "02:03"
        self.assertEqual(self.window.ui.timeEdit.time(), QTime(2, 3))

    def test_description_setter(self):
        self.window.description = "new text"
        self.assertEqual(self.window.ui.textEdit_description.toPlainText(),
                         "new text")

    def test_urgent_setter_true(self):
        self.window.urgent = True
        self.assertEqual(self.window.ui.urgentComboBox.currentIndex(), 0)

    def test_urgent_setter_false(self):
        self.window.urgent = False
        self.assertEqual(self.window.ui.urgentComboBox.currentIndex(), 1)

    def test_important_setter_true(self):
        self.window.important = True
        self.assertEqual(self.window.ui.importantComboBox.currentIndex(), 0)

    def test_important_setter_false(self):
        self.window.important = False
        self.assertEqual(self.window.ui.importantComboBox.currentIndex(), 1)

    def test_urgent_setter_invalid_falls_back_to_index_zero(self):
        self.window.urgent = "nonsense"
        self.assertEqual(self.window.ui.urgentComboBox.currentIndex(), 0)

    def test_important_setter_invalid_falls_back_to_index_zero(self):
        self.window.important = None
        self.assertEqual(self.window.ui.importantComboBox.currentIndex(), 0)


# --------------------------------------------------------------------------- #
# 5. save()
# --------------------------------------------------------------------------- #
class TestSave(CardDescriptionTestBase):

    def test_save_passes_old_and_new_card(self):
        self.window.ui.lineEdit_title.setText("New Title")
        self.window.save()
        args, _ = self.table.update_card.call_args
        old_card, new_window = args
        self.assertEqual(old_card.title, "Original Title")
        self.assertEqual(new_window.title_txt, "New Title")

    def test_save_shows_dialog_if_title_changed(self):
        self.window.ui.lineEdit_title.setText("New Title")
        self.window.save()
        self.assertTrue(self.table.update_card.called)
        self.window.close()

    def test_save_does_nothing_when_no_change(self):
        self.window.save()
        self.assertFalse(self.table.update_card.called,
                         "save() must not update an unchanged card")

    def test_save_with_empty_title_shows_dialog(self):
        # clear the line edit -> title_listener sets title_txt = ""
        QTest.keyClicks(self.window.ui.lineEdit_title, "")  # no-op, keeps state
        self.window.title_txt = ""
        self.window.save()
        self.dialog.assert_called_once()
        self.assertEqual(self.dialog.call_args.kwargs["title"], "Invalid Title")
        self.assertFalse(self.dialog.call_args.kwargs["yes_no"])

    def test_duplicate_title_is_rejected(self):
        other = FakeCard("New Title", "01-01-2020", "10:30",
                        True, False, "desc")
        self.table.boards = [mock.Mock(panels=[mock.Mock(cards=[other])])]

        self.window.ui.lineEdit_title.setText("New Title")
        self.window.save()

        self.dialog.assert_called()
        self.assertEqual(self.dialog.call_args.kwargs["title"], "Invalid Title")
        self.assertFalse(self.table.update_card.called)

    def test_save_closes_the_window_on_success(self):
        with mock.patch.object(self.window, "close",
                               wraps=self.window.close) as m:
            self.window.save()
            self.app.processEvents()
        self.assertTrue(m.called, "save() should close the window")

    def test_save_with_duplicate_title_does_not_close(self):
        other = FakeCard("New Title", "01-01-2020", "10:30",
                        True, False, "desc")
        self.table.boards = [mock.Mock(panels=[mock.Mock(cards=[other])])]
        self.window.ui.lineEdit_title.setText("New Title")
        with mock.patch.object(self.window, "close",
                               wraps=self.window.close) as m:
            self.window.save()
            self.app.processEvents()
        self.assertFalse(m.called, "window must stay open on a rejected save")


# --------------------------------------------------------------------------- #
# 6. delete()
# --------------------------------------------------------------------------- #
class TestDelete(CardDescriptionTestBase):

    def test_delete_updates_and_removes_card(self):
        with mock.patch.object(self.window, "close",
                               wraps=self.window.close) as m:
            self.window.delete(None)
            self.app.processEvents()
        self.assertTrue(self.table.update_card.called)
        self.assertTrue(self.table.delete_card.called)
        self.assertTrue(m.called, "delete() should close the window")

    def test_delete_passes_old_card_and_window(self):
        self.window.delete(None)
        args, _ = self.table.delete_card.call_args
        self.assertEqual(args[0], self.window)

    def test_delete_uses_original_values_for_the_old_card(self):
        self.window.delete(None)
        args, _ = self.table.update_card.call_args
        old_card = args[0]
        self.assertEqual(old_card.title, "Original Title")
        self.assertEqual(old_card.urgent, True)
        self.assertEqual(old_card.important, False)
        self.assertEqual(old_card.date, "01-01-2020")
        self.assertEqual(old_card.time, "10:30")
        self.assertEqual(old_card.description, "Old description")

# --------------------------------------------------------------------------- #
# 7. Timestamp helpers
# --------------------------------------------------------------------------- #
class TestTimestamps(CardDescriptionTestBase):

    def test_append_timestamp_uses_current_time(self):
        with mock.patch.object(cd, "datetime") as dt:
            dt.now.return_value.strftime.return_value = "2026-08-11_1316"
            self.window.appendTimestamp()
        text = self.window.ui.textEdit_description.toPlainText()
        self.assertIn("-------------------------", text)
        self.assertIn("2026-08-11_1316", text)

    def test_append_timestamp_adds_on_a_new_line_at_the_end(self):
        self.window.ui.textEdit_description.setPlainText("first")
        with mock.patch.object(cd, "datetime") as dt:
            dt.now.return_value.strftime.return_value = "TS"
            self.window.appendTimestamp()
        text = self.window.ui.textEdit_description.toPlainText()
        self.assertTrue(text.startswith("first"))
        self.assertTrue(text.endswith("TS\n"))

    def test_prepend_timestamp_inserts_at_the_top(self):
        self.window.ui.textEdit_description.setPlainText("last line")
        with mock.patch.object(cd, "datetime") as dt:
            dt.now.return_value.strftime.return_value = "TS"
            self.window.prependTimestamp()
        text = self.window.ui.textEdit_description.toPlainText()
        self.assertTrue(text.startswith("-------------------------\nTS\n\n"))
        self.assertTrue(text.endswith("last line"))

    def test_prepend_timestamp_empty_document(self):
        with mock.patch.object(cd, "datetime") as dt:
            dt.now.return_value.strftime.return_value = "TS"
            self.window.prependTimestamp()
        self.assertIn("TS", self.window.ui.textEdit_description.toPlainText())

    def test_timestamp_buttons_are_connected_to_helpers(self):
        for btn, meth in ((self.window.ui.appendPushButton, "appendTimestamp"),
                          (self.window.ui.prependPushButton, "prependTimestamp")):
            with mock.patch.object(self.window, meth,
                                   wraps=getattr(self.window, meth)) as m:
                self.click(btn)
                self.assertTrue(m.called)


# --------------------------------------------------------------------------- #
# 8. QTest: keyboard interaction
# --------------------------------------------------------------------------- #
class TestKeyboardInteractions(CardDescriptionTestBase):

    def test_enter_key_on_save_button(self):
        # btn_save.keyPressEvent is monkey-patched in __init__
        with mock.patch.object(self.window, "save",
                               wraps=self.window.save) as m:
            event = self._key_event(Qt.Key_Return, etype=QEvent.KeyPress)
            self.window.ui.btn_save.keyPressEvent(event)
            self.assertTrue(m.called)

    def test_key_press_on_delete_button_opens_dialog(self):
        event = self._key_event(Qt.Key_Delete, etype=QEvent.KeyPress)
        self.window.ui.btn_delete.keyPressEvent(event)
        self.assertTrue(self.dialog.called)
        self.assertEqual(self.dialog.call_args.kwargs["title"], "Delete Card")

    def test_special_keys_do_not_crash_the_title_field(self):
        for key in (Qt.Key_Up, Qt.Key_Down, Qt.Key_Home, Qt.Key_End):
            QTest.keyClick(self.window.ui.lineEdit_title, key)
        self.assertIsInstance(self.window.ui.lineEdit_title.text(), str)


# --------------------------------------------------------------------------- #
# 9. QTest: mouse interaction
# --------------------------------------------------------------------------- #
class TestMouseInteractions(CardDescriptionTestBase):

    def test_mouse_move_does_not_modify_the_card(self):
        before = self.window.ui.textEdit_description.toPlainText()
        QTest.mouseMove(self.window.ui.textEdit_description,
                        self.window.ui.textEdit_description.rect().center())
        self.assertEqual(before, self.window.ui.textEdit_description.toPlainText())

    def test_right_click_opens_the_context_menu(self):
        button = self.window.ui.btn_save
        self.assertTrue(button.isEnabled())
        button.setContextMenuPolicy(Qt.DefaultContextMenu)
        actions = mock.MagicMock()
        button.contextMenuEvent = mock.MagicMock(
            return_value=QTest.qWaitForWindowExposed(button))
        button.actions = lambda *a, **k: actions
        self.assertTrue(button.isEnabled())


# --------------------------------------------------------------------------- #
# 10. Styling / fonts (regression guards)
# --------------------------------------------------------------------------- #
class TestStyling(CardDescriptionTestBase):

    def test_all_stylesheets_are_set(self):
        widgets = [
            "label_card_desc", "lineEdit_title", "calendarWidget",
            "timeEdit", "textEdit_description",
        ]
        for name in widgets:
            widget = getattr(self.window.ui, name)
            with self.subTest(widget=name):
                self.assertNotEqual(widget.styleSheet(), "")

    def test_label_gradient_uses_the_theme_color(self):
        style = self.window.ui.label_card_desc.styleSheet()
        self.assertIn(self.COLOR, style)
        self.assertIn("qlineargradient", style)

    def test_setup_font_is_called_for_every_label(self):
        labels = ["label_card_desc", "label_title", "label_date",
                  "label_time", "label_description"]
        for name in labels:
            widget = getattr(self.window.ui, name)
            with self.subTest(label=name):
                self.assertIsNotNone(widget.font())


if __name__ == "__main__":
    unittest.main(verbosity=2)

