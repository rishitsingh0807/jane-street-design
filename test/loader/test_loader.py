import random
import sys
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "model"))
from engine import assemble  # noqa: E402

HALF = 4  # clk cycles per half SCK period (SCK = clk/8)


async def reset(dut):
    cocotb.start_soon(Clock(dut.clk, 50, unit="ns").start())  # 20 MHz
    dut.rst_n.value = 0
    dut.sclk.value = 0
    dut.cs_n.value = 1
    dut.mosi.value = 0
    dut.raddr.value = 0
    await ClockCycles(dut.clk, 5)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 5)


async def spi_frame(dut, value, bits=24):
    """Play the host: send `bits` bits, MSB first, SPI mode 0."""
    dut.cs_n.value = 0
    await ClockCycles(dut.clk, HALF)
    for i in reversed(range(bits)):
        dut.mosi.value = (value >> i) & 1
        await ClockCycles(dut.clk, HALF)
        dut.sclk.value = 1
        await ClockCycles(dut.clk, HALF)
        dut.sclk.value = 0
    await ClockCycles(dut.clk, HALF)
    dut.cs_n.value = 1
    await ClockCycles(dut.clk, 8)


def write_cmd(addr, word, cmd=1):
    return cmd << 20 | addr << 16 | word


async def read_all(dut):
    words = []
    for addr in range(16):
        dut.raddr.value = addr
        await ClockCycles(dut.clk, 1)
        words.append(int(dut.rdata.value))
    return words


@cocotb.test()
async def words_land_where_expected(dut):
    await reset(dut)
    assert await read_all(dut) == [0] * 16
    words = [random.randrange(4096) for _ in range(16)]
    for addr in random.sample(range(16), 16):   # any order
        await spi_frame(dut, write_cmd(addr, words[addr]))
    assert await read_all(dut) == words


@cocotb.test()
async def loads_the_uart_program(dut):
    await reset(dut)
    program = assemble((ROOT / "programs" / "uart_tx.asm").read_text())
    for addr, word in enumerate(program):
        await spi_frame(dut, write_cmd(addr, word))
    assert (await read_all(dut))[:len(program)] == program


@cocotb.test()
async def bad_frames_are_ignored(dut):
    await reset(dut)
    await spi_frame(dut, write_cmd(3, 0xABC))
    await spi_frame(dut, 0x13FFF, bits=17)            # too short
    await spi_frame(dut, write_cmd(3, 0x111), bits=25)  # too long
    await spi_frame(dut, write_cmd(3, 0x222, cmd=2))  # unknown command
    assert (await read_all(dut))[3] == 0xABC
