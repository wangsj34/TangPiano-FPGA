# 自动播放后实体琴键实验版验证

工程：`piano_auto_fix4`
基线：`piano_refine6`，延音、泛音和起音参数未修改

## 修改
- 将手动事件（实体矩阵按键、电脑按键、S2触发）放入独立 `manual_pending/manual_queue`
- 手动队列优先于自动曲谱队列服务 8 个发声声部
- 自动曲谱仍使用原 `pending/queue`，没有改变音色 ROM、包络和衰减参数
- 没有写入 Flash，仅生成并临时写入 SRAM

## 验证
- RTL `auto_manual_tb.v`：PASS，自动播放运行时手动 SW1 事件被接受
- Gowin 综合/布局布线：完成，器件 GW2AR-18C
- 时序：工具完成。工程原有报告显示综合级 Fmax 约 55.059 MHz，原稳定版约 57.340 MHz。该报告存在原有约束路径负 Slack，故本次只做临时 SRAM 验证
- SRAM 烧录：成功，User Code `0x00009B15`
- 板端串口自动播放 + 手动事件：`packet=1033, mask=0x85, hits=0x85, flags=0xC8`
- 板端音频快速检查：0.18 s 峰值 5053 / RMS 3174，0.50 s 峰值 1444 / RMS 815，1.0 s 峰值 420 / RMS 216，延音输出仍在衰减

## 当前需要人工确认
串口测试无法替代真实矩阵按键。请在板上按第16键启动自动播放，播放过程中按 SW1 或任意普通琴键，确认喇叭能立即发出手动音符。若仍无响应，下一步应检查矩阵扫描线/按键焊接和 `keys[14:0]` 实测状态，而不是继续改音色。


# auto_fix5 追加验证

- 在 auto_fix4 基础上增加 `manual_active`，只在暂停状态存在手动声部时放行音频时钟。自动曲谱的 `seq_paused` 状态保持不变。
- RTL `auto_manual_tb.v`：PASS。
- RTL `paused_manual_tb.v`：PASS，暂停时 active 由 7 增至 15。
- Gowin 综合/布局布线完成，综合级 Fmax 约 54.575 MHz，警告类型与旧工程相同。
- SRAM 烧录成功，User Code `0x0000A88E`。
- 板端串口自动播放中插入手动事件：`mask=0x85, hits=0x85, flags=0xC8`。
- 板端串口暂停后插入手动事件：`mask=0x85, hits=0x85, flags=0xE8`。
- 板端音频快速检查：0.18 s 峰值 5045 / RMS 3176，0.50 s 峰值 1444 / RMS 812，1.0 s 峰值 420 / RMS 215，衰减仍然存在。

当前仍需真实矩阵按键确认。请按第16键启动自动播放，再按普通琴键。再按第16键暂停后重复一次。若实体键仍无声，需读取矩阵 `keys[14:0]` 的现场状态来区分焊接/扫描问题与音频队列问题。

## 实体板最终确认
用户已确认自动播放运行中、自动播放暂停后，实体琴键均能正常响应，延音恢复正常。auto_fix5 的 SRAM 验证完成。

## Flash 正式烧录确认
- 使用 operation_index 37 写入外部 Flash，日志显示 Program and Verify flash successfully。
- 随后执行 Reprogram，从 Flash 重新配置成功。
- 重配置后串口自动播放 + 手动事件：mask=0x85，hits=0x85，flags=0xC8。
- 重配置后暂停 + 手动事件：mask=0x85，hits=0x85，flags=0xE8。
- 重配置后音频快速检查：0.18 s 峰值 5045 / RMS 3173，0.50 s 峰值 1444 / RMS 815，1.0 s 峰值 421 / RMS 215。
