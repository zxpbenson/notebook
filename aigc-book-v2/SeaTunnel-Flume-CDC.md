# Apache SeaTunnel 技术原理与架构

**从订单同步理解 CDC，再沿 Zeta 源码追踪一份作业如何执行和恢复。**

本文假定读者能读懂基本 SQL，了解进程与网络连接。第 1 至 9 章介绍同步语义、变更捕获和连接器。第 10 至 16 章沿一份作业追踪分布式执行。第 17 至 20 章讨论故障时哪些状态还能相信。最后两章用目标表和事件流验证结果。

> **版本与图例**　Zeta 实现、配置和源码链接以 Apache SeaTunnel 2.3.12 为准。通用模型用于解释设计选择，产品实现以对应章节的源码入口为准。所有示例为教学用途，未执行真实集群及数据库故障实验。图表使用 Mermaid。

## 目录

- [第一篇　数据集成的基本问题](#part1)
  - [第 1 章　为什么复制一张表也需要数据集成](#ch1)
  - [第 2 章　全量、增量、批处理和流处理分别描述什么](#ch2)
  - [第 3 章　从 Flume 看 SeaTunnel 的职责](#ch3)

- [第二篇　从数据库状态到变更事件](#part2)
  - [第 4 章　CDC 究竟捕获什么](#ch4)
  - [第 5 章　为什么 CDC 客户端可以像数据库副本一样工作](#ch5)
  - [第 6 章　已有十亿行时，历史与增量在哪里交接](#ch6)

- [第三篇　SeaTunnel 如何组织一个作业](#part3)
  - [第 7 章　引擎、客户端与插件的边界](#ch7)
  - [第 8 章　Connector 怎样把外部系统接入执行引擎](#ch8)
  - [第 9 章　一行数据如何穿过不同类型系统](#ch9)

- [第四篇　Zeta 如何把任务分到多台机器](#part4)
  - [第 10 章　五台服务器如何组成一个集群](#ch10)
  - [第 11 章　控制面与数据面怎样协作](#ch11)
  - [第 12 章　一份配置如何变成物理执行计划](#ch12)
  - [第 13 章　谁决定任务运行在哪台 Worker](#ch13)
  - [第 14 章　让八个 Reader 分担十亿行数据](#ch14)
  - [第 15 章　哪些数据过网络，哪些留在 JVM](#ch15)
  - [第 16 章　下游写不动时，反压怎样传回源头](#ch16)

- [第五篇　一致性、恢复与源码导读](#part5)
  - [第 17 章　检查点怎样把各处的进度对齐](#ch17)
  - [第 18 章　Worker 失效和 Master 切换分别要恢复什么](#ch18)
  - [第 19 章　目标库收到两次写入，结果为什么可能仍然正确](#ch19)
  - [第 20 章　带着一笔订单读源码](#ch20)

- [第六篇　从原理回到工程验证](#part6)
  - [第 21 章　从变更流重建当前表](#ch21)
  - [第 22 章　先验证一条记录，再决定是否增加组件](#ch22)
  - [附录　资料与版本索引](#ch23)

<a id="part1"></a>

## 第一篇　数据集成的基本问题
<a id="ch1"></a>

### 第 1 章　为什么复制一张表也需要数据集成

把 MySQL 的订单表同步到分析库，第一天只要把已有订单复制过去。第二天，有人退款，有人修改地址，还有人删除了测试订单。此时即便每天新增的订单一条也没漏，分析库中的订单总额仍然可能算错。

Apache SeaTunnel 是一个分布式数据集成（Data Integration）平台。它把读取、转换、写入组织成可配置的作业，支持有终点的批处理和持续运行的流处理。判断一个同步方案是否正确，首先要说清目标端要保留每一笔变化，还是只保留每张订单的最新状态。

**数据集成（Data Integration）** 是把来源、结构或含义不同的数据组织起来，让目标系统能按约定使用它们。两个数据库即使都能执行 SQL，也可能用不同的主键、时区、金额单位和删除方式。这就是异构数据源带来的难点。

例如，商城以分保存支付金额，报表以元统计收入。直接复制整数 1999，网络和数据库都不会报错，结果却放大了 100 倍。先核对单位、精度和退款口径，才知道应该怎么转。

| 工作 | 订单例子 | 判断是否完成 |
|---|---|---|
| 采集 | 从订单库读出一批行或一段变更 | 需要的数据能被读出 |
| 传输 | 把记录交给另一台机器 | 记录已按约定送达 |
| 迁移 | 旧订单库切换到新库 | 补齐差异、校验并完成切换 |
| 同步 | 让分析库持续跟随订单库 | 在约定延迟内反映新增、修改和删除 |
| 集成 | 合并订单与支付数据 | 主键、金额、时间和业务含义一致 |

#### 转换发生在哪里

提取（Extract）、转换（Transform）、加载（Load）按顺序组合成 ETL。若先把原始数据落入数仓，随后用数仓算力转换，顺序就是 ELT。

```mermaid
flowchart TB
    R["业务库 · 1999 分"] --> A["提取订单"]
    A --> B["ETL · 在同步任务里转为 19.99 元"]
    B --> C["加载到报表表"]
    A --> D["ELT · 原始金额先入仓"]
    D --> E["仓内 SQL 转换"]
    E --> F["生成报表表"]
```

敏感字段必须在出源端边界前移除时，应把脱敏放在合规边界内。若报表口径常变，保留有访问控制的原始层更方便重算。SeaTunnel 可以承担 ETL，也可以只做 ELT 前面的提取和加载。

<a id="ch2"></a>

### 第 2 章　全量、增量、批处理和流处理分别描述什么

凌晨只读取昨天变更过的订单，这个任务同时具备“增量”和“批处理”两个特征。要把这几个词分清，可以依次问四个问题。

| 问题 | 维度 | 常见选择 |
|---|---|---|
| 读哪些记录？ | 数据范围 | 全量读取某个时点的全部存量，增量读取基准之后的变化 |
| 何时结束？ | 执行方式 | 批处理（Batch）处理有界输入后结束，流处理（Streaming）通常持续等待新输入 |
| 允许多晚看到结果？ | 时效 | 次日离线、分钟级准实时、秒级实时，需约定可测的延迟 |
| 选哪些对象？ | 表范围 | 单表、多表、整库，通常还可筛选对象 |

**整库与全量是两条轴。** 同步整库可以只从某个位点开始追变更。只迁移一张表也可以读全量。表级整库同步通常不意味着复制账号、存储过程、索引、权限和所有数据库对象。

批流一体意味着批任务和流任务可以共享一套描述方式、数据模型与部分连接器。能否发现一行刚被删除，取决于源端提供的信息。把一条普通查询循环执行，即使间隔只有一秒，也可能看不到这一秒内插入又删除的行。

<a id="ch3"></a>

### 第 3 章　从 Flume 看 SeaTunnel 的职责

先从整体看 SeaTunnel 能够连接哪些系统。图中列出的是可选的数据源和目标端，一条作业只需选择实际使用的路径。

```mermaid
flowchart LR
    subgraph Source["数据源"]
        A[MySQL]
        B[PostgreSQL]
        C[Kafka]
        D[Oracle]
    end
    subgraph ST["SeaTunnel"]
        E[Source Connector]
        F[Transform]
        G[Sink Connector]
        E --> F --> G
    end
    subgraph Target["目标端"]
        H[ClickHouse]
        I[Doris]
        J[Hive]
        K[Elasticsearch]
    end
    A & B & C & D --> E
    G --> H & I & J & K
```

#### Flume 如何传递事件

```mermaid
flowchart LR
    A[Source] --> B[Interceptor]
    B --> C[Channel]
    C --> D[Sink]
```

Flume 的 Event 由字节内容和可选的字符串头字段组成。Source 接收事件，Interceptor 可以过滤或修改事件，Channel 暂存事件，Sink 从 Channel 取出并发送。多个采集端可以向同一个汇聚端发送数据。

把多个 Agent 连起来，就能形成分层汇聚拓扑。下面的两个汇聚节点分别承接不同的采集端。

```mermaid
flowchart LR
    A[Agent 1] --> D[Agent 4]
    B[Agent 2] --> D
    C[Agent 3] --> E[Agent 5]
    D --> F[HDFS]
    E --> F
```

#### SeaTunnel 如何同步一张表

SeaTunnel 的一条典型数据链路可以简化为三段。无需转换时可以省略中间阶段。

```mermaid
flowchart LR
    A[Source] --> B[Transform]
    B --> C[Sink]
```

以 MySQL 用户表同步到 ClickHouse 为例，只保留成年用户的三个字段。

```mermaid
flowchart LR
    A["MySQL · users"] --> B["JDBC Source"]
    B --> C["SQL Transform"]
    C --> D["ClickHouse Sink"]
    D --> E["目标表 · adult_users"]
```

```sql
SELECT id, name, age FROM users WHERE age >= 18;
```

这是一次批量读取的示例。要持续捕获后续修改和删除，还要选择合适的增量采集方式，并确认目标端如何应用变更。

| 关注点 | Flume | SeaTunnel |
|---|---|---|
| 数据模型 | Event，业务代码解释字节内容 | 带字段类型和表结构的行数据，可表达变更类型 |
| 处理逻辑 | Interceptor | Transform，可用 SQL 做投影和过滤 |
| 分布式运行 | 配置多个 Agent 及其连接 | 提交作业，由执行引擎安排并行任务 |
| 典型需求 | 日志采集、事件汇聚与转发 | 异构数据源批量迁移、持续同步、整库同步 |

**Channel 和 Transform 不能直接对应。** Channel 解决上下游读写速度不同的问题。Transform 处理记录内容，职责更接近 Interceptor。
关于 Flume 的维护状态，官网列出的 1.11.0 发布于 2022 年 10 月。Apache Logging Services 曾在项目报告中称其为事实上的休眠状态（dormant）。这与正式宣布项目退役有区别。

**两者都能分布式运行。** Flume 的基本单元是事件，SeaTunnel 还要把表标识、数据类型和变更语义带到目标端。对一次数据迁移，先看源和目标连接器能否满足要求。对持续同步，还要确认删除、重放和表结构变化的行为。

<a id="part2"></a>

## 第二篇　从数据库状态到变更事件
<a id="ch4"></a>

### 第 4 章　CDC 究竟捕获什么

**变更数据捕获（Change Data Capture，CDC）是识别源数据发生了哪些变化，并把变化交给下游处理的一类技术。** 在数据库场景里，消费方通常希望知道哪张表的哪一行发生了插入、修改或删除，变化后的内容是什么，以及下一次从哪里继续读。

设想订单表是一本随时会被修改的登记簿。打开它能看到现在写着什么。如果要回答“这笔订单有没有支付过”，还需要知道过去发生过什么。把所有行再读一遍，也不能补回已经被覆盖的历史。

以订单 1001 为例，假设每次操作都独立提交。

| 时间 | 操作 | 变更前 | 变更后 |
|---|---|---|---|
| 10:00 | INSERT | 无 | 待支付 |
| 10:01 | UPDATE | 待支付 | 已支付 |
| 10:05 | UPDATE | 已支付 | 退款中 |
| 10:06 | UPDATE | 退款中 | 已退款 |
| 10:10 | DELETE | 已退款 | 无 |

10:11 再查订单表，已经找不到这条记录。即使按更新时间轮询，两次查询之间的多次修改也可能只留下最后一个状态。持续读取覆盖这段时间的行级变更日志，就有机会还原上述五次操作。

#### 从一次查询推导出 CDC 的需求

第一种做法是定期执行 `SELECT * FROM orders`。单次扫描得到可见的行，连续两份一致快照按主键做差，可以推断净变化。若这张订单在两次扫描之间走完生命周期，两份结果都没有它。

第二种做法是缩小扫描范围。

```sql
SELECT id, status, updated_at
FROM orders
WHERE updated_at > :last_cutoff AND updated_at <= :cutoff;
```

这里用命名占位符示意时间范围。若 10:00:59 写入时间戳，事务到 10:01:02 才提交，10:01 的查询看不到它，下一次查询又因时间戳太早跳过它。复合游标可解决同一时间戳的分页问题，却无法单独解决这个提交顺序问题。

第三种做法是让变更留下可消费的记录。对有合适日志的数据库，持续读取已提交的行变更，可以在不反复扫描整表的情况下，区分支付、退款和删除。**增量同步描述希望传递的范围，CDC 描述怎样发现变化。** CDC 的输出也可以只用于审计或触发计算。

| 方法 | 变化如何留下来 | 主要代价与盲点 |
|---|---|---|
| 时间戳轮询 | 应用或数据库维护更新时间 | 依赖更新时间与可见性，物理删除通常不可见 |
| 版本号轮询 | 每次更改推进可查询版本 | 行内版本不等于全局提交顺序，删除需留标记 |
| 触发器 | 同事务写一份变更表 | 增加写入和维护成本，消费后需清理 |
| 快照差分 | 按稳定主键比较两个时点 | 可发现净删除，无法还原中间次序 |
| 日志捕获 | 解析数据库的变更记录 | 依赖权限、日志格式、保留时间及恢复位点 |

广义讨论会把这些变化检测方法放在一起。后文的 MySQL CDC 专指基于日志的持续捕获。Canal、Debezium、Flink CDC 和 SeaTunnel 的 CDC 连接器处于不同的软件层次，可以共享底层实现思路。Kafka 是可选的事件载体。

```mermaid
flowchart LR
    A[业务系统] -->|INSERT UPDATE DELETE| B[MySQL]
    B --> C[Binlog]
    C --> D[CDC]
    D --> E[Kafka]
    D --> F[Elasticsearch]
    D --> G[ClickHouse]
```

这些下游代表不同用途。Kafka 可以保留事件供多个消费者读取，搜索和分析系统则可以直接接收同步结果。

<a id="ch5"></a>

### 第 5 章　为什么 CDC 客户端可以像数据库副本一样工作

MySQL 为了让副本追上主库，需要保留可供重放的二进制日志（Binary Log，Binlog）。在行模式下，CDC 客户端可以利用复制协议请求指定位置之后的日志，解释表和行事件，再交给下游。它既不需要在本机维护一套可查询的完整副本，也不要求业务程序同时写两套库。

```mermaid
flowchart TB
    A[MySQL Primary] --> B[Binlog]
    B --> C["Replica I/O Thread"]
    C --> D[Relay Log]
    D --> E[SQL Thread]
    E --> F[MySQL Replica]
    B --> G[CDC Client]
    G --> H[Binlog Parser]
    H --> I[Change Event]
    I --> J["Kafka / Flink"]
```

左侧展示简化的主从复制过程，副本接收并重放日志。右侧的 CDC 客户端可以通过复制协议读取同一份日志，把变更解析成下游可以消费的事件。

一次支付更新可以简化成下面的事件。前后镜像能包含哪些字段取决于源库日志配置和连接器。

```json
{
  "op": "u",
  "source": {"db": "business", "table": "orders"},
  "before": {"id": 1001, "status": "UNPAID"},
  "after": {"id": 1001, "status": "PAID"}
}
```

在 Debezium 常见的事件格式中，创建、更新、删除、读取快照分别用 c、u、d、r 表示。快照中读到一笔已支付订单，只能说明它在快照时已经支付。若把快照读取时间当成支付时间，就可能误触发“五分钟内申请退款”的规则。

#### 同一行的三种变化

下面按 Debezium 风格给出完整的最小示例。为了便于比较，假定表只有两列，日志包含完整行镜像，省略时间、事务和来源元数据。最后一条删除发生在退款之后。数组只选择五次操作中的三次。

```json
[
  {"op":"c","before":null,"after":{"id":1001,"status":"UNPAID"}},
  {"op":"u","before":{"id":1001,"status":"UNPAID"},"after":{"id":1001,"status":"PAID"}},
  {"op":"d","before":{"id":1001,"status":"REFUNDED"},"after":null}
]
```

变更前镜像（Before Image）与变更后镜像（After Image）描述行内容。事务 ID 用于关联同一事务中的多条变化，位点（Offset）标记读取进度。一个事务可以修改许多行，只拿事务 ID 当事件唯一键会误删有效记录。跨分区写入还可能打破原事务的整体可见性。

插入、修改和删除属于数据操纵语言（DML）的范畴。加列、改名等数据定义语言（DDL）改变了解释后续记录的规则，需要相应的结构变更事件。数据库显示订单变为 PAID，只证明行状态变化，若要确认真实扣款还应结合支付流水。

#### 换一个数据库，哪些概念仍然成立

| 来源 | 变更入口 | 恢复进度的线索 |
|---|---|---|
| MySQL | 行级 Binlog 与复制协议 | 文件和位置，或适用的 GTID 集合 |
| PostgreSQL | 预写日志（WAL）经逻辑解码输出 | 日志序列号（LSN）与复制槽状态 |
| Oracle | Redo Log，例如通过 LogMiner 解析 | 系统变更号（SCN）等 |
| SQL Server | 原生 CDC 将日志变化写入变更表 | LSN 范围 |
| MongoDB | 基于复制日志的 Change Streams | 恢复令牌（Resume Token） |

PostgreSQL 的 WAL 首先服务于崩溃恢复。逻辑解码（Logical Decoding）将底层记录解释为可消费的逻辑变化。逻辑复制槽（Replication Slot）让服务器知道消费者仍需要哪些日志。消费者停得过久，保留的 WAL 可能占满磁盘。若设置保留上限并超过它，槽也可能失效。对 MySQL 同样要检查所需 Binlog 是否已清理。两者共同的问题是，保存了读取位置并不保证对应日志仍然存在。

<a id="ch6"></a>

### 第 6 章　已有十亿行时，历史与增量在哪里交接

#### 已有历史数据如何衔接增量

```mermaid
sequenceDiagram
    participant DB as MySQL
    participant CDC as CDC Engine
    participant Sink as 目标数据库
    CDC->>DB: 获取一致性快照及对应 Binlog 位点 P
    CDC->>DB: 读取历史数据
    DB-->>CDC: 返回快照数据
    CDC->>Sink: 写入全量数据
    Note over DB: 业务期间仍然产生新变更
    CDC->>DB: 从位点 P 开始订阅 Binlog
    DB-->>CDC: 返回期间产生的增量变更
    CDC->>Sink: 写入增量数据
    loop 持续运行
        DB-->>CDC: 新的变更事件
        CDC->>Sink: 同步变更
    end
```

这是整表快照的一种简化流程。关键是让快照与日志位点对应。若等扫描结束才取最新位点，扫描期间发生的更新可能被跳过。故障恢复还要考虑日志保留时长、已保存位点，以及目标端能否安全重放重复事件。

#### 分片快照把一次长扫描拆成多个短过程

假设按主键将 1 至 1000 作为一个块（Chunk）。采集器记下开始位点 L，扫描该范围，再记下结束位点 H。扫描并非瞬间完成，期间 42 号订单可能刚好完成支付，73 号订单可能被删除。

```mermaid
sequenceDiagram
    participant L as 变更日志
    participant R as 快照读取器
    participant B as 分片缓冲区
    R->>L: 记录低水位 L
    R->>B: 放入扫描到的 42 和 73
    Note over L: 42 支付，73 删除
    R->>L: 记录高水位 H
    L-->>R: 读取 L 到 H 之间的相关变化
    R->>B: 校正 42 的状态并移除 73
    B-->>R: 输出与 H 对应的分片状态
```

这是按主键回填的一种原理模型。低水位和高水位（Low / High Watermark）限定需要核对的日志区间。若更新已经包含在查询结果里，按行镜像覆盖可避免再次累加。删除必须能移除缓冲行。各块的 H 通常不同，持续读取阶段还要结合所属分片的高水位，避免一刀切地跳过某个块尚未覆盖的变化。

这类增量快照解决初始化时的并发写问题。它不保证把快照期间每次中间修改都作为单独的审计事件发出。这里的水位描述日志边界，Flink 事件时间水位用于估计事件时间推进程度，二者不能替换。

#### SeaTunnel MySQL CDC 的启动选择

2.3.12 中 `startup.mode` 默认是 `initial`，先读历史再追增量。`latest` 从最新位置开始，适用于只关心未来变化的消费者。`earliest` 只能追到仍然可读的最早日志，不能凭空补齐更早的存量。`specific` 使用指定文件和位置，`timestamp` 按时间寻找起点。恢复已有作业时还要核对实际恢复状态，不能把首次启动参数当作强制回退开关。

`snapshot.split.size` 控制快照分片的目标大小，`snapshot.fetch.size` 影响每次取数规模。前者影响任务粒度，后者影响读取批次和内存。分片过小，查询和协调次数增加。取数过大，多个 Reader 的内存峰值会叠加。
<a id="part3"></a>

## 第三篇　SeaTunnel 如何组织一个作业
<a id="ch7"></a>

### 第 7 章　引擎、客户端与插件的边界

#### SeaTunnel 的执行层

一份作业配置描述数据依赖。执行引擎把它转成有向无环图（Directed Acyclic Graph，DAG），再安排实际运行的任务。图上的箭头在这里表示上游输出供下游消费。流作业可以持续运行，下游不必等上游全部结束才开始工作。

```mermaid
flowchart TB
    A[Job Configuration]
    B[任务解析与执行计划]
    C[SeaTunnel Connector API]
    A --> B --> C
    C --> D["SeaTunnel Engine / Zeta"]
    C --> E[Flink]
    C --> F[Spark]
    D & E & F --> G[底层计算与资源环境]
```

图中三条分支代表可选执行路径，仅展开 Zeta。具体可用的引擎和连接器组合取决于版本。同一个 Worker 可以承载不同阶段的任务。

#### 为什么有了 Flink 和 Spark 还需要专用引擎

一次 MySQL 到分析库的同步，主要工作往往是并行取数、轻量转换和批量提交。若团队没有运行通用计算集群，专用引擎可以直接管理这些任务，减少需要独立部署和适配的组件。若作业还要把来自不同源的记录按业务键重新分组、开窗并维护长期状态，则应把这些计算需求单独评估。

图表示组件依赖，具体执行计划由相应运行时构造。**Zeta 就是 SeaTunnel 自研的分布式执行引擎。** 用它运行作业无需预先部署 Flink 或 Spark。生产集群仍需要可达的外部数据源、目标端、必要的插件和可靠的状态存储。

SeaTunnel Web 提供可选的管理与可视化入口。命令行客户端也能直接提交任务。提交成功只表明引擎受理了请求，执行中还可能发生资源不足、插件加载失败、网络超时和写入错误。

Zeta 面向数据集成，能够直接围绕分片、读写链和提交协议组织执行。适配其他引擎时，需要把相同的连接器生命周期映射到各自的运行时。API 复用可以减少重复实现，却无法消除引擎版本、插件依赖和状态语义的差异。已有 Flink 集群只说明具备一套运行环境，选型仍要逐项核对。

#### 读懂一份作业配置

下面把第 3 章的过滤查询放回作业里。示例采用 HOCON 配置语法，省略连接地址、认证、驱动、插件安装和目标表建表参数。单输入、单输出时，先顺着三个插件读一遍。

```hocon
env {
  job.mode = "BATCH"
  parallelism = 4
}
source {
  Jdbc {
    query = "SELECT id, name, age FROM users"
    plugin_output = "users_input"
  }
}
transform {
  Sql {
    plugin_input = "users_input"
    plugin_output = "adult_users"
    query = "SELECT id, name, age FROM users_input WHERE age >= 18"
  }
}
sink {
  Clickhouse {
    plugin_input = "adult_users"
    database = "warehouse"
    table = "adult_users"
  }
}
```

这里有三个不同层次的名称。Jdbc 查询中的 users 是 MySQL 实表。users_input 是作业内的数据集，供 SQL 转换读取。转换结果恰好与目标表同名，改成另一个名字并同步修改 Sink 的输入引用，也可以写入原来的物理表。多条支路共存时，沿着输入输出名称才能准确读出依赖。旧版示例还会出现 source_table_name 和 result_table_name，使用时应核对该版本的配置说明。

把 BATCH 改为 STREAMING 并不会让一条普通 SELECT 自动跟踪删除。运行模式描述作业怎样执行，源连接器决定它能读到哪些变化。

#### 从配置错误定位到具体一层

找不到插件时先核对插件名、连接器包以及执行节点的可见性。报 JDBC 驱动类缺失时，说明数据访问驱动依赖需要单独核对。能够连接却查不到字段时，再沿源查询、作业内数据集和目标表逐级核对。客户端能连接 MySQL，并不能说明实际执行读取的 Worker 也能连接。

<a id="ch8"></a>

### 第 8 章　Connector 怎样把外部系统接入执行引擎

Java 数据库连接（JDBC）驱动知道怎样连接某种数据库、提交 SQL 和读取结果集。连接器（Connector）还得决定读哪几张表、如何切分任务、把数据库类型转成什么内部类型、怎样恢复和提交。引擎负责调度执行这些方法。换掉驱动不会自动获得日志捕获能力。

#### 读取端把“有什么工作”和“怎样读取”拆开

```mermaid
flowchart TB
    S["Source · 数据源定义"] --> E["Split Enumerator · 枚举与分配"]
    E --> A["Reader 0"]
    E --> B["Reader 1"]
    A -->|读取分片 1 和 3| D["外部数据库"]
    B -->|读取分片 2 和 4| D
    A -.->|请求下一片| E
```

Split 是一份可分配的工作描述，例如表名和主键上下界。把描述发给 Reader 的开销通常远低于先把几百万行拉到 Master 再转发。Reader 在执行节点直接访问外部系统。枚举器关心哪些分片尚未分配，读取器还得知道已领分片处理到了哪里。恢复时两者的记录必须能对应起来。

#### 写入端把“写完了”和“对外可见”拆开

| 抽象 | 它需要知道什么 |
|---|---|
| `SinkWriter` | 怎样缓冲、写入并在适用时通过 `prepareCommit` 产出待提交信息 |
| `SinkCommitter` | 怎样提交已准备的数据，失败时哪些需要重试或中止 |
| `SinkAggregatedCommitter` | 当目标支持汇总提交时，如何把多个写入者的提交信息合起来处理 |

这些能力由连接器选择实现。文件写入可以先生成临时文件，再发布清单。数据库可使用事务。普通批量写入若一批完成就提交，后续引擎故障无法借助回滚撤销已公开结果。第 19 章会推演具体时间点。

#### 插件怎样被发现

配置中的 Jdbc 是插件标识。运行环境需要通过插件发现机制找到相应工厂，由工厂校验配置并构造连接器。部署到 Worker 时，还要使任务能加载插件及其依赖。这里有两种容易混淆的版本问题。一个是连接器与 SeaTunnel API 不兼容，另一个是数据库驱动和数据库服务端不匹配。前者往往在加载类或调用接口时暴露，后者可能到建连或执行 SQL 时才出现。

<a id="ch9"></a>

### 第 9 章　一行数据如何穿过不同类型系统

有三种来源、四个目标时，为每一对单独开发转换最多需要 12 种组合。引入统一内部类型后，可先做三套读入映射和四套写出映射。代价是中间类型必须能够保留业务需要的含义。

```mermaid
flowchart LR
    A[MySQL] --> T["SeaTunnel 数据类型与行"]
    B[PostgreSQL] --> T
    C[Oracle] --> T
    T --> D[ClickHouse]
    T --> E[Doris]
    T --> F[Hive]
    T --> G[文件]
```

拿 `orders(id BIGINT, amount DECIMAL(12,2))` 举例。表结构说明第 2 列是金额，行实例携带的是某笔订单的 19.99。只传值数组，接收方很难判断它属于哪张表、应该保留几位小数、要插入还是删除。

| 层次 | API 类型 | 解决的问题 |
|---|---|---|
| 元数据访问 | `Catalog` | 怎样发现库表、获取表定义或在支持时管理表 |
| 表身份与描述 | `TableIdentifier`、`CatalogTable` | 区分同名表，把表身份、结构及相关属性关联起来 |
| 表结构 | `TableSchema` | 哪些列、约束和键构成这张表 |
| 行和字段类型 | `SeaTunnelRowType`、`SeaTunnelDataType` | 各位置字段叫什么、如何解释 |
| 运行中的记录 | `SeaTunnelRow`、`RowKind` | 字段值、所属表和这次变化的性质 |

一次更新在逻辑上可以拆成撤销旧行和加入新行。`RowKind` 定义了 INSERT（+I）、UPDATE_BEFORE（-U）、UPDATE_AFTER（+U）、DELETE（-D）。按键覆盖的下游有时只需新值，按类别统计金额的下游可能还需要旧值。不能从枚举有四项推断每个源都会发齐两条更新记录。第 5 章的 JSON 是外部事件示例，也不等同于 Java 内存对象。

#### 类型映射要用边界值测试

| 来源数据 | 直接转换的风险 | 建议验证 |
|---|---|---|
| MySQL BIGINT UNSIGNED | 最大值超过有符号 64 位整数 | 试写 18446744073709551615，检查所有环节能否用足够精度的十进制或字符串承载 |
| DECIMAL(12,2) | 转浮点引入舍入误差，缩小精度会溢出 | 比对单笔金额、总额和极值 |
| 时间戳 | 相同字面时间使用不同会话时区 | 区分绝对时刻与本地日期时间，用跨日样本往返 |
| NULL、缺列、默认值 | 显式写 NULL 可能绕过默认值 | 分别测试省略字段、空值和空串 |
| JSON、Array、Map | 转字符串后丢失结构或数值类型 | 检查嵌套空值、数组顺序和高精度数字 |

#### 多张表怎样同时演进

元数据（Metadata）包括表名、列、键和属性。模式（Schema）是其中的结构约定。发现（Discovery）先取得源定义，映射（Mapping）决定列名与目标类型，演进（Evolution）处理任务运行中的结构变化。自动建表还依赖目标方言、建表策略和权限，不能假定源库所有索引都会复制。

整库同步时，一份作业可能同时处理多个表。假设 shop_a.orders 和 shop_b.orders 的主键都从 1 开始，直接合并到同一张表并用订单号覆盖，就会把两家店的订单当成同一笔。可以保留不同目标表，也可以在合并前加入店铺标识，使用店铺和订单号组成联合键。

表结构演进（Schema Evolution）又多了一层依赖。源库执行 ADD COLUMN 后，源连接器需要识别结构变化，中间转换要保留或重新映射字段，目标连接器和数据库还要支持相应的结构变更。只要其中一环不支持，就需要安排人工迁移或暂停同步。新增可空列测试通过，也不能据此推断改名、删列和降低数值精度同样安全。

在 2.3.12 的 MySQL CDC 文档中，`schema-changes.enabled` 默认关闭。源端能识别某种 DDL，仍需依次验证转换、目标连接器和数据库。在测试表新增可空列后立刻写入非空值，检查目标列何时出现、第一笔新值有没有丢，再单独测试改名和删列。生产中不要用破坏性 DDL 做探测。

<a id="part4"></a>

## 第四篇　Zeta 如何把任务分到多台机器
<a id="ch10"></a>

### 第 10 章　五台服务器如何组成一个集群

从这里开始，假定要把十亿行 MySQL 历史订单清洗后写入 ClickHouse。先考虑有界批任务，再把输入换成连续 CDC。以五台独立机器为例，两台承担 Master 角色，三台承担 Worker 角色。这组数字只用来解释职责，未按生产容灾要求选型。

```mermaid
flowchart TB
    subgraph M["分离部署 · 管理节点"]
        A["Master A · 当前协调"] ---|成员关系与元数据备份| B["Master B · 备用"]
    end
    A -->|部署任务| W1["Worker 1"]
    A -->|部署任务| W2["Worker 2"]
    A -->|部署任务| W3["Worker 3"]
    W1 & W2 & W3 -->|直接读写| D["外部数据系统"]
```

#### 从发现节点到选出协调者

一个刚启动的 JVM 最初只知道本机配置。以 TCP/IP 发现为例，进程根据集群名、端口和候选成员地址尝试加入。建立连接之后，成员服务维护当前成员视图，心跳和连接事件帮助识别失联节点。种子地址解决第一次去哪里找，运行中的成员列表还会随节点加入和离开而变。

Hazelcast 是分布式内存数据网格（In-Memory Data Grid，IMDG），可以让多个进程共同管理分区数据。Zeta 利用 Hazelcast 的成员管理、分布式映射（IMap）和远程操作。2.3.12 的 `SeaTunnelServer.isMasterNode()` 比较本节点与 Hazelcast 报告的 Master 地址。`CoordinatorService.checkNewActiveMaster()` 在角色改变时初始化或清理协调服务。这两步分别回答“谁是当前协调者”和“成为协调者以后做什么”。

#### 元数据放在哪里

分离部署下，Worker 不参与 Master 选举，也不承载管理用的 IMap 数据。混合部署允许同一成员同时承担协调和执行职责，部署简单，但大批对象分配或长时间 GC 也可能拖慢协调。操作系统进程、物理机器和逻辑角色不能直接画等号。

IMap 将键值按分区放在成员上，可按配置保留备份。备份有助于单成员丢失时接管，不能替代独立持久化存储。ZooKeeper、etcd 常用作独立协调服务，Hazelcast 还可以在进程内提供分布式数据结构和远程操作。判断一致性要看具体原语和配置。普通 IMap 的存在不能证明使用了 Raft 或具备线性一致性。

失联可能是崩溃，也可能是网络隔离。若两个网络分区都能写同一外部库，就有双写风险。应分别核查成员存活判定、分区保护、旧写入者能否被目标拒绝。两台 Master 能演示接管，不能证明任意网络分区下只有一个有效写入者。

<a id="ch11"></a>

### 第 11 章　控制面与数据面怎样协作

控制面（Control Plane）决定运行什么、在哪里运行、失败后如何处置。数据面（Data Plane）真正读行、转换和写出。两者分开的直接好处是增加 Reader 时不用让每一行都经过 Master。

```mermaid
flowchart TB
    C[Client] --> S["CoordinatorService · 管理作业"]
    S --> J["JobMaster · 单个作业"]
    J -->|申请资源| R[ResourceManager]
    R -->|请求 Slot| L["Worker · SlotService"]
    J -->|部署任务组| T["Worker · TaskExecutionService"]
    D[MySQL] -->|记录| T
    T -->|记录| K[ClickHouse]
    T -.->|状态与确认| J
```

集群层面的协调器维护待运行作业和运行中的 JobMaster。某个 JobMaster 关心自己这份作业的执行计划、所需资源和检查点。Worker 上的资源服务负责确认可用位置，任务执行服务才负责部署和运行。能拿到资源并不保证任务初始化成功，驱动缺失往往要到创建连接时才暴露。

下面保留按阶段分工的概念图。它便于理解三种职责，但不能据此推断每条记录一定跨过三台机器。下一章会把它与源码中的任务组对照。

```mermaid
flowchart TB
    A[Job Config] --> B[Master]
    B --> C["DAG / 任务调度"]
    C --> D[Worker 1]
    C --> E[Worker 2]
    C --> F[Worker 3]
    D --> G[Source Tasks]
    E --> H[Transform Tasks]
    F --> I[Sink Tasks]
```

<a id="ch12"></a>

### 第 12 章　一份配置如何变成物理执行计划

假设从订单表读取金额，以 SQL 过滤测试订单，然后写入分析库。从业务看是三个动作，从调度看却可能是一组可以整体搬到另一台 Worker 的读写任务。

```mermaid
flowchart TB
    A["配置与插件解析"] --> B["LogicalDag · Action 与依赖"]
    B --> C["ExecutionPlan · 顶点和边"]
    C --> D["划分 Pipeline，组织转换链"]
    D --> E["PhysicalPlan · SubPlan 与 PhysicalVertex"]
    E --> F["数据任务组"]
    E --> G["枚举器及可选的提交协调任务"]
    E -.-> H["CheckpointPlan · 参与者"]
```

1. **逻辑依赖。** 一份提交是一个 Job。Source、Transform、Sink 等动作（Action）通过输入输出组成逻辑 DAG。图上某一步使用哪个上游的结果，此时已经明确。
2. **执行关系。** `ExecutionPlanGenerator.generate()` 组织执行顶点（ExecutionVertex）和边，处理可以串联的转换，划分流水线（Pipeline）。一个 Pipeline 可以含多个处理阶段。一个作业也可以有多条流水线。
3. **物理部署。** `PhysicalPlanGenerator.generate()` 为流水线组织子计划（SubPlan），创建物理顶点和检查点计划。物理顶点管理任务组（TaskGroup）的部署与执行状态。一个任务组可包含多个运行任务（Task）。
4. **资源落位。** 拿到 Slot 后，物理顶点才有具体的执行位置。计划中有八个并行实例，不能由此推出必须准备八台机器。

#### 为什么不能直接把三个算子的并行度相加

在 2.3.12 的 `getSourceTask()` 中，生成器沿 Source 取得后续处理流，按 Source 的并行度循环创建任务组。存在中间执行流时，它可以创建包含读取任务和后续任务的队列型任务组。枚举与提交还可能需要单独的协调顶点。

```mermaid
flowchart TB
    E["分片枚举器"] -.->|分配范围| A
    E -.->|分配范围| D
    subgraph X["Worker A · TaskGroup 0"]
        A["读取 0"] --> B["组内队列"] --> C["后续处理与写入 0"]
    end
    subgraph Y["Worker B · TaskGroup 1"]
        D["读取 1"] --> F["组内队列"] --> G["后续处理与写入 1"]
    end
    C & G --> K["目标库"]
```

这里画的是有中间队列的一种布局。分布式并行来自多台机器同时处理不同分片。每条记录完全可以只经过其中一台 Worker。具体转换位于哪一侧取决于生成的 Flow，不能靠配置块的个数猜线程数。

<a id="ch13"></a>

### 第 13 章　谁决定任务运行在哪台 Worker

假设三台 Worker 各有三个固定资源槽（Slot），每台已有一个槽被其他作业占用。全体只剩六个空槽。若新一批需要同时部署八个任务组，集群机器都在线也无法一次满足它。真实预算还应计入需要资源的协调任务。

Slot 是分配和归还执行资源的单位。线程是 JVM 调度工作的一种载体，CPU Core 是硬件，进程堆由同一 JVM 内的任务共享。只凭 Slot 数量无法推导线程数量、硬件核数或内存硬隔离。

```mermaid
sequenceDiagram
    participant J as JobMaster
    participant R as ResourceManager
    participant W as Worker SlotService
    participant T as TaskExecutionService
    J->>R: 为待部署的任务组预申请资源
    R->>W: 在候选节点请求 Slot
    W-->>R: 返回分配结果
    R-->>J: 汇总可用位置
    alt 本次申请得到满足
        J->>T: 按分配结果部署
    else 资源不足
        J->>R: 释放已获得的部分资源
    end
```

为什么要释放？假设作业甲和乙都必须得到四个槽才能启动，各占三个又都等最后一个，就可能相互等待。`JobMaster.preApplyResources` 的预申请和失败释放路径值得和待调度队列一起看。申请失败后是等待、重试还是结束，还要看调度策略和错误类型。

2.3.12 提供随机（RANDOM）、系统负载（SYSTEM_LOAD）、槽位比例（SLOT_RATIO）等分配策略。固定槽能提供明确上限，动态槽允许按需求申请。动态槽不能替数据库增加并发连接上限，也不等于自动改变作业并行度。多作业竞争时，还要看连接数、堆内存和写入限额。
<a id="ch14"></a>

### 第 14 章　让八个 Reader 分担十亿行数据

启动八个 Reader 却让它们都执行无范围限制的查询，可能把整表读八次。并行度决定同时能有多少个读取实例，分片策略才决定各自负责哪部分数据。

#### 并行度到底控制什么

把一张表交给四个读取实例，需要先把读取范围分开。假设主键从 1 到 400 万，按主键范围切分可以得到下图。这里演示切分原理，具体分片方法由连接器及其配置决定。

```mermaid
flowchart TB
    T["MySQL 用户表"] --> A["读取 1 至 100 万"]
    T --> B["读取 100 万以上至 200 万"]
    T --> C["读取 200 万以上至 300 万"]
    T --> D["读取 300 万以上至 400 万"]
    A & B & C & D --> W["目标端批量写入"]
```

如果主键中间有大段空洞，等宽的范围就会产生不等量的工作。三个实例已经读完，最后一个仍在忙，这种负载失衡称为数据倾斜。提高全局并行度也无法保证单个源产生足够的分片。

#### 先切出范围，再决定范围交给谁

把十亿行拆成约 1000 个范围，八个 Reader 平均分担约 125 片，这是均衡假设，不保证每个 Reader 刚好拿到 125 片。主键范围应明确包含哪一侧边界，例如 `id >= 1000 AND id < 2000`，下一片从 2000 开始。切分键若允许空值，还要安排 NULL 行的归属。并发更新可能把行移出原范围，边界正确仍不能代替一致性快照。

在 2.3.12 的 `JdbcSourceSplitEnumerator` 中，`run()` 请求切分器生成分片。`addPendingSplit` 对分片 ID 调用以下函数确定 Reader，随后按 Reader 归集、下发。

```java
private static int getSplitOwner(String tp, int numReaders) {
    return (tp.hashCode() & Integer.MAX_VALUE) % numReaders;
}
```

取模使用的是分片 ID 的哈希值。假设一个分片里有一百万行，它们会作为同一份工作交给某个 Reader。这个方法没有把一百万行逐行按订单号哈希。即使每人分到同样多的片，行数、行宽和读取代价也可能完全不同。

静态预分配容易推断工作归属，动态领取可以让空闲 Reader 继续拿下一片。连接器 API 能表达分片请求，不代表每种实现都采用谁先空闲谁拿的策略。上面的 JDBC 源就是一个反例。`addSplitsBack` 提供退还工作的途径，故障后还要核对枚举器快照和读取器状态。

| 输入 | 天然工作单元 | 并行上限的常见约束 |
|---|---|---|
| JDBC 表 | 范围或连接器支持的其他切片 | 索引、分布、源库连接和扫描负载 |
| Kafka | Topic Partition | 可用分区数与分区内顺序 |
| HDFS、对象存储 | 文件、对象、可切分区间 | 压缩格式能否从中间解码 |
| MySQL CDC | 快照块与后续日志流 | 单个源的有序日志不能简单按快照块并行度拆读 |

<a id="ch15"></a>

### 第 15 章　哪些数据过网络，哪些留在 JVM

判断网络成本时，沿着一条记录走一遍比统计集群节点数更有用。第 12 章的任务组从 MySQL 拉取数据，转换后通过目标客户端写入 ClickHouse。至少源和目标连接可能经过网络，记录在同组内交接可以直接通过 Java 对象和队列完成。

```mermaid
flowchart LR
    M["Master"] -.->|部署和检查点指令| W["Worker"]
    E["枚举器"] -.->|分片描述| W
    D["MySQL"] -->|数据库协议| W
    W -->|目标协议| K["ClickHouse"]
    W -.->|状态确认| M
```

从 `AssignSplitOperation`、`CheckpointBarrierTriggerOperation` 可以看到跨成员控制消息的例子。`TaskExecutionService.deployTask` 能接收序列化的部署信息。跨 JVM 传输必须把对象编码为接收方能解释的字节，本地队列却可以直接交接记录引用。实际业务连接如何复用、是否批量、如何编码通常还要下钻到 JDBC 驱动或目标客户端。无法用一个统一的 TCP 连接数概括所有插件。

#### 如果上下游并行度分别为 2、3、2

下图专门解释通用的重分发（Shuffle）问题。它不是第 12 章 Zeta 作业的实际部署图。箭头代表候选路径，不代表每条记录广播给所有实例，也不代表创建了 12 条独立 TCP 连接。

```mermaid
flowchart LR
    subgraph S["读取"]
        A1["读取 1"]
        A2["读取 2"]
    end
    subgraph T["转换"]
        B1["转换 1"]
        B2["转换 2"]
        B3["转换 3"]
    end
    subgraph K["写入"]
        C1["写入 1"]
        C2["写入 2"]
    end
    A1 & A2 --> B1 & B2 & B3
    B1 & B2 & B3 --> C1 & C2
```

| 通用策略 | 一条记录交给谁 | 后果 |
|---|---|---|
| Forward | 对应下游实例 | 尽量保留原分区，通常要求匹配的并行关系 |
| Round Robin | 轮流交给下游 | 分散数量，但相同用户可能分散 |
| Hash Partition | 由业务键决定 | 同键聚合更方便，热点键仍可能过载 |
| Broadcast | 所有下游各一份 | 适合小型规则或维表，流量随并行度增长 |

上述策略用于解释设计空间，不能当作 Zeta 2.3.12 的配置选项清单。即使同一个键都到了同一个接收者，来自两个上游的消息仍可能交错。涉及状态覆盖时需明确可比较的业务版本、分区顺序或日志顺序。跨库来源的两个 Binlog 位点通常不能直接比较。

<a id="ch16"></a>

### 第 16 章　下游写不动时，反压怎样传回源头

再假设源端每秒能读 8 万行，目标只能写 3 万行。两者都保持该速率时，每秒就会多积压 5 万行。缓冲区填满后，下游减速会逐级限制上游，这就是反压（Backpressure）。此时应先观察目标端批次耗时、写入并发和数据库负载。只增加读取实例还会给源库增加连接和扫描压力。

```mermaid
flowchart RL
    K["目标批次提交变慢"] --> W["Writer 消费减速"]
    W --> Q["有界队列填满"]
    Q --> R["上游 put 等待"]
    R --> S["下一轮读取推迟"]
```

2.3.12 随包配置使用 `queue-type: blockingqueue`。`TaskGroupWithIntermediateBlockingQueue` 创建有界的 `ArrayBlockingQueue`，`IntermediateBlockingQueue.received` 通过 `put` 入队，`collect` 通过带超时的 `poll` 取出。满队列会让生产者等待，空队列使消费者短暂等待。源码还提供 Disruptor 路径，不能把阻塞队列的行为套到所有配置。

推送（Push）强调上游主动交付，拉取（Pull）强调下游主动索取，实际系统可以同时使用两者。无界队列把压力变成堆占用，非阻塞入队失败后则必须明确重试、暂停还是丢弃。TCP 接收窗口限制套接字层面的在途数据，应用已经从套接字取走并放入堆中的对象仍可能持续增长。

#### 一次吞吐下降的排查顺序

先看源端读入量、目标端实际提交量和积压趋势。若队列长期接近上限且目标提交耗时上升，先查目标锁等待、磁盘和并发写入。如果只有一个 Reader 忙，回看分片倾斜。如果所有队列都空，先查源查询计划、连接等待和源端是否真的有新事件。缓冲只能吸收短时波动，长期输入大于输出最终仍会积压。

<a id="part5"></a>

## 第五篇　一致性、恢复与源码导读
<a id="ch17"></a>

### 第 17 章　检查点怎样把各处的进度对齐

一个瞬间，Reader 读到第 10000 行，转换处理到第 8000 行，目标只提交了 6000 行。直接存下 10000 然后从 10001 继续，前面仍在队列里的数据会消失。回到 6000 又可能让已经更新过的计算状态重复累加。**恢复需要的是一组彼此兼容的状态。**

分布式快照的经典思路可以追溯到 Chandy–Lamport 算法。它用标记区分各进程的本地状态和通道中的消息。流处理系统也使用屏障（Barrier）划定一轮快照的边界。实现可以等待一部分输入，也可以记录在途数据，不能仅凭出现 Barrier 就断言实现了某个算法的全部步骤。

```mermaid
sequenceDiagram
    participant C as CheckpointCoordinator
    participant R as 起始任务
    participant T as 后续任务
    participant K as 写入端
    participant D as 状态存储
    C->>R: 触发检查点 100
    R->>T: 屏障 100 跟在此前记录之后
    R-->>C: 确认并报告读取状态
    T->>K: 处理边界前记录并传递屏障
    T-->>C: 报告相关状态
    K-->>C: 报告写入或待提交信息
    C->>D: 持久化已收齐的检查点
    D-->>C: 成功
    C-->>K: 通知检查点完成
```

图中按职责拆开参与者，实际可以同组执行，确认到达次序也可不同。2.3.12 的 `CheckpointCoordinator.triggerCheckpoint` 从计划中的起始子任务触发。`completePendingCheckpoint` 包含序列化和向检查点存储写入的路径，完成通知与外部事务是否已提交仍是两个观察点。

#### 两路输入的屏障为何不能谁先来就算完成

假设 A 的屏障先到，B 还有三条属于旧批次的记录。若 A 的新记录立刻更新聚合状态，稍后 B 的三条旧记录又混进来，截取的状态就跨过了期望的边界。屏障对齐（Barrier Alignment）的一种做法是先暂缓 A，继续接收 B，等同一轮的屏障到齐再保存。代价是慢输入会拖长等待。这里解释多输入算法，单输入的本地队列不需要凭空增加第二路对齐。

周期短通常能减少故障后的回放量，却会增加状态写入和提交频率。一轮超时不能视为成功，恢复应以仍然有效的已完成状态为准。排障时应分别看触发、等待任务确认、存储写入、完成通知的耗时。

#### 状态文件究竟保存在哪里

2.3.12 的 `config/seatunnel.yaml` 示例把存储插件写为 `hdfs`，但同时把 `fs.defaultFS` 指向 `file:///tmp/`。只看插件名很容易把本机临时目录误当共享存储。生产部署要从接管节点验证同一份状态真的可以读取，并检查清理、保留数量和权限。

<a id="ch18"></a>

### 第 18 章　Worker 失效和 Master 切换分别要恢复什么

```mermaid
sequenceDiagram
    participant A as 当前协调者
    participant X as Worker 1
    participant Y as Worker 2
    participant D as 检查点存储
    X-->>A: 运行状态
    Note over X: 进程退出
    A->>A: 识别受影响的任务组和流水线
    A->>A: 判断是否允许恢复并重新申请资源
    A->>Y: 部署恢复任务
    D-->>Y: 经恢复流程提供已保存状态
    Y-->>A: 恢复处理并报告进度
```

图示假定重试条件满足、备用资源充足、连接器可以恢复。成员离开时可从 `CoordinatorService.failedTaskOnMemberRemoved` 查到受影响的任务。`SubPlan.canRestorePipeline` 和 `restorePipeline` 是判断流水线恢复范围的入口。单个进程退出可能影响多个任务组，故障范围不能简单按“一台机器只补一个 Task”计算。

```mermaid
sequenceDiagram
    participant M as 原 Master
    participant H as Hazelcast 成员与 IMap
    participant N as 接管节点
    participant W as 存活 Worker
    M->>H: 记录运行作业信息
    Note over M: 原 Master 失联
    N->>H: 核对当前 Master 地址
    H-->>N: 当前成员视图与运行作业信息
    N->>N: 重建 JobMaster 和协调状态
    N->>W: 继续管理或按恢复条件重新部署
```

Master 失效首先丢的是协调进程。备用节点成为当前 Master 后，`restoreAllRunningJobFromMasterNodeSwitch` 遍历运行作业信息，按作业重建管理对象。IMap 中的运行作业信息回答“有哪些作业需要管理”，检查点回答“数据从何处恢复”。两者都不能单独证明目标端事务是否已成功。

| 故障现场 | 优先保留和检查的证据 |
|---|---|
| 某个 Task 反复异常 | 首个异常、表名和输入类型，排除确定性坏数据 |
| Worker 丢失 | 成员事件、关联流水线、剩余槽位和最近成功检查点 |
| Master 切换 | 活动成员地址、运行元数据副本、恢复的作业 ID |
| 网络分区 | 两侧各自成员视图、目标端写入者和事务记录 |
| 全集群停机 | 持久状态、原配置、插件版本及源日志的可用范围 |
| 目标端超时 | 事务是否已提交，不能把未收到响应直接当作失败 |

#### 计划内停止与故障重启

保存点（Savepoint）适合计划内停止再恢复。2.3.12 的命令行文档说明，成功触发下列保存点操作会结束任务。只对可停的测试作业操作。先确认连接器支持检查点，并保留兼容的配置和状态存储。

```bash
# JOB_ID 为原测试作业的作业号，JOB_CONFIG 为可恢复的配置文件
./bin/seatunnel.sh -s "$JOB_ID"
# 确认保存成功、原任务已结束后再执行
./bin/seatunnel.sh -c "$JOB_CONFIG" -r "$JOB_ID"
```

恢复后用一条新的变更验证消费是否继续，再核对停机期间的增量。首次启动策略、自动故障恢复和显式保存点恢复有不同的起点，不能混为一次重新提交。

<a id="ch19"></a>

### 第 19 章　目标库收到两次写入，结果为什么可能仍然正确

#### 检查点能恢复什么

检查点（Checkpoint）记录可用于恢复的一致进度及相关状态。用简化的事件序号表示读取位置，可以看清故障发生在哪个间隙。

```mermaid
sequenceDiagram
    participant E as 同步引擎
    participant S as 目标库
    participant C as 检查点存储
    E->>C: 完成检查点，进度为 100
    E->>S: 写入事件 101
    S-->>E: 已提交且外部可见
    Note over E: 下一检查点完成前进程退出
    C-->>E: 恢复到进度 100
    E->>S: 重放事件 101
```

假设目标端独立提交，事件 101 的效果就可能出现两次。把余额设为 200，连续执行两次仍为 200。把余额增加 20，执行两次就会增加 40。前一种操作具备幂等性，但如果旧事件迟到，仍可能覆盖更新的值。

至少一次（At-least-once）允许故障后重放。端到端精确一次（Exactly-once）关注最终可观察的效果，需要源端可恢复、引擎协调进度、目标端配合提交。以部分 JDBC Sink 为例，事务方案还要求驱动和数据库支持 XA 分布式事务。仅设置检查点间隔无法提供这项保证。

检查点也无法重建源库已经清理的日志。评估日志保留期时，要把最长停机时间、排障时间和追赶积压所需时间一起算进去，并留出余量。

| 语义 | 故障窗口 | 适用前提 |
|---|---|---|
| 至多一次（At-most-once） | 先推进进度后写出，失败可能漏写 | 可以接受损失，避免重放 |
| 至少一次（At-least-once） | 先写出后推进进度，故障可能重复 | 可以去重或安全覆盖 |
| 精确一次（Exactly-once） | 内部可以重试，约定范围内仅有一次可见效果 | 可回放输入与可恢复状态，还需目标端协作 |

#### 两阶段提交（Two-Phase Commit，2PC）怎样缩小这个窗口

设目标是支持 XA 的关系数据库，写入者把一批更改置于事务 T。第一阶段准备（Prepare）让目标保存可提交的事务，检查点记录恢复所需的事务标识。第二阶段依据持久化的决定提交（Commit）或中止（Abort）。下面展示通用协议思路，具体通知和重试要核对连接器。

```mermaid
sequenceDiagram
    participant W as Writer
    participant DB as 支持事务的目标
    participant C as 协调与状态存储
    W->>DB: 写入事务 T 并准备
    DB-->>W: 已准备
    W->>C: 上报 T 的标识与状态
    alt 全局检查点可恢复且决定提交
        C-->>W: 通知完成
        W->>DB: 提交 T
    else 确认该轮取消且未决定提交
        W->>DB: 中止 T
    end
```

| 宕机时刻 | 恢复时需要判断什么 |
|---|---|
| 准备之前 | 未提交数据能否回滚，随后从已完成位置重放 |
| 已准备，尚无可靠决定 | 查询协调状态，避免对不明事务盲目提交或回滚 |
| 已有提交决定，尚未送达目标 | 从保存的标识恢复并继续完成提交 |
| 数据库已提交，响应丢失 | 核实同一事务的结果，不能另开事务重复扣款 |

XA 是协调外部事务资源的一套接口规范。2.3.12 JDBC Sink 提供 `is_exactly_once` 与 `xa_data_source_class_name` 等选项，前者默认关闭。数据库、驱动、事务超时与悬挂事务清理都必须验证。不要把这个结论直接套在 ClickHouse 写入上。对于只能做覆盖写的目标，还要验证同键乱序、历史重放、删除后旧值复活等问题。
<a id="ch20"></a>

### 第 20 章　带着一笔订单读源码

建议检出 [Apache SeaTunnel 2.3.12](https://github.com/apache/seatunnel/tree/2.3.12)。以下链接全部锁定这个标签。按作业生命周期列出入口，跨线程、异步回调和远程调用不会出现在一条连续的 Java 栈里。

| 观察点 | 源码入口 | 断点处要回答的问题 |
|---|---|---|
| 构造逻辑图 | [LogicalDagGenerator](https://github.com/apache/seatunnel/blob/2.3.12/seatunnel-engine/seatunnel-engine-core/src/main/java/org/apache/seatunnel/engine/core/dag/logical/LogicalDagGenerator.java) 的 `generate` | 数据集名称如何对应动作之间的边？ |
| 接收作业 | [CoordinatorService](https://github.com/apache/seatunnel/blob/2.3.12/seatunnel-engine/seatunnel-engine-server/src/main/java/org/apache/seatunnel/engine/server/CoordinatorService.java) 的 `submitJob`、`pendingJobSchedule` | 作业什么时候离开等待队列？ |
| 初始化 | [JobMaster](https://github.com/apache/seatunnel/blob/2.3.12/seatunnel-engine/seatunnel-engine-server/src/main/java/org/apache/seatunnel/engine/server/master/JobMaster.java) 的 `init` | 作业信息、资源和状态由谁持有？ |
| 生成计划 | [ExecutionPlanGenerator](https://github.com/apache/seatunnel/blob/2.3.12/seatunnel-engine/seatunnel-engine-server/src/main/java/org/apache/seatunnel/engine/server/dag/execution/ExecutionPlanGenerator.java)、[PhysicalPlanGenerator](https://github.com/apache/seatunnel/blob/2.3.12/seatunnel-engine/seatunnel-engine-server/src/main/java/org/apache/seatunnel/engine/server/dag/physical/PhysicalPlanGenerator.java) 的 `generate` | 哪些动作被合并？循环次数由谁的并行度决定？ |
| 预申请 | [JobMaster](https://github.com/apache/seatunnel/blob/2.3.12/seatunnel-engine/seatunnel-engine-server/src/main/java/org/apache/seatunnel/engine/server/master/JobMaster.java) 的 `preApplyResources`、[DefaultSlotService](https://github.com/apache/seatunnel/blob/2.3.12/seatunnel-engine/seatunnel-engine-server/src/main/java/org/apache/seatunnel/engine/server/service/slot/DefaultSlotService.java) 的 `requestSlot` | 资源不足时如何归还已分配部分？ |
| 部署 | [PhysicalVertex](https://github.com/apache/seatunnel/blob/2.3.12/seatunnel-engine/seatunnel-engine-server/src/main/java/org/apache/seatunnel/engine/server/dag/physical/PhysicalVertex.java) 的 `deploy`、[TaskExecutionService](https://github.com/apache/seatunnel/blob/2.3.12/seatunnel-engine/seatunnel-engine-server/src/main/java/org/apache/seatunnel/engine/server/TaskExecutionService.java) 的 `deployTask` | 部署信息在哪个节点变成可运行任务？ |
| 分片 | [JdbcSourceSplitEnumerator](https://github.com/apache/seatunnel/blob/2.3.12/seatunnel-connectors-v2/connector-jdbc/src/main/java/org/apache/seatunnel/connectors/seatunnel/jdbc/source/JdbcSourceSplitEnumerator.java) 的 `addPendingSplit`、`assignSplit` | 范围与 Reader 如何对应？ |
| CDC 初始化 | [HybridSplitAssigner](https://github.com/apache/seatunnel/blob/2.3.12/seatunnel-connectors-v2/connector-cdc/connector-cdc-base/src/main/java/org/apache/seatunnel/connectors/cdc/base/source/enumerator/HybridSplitAssigner.java)、[SnapshotSplitAssigner](https://github.com/apache/seatunnel/blob/2.3.12/seatunnel-connectors-v2/connector-cdc/connector-cdc-base/src/main/java/org/apache/seatunnel/connectors/cdc/base/source/enumerator/SnapshotSplitAssigner.java) | 什么时候还在分配快照，何时进入增量阶段？ |
| 数据流 | [SourceFlowLifeCycle](https://github.com/apache/seatunnel/blob/2.3.12/seatunnel-engine/seatunnel-engine-server/src/main/java/org/apache/seatunnel/engine/server/task/flow/SourceFlowLifeCycle.java)、[IntermediateBlockingQueue](https://github.com/apache/seatunnel/blob/2.3.12/seatunnel-engine/seatunnel-engine-server/src/main/java/org/apache/seatunnel/engine/server/task/group/queue/IntermediateBlockingQueue.java)、[SinkFlowLifeCycle](https://github.com/apache/seatunnel/blob/2.3.12/seatunnel-engine/seatunnel-engine-server/src/main/java/org/apache/seatunnel/engine/server/task/flow/SinkFlowLifeCycle.java) | 普通记录和 Barrier 在哪处分流？ |
| 检查点 | [CheckpointCoordinator](https://github.com/apache/seatunnel/blob/2.3.12/seatunnel-engine/seatunnel-engine-server/src/main/java/org/apache/seatunnel/engine/server/checkpoint/CheckpointCoordinator.java) 的 `triggerCheckpoint`、`completePendingCheckpoint` | 哪些子任务被触发，快照在哪里持久化？ |
| 目标提交 | [SinkFlowLifeCycle](https://github.com/apache/seatunnel/blob/2.3.12/seatunnel-engine/seatunnel-engine-server/src/main/java/org/apache/seatunnel/engine/server/task/flow/SinkFlowLifeCycle.java) 的 `notifyCheckpointComplete`、[SinkCommitter](https://github.com/apache/seatunnel/blob/2.3.12/seatunnel-api/src/main/java/org/apache/seatunnel/api/sink/SinkCommitter.java) | 写入端是否真的实现了可恢复提交？ |
| 失效恢复 | [SubPlan](https://github.com/apache/seatunnel/blob/2.3.12/seatunnel-engine/seatunnel-engine-server/src/main/java/org/apache/seatunnel/engine/server/dag/physical/SubPlan.java) 的 `restorePipeline`、[CoordinatorService](https://github.com/apache/seatunnel/blob/2.3.12/seatunnel-engine/seatunnel-engine-server/src/main/java/org/apache/seatunnel/engine/server/CoordinatorService.java) 的 `restoreAllRunningJobFromMasterNodeSwitch` | 流水线重启和重建管理对象各依赖哪些信息？ |

调试时记录 Job ID、Pipeline ID、TaskGroup 位置、分片 ID 与 Checkpoint ID。订单主键用于追数据，任务和检查点标识用于追控制流程。拿订单号搜索全部调度日志，通常找不到资源申请失败的原因。

#### 与 Flink 的架构对照

| 问题 | Zeta 2.3.12 的阅读入口 | Flink 中相近的概念 |
|---|---|---|
| 谁接收作业并协调执行 | CoordinatorService、JobMaster | Dispatcher、JobMaster |
| 如何组织工作 | Pipeline、SubPlan、PhysicalVertex、TaskGroup | JobGraph、ExecutionGraph、并行子任务 |
| 谁提供资源 | ResourceManager、Worker SlotService | ResourceManager、TaskManager、Task Slot |
| 数据怎样交换 | 先查处理流与组内队列，再查连接器 | 算子链、分区交换、网络缓冲 |
| 失败从哪里继续 | 流水线恢复及连接器状态 | 作业或故障区域恢复与算子状态 |

同名 Slot 不保证相同的共享规则。面对大规模按键重分区、事件时间窗口或跨流关联，应直接验证计算引擎的能力。若主要成本来自扫描和写入，优先验证源端能否切分、目标端能否正确提交。

<a id="part6"></a>

## 第六篇　从原理回到工程验证
<a id="ch21"></a>

### 第 21 章　从变更流重建当前表

一张动态表（Dynamic Table）表示随时间变化的关系。给定初始表和按约定顺序到达的完整变更流（Changelog Stream），逐条应用变化就能重建当前表。反方向需要持续观察更新过程，仅凭某一刻的表内容无法推回唯一历史。

#### 同一条变更写入两类目标

第 4 章的订单 1001 经历了五次操作。下图假设完整捕获这五次操作，且没有重复写入。

```mermaid
flowchart TB
    A["订单 1001 的五次变更"] --> B["按事件追加"]
    A --> C["按订单主键合并"]
    B --> D["历史表保留五条事件"]
    C --> E["更新覆盖旧值，删除移除该行"]
    E --> F["当前表中剩零条"]
```

历史表适合追查支付到退款的间隔，当前表适合查询仍然存在的订单。当前表通常需要按主键插入或更新（Upsert），还要明确处理删除。只支持追加的写入路径需要额外的合并逻辑才能得到当前状态。

再看第 3 章的成年用户过滤。用户年龄从 19 岁更正为 17 岁时，目标当前表应移除该用户。如果只对更新后的行执行过滤，17 岁被丢弃，目标端却收不到撤销旧记录的指令。将批量 SQL 用于变更流之前，要验证处理链怎样表达一行从满足条件到不满足条件的变化。

#### 不同接收端需要不同的更新表达

| 表达方式 | 如何表示金额从 100 改到 120 | 接收端的前提 |
|---|---|---|
| 追加流（Append） | 追加一条描述修改的新事件 | 事件本身是不可变事实，若求当前值仍需折叠历史 |
| 撤回流（Retract） | 撤回旧行 100，再加入新行 120 | 能识别要撤回的旧结果 |
| 按键更新流（Upsert） | 对该订单键写入 120 | 具有稳定唯一键，能处理删除和顺序 |

假设物化视图（Materialized View）保存每个店铺的订单总额。若原总额是 500，本次变化应得到 520。仅收到“新金额 120”的算子必须能查回旧金额 100，才能知道应当增加 20。若店铺本身也变了，就得从旧店扣 100，再给新店加 120。这里能看到旧值、状态和分区为何经常要一起设计。

<a id="ch22"></a>

### 第 22 章　先验证一条记录，再决定是否增加组件

#### 实验一　不连接外部数据库，先理解作业边界

准备已解压的 2.3.12 发行包、适配的 Java 环境和 FakeSource、Console 插件。将以下内容保存为 `config/learn.conf`。这是基于发行版模板的本地练习，预期现象未在本次编辑中实跑。

```hocon
env {
  parallelism = 1
  job.mode = "BATCH"
}
source {
  FakeSource {
    parallelism = 1
    row.num = 5
    schema = {
      fields {
        name = "string"
        age = "int"
      }
    }
  }
}
sink {
  Console {}
}
```

```bash
./bin/seatunnel.sh -c config/learn.conf -m local
```

预期在控制台或执行日志看到五条生成记录，批作业随后结束。将两处并行度都改为 2，再观察总数。该版本 FakeSource 的 `row.num` 按并行实例计算，预期为十条。这个实验只说明生成器的行为。把读取固定表的 JDBC 并行度翻倍，正确分片后总行数应保持不变。

#### 实验二　观察真实变更与恢复

在隔离测试库中准备一笔未支付订单，启动全量加增量同步。等快照完成，依次提交支付、退款和删除。下面列出预期结果，供验证具体连接器组合时使用。

| 操作 | 应观察到的结果 | 异常时先查什么 |
|---|---|---|
| 快照结束 | 目标当前表有一笔未支付订单 | 选表范围、字段映射、快照进度 |
| 支付后立即退款 | 当前表为已退款，历史流能辨认两次变化 | 采集方式、事件顺序、是否只保留最新值 |
| 删除订单 | 当前表找不到该订单 | 主键、删除事件和目标写入模式 |
| 重建测试数据，在写入期间重启任务 | 恢复后核对主键集合、金额和重复事件 | 恢复位点、重放、事务与幂等策略 |

验收时同时看事件历史和最终状态。即使源表与目标表最终都为空，也可能整条链路从未传过一条数据。

试着再加两个反例。先让某行从满足过滤条件变为不满足，再检查旧值是否从目标消失。然后只在隔离环境模拟目标端响应中断，记录事务标识、最后成功检查点和实际可见行。若无法控制故障时刻，应明确标记未覆盖的窗口，避免把一次正常重启当成端到端保证。

#### 工具怎样组合

| 需要完成的工作 | 可以优先考察 | 决策依据 |
|---|---|---|
| 多台主机持续汇聚日志 | Flume 等采集工具 | 关注文件采集、缓冲、转发和维护状态 |
| 定期批量迁移表 | DataX、SeaTunnel | 关注并行读取、类型映射和重复执行 |
| 将数据库变更持续同步到异构存储 | SeaTunnel、Flink CDC | 逐一核对源、目标、删除及结构变更支持 |
| 订阅数据库变更供多个应用消费 | Canal、Debezium 配合消息系统 | 关注事件格式、顺序、保留和独立回放 |
| 跨事件关联、窗口计算、规则匹配 | Flink | 关注按键分区、事件时间与状态恢复 |
| 多个独立作业按日历或依赖启动 | DolphinScheduler 等调度器 | 外部调度决定何时启动，执行引擎安排作业内的并行任务 |

#### 与规则引擎组合

以 GSPL 规则引擎为例，可以把接入和规则计算分开部署。下图是一种可选方案，适合多个下游需要复用同一份变更流的场景。

```mermaid
flowchart TB
    A["业务数据库"] --> B["SeaTunnel CDC"]
    B --> C["Kafka 变更事件"]
    C --> D["Flink 按订单 ID 分区"]
    D --> E["GSPL 关联支付和退款事件"]
    E --> F["输出规则命中结果"]
    C --> G["其他消费者同步订单现状"]
```

进一步把入口和出口都交给 SeaTunnel，平台就可以分别维护采集作业、规则作业和分发作业。图中两个 Kafka 节点表示输入与输出两类主题，可以部署在同一集群。

```mermaid
flowchart TB
    A[业务数据库] --> D
    B[日志系统] --> D
    C[其他数据源] --> D
    D[SeaTunnel 数据采集与标准化]
    D --> E[Kafka]
    E --> F
    subgraph Engine["流计算平台"]
        F[Flink]
        F --> G[GSPL 规则执行]
        G --> H["关联 / 聚合 / CEP"]
    end
    H --> I[Kafka]
    I --> J[SeaTunnel 数据分发]
    J --> K[ClickHouse]
    J --> L[Elasticsearch]
    J --> M[Doris]
```

如果只有一个计算作业消费数据，也可以让 Flink 直接接入 CDC 源。是否增加 Kafka 和独立同步作业，取决于消费方是否需要独立回放、独立扩缩容，以及能否承担额外运维成本。

#### 复习时用这四个问题检查理解

1. 两份订单快照完全相同，期间可能发生退款吗？可以。中间发生的变化可能被覆盖或删除，净状态无法证明历史。
2. 八个 Reader 一定比四个快吗？先查分片数量与分布，再查源端连接、目标吞吐和反压。
3. Master 切换成功就能保证数据不重复吗？还要确认读取进度与目标端提交能否一致恢复。
4. 已有按订单键覆盖的目标表，为什么还要保留事件流？如果要审计支付到退款的过程，当前值无法回答经过哪些状态。

<a id="ch23"></a>

### 附录　资料与版本索引

- [SeaTunnel 2.3.12 源码](https://github.com/apache/seatunnel/tree/2.3.12) · 第 20 章的实现依据
- [引擎随包配置](https://github.com/apache/seatunnel/blob/2.3.12/config/seatunnel.yaml) · [分离部署](https://github.com/apache/seatunnel/blob/2.3.12/docs/en/seatunnel-engine/separated-cluster-deployment.md) · [混合部署](https://github.com/apache/seatunnel/blob/2.3.12/docs/en/seatunnel-engine/hybrid-cluster-deployment.md) · [Slot 策略](https://github.com/apache/seatunnel/blob/2.3.12/docs/en/seatunnel-engine/slot-allocation-strategy.md)
- [MySQL CDC](https://github.com/apache/seatunnel/blob/2.3.12/docs/en/connector-v2/source/MySQL-CDC.md) · [JDBC Source](https://github.com/apache/seatunnel/blob/2.3.12/docs/en/connector-v2/source/Jdbc.md) · [SQL Transform](https://github.com/apache/seatunnel/blob/2.3.12/docs/en/transform-v2/sql.md) · [JDBC Sink](https://github.com/apache/seatunnel/blob/2.3.12/docs/en/connector-v2/sink/Jdbc.md) · [ClickHouse Sink](https://github.com/apache/seatunnel/blob/2.3.12/docs/en/connector-v2/sink/Clickhouse.md)
- [检查点存储](https://github.com/apache/seatunnel/blob/2.3.12/docs/en/seatunnel-engine/checkpoint-storage.md) · [保存点恢复](https://github.com/apache/seatunnel/blob/2.3.12/docs/en/seatunnel-engine/savepoint.md) · [结构演进](https://github.com/apache/seatunnel/blob/2.3.12/docs/en/concept/schema-evolution.md)
- [FakeSource](https://github.com/apache/seatunnel/blob/2.3.12/docs/en/connector-v2/source/FakeSource.md) · [批处理模板](https://github.com/apache/seatunnel/blob/2.3.12/config/v2.batch.config.template) · [命令行](https://github.com/apache/seatunnel/blob/2.3.12/docs/en/seatunnel-engine/user-command.md)
- [Flink 适配](https://github.com/apache/seatunnel/blob/2.3.12/docs/en/other-engine/flink.md) · [Spark 适配](https://github.com/apache/seatunnel/blob/2.3.12/docs/en/other-engine/spark.md) · [SeaTunnel Web](https://github.com/apache/seatunnel-web)
- [PostgreSQL 逻辑解码](https://www.postgresql.org/docs/current/logicaldecoding-explanation.html) · [Flink 动态表](https://nightlies.apache.org/flink/flink-docs-stable/docs/dev/table/concepts/dynamic_tables/)
- [Apache Flume 用户指南](https://flume.apache.org/FlumeUserGuide.html) · Event、Agent、Channel 与 Avro
- [Flume 发布记录](https://flume.apache.org/) 与 [Apache Logging Services 项目报告](https://www.apache.org/foundation/board/minutes/Logging_Services.html)
- [Debezium MySQL Connector](https://debezium.io/documentation/reference/3.4/connectors/mysql.html) · 快照、Binlog 与变更事件
