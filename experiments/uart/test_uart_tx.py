import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, ClockCycles

CLKS = 174  # must match CLKS_PER_BIT in uart_tx.v


async def reset(dut):
    cocotb.start_soon(Clock(dut.clk, 50, unit="ns").start())  # 20 MHz
    dut.rst_n.value = 0
    dut.start.value = 0
    dut.data.value = 0
    await ClockCycles(dut.clk, 5)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 2)


async def send_and_receive(dut, byte):
    """Ask the DUT to send `byte`, decode what appears on tx, return it."""
    dut.data.value = byte
    dut.start.value = 1
    await RisingEdge(dut.clk)
    dut.start.value = 0

    # wait for the falling edge = start bit
    while int(dut.tx.value) == 1:
        await RisingEdge(dut.clk)

    # move to the middle of the start bit and check it is still 0
    await ClockCycles(dut.clk, CLKS // 2)
    assert int(dut.tx.value) == 0, "start bit should be 0"

    # sample 8 data bits, LSB first, one bit time apart
    received = 0
    for i in range(8):
        await ClockCycles(dut.clk, CLKS)
        received |= int(dut.tx.value) << i

    # stop bit
    await ClockCycles(dut.clk, CLKS)
    assert int(dut.tx.value) == 1, "stop bit should be 1"

    # wait until the transmitter is idle again
    while int(dut.busy.value):
        await RisingEdge(dut.clk)
    return received


@cocotb.test()
async def idle_is_high(dut):
    await reset(dut)
    await ClockCycles(dut.clk, 50)
    assert int(dut.tx.value) == 1
    assert int(dut.busy.value) == 0


@cocotb.test()
async def send_bytes(dut):
    await reset(dut)
    for byte in [0x55, 0xA5, 0x00, 0xFF, 0x41, 0x80, 0x01]:
        got = await send_and_receive(dut, byte)
        dut._log.info(f"sent {byte:#04x}, received {got:#04x}")
        assert got == byte

from cocotbext.uart import UartSink

@cocotb.test()
async def with_cocotbext_uart(dut):
    await reset(dut)
    sink = UartSink(dut.tx, baud=115200, bits=8)
    for byte in [0x55, 0xA5, 0x3C]:
        dut.data.value = byte
        dut.start.value = 1
        await RisingEdge(dut.clk)
        dut.start.value = 0
        got = await sink.read()
        assert got == bytearray([byte])
        while int(dut.busy.value):
            await RisingEdge(dut.clk)