module uart_tx #(
    parameter CLKS_PER_BIT = 174
) (
    input  wire       clk,
    input  wire       rst_n,
    input  wire [7:0] data,   // byte to send
    input  wire       start,  // pulse high for 1 clock to begin
    output reg        tx,
    output wire       busy
);
    localparam IDLE = 2'd0, START = 2'd1, DATA = 2'd2, STOP = 2'd3;

    reg [1:0]  state;
    reg [7:0]  clk_cnt;   // counts clocks within one bit
    reg [2:0]  bit_idx;   // which data bit (0 to 7)
    reg [7:0]  shreg;     // copy of the byte being sent

    assign busy = (state != IDLE);

    always @(posedge clk) begin
        if (!rst_n) begin
            state   <= IDLE;
            tx      <= 1'b1;
            clk_cnt <= 8'd0;
            bit_idx <= 3'd0;
            shreg   <= 8'd0;
        end else begin
            case (state)
                IDLE: begin
                    tx      <= 1'b1;
                    clk_cnt <= 8'd0;
                    bit_idx <= 3'd0;
                    if (start) begin
                        shreg <= data;
                        state <= START;
                    end
                end

                START: begin
                    tx <= 1'b0;
                    if (clk_cnt == CLKS_PER_BIT - 1) begin
                        clk_cnt <= 8'd0;
                        state   <= DATA;
                    end else
                        clk_cnt <= clk_cnt + 8'd1;
                end

                DATA: begin
                    tx <= shreg[0];
                    if (clk_cnt == CLKS_PER_BIT - 1) begin
                        clk_cnt <= 8'd0;
                        shreg   <= {1'b0, shreg[7:1]};  // shift right
                        if (bit_idx == 3'd7)
                            state <= STOP;
                        else
                            bit_idx <= bit_idx + 3'd1;
                    end else
                        clk_cnt <= clk_cnt + 8'd1;
                end

                STOP: begin
                    tx <= 1'b1;
                    if (clk_cnt == CLKS_PER_BIT - 1) begin
                        clk_cnt <= 8'd0;
                        state   <= IDLE;
                    end else
                        clk_cnt <= clk_cnt + 8'd1;
                end
            endcase
        end
    end
endmodule