# SpecMan Frequency GUI

A Tkinter GUI for calculating and setting LO1 and LO2 frequencies for a
millimeter-wave EPR spectrometer controlled by SpecMan.

## Requirements

- Python 3.10 or newer
- Tkinter (normally included with Python on Windows)
- A SpecMan TCP server at `localhost:8023` to set or read source frequencies

The frequency plan can be calculated without a running SpecMan server. The
application connects only when a set or read-back action is requested.

## Installation and use

```console
python -m pip install .
specman-frequency-gui
```

The equivalent module command is `python -m specman_frequency_gui`.

For development and distribution builds:

```console
python -m pip install -e ".[test]"
python -m pytest
python -m build
```

## Frequency model

For bridge RF frequency `Bridge`, AWG frequency `AWG`, digitizer IF `DIG`, TX
multiplier `Nt`, and RX multiplier `Nr`, the application uses:

```text
(LO1 + AWG) * Nt = Bridge
Bridge - Nr * LO2 - LO1 = DIG
```

LO1 and LO2 are selected on a 100 Hz grid within the 6–14 GHz source range.
The search requires the requested digitizer IF exactly and minimizes bridge RF
error, with deterministic tie-breaking toward the ideal LO1.

The bridge frequency is a calculation input only. The application writes only
`.spec.SRC.FrequencyA` and `.spec.SRC.FrequencyB`; it never writes
`.spec.BRIDGE.Frequency`.
