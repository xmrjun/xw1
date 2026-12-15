# xw1 — 开源 DIY 硬件钱包

**xw1** 是一款从零设计硬件电路、外壳结构并完成固件移植的开源 DIY 硬件钱包。硬件引脚沿用 Trezor Safe 7 架构，运行自编译的 **Trezor 固件（Safe 7 界面 + 简体中文）**，支持通过 **USB-C** 与 **蓝牙（BLE / THP）** 连接 Trezor Suite、MetaMask、Rabby、OKX 等主流钱包客户端。

> **配套固件仓库**：[xmrjun/trezor-dk2](https://github.com/xmrjun/trezor-dk2)（包含 `xw1` 与 `STM32U5G9J-DK2` 完整板级支持、中文界面、自签名密钥工具链与蓝牙固件）

---

## 外观预览

![xw1 V5 圆角包外观四格图](docs/images/合体_效果图.png)

<p align="center">
  <img src="docs/images/合体_转圈.gif" alt="xw1 整机旋转预览（左：黑框白壳，右：白框黑壳）" width="760">
</p>

> 上图为 V5 圆角包外壳渲染预览（左：黑框白壳，右：白框黑壳；屏幕图案为示意）。外形尺寸 **63.5 × 84.7 × 13.45 mm**，全无胶水自攻装配。

---

## 安全声明（复现前必读）

1. **本项目为开源 DIY 与安全学习项目，使用者需自行承担资产风险。**
2. **务必自行生成签名密钥**：固件仓库中绝不包含私钥，且禁止静默回退到 Trezor 公开开发密钥。复现时请严格按指南生成属于你自己的 **主控签名密钥** 与 **nRF 蓝牙 MCUboot 签名密钥**，并离线妥善保管。
3. **当前安全机制（v0.1 实测）**：
   - 主控支持 **可逆 RDP Level 1** 锁定（防止调试器读出 Flash，同时保留通过自签名专用固件擦除降级回 Level 0 的能力；**请勿**写入不可逆的 `RDP=0xCC` / Level 2）。
   - 蓝牙模块支持自签名 MCUboot + **APPROTECT** 调试口锁定 + 主控/蓝牙启动期双向认证（`nrf-pair`）。
   - **安全芯片型号注意**：打板贴片或自行采购 U5 时，请务必购买**标准版 OPTIGA Trust M V3**（`SLS32AIA010MKUSON10XTMB2`），**不要**误买 `XTMA3`（Trust M Express，出厂锁死 `0xE140`/`0xF1D0`，无法开启标准屏蔽连接和 `optiga-pair`）。v0.1 固件中 `xw1.h` 的 `OPTIGA_EXPRESS_UNPAIRED` 宏就是为早期 Express 样片准备的兼容开关，换上标准版 `XTMB2` 后请注释该宏并执行 `optiga-pair`。
4. **Trezor Suite 提示**：自签名固件无法通过官方“固件真实性检查”，需在 Trezor Suite 的「设置 → 设备 → 高级设置」中关闭该选项，才能正常使用复制/校验地址功能。

---

## 核心特性

* **主控芯片**：ST `STM32U5G9ZJT6Q`（LQFP-144，内置 TrustZone 与 MIPI-DSI 控制器，引脚外露便于手工返修）
* **显示与触摸**：2.8 寸 480×640 IPS 电容触摸屏（柯达科 `KD028VGFID080-C026A`，ST7701S 2-lane MIPI-DSI + FT5436 触摸），Safe 7 界面按 1.2× 缩放适配
* **电源与电池**：Nordic `nPM1300-QEAA` PMIC（USB 充电、NTC 温控保护、双路降压、运输模式低功耗关机）+ 500 mAh 三线锂电池（带 10 kΩ NTC）
* **安全芯片**：Infineon `OPTIGA Trust M V3`（独立 I2C 总线与电源开关控制）
* **蓝牙连接**：亿佰特 `E73-2G4M04S1B`（`nRF52832` + PCB 板载天线），支持 THP 协议直连 Trezor Suite
* **简体中文界面**：内置点阵字库与中文断行逻辑，配合自签名中文语言包完整汉化
* **结构设计**：V5 圆角包四件套外壳（面框 + 托框 + 底壳 + 侧键帽），**无需螺母、无需铜柱、无需 AB 胶**，仅用 7 颗 M2×8 自攻螺丝和一圈 3M 9448AB 双面胶即可完成装配与拆修

---

## 硬件规格与核心 BOM

完整器件清单与贴片坐标见 [hardware/kicad/xw1_bom.csv](hardware/kicad/xw1_bom.csv) 与 [hardware/fab/smt/](hardware/fab/smt/)。

| 模块 | 选型 | 关键参数 / 立创编号 | 备注 |
|---|---|---|---|
| 主控 MCU | `STM32U5G9ZJT6Q` | LQFP-144 / `C22445371` | 带 MIPI-DSI 与硬件加密引擎 |
| 电源管理 PMIC | `nPM1300-QEAA` | TQFN-32 / `C7466043` | 与 Safe 7 同款，充电电流限制 ≤ 250 mA |
| 安全芯片 | `SLS32AIA010MKUSON10XTMB2` | USON-10 / Mouser `726-010MKUSON10XTMB2` | 务必买标准版 `XTMB2`，避开 Express 版 `XTMA3` |
| 蓝牙模块 | `E73-2G4M04S1B` | nRF52832 PCB 天线 / `C411306` | 勿买带 IPEX 座的 `S1BX` |
| 背光升压 | `SGM3732YTN6G/TR` | TSOT-23-6 / `C116578` | 驱动 21.6–26.4 V / 20 mA 串灯背光 |
| USB-C 接口 | `HRO TYPE-C-31-M-12` | 16P 顶贴 / `C165948` | 搭配 `USBLC6-2SC6`（`C7519`）做 ESD 防护 |
| 侧边电源键 | `HX TS34CAZJ` | 沉板侧按 / `C25168833` | 位于 PCB 左侧边缘缺口，背面焊接 |
| 屏幕模组 | `KD028VGFID080-C026A` | 2.8 寸 480×640 IPS + 电容触摸 | 20P MIPI + 8P 触摸双排线 |
| 锂电池 | `303450T` 500 mAh | 3.7 V 三线带 10 kΩ NTC，实测厚 ~2.9 mm | 需选有 3C 认证电芯，持续放电 ≤ 250 mA |
| PCB 规格 | 4 层板，1.0 mm 厚 | 约 56 × 77 mm，叠层 `JLC04101H-3313` | MIPI 差分阻抗控制（0.18 mm 线宽 / 0.5 mm 中心距） |

### PCB 与外壳结构图

| PCB 顶层（朝向屏幕） | PCB 底层（电池与无线面） | 外壳结构爆炸图 |
|---|---|---|
| ![PCB顶层](docs/images/v0.1_routed_top.png) | ![PCB底层](docs/images/v0.1_routed_bottom.png) | ![外壳爆炸图](docs/images/爆炸图_A黑框白壳.png) |

---

## 仓库目录结构

```text
xw1/
├── README.md                          # 项目主说明（本文件）
├── LICENSE                            # MIT 开源协议
├── docs/
│   ├── assembly.md                    # 制板贴片、背面手焊、电池与装壳完整指南
│   ├── firmware-and-hardening.md      # 固件编译、自签名、刷机、配对与 RDP Level 1 加固流程
│   └── images/                        # 渲染图、爆炸图、截面图与 PCB 预览图
├── hardware/
│   ├── kicad/                         # KiCad 完整工程（原理图、PCB、规则、自定义库、PDF 原理图）
│   └── fab/                           # v0.1 生产文件（Gerber 压缩包、SMT BOM/CPL、手焊位置示意）
└── case/
    ├── README.md                      # V5 圆角包外壳设计说明、五金件清单与 3D 打印建议
    ├── models/                        # 可直接发打印的 STL 文件与可编辑的 STEP 文件
    └── scripts/                       # CadQuery 参数化建模与渲染脚本
```

---

## 复现路线

1. **PCB 打板与焊接**：直接使用 [hardware/fab/](hardware/fab/) 里的 Gerber 和 SMT 文件发厂制板贴片，再参照 [装配与焊接指南](docs/assembly.md) 补焊背面少量器件和电池线。
2. **编译并烧录固件**：克隆固件仓库 [xmrjun/trezor-dk2](https://github.com/xmrjun/trezor-dk2)，参照 [固件编译、刷机与加固指南](docs/firmware-and-hardening.md) 生成个人密钥、编译 `-b xw1` 主控与蓝牙固件，完成烧录、配对、RDP Level 1 锁定及中文语言包安装。
3. **3D 打印与装壳**：使用 [case/models/](case/models/) 中的 4 个零件模型发 3D 打印，备齐 7 颗 M2×8 沉头自攻螺丝和 1 mm 宽 3M 9448AB 双面胶，参照 [外壳说明](case/README.md) 与 [装配指南](docs/assembly.md) 完成整机组装。

---

## 开源协议

* 本仓库中的硬件原理图、PCB、生产文件、外壳 3D 模型、参数化脚本及文档采用 **[MIT License](LICENSE)** 开源。
* 配套固件仓库 [xmrjun/trezor-dk2](https://github.com/xmrjun/trezor-dk2) 基于 Trezor 官方固件修改，沿用 **GPLv3** 协议；内置中文字库基于 Noto Sans SC（**SIL OFL 1.1**）。
