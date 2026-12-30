# 延音恢复与泛音对比记录

仿真：PASS refined harmonic ROM, note trigger, matrix, and decay

稳定版实际采集（C4）RMS：
- 180 ms：3166
- 500 ms：804
- 1 s：220

第六阶段 SRAM 实际采集（C4）RMS：
- 180 ms：3177
- 500 ms：813
- 1 s：220

第六阶段 180 ms 泛音：H1 1.000, H2 0.265, H3 0.109, H4 0.066, H5 0.032, H6 0.086。
目标 WAV：H1 1.000, H2 0.304, H3 0.126, H4 0.088, H5 0.035, H6 0.086。

结论：延音已经恢复到稳定版水平，H5/H6 与目标接近。当前仅为 SRAM 临时烧录，稳定 Flash `0x0000EDD4` 未覆盖。
