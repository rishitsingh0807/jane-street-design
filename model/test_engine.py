"""Run from the repo root:  python3 model/test_engine.py"""
from pathlib import Path
from engine import Engine, assemble

SOURCE = Path(__file__).parent.parent / "programs" / "uart_tx.asm"


def test_uart_tx():
    for byte in range(256):
        engine = Engine(assemble(SOURCE.read_text()))
        engine.tx = byte
        wave = []
        for _ in range(40):
            engine.step()
            wave.append(engine.pins[0])
        start = wave.index(0, 2)      # first low after the pin is set up
        frame = [0] + [(byte >> i) & 1 for i in range(8)] + [1]
        expected = [level for bit in frame for level in (bit, bit)]
        assert wave[start:start + 20] == expected, f"byte {byte:#04x}"
        assert all(wave[start + 20:]) and engine.dirs[0] == 1


if __name__ == "__main__":
    test_uart_tx()
    print("PASS: all 256 bytes framed correctly")
