"""Step-level model of the pin engine (see docs/isa.md).

One call to step() is one engine step, which is one clock-divider tick.
Run from the repo root:  python3 model/engine.py programs/uart_tx.asm 55
"""
import sys

SETP, SETD, OUT, IN, WAIT, LDX, JMP, FIFO = range(8)
NAMES = {"setp": SETP, "setd": SETD, "out": OUT, "in": IN, "wait": WAIT,
         "ldx": LDX, "jmp": JMP, "djnz": JMP, "pull": FIFO, "push": FIFO}


def assemble(text):
    lines, labels = [], {}
    for raw in text.splitlines():
        line = raw.split(";")[0].strip()
        if line.endswith(":"):
            labels[line[:-1]] = len(lines)
        elif line:
            lines.append(line)
    assert len(lines) <= 16, "program memory holds 16 words"
    words = []
    for line in lines:
        code, _, delay = line.partition("[")
        delay = int(delay.rstrip("] ") or 0)
        name, *args = code.replace(",", " ").split()
        nums = [labels[a] if a in labels else int(a) for a in args]
        op = NAMES[name]
        if op in (SETP, SETD, WAIT):
            arg = nums[0] | nums[1] << 2          # pin, value
        elif name in ("djnz", "push"):
            arg = (16 if name == "djnz" else 1) | (nums[0] if nums else 0)
        else:
            arg = nums[0] if nums else 0
        assert 0 <= arg < 64 and 0 <= delay < 8, f"out of range: {line}"
        words.append(op << 9 | delay << 6 | arg)
    return words


class Engine:
    def __init__(self, program):
        self.mem = program + [0] * (16 - len(program))
        self.pc = self.x = self.osr = self.isr = self.wait = 0
        self.pins, self.dirs, self.inputs = [0] * 4, [0] * 4, [1] * 4
        self.tx, self.rx = None, None             # one-byte buffers

    def step(self):
        if self.wait:                             # delay steps
            self.wait -= 1
            return
        word = self.mem[self.pc]
        op, delay, arg = word >> 9, (word >> 6) & 7, word & 63
        pin, val, nxt = arg & 3, (arg >> 2) & 1, (self.pc + 1) % 16
        if op == SETP:
            self.pins[pin] = val
        elif op == SETD:
            self.dirs[pin] = val
        elif op == OUT:
            self.pins[pin], self.osr = self.osr & 1, self.osr >> 1
        elif op == IN:
            self.isr = self.isr >> 1 | self.inputs[pin] << 7
        elif op == WAIT and self.inputs[pin] != val:
            return                                # stall
        elif op == LDX:
            self.x = arg
        elif op == JMP:
            if arg & 16:                          # DJNZ
                self.x = (self.x - 1) & 255
            if not arg & 16 or self.x:
                nxt = arg & 15
        elif op == FIFO and arg & 1:              # PUSH
            if self.rx is not None:
                return                            # stall: buffer full
            self.rx = self.isr
        elif op == FIFO:                          # PULL
            if self.tx is None:
                return                            # stall: buffer empty
            self.osr, self.tx = self.tx, None
        self.pc, self.wait = nxt, delay


if __name__ == "__main__":
    with open(sys.argv[1]) as f:
        engine = Engine(assemble(f.read()))
    engine.tx = int(sys.argv[2], 16)
    for step in range(30):
        engine.step()
        print(f"step {step:2}  pc={engine.pc}  pin0={engine.pins[0]}")
