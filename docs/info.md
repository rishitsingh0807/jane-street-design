<!---

This file is used to generate your project datasheet. Please fill in the information below and delete any unused
sections.

You can also include images in this folder and reference them in the markdown. Each image must be less than
512 kb in size, and the combined size of all images must be less than 1 MB.
-->

## How it works

This project is a tiny reprogrammable engine for serial protocols, built for the Jane Street protocol emulator ASIC competition. It runs a program of up to 16 instructions (12 bits each) that drives and reads four pins, so the same chip can speak UART, SPI or other protocols just by loading a different program after fabrication.

A host (the RP2350 on the Tiny Tapeout demo board) loads the program, sets a clock divider, and sends or receives bytes through a small SPI loader interface. The engine steps through the program at a rate set by the divider. Each step can set a pin, shift a bit out, shift a bit in, wait for a pin, loop, or move a byte to or from the host.

The design is inspired by the RP2040 PIO block. The instruction format, delay field and loader are my own design.

## How to test

1. Reset the chip with rst_n low, then release it.
2. Use the loader pins (ui[0] SCLK, ui[1] CS_n, ui[2] MOSI, uo[0] MISO) to write a program, set the clock divider and start the engine.
3. Connect a UART or SPI device to the four protocol pins (uio[3:0]) and send or receive bytes through the loader.
4. Simulation tests are in the test folder. Run `make` there.

## External hardware

None needed for UART and SPI. I2C needs pull-up resistors on the data and clock pins.
