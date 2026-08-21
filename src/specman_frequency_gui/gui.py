"""Tkinter user interface."""

import tkinter as tk
from tkinter import messagebox, ttk

from .calculation import calculate_frequency_plan, hz_to_ghz, hz_to_mhz
from .client import SpecManClient

SHIFT_MASK = 0x0001
CONTROL_MASK = 0x0004


def increment_multiplier(modifier_state: int) -> int:
    """Return the spinbox step multiplier represented by Tk modifier bits."""
    if modifier_state & CONTROL_MASK:
        return 100 if modifier_state & SHIFT_MASK else 10
    return 1


class FrequencyGUI(tk.Tk):
    def __init__(self, client: SpecManClient | None = None) -> None:
        super().__init__()
        self.client = client or SpecManClient()
        self.title("SpecMan EPR Frequency Control")
        self.resizable(False, False)

        self.bridge_var = tk.DoubleVar(value=200.0)
        self.awg_var = tk.DoubleVar(value=250.0)
        self.dig_var = tk.DoubleVar(value=250.0)
        self.nt_var = tk.IntVar(value=18)
        self.nr_var = tk.IntVar(value=24)
        self.lo1_var = tk.StringVar(value="--")
        self.lo2_var = tk.StringVar(value="--")
        self.actual_rf_var = tk.StringVar(value="--")
        self.rf_error_var = tk.StringVar(value="--")
        self.actual_dig_var = tk.StringVar(value="--")
        self.status_var = tk.StringVar(value="Not connected")
        self.last_plan = None

        self._build_gui()
        self.recalculate()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def _spinbox(self, parent: ttk.Widget, variable: tk.Variable, from_: float, to: float, increment: float, width: int = 16) -> ttk.Spinbox:
        widget = ttk.Spinbox(parent, textvariable=variable, from_=from_, to=to, increment=increment, width=width, command=self.recalculate)
        widget.bind(
            "<Control-Button-1>",
            lambda event, step=increment: self._modified_spin(event, step),
        )
        widget.bind(
            "<Control-Shift-Button-1>",
            lambda event, step=increment: self._modified_spin(event, step),
        )
        return widget

    @staticmethod
    def _modified_spin(event: tk.Event, base_increment: float) -> str | None:
        """Apply a modified arrow click before ttk's class binding can spin."""
        widget = event.widget
        element = widget.identify(event.x, event.y)
        if "uparrow" in element or "rightarrow" in element:
            virtual_event = "<<Increment>>"
        elif "downarrow" in element or "leftarrow" in element:
            virtual_event = "<<Decrement>>"
        elif "spinbutton" in element:
            virtual_event = (
                "<<Decrement>>" if event.y * 2 >= widget.winfo_height() else "<<Increment>>"
            )
        else:
            return None

        widget.configure(
            increment=base_increment * increment_multiplier(event.state)
        )
        try:
            widget.event_generate(virtual_event)
        finally:
            widget.configure(increment=base_increment)
        return "break"

    def _build_gui(self) -> None:
        main = ttk.Frame(self, padding=12)
        main.grid(row=0, column=0, sticky="nsew")
        inputs = ttk.LabelFrame(main, text="Frequency Plan", padding=10)
        inputs.grid(row=0, column=0, sticky="ew")

        fields = (
            ("Bridge Frequency", self.bridge_var, 100.0, 400.0, 0.001, "GHz"),
            ("AWG Frequency", self.awg_var, 0.0, 400.0, 1.0, "MHz"),
            ("DIG Frequency", self.dig_var, 0.0, 400.0, 1.0, "MHz"),
            ("Nt (TX multiplier)", self.nt_var, 1, 100, 1, ""),
            ("Nr (RX multiplier)", self.nr_var, 1, 100, 1, ""),
        )
        widgets = []
        for row, (label, variable, minimum, maximum, increment, unit) in enumerate(fields):
            ttk.Label(inputs, text=label).grid(row=row, column=0, sticky="w", pady=3)
            widget = self._spinbox(inputs, variable, minimum, maximum, increment)
            widget.grid(row=row, column=1, padx=8)
            ttk.Label(inputs, text=unit).grid(row=row, column=2, sticky="w")
            widgets.append(widget)
        for widget in widgets:
            widget.bind("<Return>", lambda _event: self.recalculate())
            widget.bind("<FocusOut>", lambda _event: self.recalculate())

        results = ttk.LabelFrame(main, text="Calculated Hardware Settings", padding=10)
        results.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        for row, (label, variable) in enumerate((
            ("LO1 / SRC.FrequencyA", self.lo1_var),
            ("LO2 / SRC.FrequencyB", self.lo2_var),
            ("Actual Bridge RF", self.actual_rf_var),
            ("Bridge RF Error", self.rf_error_var),
            ("Actual DIG IF", self.actual_dig_var),
        )):
            self._result_row(results, row, label, variable)

        buttons = ttk.Frame(main)
        buttons.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        ttk.Button(buttons, text="Recalculate", command=self.recalculate).grid(row=0, column=0, padx=(0, 6))
        ttk.Button(buttons, text="Set LO1 / LO2 in SpecMan", command=self.apply_to_specman).grid(row=0, column=1, padx=6)
        ttk.Button(buttons, text="Read Back Sources", command=self.read_back).grid(row=0, column=2, padx=(6, 0))

        status = ttk.LabelFrame(main, text="Status", padding=8)
        status.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        ttk.Label(status, textvariable=self.status_var, width=70, wraplength=500).grid(row=0, column=0, sticky="w")

    def _result_row(self, parent: ttk.Widget, row: int, name: str, variable: tk.StringVar) -> None:
        ttk.Label(parent, text=name).grid(row=row, column=0, sticky="w", pady=2)
        value = ttk.Entry(
            parent, textvariable=variable, width=28, state="readonly"
        )
        value.grid(row=row, column=1, sticky="e", padx=(12, 6))
        value.bind("<Double-Button-1>", self._select_all_result)
        ttk.Button(
            parent,
            text="Copy",
            command=lambda: self._copy_result(name, variable.get()),
        ).grid(row=row, column=2, sticky="e")

    @staticmethod
    def _select_all_result(event: tk.Event) -> str:
        event.widget.focus_set()
        event.widget.selection_range(0, tk.END)
        return "break"

    def _copy_result(self, name: str, value: str) -> None:
        self.clipboard_clear()
        self.clipboard_append(value)
        self.status_var.set(f"Copied {name}: {value}")

    def recalculate(self) -> None:
        try:
            plan = calculate_frequency_plan(float(self.bridge_var.get()), float(self.awg_var.get()), float(self.dig_var.get()), int(self.nt_var.get()), int(self.nr_var.get()))
            self.last_plan = plan
            self.lo1_var.set(f"{hz_to_ghz(plan.lo1_hz):.9f} GHz")
            self.lo2_var.set(f"{hz_to_ghz(plan.lo2_hz):.9f} GHz")
            self.actual_rf_var.set(f"{hz_to_ghz(plan.actual_rf_hz):.9f} GHz")
            self.rf_error_var.set(f"{plan.rf_error_hz:+d} Hz")
            self.actual_dig_var.set(f"{hz_to_mhz(plan.actual_dig_hz):.6f} MHz")
            self.status_var.set("Frequency plan calculated. Press 'Set LO1 / LO2 in SpecMan' to apply it.")
        except Exception as exc:
            self.last_plan = None
            for variable in (self.lo1_var, self.lo2_var, self.actual_rf_var, self.rf_error_var, self.actual_dig_var):
                variable.set("--")
            self.status_var.set(f"Calculation error: {exc}")

    def apply_to_specman(self) -> None:
        self.recalculate()
        if self.last_plan is None:
            messagebox.showerror("Frequency Error", "No valid frequency plan is available.")
            return
        try:
            self.client.set_source_frequency("FrequencyA", self.last_plan.lo1_hz)
            self.client.set_source_frequency("FrequencyB", self.last_plan.lo2_hz)
            self.status_var.set(f"SpecMan updated: SRC.FrequencyA = {hz_to_ghz(self.last_plan.lo1_hz):.9f} GHz, SRC.FrequencyB = {hz_to_ghz(self.last_plan.lo2_hz):.9f} GHz")
        except Exception as exc:
            self.client.disconnect()
            messagebox.showerror("SpecMan Error", str(exc))
            self.status_var.set(f"SpecMan communication error: {exc}")

    def read_back(self) -> None:
        try:
            lo1 = self.client.get_source_frequency("FrequencyA")
            lo2 = self.client.get_source_frequency("FrequencyB")
            self.status_var.set(f"Readback: SRC.FrequencyA = {float(lo1) / 1e9:.9f} GHz, SRC.FrequencyB = {float(lo2) / 1e9:.9f} GHz")
        except Exception as exc:
            self.client.disconnect()
            messagebox.showerror("SpecMan Error", str(exc))
            self.status_var.set(f"SpecMan readback error: {exc}")

    def on_close(self) -> None:
        self.client.disconnect()
        self.destroy()
