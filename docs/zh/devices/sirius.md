# 小米 8 SE（sirius）

[57UU/UniXNU-sirius](https://github.com/57UU/UniXNU-sirius)

<div v-pre>

小米 8 SE 通过 U-Boot UEFI 启动 XNU 23.6.0 和 iPadOS 17.7.11，使用 eMMC 持久化 Data。八核 CPU 使用 16 KiB 页，Adreno 616 使用 4 KiB GPU 页和 NativeMetal ABI 2。手机布局、触摸、主屏幕和资源库已在真机验证。网络、音频和睡眠恢复尚未完成。

[已发布的完整移植记录](https://github.com/57UU/UniXNU-sirius/blob/15300949db418c6512724b5c5e06ed7395011dfc/porting.toml)

| 子系统 | 状态 | 所选组件 |
| --- | --- | --- |
| <span id="configuration"></span>配置 | `device-verified` | `ArmDTPlatform`, `DarwinBoot` |
| <span id="firmware"></span>固件与启动 | `device-verified` | `DarwinBoot` |
| <span id="cpu"></span>CPU 与中断 | `device-verified` | `ArmCpu` |
| <span id="memory"></span>内存与 DMA | `device-verified` | `ArmDTPlatform` |
| <span id="storage"></span>存储与根卷 | `device-verified` | — |
| <span id="display"></span>显示 | `device-verified` | `GopFramebuffer` |
| <span id="input"></span>输入 | `device-verified` | `ShengHidInput`, `ShengNovatekTouch`, `QcomGeniSpi` |
| <span id="gpu"></span>GPU | `device-verified` | `Adreno6xx`, `AdrenoPM4`, `AdrenoFirmware`, `ArmSmmu4K` |
| <span id="network"></span>网络 | `planned` | — |
| <span id="audio"></span>音频 | `planned` | — |
| <span id="power"></span>电源 | `device-verified` | `AppleKeyStoreState` |
| <span id="packaging"></span>镜像组装 | `device-verified` | `XnuPrelink` |
| <span id="diagnostics"></span>诊断 | `device-verified` | — |
| <span id="boot-chain"></span>引导链 | `device-verified` | `DarwinBoot` |

## 验证日志

- [sirius-20270102-bringup.log](https://github.com/57UU/UniXNU-sirius/blob/15300949db418c6512724b5c5e06ed7395011dfc/docs/evidence/sirius-20270102-bringup.log)
- [sirius-20270102-long-run.log](https://github.com/57UU/UniXNU-sirius/blob/15300949db418c6512724b5c5e06ed7395011dfc/docs/evidence/sirius-20270102-long-run.log)
- [sirius-20270102-metal.log](https://github.com/57UU/UniXNU-sirius/blob/15300949db418c6512724b5c5e06ed7395011dfc/docs/evidence/sirius-20270102-metal.log)
- [sirius-20270102-panels.log](https://github.com/57UU/UniXNU-sirius/blob/15300949db418c6512724b5c5e06ed7395011dfc/docs/evidence/sirius-20270102-panels.log)
- [sirius-20270102-release.log](https://github.com/57UU/UniXNU-sirius/blob/15300949db418c6512724b5c5e06ed7395011dfc/docs/evidence/sirius-20270102-release.log)

</div>
