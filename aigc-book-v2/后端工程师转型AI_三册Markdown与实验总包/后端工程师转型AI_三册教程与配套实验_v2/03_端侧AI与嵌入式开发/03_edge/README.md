# 端侧 AI 与嵌入式实验 · v2 · 2026-12-30

本目录可以单独复制。主线输入均为合成波形，拓展实验另用自设算子代价、注意力向量和本地临时数据库，实验在本地执行，无需账号、网络、GPU、开发板或 Python 第三方包。不要用这些参数判断真实设备故障或控制设备。

## 先选一种运行方式

在此目录打开终端，使用 Python 3.10 或更高版本，建议使用包含标准库 sqlite3 模块的完整发行版。Python 脚本会在本目录生成或覆盖 `generated/` 下的实验产物。不要并行启动多个构建。

| 目的 | Linux / macOS | Windows |
| --- | --- | --- |
| 只用 Python 训练、选阈值、量化并导出头文件 | `python3 lab.py --python-only` | `py -3 lab.py --python-only` |
| 完整训练与 C99 验证 | `python3 lab.py` 或 `python3 lab.py --cc clang` | `py -3 lab.py --cc gcc` |
| 第 3、5 章，频谱、泄漏及频带规则与逻辑回归的对照 | `python3 spectrum.py` | `py -3 spectrum.py` |
| 第 5 至 7 章，训练损失、判定阈值与逐项量化误差 | `python3 inspect_model.py` | `py -3 inspect_model.py` |
| 第 8 章，演算 DMA 覆盖、固定优先级响应与阻塞队列 | `python3 timing.py` | `py -3 timing.py` |
| 一分钟连续波形回放与缺口验证 | `python3 stream.py` | `py -3 stream.py` |
| 第 9 章，同一段连续波形的二进制 C 读取与事件对齐 | `python3 wire.py` 或 `python3 wire.py --cc clang` | `py -3 wire.py --cc gcc` |
| 第 9 章，事务回滚、确认丢失、重试与 ID 冲突 | `python3 delivery.py` | `py -3 delivery.py` |
| 第 11 章，按给定假设枚举 CPU 和 NPU 分工 | `python3 placement.py` | `py -3 placement.py` |
| 第 12 章，手算注意力与键值缓存 | `python3 attention.py` | `py -3 attention.py` |
| 第 14 章，用连续迟读模拟混杂数据与重复通知 | `python3 overwrite.py` | `py -3 overwrite.py` |
| 全部十四项单元测试，不需要 C 编译器 | `python3 -m unittest -v test_edge` | `py -3 -m unittest -v test_edge` |
| 共享库对齐和热调用计时 | 仅原生 Linux 或 WSL 内运行 `python3 linux_probe.py` | 在 WSL 中使用 Linux 命令 |

编译器需要接受 GCC 或 Clang 风格参数并生成当前系统能够运行的程序。默认使用 `CC` 环境变量或 `cc`，也可在 `--cc` 后给出一个编译器可执行文件路径。若环境中没有 C 编译器，先只运行 Python 训练、回放与单元测试。本次仅实测 Linux。Windows 运行方式供配有相应 Python 启动器及 GCC 工具链的环境使用。

## 怎样阅读结果

主实验按虚拟设备分成 960 个训练、320 个验证、320 个测试窗口。比较两种规则、浮点逻辑回归和整数量化路径。每组计数的顺序固定为 TN、FP、FN、TP。编译过的测试程序还需要通过空指针、长度、触顶、常量、极值与舍入检查。

参考执行环境为 Linux、Python 3.12.16、GCC 14.2.0。浮点与整数有 7 个窗口分类不同。Python 整数参考与 C99 的 320 个窗口各六项结果完全一致。浮点参考数值可能随平台略变，生成头文件和本机跨语言校验应在同一套代码下完成。

```text
MAD     (7, 153, 1, 159)
DIFF    (67, 93, 3, 157)
float   (113, 47, 3, 157)
integer (117, 43, 4, 156)
C99 exact match 320/320 + edge cases + 6 firmware vectors
```

回放脚本另行构造 60 秒连续波形，在两个位置丢块。保留 475 个有效窗，三连命中规则产生 8.375、20.375、28.375 和 37.625 秒四条通知。28.375 秒的提示来自人为设置的干扰。短事件没有在匹配区间内得到通知。匹配、分母和延迟解释见教程第 9 章。

`wire.py` 留下的 `generated/replay.bin` 每条记录含一个小端 32 位无符号序号和 128 个小端 16 位有符号数。主机 C 读取器对齐了 478 块、475 窗和四条通知，另查空文件、单块、截断、重复和触顶。可用 `./generated/reader generated/replay.bin` 在 Linux 上查看逐窗值。`check.c` 则只接收本实验产生的可信十进制输入，不是通用文本解析器。

`spectrum.py` 使用验证集选择 RMS 门槛 120。另生成设备 20 至 23 作为新对照，两特征浮点逻辑回归和频带规则的代价分别为 81 和 60。频带规则没有部署到 C。主机 `delivery.py` 使用两个临时 SQLite 数据库模拟提交顺序，退出自动清理，没有测试实际断电。Linux 的 `linux_probe.py` 核对 320 个共享库输出，再分别计时预构造输入、每次新建输入两组各 16,000 次热调用，均含调用开销，不含采集、编译和库加载。

`timing.py`、`placement.py` 和 `overwrite.py` 使用假设的时序与资源成本，不能代替硬件测量。最后一个脚本中，单个受影响块不足以构成三连提示，连续两组各三个迟读块才在所选波形上得到编号 6 和 14 的通知。丢弃过期块与及时复制两条路径均消除了本例的错误提示，前者只处理 11 窗，后者保留全部 19 窗。`attention.py` 只验证单个注意力头的因果计算和缓存预算。

## 文件定位

| 文件 | 作用 |
| --- | --- |
| `lab.py` | 数据、规则基线、训练、阈值搜索、整数参考、导出、主机 C 差分与简短事件测试 |
| `edge_model.h`、`check.c` | 只读样本推理接口、边界自检、批量标准输入输出 |
| `stream.py`、`test_edge.py` | 连续波形回放、丢块、通知匹配和独立单元测试 |
| `spectrum.py`、`inspect_model.py` | 直接 DFT、频带 RMS、训练过程与翻转归因 |
| `timing.py`、`overwrite.py` | 轮转块的可用时长、队列和可重复的告警反例 |
| `reader.c`、`wire.py` | 二进制文件、连续拼窗、C 状态机，以及 Python 对照 |
| `delivery.py` | 以 SQLite 模拟本地发件箱和远端唯一约束 |
| `placement.py`、`attention.py` | 图分区代价与因果注意力的独立演算 |
| `entry.c`、`linux_probe.py` | Linux 共享库和 Python ctypes 接口 |
| `zephyr_app/` | 可选目标固件，与主机共用同一份分类器和固定向量 |
| `generated/model_data.h`、`generated/golden.h` | 运行时生成，分别包含量化参数和六个固定向量 |

## 可选的 Zephyr 构建

先完成 [Zephyr 官方安装](https://docs.zephyrproject.org/latest/develop/getting_started/index.html)，并验证官方 Hello World。进入已激活的 Zephyr 工作区，把环境变量指向本实验目录。使用单独的构建目录。

```bash
EDGE=/absolute/path/to/03_edge
python3 "$EDGE/lab.py" --python-only
west build -b qemu_x86 -d build-vib-qemu "$EDGE/zephyr_app"
west build -d build-vib-qemu -t run
```

期望串口或控制台打印 `VIB GOLDEN PASS`。完整板卡步骤见教程第 10 章。固件自检只跑六个固定输入，未连接传感器。此次验证范围是主机 Python、主机 C99、Linux 共享库和相同的固件测试向量，未运行 QEMU、实物开发板、NPU 或移动端。若更换数据或模型，先人工复核基准，再调整回放断言。
