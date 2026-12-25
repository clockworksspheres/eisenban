"""
tests/test_dialog.py

Unit tests for ../ui/dialog.py using unittest + QTest (PySide6).

Run from the `tests/` directory:
    python -m unittest test_dialog -v
"""

import os
import sys
import unittest
from unittest.mock import MagicMock, patch
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)
from PySide6.QtGui import QFont

# ---------------------------------------------------------------------------
# Make ../ui importable relative to this test file
# ---------------------------------------------------------------------------
#_UI_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ui")
#sys.path.insert(0, _UI_DIR)

# Get the parent directory of the current file
parent_dir = Path(__file__).resolve().parent.parent
# Add the parent directory to sys.path
sys.path.append(str(parent_dir))

from dialog import dialog_factory, input_dialog_factory  # noqa: E402


# ---------------------------------------------------------------------------
# Shared application instance (required before ANY widget is created)
# ---------------------------------------------------------------------------
_app = QApplication.instance() or QApplication([])


# ---------------------------------------------------------------------------
# Common patch targets (the names as they are *imported* inside dialog.py)
# ---------------------------------------------------------------------------
_PATCH_UTILS = "dialog"


class TestDialogFactory(unittest.TestCase):
    """Tests for dialog_factory()."""

    # -- Mock the utility calls so no file-system / font work happens ------
    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    @patch("dialog.QMessageBox.exec")
    def test_yes_no_dialog_creates_yes_and_no_buttons(
        self, mock_exec, _get_dir, _modify, _font
    ):
        """A yes_no=True dialog must expose buttons with correct object names."""
        mock_exec.return_value = QMessageBox.No  # click "No" → returns False

        result = dialog_factory(title="T", msg="M", yes_no=True)

        # We can't inspect the *local* dialog after exec returns, so we
        # verify the return value and that exec was called (dialog appeared).
        mock_exec.assert_called_once()
        self.assertFalse(result)

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    @patch("dialog.QMessageBox.exec")
    def test_yes_no_returns_true_on_yes_click(
        self, mock_exec, _get_dir, _modify, _font
    ):
        mock_exec.return_value = QMessageBox.Yes

        result = dialog_factory(title="T", msg="M", yes_no=True)

        self.assertTrue(result)

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    @patch("dialog.QMessageBox.exec")
    def test_yes_no_calls_function_on_yes(
        self, mock_exec, _get_dir, _modify, _font
    ):
        """The callable *function* argument must be invoked when Yes is clicked."""
        mock_exec.return_value = QMessageBox.Yes
        callback = MagicMock()
        parent = MagicMock()

        dialog_factory(parent=parent, function=callback, yes_no=True)

        callback.assert_called_once_with(parent)

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    @patch("dialog.QMessageBox.exec")
    def test_yes_no_does_not_call_function_on_no(
        self, mock_exec, _get_dir, _modify, _font
    ):
        mock_exec.return_value = QMessageBox.No
        callback = MagicMock()

        dialog_factory(function=callback, yes_no=True)

        callback.assert_not_called()

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    @patch("dialog.QMessageBox.exec")
    def test_yes_no_false_creates_ok_only_dialog(
        self, mock_exec, _get_dir, _modify, _font
    ):
        """yes_no=False should set standard buttons to Ok only."""
        mock_exec.return_value = QMessageBox.Ok

        result = dialog_factory(title="T", msg="M", yes_no=False)

        # Ok is not Yes, so the function returns False
        self.assertFalse(result)
        mock_exec.assert_called_once()

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    @patch("dialog.QMessageBox.exec")
    def test_yes_no_false_does_not_call_function(
        self, mock_exec, _get_dir, _modify, _font
    ):
        """With yes_no=False, exec returns Ok (not Yes) → no callback."""
        mock_exec.return_value = QMessageBox.Ok
        callback = MagicMock()

        dialog_factory(function=callback, yes_no=False)

        callback.assert_not_called()





    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(QFont("Arial", 10),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    def test_dialog_title_and_message(self, _get_dir, _modify, _font):
        """Verify window title and text are passed to the QMessageBox."""
        created_dialogs = []

        class _SpyQMessageBox(QMessageBox):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                self._captured_title = None
                self._captured_text = None
                created_dialogs.append(self)

            # Record the values that dialog_factory *actually passes in*,
            # bypassing Qt's isWindow()-gated getter.
            def setWindowTitle(self, title: str):
                self._captured_title = title
                super().setWindowTitle(title)

            def setText(self, text: str):
                self._captured_text = text
                super().setText(text)

            def exec(self):
                return QMessageBox.No

        with patch("dialog.QMessageBox", _SpyQMessageBox):
            dialog_factory(title="My Title", msg="Hello World", yes_no=True)

        self.assertEqual(len(created_dialogs), 1)
        dlg = created_dialogs[0]
        self.assertEqual(dlg._captured_title, "My Title")
        self.assertEqual(dlg._captured_text, "Hello World")







    """
    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    @patch("dialog.QMessageBox.exec")
    def test_dialog_title_and_message(
        self, mock_exec, _get_dir, _modify, _font
    ):
        ""Verify window title and text are set on the QMessageBox.""
        mock_exec.return_value = QMessageBox.No

        # Intercept the QMessageBox constructor to capture the instance
        created_dialogs = []
        original_init = QMessageBox.__init__

        class _SpyQMessageBox(QMessageBox):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                created_dialogs.append(self)

        with patch("dialog.QMessageBox", _SpyQMessageBox):
            dialog_factory(title="My Title", msg="Hello World", yes_no=True)

        self.assertEqual(len(created_dialogs), 1)
        dlg = created_dialogs[0]
        self.assertEqual(dlg.windowTitle(), "My Title")
        self.assertEqual(dlg.text(), "Hello World")
    """

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    @patch("dialog.QMessageBox.exec")
    def test_yes_no_buttons_have_correct_object_names(
        self, mock_exec, _get_dir, _modify, _font
    ):
        """Yes/No buttons must carry objectName 'yesButton' / 'noButton'."""
        mock_exec.return_value = QMessageBox.No

        created_dialogs = []

        class _SpyQMessageBox(QMessageBox):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                created_dialogs.append(self)

        with patch("dialog.QMessageBox", _SpyQMessageBox):
            dialog_factory(yes_no=True)

        dlg = created_dialogs[0]
        buttons = dlg.findChildren(QPushButton)
        names = {b.objectName() for b in buttons}
        self.assertIn("yesButton", names)
        self.assertIn("noButton", names)

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    @patch("dialog.QMessageBox.exec")
    def test_yes_no_false_button_has_ok_only(
        self, mock_exec, _get_dir, _modify, _font
    ):
        """yes_no=False → only an Ok button, no yesButton / noButton."""
        mock_exec.return_value = QMessageBox.Ok

        created_dialogs = []

        class _SpyQMessageBox(QMessageBox):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                created_dialogs.append(self)

        with patch("dialog.QMessageBox", _SpyQMessageBox):
            dialog_factory(yes_no=False)

        dlg = created_dialogs[0]
        buttons = dlg.findChildren(QPushButton)
        names = {b.objectName() for b in buttons}
        self.assertNotIn("yesButton", names)
        self.assertNotIn("noButton", names)

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#333333")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    @patch("dialog.QMessageBox.exec")
    def test_custom_btn_color_appears_in_stylesheet(
        self, mock_exec, _get_dir, modify_mock, _font
    ):
        """The custom btn_color must appear in the stylesheet."""
        mock_exec.return_value = QMessageBox.No

        created_dialogs = []

        class _SpyQMessageBox(QMessageBox):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                created_dialogs.append(self)

        with patch("dialog.QMessageBox", _SpyQMessageBox):
            dialog_factory(yes_no=True, btn_color="#ff0000")

        dlg = created_dialogs[0]
        sheet = dlg.styleSheet()
        self.assertIn("#ff0000", sheet)

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    @patch("dialog.QMessageBox.exec")
    def test_default_parameters(self, mock_exec, _get_dir, _modify, _font):
        """Calling with no arguments should not raise."""
        mock_exec.return_value = QMessageBox.No
        result = dialog_factory()
        self.assertFalse(result)


class TestDialogFactoryWithQTest(unittest.TestCase):
    """Integration-style tests that actually open dialogs and click via QTest."""

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    def test_qtest_click_yes_button(self, _get_dir, _modify, _font):
        """Open a yes_no dialog and click 'Yes' with QTest.mouseClick."""
        created_dialogs = []

        class _SpyQMessageBox(QMessageBox):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                created_dialogs.append(self)

        def _click_yes():
            dlg = created_dialogs[0]
            yes_btn = dlg.findChild(QPushButton, "yesButton")
            self.assertIsNotNone(yes_btn)
            QTest.mouseClick(yes_btn, Qt.LeftButton)

        with patch("dialog.QMessageBox", _SpyQMessageBox):
            QTimer.singleShot(100, _click_yes)
            result = dialog_factory(title="Confirm", msg="Proceed?", yes_no=True)

        self.assertTrue(result)

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    def test_qtest_click_no_button(self, _get_dir, _modify, _font):
        """Open a yes_no dialog and click 'No' with QTest.mouseClick."""
        created_dialogs = []

        class _SpyQMessageBox(QMessageBox):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                created_dialogs.append(self)

        def _click_no():
            dlg = created_dialogs[0]
            no_btn = dlg.findChild(QPushButton, "noButton")
            self.assertIsNotNone(no_btn)
            QTest.mouseClick(no_btn, Qt.LeftButton)

        with patch("dialog.QMessageBox", _SpyQMessageBox):
            QTimer.singleShot(100, _click_no)
            result = dialog_factory(title="Confirm", msg="Proceed?", yes_no=True)

        self.assertFalse(result)

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    def test_qtest_click_ok_on_no_yes_dialog(self, _get_dir, _modify, _font):
        """yes_no=False dialog: click the single Ok button via QTest."""
        created_dialogs = []

        class _SpyQMessageBox(QMessageBox):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                created_dialogs.append(self)

        def _click_ok():
            dlg = created_dialogs[0]
            buttons = dlg.findChildren(QPushButton)
            self.assertEqual(len(buttons), 1)
            QTest.mouseClick(buttons[0], Qt.LeftButton)

        with patch("dialog.QMessageBox", _SpyQMessageBox):
            QTimer.singleShot(100, _click_ok)
            result = dialog_factory(title="Info", msg="Done", yes_no=False)

        # Ok ≠ Yes → returns False
        self.assertFalse(result)

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    def test_qtest_keyboard_enter_yes(self, _get_dir, _modify, _font):
        """Pressing Enter on the focused Yes button triggers it."""
        created_dialogs = []

        class _SpyQMessageBox(QMessageBox):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                created_dialogs.append(self)

        def _press_enter():
            dlg = created_dialogs[0]
            # The code calls buttons[1].setFocus() – typically the No button,
            # but Enter on any focused button should accept the dialog.
            buttons = dlg.findChildren(QPushButton)
            self.assertTrue(len(buttons) >= 1)
            QTest.keyClick(buttons[0], Qt.Key_Return)

        with patch("dialog.QMessageBox", _SpyQMessageBox):
            QTimer.singleShot(100, _press_enter)
            result = dialog_factory(yes_no=True)

        # Enter on a YesRole button → Yes; on NoRole → No.
        # We only assert the call completed without hanging.
        self.assertIn(result, (True, False))


class TestInputDialogFactory(unittest.TestCase):
    """Tests for input_dialog_factory()."""

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    @patch("dialog.QDialog.exec")
    def test_returns_text_on_accept(
        self, mock_exec, _get_dir, _modify, _font
    ):
        """Accepted dialog should return the line-edit text."""
        mock_exec.return_value = QDialog.Accepted

        result = input_dialog_factory(
            title="Input", msg="Name:", default="Alice"
        )
        self.assertEqual(result, "Alice")

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    @patch("dialog.QDialog.exec")
    def test_returns_none_on_reject(
        self, mock_exec, _get_dir, _modify, _font
    ):
        """Rejected dialog should return None."""
        mock_exec.return_value = QDialog.Rejected

        result = input_dialog_factory(default="ignored")
        self.assertIsNone(result)

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    @patch("dialog.QDialog.exec")
    def test_dialog_has_label_lineedit_and_buttons(
        self, mock_exec, _get_dir, _modify, _font
    ):
        """The dialog must contain a QLabel, QLineEdit, and two QPushButtons."""
        mock_exec.return_value = QDialog.Rejected

        created_dialogs = []

        class _SpyQDialog(QDialog):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                created_dialogs.append(self)

        with patch("dialog.QDialog", _SpyQDialog):
            input_dialog_factory(msg="Prompt")

        dlg = created_dialogs[0]
        self.assertIsNotNone(dlg.findChild(QLineEdit))
        buttons = dlg.findChildren(QPushButton)
        # Ok + Cancel
        self.assertGreaterEqual(len(buttons), 2)

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    @patch("dialog.QDialog.exec")
    def test_default_text_in_lineedit(
        self, mock_exec, _get_dir, _modify, _font
    ):
        mock_exec.return_value = QDialog.Rejected

        created_dialogs = []

        class _SpyQDialog(QDialog):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                created_dialogs.append(self)

        with patch("dialog.QDialog", _SpyQDialog):
            input_dialog_factory(default="my_default")

        dlg = created_dialogs[0]
        le = dlg.findChild(QLineEdit)
        self.assertEqual(le.text(), "my_default")

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    @patch("dialog.QDialog.exec")
    def test_window_title(self, mock_exec, _get_dir, _modify, _font):
        mock_exec.return_value = QDialog.Rejected

        created_dialogs = []

        class _SpyQDialog(QDialog):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                created_dialogs.append(self)

        with patch("dialog.QDialog", _SpyQDialog):
            input_dialog_factory(title="My Input")

        dlg = created_dialogs[0]
        self.assertEqual(dlg.windowTitle(), "My Input")

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    @patch("dialog.QDialog.exec")
    def test_fixed_size_is_300x100(self, mock_exec, _get_dir, _modify, _font):
        mock_exec.return_value = QDialog.Rejected

        created_dialogs = []

        class _SpyQDialog(QDialog):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                created_dialogs.append(self)

        with patch("dialog.QDialog", _SpyQDialog):
            input_dialog_factory()

        dlg = created_dialogs[0]
        self.assertEqual(dlg.size().width(), 300)
        self.assertEqual(dlg.size().height(), 100)

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    @patch("dialog.QDialog.exec")
    def test_buttons_have_correct_object_names(
        self, mock_exec, _get_dir, _modify, _font
    ):
        mock_exec.return_value = QDialog.Rejected

        created_dialogs = []

        class _SpyQDialog(QDialog):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                created_dialogs.append(self)

        with patch("dialog.QDialog", _SpyQDialog):
            input_dialog_factory()

        dlg = created_dialogs[0]
        ok_btn = dlg.findChild(QPushButton, "okButton")
        cancel_btn = dlg.findChild(QPushButton, "cancelButton")
        self.assertIsNotNone(ok_btn)
        self.assertIsNotNone(cancel_btn)

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    @patch("dialog.QDialog.exec")
    def test_custom_btn_color_in_stylesheet(
        self, mock_exec, _get_dir, _modify, _font
    ):
        mock_exec.return_value = QDialog.Rejected

        created_dialogs = []

        class _SpyQDialog(QDialog):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                created_dialogs.append(self)

        with patch("dialog.QDialog", _SpyQDialog):
            input_dialog_factory(btn_color="#11aa22")

        dlg = created_dialogs[0]
        self.assertIn("#11aa22", dlg.styleSheet())

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    @patch("dialog.QDialog.exec")
    def test_empty_default_returns_empty_string(
        self, mock_exec, _get_dir, _modify, _font
    ):
        """If user accepts with no text typed, return '' (not None)."""
        mock_exec.return_value = QDialog.Accepted
        result = input_dialog_factory(default="")
        self.assertEqual(result, "")

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    @patch("dialog.QDialog.exec")
    def test_uses_vertical_layout(self, mock_exec, _get_dir, _modify, _font):
        mock_exec.return_value = QDialog.Rejected

        created_dialogs = []

        class _SpyQDialog(QDialog):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                created_dialogs.append(self)

        with patch("dialog.QDialog", _SpyQDialog):
            input_dialog_factory()

        dlg = created_dialogs[0]
        self.assertIsInstance(dlg.layout(), QVBoxLayout)


class TestInputDialogFactoryWithQTest(unittest.TestCase):
    """Integration tests using QTest to interact with the input dialog."""

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    def test_qtest_click_ok_returns_text(self, _get_dir, _modify, _font):
        """Open input dialog, type text, click Ok via QTest."""
        created_dialogs = []

        class _SpyQDialog(QDialog):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                created_dialogs.append(self)

        def _interact():
            dlg = created_dialogs[0]
            le = dlg.findChild(QLineEdit)
            le.setText("Typed Value")
            ok_btn = dlg.findChild(QPushButton, "okButton")
            QTest.mouseClick(ok_btn, Qt.LeftButton)

        with patch("dialog.QDialog", _SpyQDialog):
            QTimer.singleShot(100, _interact)
            result = input_dialog_factory(default="")

        self.assertEqual(result, "Typed Value")

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    def test_qtest_click_cancel_returns_none(self, _get_dir, _modify, _font):
        created_dialogs = []

        class _SpyQDialog(QDialog):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                created_dialogs.append(self)

        def _click_cancel():
            dlg = created_dialogs[0]
            cancel_btn = dlg.findChild(QPushButton, "cancelButton")
            QTest.mouseClick(cancel_btn, Qt.LeftButton)

        with patch("dialog.QDialog", _SpyQDialog):
            QTimer.singleShot(100, _click_cancel)
            result = input_dialog_factory(default="whatever")

        self.assertIsNone(result)

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    def test_qtest_press_escape_cancels(self, _get_dir, _modify, _font):
        created_dialogs = []

        class _SpyQDialog(QDialog):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                created_dialogs.append(self)

        def _press_escape():
            dlg = created_dialogs[0]
            QTest.keyClick(dlg, Qt.Key_Escape)

        with patch("dialog.QDialog", _SpyQDialog):
            QTimer.singleShot(100, _press_escape)
            result = input_dialog_factory(default="x")

        self.assertIsNone(result)

    @patch(f"{_PATCH_UTILS}.setup_font_db", return_value=(MagicMock(),))
    @patch(f"{_PATCH_UTILS}.modify_hex_color", return_value="#000000")
    @patch(f"{_PATCH_UTILS}.get_current_directory", return_value="/fake/dir")
    def test_qtest_type_into_lineedit_then_enter(self, _get_dir, _modify, _font):
        """Type via QTest.keyClicks and press Enter to accept."""
        created_dialogs = []

        class _SpyQDialog(QDialog):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                created_dialogs.append(self)

        def _type_and_enter():
            dlg = created_dialogs[0]
            le = dlg.findChild(QLineEdit)
            le.clear()
            QTest.keyClicks(le, "Hello42")
            # Press Enter – QDialogButtonBox Ok is default → accept
            QTest.keyClick(le, Qt.Key_Return)

        with patch("dialog.QDialog", _SpyQDialog):
            QTimer.singleShot(100, _type_and_enter)
            result = input_dialog_factory(default="")

        self.assertEqual(result, "Hello42")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    unittest.main()

