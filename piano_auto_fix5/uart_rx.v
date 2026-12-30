// ============================================================
//  uart_rx.v -- 115200 8N1 UART 接收器 (V15.0)
//
//  板载调试器(BL616/FTDI)的 USB 串口连到 FPGA:
//     pin 70 = uart_rx (PC -> FPGA)   pin 69 = uart_tx (FPGA -> PC, 暂未用)
//  波特率 115200, 8 数据位, 无校验, 1 停止位。
//
//  27 MHz / 115200 = 234.375 -> 取 234 个时钟为 1 bit
//  (误差 0.16%, 10 位累计 ~1.5% 位宽, 足够)
//
//  做法: 两级同步 -> 等起始位下降沿 -> 半位后确认 -> 每隔 1 位采样
//        -> 输出 data + 1 个时钟的 valid 脉冲 (LSB 先到)
// ============================================================
`timescale 1ns / 1ps

module uart_rx #(
    parameter integer CLK_HZ = 27000000,
    parameter integer BAUD   = 115200
) (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       rx,        // 串口输入线(空闲 = 高)
    output reg  [7:0] data = 8'd0,
    output reg        valid = 1'b0
);

    localparam integer DIV = CLK_HZ / BAUD;     // 234

    // ---- 两级同步(防亚稳态) ----
    reg rx_s1 = 1'b1;
    reg rx_s2 = 1'b1;
    always @(posedge clk) begin
        rx_s1 <= rx;
        rx_s2 <= rx_s1;
    end

    // ---- 状态机 ----
    localparam [1:0] U_IDLE  = 2'd0,
                     U_START = 2'd1,
                     U_DATA  = 2'd2,
                     U_STOP  = 2'd3;

    reg [1:0]  st    = U_IDLE;
    reg [15:0] cnt   = 16'd0;
    reg [3:0]  bitn  = 4'd0;
    reg [7:0]  shreg = 8'd0;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            st    <= U_IDLE;
            cnt   <= 16'd0;
            bitn  <= 4'd0;
            shreg <= 8'd0;
            data  <= 8'd0;
            valid <= 1'b0;
        end
        else begin
            valid <= 1'b0;
            case (st)
                U_IDLE: begin
                    if (!rx_s2) begin            // 看到低电平: 可能是起始位
                        st  <= U_START;
                        cnt <= DIV / 2 - 1;      // 半个位时间后到起始位中央
                    end
                end

                U_START: begin
                    if (cnt == 16'd0) begin
                        if (!rx_s2) begin        // 中间还是低 -> 真的起始位
                            st   <= U_DATA;
                            cnt  <= DIV - 1;
                            bitn <= 4'd0;
                        end
                        else begin               // 毛刺
                            st <= U_IDLE;
                        end
                    end
                    else
                        cnt <= cnt - 16'd1;
                end

                U_DATA: begin
                    if (cnt == 16'd0) begin
                        shreg <= {rx_s2, shreg[7:1]};   // LSB 先到
                        cnt   <= DIV - 1;
                        if (bitn == 4'd7) begin
                            bitn <= 4'd0;
                            st   <= U_STOP;
                        end
                        else
                            bitn <= bitn + 4'd1;
                    end
                    else
                        cnt <= cnt - 16'd1;
                end

                default: begin // U_STOP
                    if (cnt == 16'd0) begin
                        data  <= shreg;
                        valid <= 1'b1;
                        st    <= U_IDLE;
                    end
                    else
                        cnt <= cnt - 16'd1;
                end
            endcase
        end
    end

endmodule
