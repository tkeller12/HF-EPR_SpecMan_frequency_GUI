import importlib
import runpy
from unittest.mock import Mock, patch

import pytest

from specman_frequency_gui.gui import FrequencyGUI, increment_multiplier


def test_public_imports():
    package = importlib.import_module("specman_frequency_gui")
    assert package.FrequencyPlan
    assert callable(package.calculate_frequency_plan)


def test_module_entrypoint_calls_main_without_starting_gui():
    with patch("specman_frequency_gui.app.main") as main:
        runpy.run_module("specman_frequency_gui.__main__", run_name="__main__")
    main.assert_called_once_with()


def test_console_entrypoint_calls_gui():
    with patch("specman_frequency_gui.app.FrequencyGUI") as gui_class:
        from specman_frequency_gui.app import main
        main()
    gui_class.return_value.mainloop.assert_called_once_with()


@pytest.mark.parametrize(
    ("modifier_state", "expected"),
    [(0x0000, 1), (0x0001, 1), (0x0004, 10), (0x0005, 100)],
)
def test_spinbox_increment_modifier(modifier_state, expected):
    assert increment_multiplier(modifier_state) == expected


@pytest.mark.parametrize(
    ("element", "state", "virtual_event", "scaled_increment"),
    [
        ("uparrow", 0x0004, "<<Increment>>", 10.0),
        ("downarrow", 0x0005, "<<Decrement>>", 100.0),
    ],
)
def test_modified_spin_handles_arrow_click(
    element, state, virtual_event, scaled_increment
):
    widget = Mock()
    widget.identify.return_value = element
    event = Mock(widget=widget, x=4, y=4, state=state)

    assert FrequencyGUI._modified_spin(event, 1.0) == "break"
    assert widget.configure.call_args_list[0].kwargs == {
        "increment": scaled_increment
    }
    widget.event_generate.assert_called_once_with(virtual_event)
    assert widget.configure.call_args_list[-1].kwargs == {"increment": 1.0}


def test_copy_result_updates_clipboard_and_status():
    gui = Mock()
    gui.status_var = Mock()

    FrequencyGUI._copy_result(gui, "LO1 / SRC.FrequencyA", "10.861112000 GHz")

    gui.clipboard_clear.assert_called_once_with()
    gui.clipboard_append.assert_called_once_with("10.861112000 GHz")
    gui.status_var.set.assert_called_once_with(
        "Copied LO1 / SRC.FrequencyA: 10.861112000 GHz"
    )


def test_double_click_selects_entire_result():
    widget = Mock()
    event = Mock(widget=widget)

    assert FrequencyGUI._select_all_result(event) == "break"
    widget.focus_set.assert_called_once_with()
    widget.selection_range.assert_called_once_with(0, "end")
