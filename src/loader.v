// SPI target (mode 0, MSB first) that writes the program memory.
// Frame: 24 bits = command[4], address[4], data[16].
// Command 1 writes data[11:0] to program memory at address.
// SCK must be at most clk/8, because the SPI pins are sampled by clk.
`default_nettype none

module loader (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        sclk,
    input  wire        cs_n,
    input  wire        mosi,
    input  wire [3:0]  raddr,   // engine reads the program here
    output wire [11:0] rdata
);
    // two flip-flops per input to synchronise it to clk
    reg [2:0] sclk_s, cs_s;
    reg [1:0] mosi_s;

    always @(posedge clk) begin
        if (!rst_n) begin
            sclk_s <= 3'b000;
            cs_s   <= 3'b111;
            mosi_s <= 2'b00;
        end else begin
            sclk_s <= {sclk_s[1:0], sclk};
            cs_s   <= {cs_s[1:0], cs_n};
            mosi_s <= {mosi_s[0], mosi};
        end
    end

    wire sclk_rise = sclk_s[1] & ~sclk_s[2];
    wire cs_rise   = cs_s[1]   & ~cs_s[2];
    wire selected  = ~cs_s[1];

    reg [23:0] shift;
    reg [4:0]  count;   // bits received in this frame
    reg [11:0] mem [0:15];
    integer i;

    always @(posedge clk) begin
        if (!rst_n) begin
            shift <= 24'd0;
            count <= 5'd0;
            for (i = 0; i < 16; i = i + 1)
                mem[i] <= 12'd0;
        end else if (selected) begin
            if (sclk_rise) begin
                shift <= {shift[22:0], mosi_s[1]};
                if (count != 5'd31)        // stop counting, don't wrap
                    count <= count + 5'd1;
            end
        end else begin
            // frame ended: act only if it was exactly 24 bits
            if (cs_rise && count == 5'd24 && shift[23:20] == 4'd1)
                mem[shift[19:16]] <= shift[11:0];
            count <= 5'd0;
        end
    end

    assign rdata = mem[raddr];
endmodule
