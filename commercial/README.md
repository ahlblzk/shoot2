# 商用原理图与 PCB

本次交付三张原理图和对应的 KiCad 布局。旧样机图仍留在 `hardware/laser-emitter`、`hardware/laser-receiver`、`hardware/laser-target-mcu`。

| 板 | 原理图 | PCB | 布局图 |
|---|---|---|---|
| 发射器 | `emitter/emitter.kicad_sch` | `emitter/emitter.kicad_pcb` | `emitter/emitter-routed.png` |
| 靶面接收头 | `receiver/receiver.kicad_sch` | `receiver/receiver.kicad_pcb` | `receiver/receiver-routed.png` |
| 底座电源 | `base/base.kicad_sch` | `base/base.kicad_pcb` | `base/base-routed.png` |

板框按 Edge.Cuts 实测：发射器 96.0 × 34.0 mm，接收头 98.0 × 98.0 mm，底座 84.0 × 56.0 mm。叠层暂按双面板、线宽 0.20 mm、间距 0.20 mm、过孔 0.60/0.30 mm。板厚、表面处理和嘉立创现价还没有用正式 Gerber 在下单页核对。

物料表：`BOM.csv`。价格栏为空，状态为 ESTIMATE，因为还没有从立创或淘宝页面读到现价。

## 发射器

- 2S 弹匣接口，保险丝，AO3401A 反接保护，就位检测，电池电压采样
- AP63203 产生 3.3 V
- STM32G431CBT6，USB-C 调试，SWD
- 650 nm 激光：VLM-650-62T LPT，3.3 V 供电。`LASER_PWM` 经 Q6/Q2 驱动 EN，`LASER_SAFE` 切断模组地，1 Ω 电流采样
- 校准光电二极管。青色窗留在原位，透明光导把枪口激光送到 D2
- 电池 NTC 经 10 kΩ 上拉进入 PB2
- DRV5055 霍尔读取扳机行程
- 后座 MOSFET，激光脉冲期间硬件禁止后座
- PAM8403 驱动喇叭
- 前置 DWM3000 测距
- ESP32-S3 负责 BLE 和 WiFi

## 靶面接收头

- 底座送来 5 V，本板再降到 3.3 V
- STM32H743VIT6 用 DCMI 读取 ArduCAM B0109 全局快门相机，接口为 2×11
- 镜头 SA-03620B，无红外截止；镜头前加 MidOpt BN660
- 扩散板后的光敏管和 TLV9061 解码 10 kHz 枪号。相机只求光斑位置
- 前置 DWM3000 应答测距
- ESP32-S3 回传成绩
- 状态灯和灯条接口

## 底座

- 12 V 桶形插座，或 PoE 分离器的 12 V 输出
- SS34 防反接
- AP63205 产生 5 V，电缆送到靶头

## 检查结果

- 发射器 ERC：0 个错误
- 底座 ERC：0 个错误
- 接收头 ERC：1 个错误。STM32H743 的两个 VCAP 脚按数据手册必须连在一起，ERC 把两个电源输出脚的并联报成错误。
- 网表已核对：激光安全脚、霍尔扳机、后座、枪声、UWB、ESP32 串口交叉、相机 DCMI_D0、底座 12 V 和 5 V 都在各自网络上。电阻、电容、电感没有两端落在同一网络。

## 布局检查

2026-12-21 用 KiCad 10.0.9 的 `kicad-cli pcb drc --refill-zones --schematic-parity --severity-error` 实测：

- 发射器：错误 9，未连接 9，原理图一致性 0。错误都是板边间距：`UWB_SCK`、`AUDIO_VREF` 贴着底边，`LASER_PG` 贴着右上圆角。未连接的是 `TRIG_HALL`、`TRIG_ADC`、`LASER_PWM`、`USB_DP`、`USB_DM`、`UWB_MOSI`、`PACK_NTC`、`LASER_PG`、`LASER_SAFE`。
- 接收头：错误 0，未连接 0，原理图一致性 0。U4 第 21 脚的地已通过过孔接到地铜。
- 底座：本次没有重布，仍以 2026-12-19 的检查记录为准。

警告仍在。发射器 22 条，接收头 14 条，底座 3 条。其中悬空线和悬空过孔是警告；ESP32 封装与库副本不一致，是因为模组散热焊盘钻孔改到了 0.30 mm。

布线后实测：

- 最小线宽 0.200 mm，最小钻孔 0.300 mm
- 天线和 UWB 禁布区里的铜：0
- ESP32 的 3.3 V 脚到就近电容，发射器 1.90 mm，接收头 2.29 mm。这是焊盘中心距
- 接收头 STM32H743 有几只 3.3 V 脚到最近电容仍是 11–15 mm。电容目前集中在芯片上方
- 电源网络线宽全部是 0.20 mm
- 底层 GND 铺铜已填充

## 还没做的事

- 没有 Gerber，没有下单
- 接收头主控去耦电容还要再靠近芯片四边
- 电源线宽还要按电流加宽
- 激光 Class 1/2 要在装上实际激光管后测量
- 相机模组的针脚要和采购到的模组核对
- 4 小时续航和 0.1 环精度要等样机实测
- 物料价格仍是 ESTIMATE
