# 固件编译、自签名、刷机与加固指南

xw1 的主控与蓝牙固件托管在配套仓库：[xmrjun/trezor-dk2](https://github.com/xmrjun/trezor-dk2)（分支 `main`）。

---

## 一、环境准备

### 1. 硬件调试工具

* **ST-Link**（烧录 STM32U5 主控 SWD；在 Apple Silicon Mac 上建议经 USB Hub 连接以减少超时）
* **DAPLink / CMSIS-DAP** 或 J-Link（通过 `pyOCD` / `OpenOCD` 烧录 E73 模块上的 nRF52832）
* 弹簧顶针夹具或飞线（对接 PCB 背面 SWD 测试焊盘）
* 能传输数据的 USB-C 数据线

### 2. 软件工具链

* [STM32CubeProgrammer](https://www.st.com/en/development-tools/stm32cubeprog.html)（提供 `STM32_Programmer_CLI`）
* **ARM GNU Toolchain 13.3**（`arm-none-eabi-gcc`）
* **Rust 工具链**：仓库根目录执行：
  ```bash
  rustup override set nightly-2026-03-16
  rustup target add thumbv8m.main-none-eabihf --toolchain nightly-2026-03-16
  ```
* **Python 3.12 + [uv](https://docs.astral.sh/uv/)**：仓库根目录执行 `uv sync`
* **nRF Connect SDK 2.9**（如需重新编译蓝牙固件，按 `nordic/trezor/west-ncs2.9.yml` 拉取）

---

## 二、生成你自己的签名密钥（必做）

**绝对不要把私钥文件放在代码仓库里**，建议存放在仓库外的独立目录（例如 `~/xw1-keys/`）并离线加密备份。

```bash
git clone https://github.com/xmrjun/trezor-dk2.git
cd trezor-dk2
git submodule update --init --recursive
uv sync

mkdir -p ~/xw1-keys

# 1. 生成主控签名密钥（boardloader / bootloader / firmware / translations / definitions）
.venv/bin/python dk2/keys/gen_keys.py ~/xw1-keys/keys.json xw1

# 2. 生成蓝牙 nRF MCUboot 签名密钥（2-of-3 Ed25519）
.venv/bin/python dk2/nrf/gen_nrf_keys.py ~/xw1-keys/nrf-keys.json
```

> **极其重要**：一旦设备锁定了 **RDP Level 1**，日后固件升级、重装语言包以及降级解锁都必须使用同一套 `keys.json` 签名，丢失密钥将无法再通过软件升级或降级。

---

## 三、编译蓝牙固件（nRF52832）

1. 将上一步 `gen_nrf_keys.py` 打印出的 3 把蓝牙公钥替换到 MCUboot 源码中（参考补丁模板 `dk2/nrf/mcuboot-xw-keys.patch`，修改 `boot/bootutil/src/image_validate.c` 中的 `BOOTLOADER_KEYS`）。
2. 使用 `XW_NRF_KEYS` 编译并签名蓝牙镜像：

```bash
cd nordic/trezor
XW_NRF_KEYS=~/xw1-keys/nrf-keys.json ./scripts/build_sign_flash.sh -b xw1 -s
```

3. 编译生成的 `zephyr.signed_trz.bin` 拷贝到 `core/embed/models/D002/trezor-ble-dev.bin`（供主控固件内嵌校验），合并后的 `zephyr.merged.signed.hex` 用于通过 SWD 刷入 nRF52832。

---

## 四、编译主控固件（STM32U5G9）

### 检查 OPTIGA 芯片配置

打开 `core/embed/models/D002/boards/xw1.h`：

* 如果你的板子焊的是**标准版 OPTIGA Trust M V3（`XTMB2`）**：请**注释掉** `#define OPTIGA_EXPRESS_UNPAIRED 1`，以启用标准屏蔽连接与 `optiga-pair`。
* 如果使用的是早期 Express 样片（`XTMA3`）：保留该宏定义。

确认 `#define XW_HARDEN 1` 开启（启用可逆加固：强制从安全扇区读取存储盐、开机强制校验蓝牙配对、限制非安全世界触发系统复位）。

### 开始编译

```bash
export PATH="<arm-gnu-toolchain>/bin:$PATH"

# 编译 boardloader / bootloader / firmware
BOARD=xw1 XW_KEYS=~/xw1-keys/keys.json dk2/build.sh

# 编译产测固件 prodtest（用于初始化芯片密钥和蓝牙/OPTIGA 配对）
BOARD=xw1 XW_KEYS=~/xw1-keys/keys.json dk2/build.sh prodtest

# 校验所有产出镜像均由你自己的公钥签名，未混入公开开发密钥
.venv/bin/python dk2/keys/verify_images.py ~/xw1-keys/keys.json
```

编译产物位于 `core/build/artifacts/D002/`。

### 生成自签名中文语言包

固件只接受由你自己签名密钥签发的语言包：

```bash
cd dk2/zh
XW_KEYS=~/xw1-keys/keys.json ../../.venv/bin/python zh_tool.py blob
```

生成 `translation-D002-zh-CN-2.13.1.bin`。

---

## 五、首次烧录与加固锁定流程（实测顺序）

**请严格遵守以下顺序**（尤其注意第 6 步的蓝牙配对时机）：

1. **烧录蓝牙并锁定调试口**：
   * 用 DAPLink 将合并好的 nRF 固件（`zephyr.merged.signed.hex`）刷入 E73 模块。
   * 写入 nRF52832 UICR `APPROTECT` 锁定蓝牙 SWD 调试口（锁定前请确认蓝牙自签名镜像能正常启动）。
2. **首次开启主控 TrustZone（新芯片仅需一次）**：
   ```bash
   STM32_Programmer_CLI -c port=SWD mode=UR -ob TZEN=1
   STM32_Programmer_CLI -c port=SWD mode=UR -ob SECBOOTADD0=0x180080
   ```
3. **刷入主控底层与产测固件**：
   * 整片擦除主控 Flash。
   * 依次写入：
     * `0x0C004000`：`boardloader.bin`
     * `0x0C01E000`：`bootloader.bin`
     * `0x0C05E000`：`prodtest.bin`
4. **初始化主控安全扇区（并配对 OPTIGA）**：
   * 接 USB-C，通过 `prodtest` 串口执行：
     * `secrets-init`
     * （若使用标准版 OPTIGA `XTMB2`）执行 `optiga-pair`
     * `nrf-pair` → `nrf-verify-pairing`（确认硬件链路正常）
5. **锁定主控为 RDP Level 1（可逆）**：
   ```bash
   STM32_Programmer_CLI -c port=SWD mode=UR -ob RDP=0xBB
   ```
   > 命令结尾出现两条读取 failed 属于正常现象（芯片已生效保护）。**绝对不要执行 `RDP=0xCC`（Level 2 永久锁死）！**
6. **彻底断电重启并在 Level 1 下完成最终配对与装机**：
   * **拔掉 ST-Link 和 USB-C，彻底断电**（已焊电池时**长按侧边电源键 > 10 秒**触发 nPM1300 硬件复位）。
   * **关键坑点**：STM32U5 硬件主密钥（DHUK）在 RDP 0 和 RDP 1 下不同，因此 **RDP 0 下做的 `nrf-pair` 在锁 Level 1 后会失效**，直接装正式固件会红屏报 `Bluetooth authentication failed`！
   * 正确做法：锁完 Level 1 并断电重启后，按住屏幕进入 bootloader → 点 **Initiate connection** → 经 USB 刷入 `prodtest.bin` → 再次执行 `nrf-pair` 和 `nrf-verify-pairing`（确认 OK）→ 执行 `reboot-to-bootloader`。
7. **安装正式固件与中文语言包**：
   * 在 bootloader 中点 **Initiate connection**，通过 `trezorctl firmware-update -f firmware.bin` 刷入正式固件（如之前装过旧固件，先执行 `trezorctl device wipe --bootloader`）。
   * 正常开机后执行：
     ```bash
     trezorctl set language translation-D002-zh-CN-2.13.1.bin
     ```
     在屏幕上确认安装中文。
   * 至此可以创建或恢复钱包助记词（钱包存储必须在 RDP Level 1 下创建）。

---

## 六、如何解锁回 RDP Level 0（实测可逆）

在 xw1（`TZEN=1` + `BOOT_LOCK=1`）上，常规调试器接入会被安全锁死，系统 bootloader 也被 `BOOT_LOCK` 禁用。如果日后需要重新通过 SWD 刷底层，可用**自己的签名密钥**编一个一次性降级固件：

1. 在 `core/embed/models/D002/boards/xw1.h` 中临时加上 `#define XW_RDP_REGRESS 1`，重新编译出 `firmware.bin`（`secmon` 会在启动时调用 `option_bytes_xw_rdp_regress()` 仅将 RDP 字节改回 `0xAA`）。
2. 在设备 bootloader 界面通过 USB 安装该一次性降级固件。
3. **拔掉 ST-Link，长按电源键 > 10 秒彻底断电**（降级会在本次上电复位时触发，并将整片 Flash 擦空，助记词数据会被清除）。
4. 完成后 `TZEN` / `SECBOOTADD0` / `BOOT_LOCK` 会保留，芯片已回到 RDP Level 0，可直接用 ST-Link 从第五节第 3 步重新刷机。记得把 `xw1.h` 中的 `XW_RDP_REGRESS` 宏删掉。
