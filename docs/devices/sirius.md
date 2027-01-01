# Xiaomi Mi 8 SE \(sirius\)

[57UU/UniXNU-sirius](https://github.com/57UU/UniXNU-sirius)

<div v-pre>

Xiaomi Mi 8 SE boots XNU 23.6.0 and iPadOS 17.7.11 through U-Boot UEFI with persistent eMMC Data. All eight cores use 16 KiB pages. Adreno 616 uses 4 KiB GPU pages and NativeMetal ABI 2 for the phone UI. Networking, audio and suspend remain unfinished.

[Full published porting record](https://github.com/57UU/UniXNU-sirius/blob/15300949db418c6512724b5c5e06ed7395011dfc/porting.toml)

| Subsystem | Status | Selected components |
| --- | --- | --- |
| <span id="configuration"></span>Configuration | `device-verified` | `ArmDTPlatform`, `DarwinBoot` |
| <span id="firmware"></span>Firmware and boot | `device-verified` | `DarwinBoot` |
| <span id="cpu"></span>CPU and interrupts | `device-verified` | `ArmCpu` |
| <span id="memory"></span>Memory and DMA | `device-verified` | `ArmDTPlatform` |
| <span id="storage"></span>Storage and root | `device-verified` | — |
| <span id="display"></span>Display | `device-verified` | `GopFramebuffer` |
| <span id="input"></span>Input | `device-verified` | `ShengHidInput`, `ShengNovatekTouch`, `QcomGeniSpi` |
| <span id="gpu"></span>GPU | `device-verified` | `Adreno6xx`, `AdrenoPM4`, `AdrenoFirmware`, `ArmSmmu4K` |
| <span id="network"></span>Network | `planned` | — |
| <span id="audio"></span>Audio | `planned` | — |
| <span id="power"></span>Power | `device-verified` | `AppleKeyStoreState` |
| <span id="packaging"></span>Image assembly | `device-verified` | `XnuPrelink` |
| <span id="diagnostics"></span>Diagnostics | `device-verified` | — |
| <span id="boot-chain"></span>Boot chain | `device-verified` | `DarwinBoot` |

## Verification logs

- [sirius-20270102-bringup.log](https://github.com/57UU/UniXNU-sirius/blob/15300949db418c6512724b5c5e06ed7395011dfc/docs/evidence/sirius-20270102-bringup.log)
- [sirius-20270102-long-run.log](https://github.com/57UU/UniXNU-sirius/blob/15300949db418c6512724b5c5e06ed7395011dfc/docs/evidence/sirius-20270102-long-run.log)
- [sirius-20270102-metal.log](https://github.com/57UU/UniXNU-sirius/blob/15300949db418c6512724b5c5e06ed7395011dfc/docs/evidence/sirius-20270102-metal.log)
- [sirius-20270102-panels.log](https://github.com/57UU/UniXNU-sirius/blob/15300949db418c6512724b5c5e06ed7395011dfc/docs/evidence/sirius-20270102-panels.log)
- [sirius-20270102-release.log](https://github.com/57UU/UniXNU-sirius/blob/15300949db418c6512724b5c5e06ed7395011dfc/docs/evidence/sirius-20270102-release.log)

</div>
