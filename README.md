# TangPiano-FPGA

TangPiano 是基于 Gowin Tang Nano 20K（GW2AR-18C）的 FPGA 电子钢琴工程。

## 当前版本

- 固件版本：piano_auto_fix5
- 设备：GW2AR-LV18QN88C/I7
- 功能：15 音符矩阵键盘、自动播放、自动播放中手动按键、暂停后手动按键、钢琴音色包络与延音
- 当前验证：自动播放运行中和暂停后实体琴键均能响应，延音已恢复
- 工程入口：`piano_auto_fix5/sine.gprj`
- 验证记录：`piano_auto_fix5/validation_report.md`

## 目录说明

- `piano_auto_fix5/` Gowin 工程、Verilog RTL、仿真 testbench、Python 工具、音符 ROM、示例曲谱和对比 WAV
- `piano_auto_fix5/impl/pnr/` 最终布局布线报告和时序路径摘要
- `scores/` 位于工程目录内的自动播放示例曲谱

临时串口日志、Python 缓存、VVP 编译缓存和中间综合文件没有上传。现有本地工程目录保持不变。
