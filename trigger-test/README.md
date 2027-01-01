# AIM10 扳机测试板

日期：2026-12-31

单独一块台架板，用来测电子扳机的连续行程（DRV5055A2）和扣动力（HX711）。主控是插在本板上的 STM32F103C8T6 Blue Pill，不包含激光、电池和无线。规格见 `docs/spec.md`。

## 状态

| 项 | 结果 |
|---|---|
| ERC | 0 error，0 warning |
| 网表 | 54 个设计引脚与 KiCad 网表一致 |
| DRC | 0 error，0 warning，0 未布线 |
| 原理图对照 | 0 条问题 |
| GND | 1 块铜皮 |
| 电源线宽 | +3V3 / +5V 没有窄于 0.40 mm 的走线 |
| 电流（计算，1 oz） | +3V3 20 mA 压降 1.8 mV；+5V 50 mA 压降 3.3 mV；GND 20 mA 压降约 0 mV。最大电流密度 0.2 A/mm |
| 走线 / 过孔 | 96 段，61 个过孔。全部横平竖直，斜线段 0。总长 756 mm |
| 面 | 18 个封装全部在顶层 |

Gerber 在 `fab/trigger-test_gerber.zip`。没有用 Gerber 查看器打开，也没有导出 STEP。

## 怎么用

1. USB 朝上插入 Blue Pill。J1 是左排，J2 是右排，第 1 脚都在 USB 那一端。
2. JP1 短接：1–2 用板上霍尔，2–3 用 J3 外接霍尔。不要两个都短。
3. J4：1 = E+，2 = E-，3 = S+，4 = S-。线色随传感器而定。
4. J5 可接外部采集：1 = 3.3 V，2 = GND，3 = HALL_ADC，4 = HX_DOUT，5 = HX_SCK，6 = 5 V，7 = GND，8 = 空。USB 供电时不要再从 J5 灌 5 V。
5. 固件脚位：PA0 = HALL_ADC，PB0 = HX_SCK，PB1 = HX_DOUT。这三个脚不是 5 V 容忍脚。

HX711 用内部振荡（XI 接地），RATE 接 3.3 V，标称 80 SPS。通道 A 增益 128 时，3.3 V 供电满量程约 ±12.9 mV（由 ±0.5×AVDD/GAIN 计算）。

## 布线（2026-12-31）

原先网格布线留下大量 45° 折线，总长 610 mm。第一版横平竖直把 HALL_ADC、HX_SCK、HX_DOUT 和 +3V3 绕到板边，总长 991 mm。现已改成就近横平竖直：模拟线仍用 `calls/60_analog.json`；HALL_ADC 用 `calls/72_hall_short.json`；HX 用 `calls/75_hx_short.json`；+5V 用 `calls/78_5v_below.json`；+3V3 用 `calls/79_3v3_short.json` 与 `calls/80_3v3_jog.json`。当前总长 756 mm。HALL_ADC 104 mm，HX_DOUT 73 mm，HX_SCK 87 mm，+3V3 261 mm，+5V 55 mm。

改线前的板子备份：网格布线在 `build/trigger-test.pre_ortho.kicad_pcb`，第一版横平竖直在 `build/trigger-test.pre_short.kicad_pcb`。

## 已定（2026-12-30）

- 霍尔行程 + 测力。
- Blue Pill 插座，板上 DRV5055A2，另留 3 针外接霍尔。
- 双层，1 oz，1.6 mm，手工焊，电阻电容 0805，10 µF 用 1206。
- 板框 80.0 × 72.0 mm，圆角 2.0 mm，四角 M2（孔径 2.2 mm）。这是台架尺寸，不是枪身内腔。
- 信号 0.25 mm，电源 0.40 mm。GND 两面铺铜。

## 未实测、待确认

- Blue Pill 两排中心距按常见 15.24 mm，实物未测。若丝印与 USB 朝向相反，以板子丝印为准。
- 磁铁尺寸和充磁方向未定。板上霍尔在右边缘，芯片顶面朝上。
- 测力传感器型号、电桥电阻和线色未定。
- 手指行程约 5–8 mm 已由用户确认，转轴半径未定。

## 下单

- 2 层，80 × 72 mm，1.6 mm，1 oz，无铅喷锡即可。
- 最小线宽 / 间距 0.20 mm（设计用 0.25 / 0.20），过孔 0.6 / 0.3 mm。
- 元件全部在顶层。Blue Pill、跳线帽、测力传感器不在贴片 BOM 里，要另买。
- 上传 `fab/trigger-test_gerber.zip`。

## 重做

KiCad 打开工程时先关掉编辑器，工具写完后再重新加载。

```
node gen_schematic.mjs
node /Users/lzk/.cursor/skills/pcb-design-workflow/scripts/mcp.mjs batch calls/10_schematic.json --project . --open --save
node gen_placement.mjs
# 然后按 pcb-design-workflow：ERC、网表、place.py --apply、铺铜、布线、DRC
# 横平竖直：从 build/trigger-test.pre_short.kicad_pcb 恢复后，按顺序执行
# calls/72_hall_short.json、73_5v_under_hall.json、74_5v_jog.json、75_hx_short.json、
# 76_hx_fix.json、78_5v_below.json、79_3v3_short.json、80_3v3_jog.json
# 76 会把 GND 过孔从 (25.3, 49.3) 移到 (25.3, 50.6)，后面的 HX 线要靠这次移动。
```
