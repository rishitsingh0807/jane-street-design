; UART transmit on pin 0. One bit = 2 engine steps, so set the divider to
; 87 for 115200 baud at 20 MHz (87 x 2 = 174 clocks per bit).
    setp 0, 1       ; idle level is high
    setd 0, 1       ; make pin 0 an output
next:
    pull            ; wait for a byte
    setp 0, 0       ; start bit
    ldx 8           ; 8 data bits
bit:
    out 0           ; next data bit, LSB first
    djnz bit
    setp 0, 1       ; stop bit
    jmp next
