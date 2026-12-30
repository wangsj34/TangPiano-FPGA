// ============================================================
//  matrix_scan.v -- 4×4 键盘矩阵扫描（16 键）
//
//  【为什么用矩阵】
//  16 个琴键如果各占一个引脚,需要 16 个引脚 —— 板子上没有那么多空闲脚。
//  用矩阵扫描,16 个键只需 8 个引脚(4 行 + 4 列)。
//
//  【扫描原理】
//  每次只把一行拉低,读 4 列;若某列为低,说明该行该列的键被按下。
//  轮流扫描 4 行,约 1 ms 扫完一轮,人感觉不到延迟。
//
//       列0   列1   列2   列3
//        │     │     │     │
//  行0 ─●───●───●───●────  (拉低行0,读列)
//  行1 ─●───●───●───●────
//  行2 ─●───●───●───●────
//  行3 ─●───●───●───●────
//
//  【必须为每个键串二极管!】
//  否则同时按 3 个键会出现"鬼键"(电流绕路,多读出一个不存在的按键),
//  弹和弦就错了。每个键串一个 1N4148:
//
//       列 ──▶│── 开关 ── 行
//           二极管
//  电流只能单向流动,无法绕路 → 无鬼键,可全键无冲。
//
//  【实现要点(避免动态索引)】
//  Gowin 综合器对 reg 数组的动态索引支持不稳定,所以这里把 16 个键
//  的采样和消抖全部用显式展开写,不用 for 循环 + 变量下标。
// ============================================================
`timescale 1ns / 1ps

module matrix_scan #(
    parameter [15:0] SCAN_DIV = 16'd540,   // 每行停留 20 μs (27MHz)
    parameter [9:0]  DEB_DIV  = 10'd200    // 消抖 ≈ 200 × 20μs = 4 ms
) (
    input  wire        clk,
    input  wire        rst_n,
    input  wire [3:0]  col_in,      // 4 列输入(内部上拉,按下为低)
    output reg  [3:0]  row_out = 4'b1111,   // 4 行输出(当前扫描行拉低)
    output wire [15:0] keys         // 16 个键状态,1 = 按下
);

    // ------------------------------------------------------------
    // 行扫描:每 SCAN_DIV 个时钟换一行
    // ------------------------------------------------------------
    reg [1:0]  row_idx  = 2'd0;
    reg [15:0] scan_cnt = 16'd0;

    wire scan_step  = (scan_cnt == SCAN_DIV - 16'd1);
    // 每行中间时刻取一次样(等电平稳定)
    wire sample_now = (scan_cnt == (SCAN_DIV >> 1) - 16'd1);

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            scan_cnt <= 16'd0;
            row_idx  <= 2'd0;
        end
        else if (scan_step) begin
            scan_cnt <= 16'd0;
            row_idx  <= row_idx + 2'd1;      // 2 位回绕 3 -> 0
        end
        else
            scan_cnt <= scan_cnt + 16'd1;
    end

    // 行输出译码:扫描行拉低(0),其余高(1)
    always @(*) begin
        case (row_idx)
            2'd0:    row_out = 4'b1110;
            2'd1:    row_out = 4'b1101;
            2'd2:    row_out = 4'b1011;
            2'd3:    row_out = 4'b0111;
            default: row_out = 4'b1111;
        endcase
    end

    // ------------------------------------------------------------
    // 每行的列采样快照(1 = 按下)
    // ------------------------------------------------------------
    reg [3:0] snap0 = 4'd0;
    reg [3:0] snap1 = 4'd0;
    reg [3:0] snap2 = 4'd0;
    reg [3:0] snap3 = 4'd0;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            snap0 <= 4'd0;  snap1 <= 4'd0;
            snap2 <= 4'd0;  snap3 <= 4'd0;
        end
        else if (sample_now) begin
            case (row_idx)
                2'd0:    snap0 <= ~col_in;
                2'd1:    snap1 <= ~col_in;
                2'd2:    snap2 <= ~col_in;
                2'd3:    snap3 <= ~col_in;
                default: ;
            endcase
        end
    end

    // ------------------------------------------------------------
    // 16 个键独立消抖
    //   每次采样时,把当前行的 4 个键快照与已确认状态比较;
    //   不一致就累加计数,连续 DEB_DIV 次一致才更新。
    // ------------------------------------------------------------
    reg [15:0] keys_r = 16'd0;

    reg [9:0] d00=10'd0, d01=10'd0, d02=10'd0, d03=10'd0;
    reg [9:0] d10=10'd0, d11=10'd0, d12=10'd0, d13=10'd0;
    reg [9:0] d20=10'd0, d21=10'd0, d22=10'd0, d23=10'd0;
    reg [9:0] d30=10'd0, d31=10'd0, d32=10'd0, d33=10'd0;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            keys_r <= 16'd0;
            d00<=10'd0; d01<=10'd0; d02<=10'd0; d03<=10'd0;
            d10<=10'd0; d11<=10'd0; d12<=10'd0; d13<=10'd0;
            d20<=10'd0; d21<=10'd0; d22<=10'd0; d23<=10'd0;
            d30<=10'd0; d31<=10'd0; d32<=10'd0; d33<=10'd0;
        end
        else begin
            // ---- 行 0 ----
            if (sample_now && row_idx == 2'd0) begin
                if (snap0[0] != keys_r[0]) begin
                    if (d00 >= DEB_DIV - 10'd1) begin keys_r[0] <= snap0[0]; d00 <= 10'd0; end
                    else d00 <= d00 + 10'd1;
                end else d00 <= 10'd0;

                if (snap0[1] != keys_r[1]) begin
                    if (d01 >= DEB_DIV - 10'd1) begin keys_r[1] <= snap0[1]; d01 <= 10'd0; end
                    else d01 <= d01 + 10'd1;
                end else d01 <= 10'd0;

                if (snap0[2] != keys_r[2]) begin
                    if (d02 >= DEB_DIV - 10'd1) begin keys_r[2] <= snap0[2]; d02 <= 10'd0; end
                    else d02 <= d02 + 10'd1;
                end else d02 <= 10'd0;

                if (snap0[3] != keys_r[3]) begin
                    if (d03 >= DEB_DIV - 10'd1) begin keys_r[3] <= snap0[3]; d03 <= 10'd0; end
                    else d03 <= d03 + 10'd1;
                end else d03 <= 10'd0;
            end

            // ---- 行 1 ----
            if (sample_now && row_idx == 2'd1) begin
                if (snap1[0] != keys_r[4]) begin
                    if (d10 >= DEB_DIV - 10'd1) begin keys_r[4] <= snap1[0]; d10 <= 10'd0; end
                    else d10 <= d10 + 10'd1;
                end else d10 <= 10'd0;

                if (snap1[1] != keys_r[5]) begin
                    if (d11 >= DEB_DIV - 10'd1) begin keys_r[5] <= snap1[1]; d11 <= 10'd0; end
                    else d11 <= d11 + 10'd1;
                end else d11 <= 10'd0;

                if (snap1[2] != keys_r[6]) begin
                    if (d12 >= DEB_DIV - 10'd1) begin keys_r[6] <= snap1[2]; d12 <= 10'd0; end
                    else d12 <= d12 + 10'd1;
                end else d12 <= 10'd0;

                if (snap1[3] != keys_r[7]) begin
                    if (d13 >= DEB_DIV - 10'd1) begin keys_r[7] <= snap1[3]; d13 <= 10'd0; end
                    else d13 <= d13 + 10'd1;
                end else d13 <= 10'd0;
            end

            // ---- 行 2 ----
            if (sample_now && row_idx == 2'd2) begin
                if (snap2[0] != keys_r[8]) begin
                    if (d20 >= DEB_DIV - 10'd1) begin keys_r[8] <= snap2[0]; d20 <= 10'd0; end
                    else d20 <= d20 + 10'd1;
                end else d20 <= 10'd0;

                if (snap2[1] != keys_r[9]) begin
                    if (d21 >= DEB_DIV - 10'd1) begin keys_r[9] <= snap2[1]; d21 <= 10'd0; end
                    else d21 <= d21 + 10'd1;
                end else d21 <= 10'd0;

                if (snap2[2] != keys_r[10]) begin
                    if (d22 >= DEB_DIV - 10'd1) begin keys_r[10] <= snap2[2]; d22 <= 10'd0; end
                    else d22 <= d22 + 10'd1;
                end else d22 <= 10'd0;

                if (snap2[3] != keys_r[11]) begin
                    if (d23 >= DEB_DIV - 10'd1) begin keys_r[11] <= snap2[3]; d23 <= 10'd0; end
                    else d23 <= d23 + 10'd1;
                end else d23 <= 10'd0;
            end

            // ---- 行 3 ----
            if (sample_now && row_idx == 2'd3) begin
                if (snap3[0] != keys_r[12]) begin
                    if (d30 >= DEB_DIV - 10'd1) begin keys_r[12] <= snap3[0]; d30 <= 10'd0; end
                    else d30 <= d30 + 10'd1;
                end else d30 <= 10'd0;

                if (snap3[1] != keys_r[13]) begin
                    if (d31 >= DEB_DIV - 10'd1) begin keys_r[13] <= snap3[1]; d31 <= 10'd0; end
                    else d31 <= d31 + 10'd1;
                end else d31 <= 10'd0;

                if (snap3[2] != keys_r[14]) begin
                    if (d32 >= DEB_DIV - 10'd1) begin keys_r[14] <= snap3[2]; d32 <= 10'd0; end
                    else d32 <= d32 + 10'd1;
                end else d32 <= 10'd0;

                if (snap3[3] != keys_r[15]) begin
                    if (d33 >= DEB_DIV - 10'd1) begin keys_r[15] <= snap3[3]; d33 <= 10'd0; end
                    else d33 <= d33 + 10'd1;
                end else d33 <= 10'd0;
            end
        end
    end

    assign keys = keys_r;

endmodule
