# Instruction set v0.1

## Machine

| Part | Size | Use |
|---|---|---|
| Program memory | 16 words x 12 bits | Written by the host through the loader |
| PC | 4 bits | Next instruction |
| X | 8 bits | Loop counter |
| Output shift register | 8 bits | Data going out |
| Input shift register | 8 bits | Data coming in |
| TX and RX buffers | 1 byte each | Between the engine and the host |
| Pins | 4 | uio[3:0] |
| Clock divider | 16 bits | Sets the length of one engine step |

## Format

| Bits | 11:9 | 8:6 | 5:0 |
|---|---|---|---|
| Field | opcode | delay | argument |

An instruction takes 1 step, plus `delay` extra steps (0 to 7). A stalled
instruction repeats every step, and its delay starts after it completes.

## Instructions

| Opcode | Assembly | Argument bits | Effect |
|---|---|---|---|
| 0 | `setp pin, v` | [1:0] pin, [2] v | Drive the pin high or low |
| 1 | `setd pin, v` | [1:0] pin, [2] v | 1 = output, 0 = input |
| 2 | `out pin` | [1:0] pin | Pin = next output bit, LSB first |
| 3 | `in pin` | [1:0] pin | Shift the pin into the input register, LSB first |
| 4 | `wait pin, v` | [1:0] pin, [2] v | Stall until the pin reads v |
| 5 | `ldx n` | [5:0] n | X = n |
| 6 | `jmp addr` | [4] = 0, [3:0] addr | Jump |
| 6 | `djnz addr` | [4] = 1, [3:0] addr | X = X - 1, jump if X is not 0 |
| 7 | `pull` | [0] = 0 | Take a byte from the TX buffer, stall if empty |
| 7 | `push` | [0] = 1 | Give the input byte to the RX buffer, stall if full |

Unused argument bits are 0.

## Loader frame

SPI mode 0, MSB first, 24 bits: command [23:20], address [19:16], data [15:0].
Command 1 writes data[11:0] to program memory. A frame that is not exactly
24 bits is ignored. SCK must be at most clk/8.

## Hand-assembled UART transmit

Source: `programs/uart_tx.asm`. One bit is 2 steps, so the divider is 87 for
115200 baud at 20 MHz. The stop bit lasts at least 3 steps, which UART allows.

| Addr | Assembly | Hex |
|---|---|---|
| 0 | `setp 0, 1` | 004 |
| 1 | `setd 0, 1` | 204 |
| 2 | `pull` | E00 |
| 3 | `setp 0, 0` | 000 |
| 4 | `ldx 8` | A08 |
| 5 | `out 0` | 400 |
| 6 | `djnz bit` | C15 |
| 7 | `setp 0, 1` | 004 |
| 8 | `jmp next` | C02 |
