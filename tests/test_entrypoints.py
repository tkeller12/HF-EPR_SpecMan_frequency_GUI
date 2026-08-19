import importlib
import runpy
from unittest.mock import patch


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

