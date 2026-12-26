# NebulaGraph 3.8.0 程序员指南

**从属性图、nGQL 到 Java 本体服务 · v1 · 2026-12-26**

一个有用的图查询通常从一个已经知道的对象出发。拿到轨迹编号 T42，可以找到哪些记录观测过它，哪一份计时记录把它关联到张三，以及撤销这份记录会影响哪些结论。本文围绕这些问题介绍 NebulaGraph，并实现一个只读的 Java 查询程序。

**适用范围**　服务端为 NebulaGraph v3.8.0。假定读者会 SQL、Java 和基本的网络程序设计，能访问独立的测试图空间。文中用 Java 17 书写示例，使用已发布的 Java 客户端 3.8.1 作为候选依赖。客户端和服务端分别发版，接入已有工程时应先核实当前锁定的依赖。本文不要求修改生产集群。

**阅读路线**　第一次接触图数据库，按第一、二篇建立直觉并完成建图。已有 NebulaGraph 经验，可以先读第三篇的查询对照和第四篇的 Java 生命周期。准备给已有本体服务做定制时，务必读第五篇的边界与故障演练。实验结果均标为预期，需在目标集群复现。

## 目录

- **[第一篇 从关系表走到属性图](#第一篇-从关系表走到属性图)**
  - [1. 同一个问题在 SQL 和图中各怎么表达](#1-同一个问题在-sql-和图中各怎么表达)
  - [2. 怎样定义点、边和身份](#2-怎样定义点边和身份)
  - [3. 一条查询怎样在分布式系统里执行](#3-一条查询怎样在分布式系统里执行)
- **[第二篇 用四条记录建一张能验证的图](#第二篇-用四条记录建一张能验证的图)**
  - [4. 在独立图空间里建模](#4-在独立图空间里建模)
  - [5. 先写入点与已知边，留一个尚未连通的部分](#5-先写入点与已知边留一个尚未连通的部分)
- **[第三篇 选对查询入口并控制代价](#第三篇-选对查询入口并控制代价)**
  - [6. FETCH、GO、MATCH 和 LOOKUP 怎样选择](#6-fetchgomatch-和-lookup-怎样选择)
  - [7. 用一条边改变整张图能回答的问题](#7-用一条边改变整张图能回答的问题)
  - [8. 没有 VID 时怎样定位起点](#8-没有-vid-时怎样定位起点)
  - [9. 读懂 EXPLAIN 和 PROFILE](#9-读懂-explain-和-profile)
- **[第四篇 把图查询接入 Java 服务](#第四篇-把图查询接入-java-服务)**
  - [10. 连接池管理什么，会话又保存什么](#10-连接池管理什么会话又保存什么)
  - [11. 用 Java 查询同一轨迹的其他描述](#11-用-java-查询同一轨迹的其他描述)
- **[第五篇 写入、修订与线上定制](#第五篇-写入修订与线上定制)**
  - [12. INSERT、UPDATE 和 UPSERT 的选择](#12-insertupdate-和-upsert-的选择)
  - [13. 在现有本体服务上做定制](#13-在现有本体服务上做定制)
  - [14. 从症状定位错误](#14-从症状定位错误)

## 第一篇 从关系表走到属性图

### 1. 同一个问题在 SQL 和图中各怎么表达

假设已有一张描述与轨迹的关系表 `obs_track(obs_id, track_id)`。想找“与 M2 观测了同一条轨迹的其他描述”，SQL 可以写成下面这样。

```sql
SELECT DISTINCT b.obs_id, a.track_id
FROM obs_track AS a
JOIN obs_track AS b ON a.track_id = b.track_id
WHERE a.obs_id = 'M2' AND b.obs_id <> a.obs_id;
```

第一次读表得到 M2 的轨迹，第二次按轨迹找所有描述，最后排除 M2 自己。为两个查询方向建好合适的索引后，关系库可以很好地完成这件事。现在把关系直接画出来。

```mermaid
flowchart TD
    A["M2　操场上有人跑步"] -->|on_track| T["T42　轨迹段"]
    B["M3　花衣跑者"] -->|on_track| T
    A -->|at_field| F["F1　一号操场"]
    C["M4　李四跑步"] -->|at_field| F
    C -->|on_track| V["T43　另一条轨迹"]
```

**图 1　从同一个点出发，可以沿不同语义的边找回不同记录。** 沿 `on_track` 找到 M3，沿 `at_field` 找到 M4。两条路径都只有两跳，第一条共享具体轨迹，第二条只共享场地。

NebulaGraph 的图查询语言称为 nGQL。用它的模式匹配语句表达同一个查询，连接条件体现为中间顶点 `t` 由两端共同引用。

```ngql
MATCH (a:obs)-[:on_track]->(t:track_seg)<-[:on_track]-(b:obs)
WHERE id(a) == "M2" AND id(b) != id(a)
RETURN DISTINCT id(b) AS candidate_id, id(t) AS via_track;
```

圆括号表示点，方括号表示边，箭头表示边在数据里的方向。读图时先从 `a` 顺向到 `t`，再逆向到 `b`。这让“找同一轨迹的其他描述”直接体现为路径。当需求从两跳扩展到“人员、运动记录、轨迹、现场描述、场地”的多种组合时，关系本身可以复用。

#### 1.1 先看访问模式，再决定放在哪里

| 业务问题 | 常见的第一选择 | 理由 |
|---|---|---|
| 根据 VID 获取某个人的现有属性 | 图中的点查或已有主数据接口 | 身份已经确定，无需搜索全图 |
| 找出经过同一设备、轨迹或工单关联的对象 | 有方向和类型约束的图遍历 | 连接是稳定、可重复使用的业务关系 |
| 同一订单扣库存、记账和生成流水必须一起提交 | 已有事务型关系库 | 需要明确的跨记录原子性与隔离 |
| 月度全量聚合、全表扫描和大规模统计 | 数仓或分析引擎 | 工作量主要来自大范围扫描与聚合 |
| 不知道实体编号，只有一段同义改写的描述 | 全文或向量检索，再查图 | 需要先找到可用的起点 |

图数据库仍然要读取数据、发送网络请求和维护索引。给定某个起点、少数关系类型和有限跳数时，邻接访问很有价值。若从全校所有人出发，把五跳以内的一切关系全部展开，图模型也消除不了结果规模本身。

### 2. 怎样定义点、边和身份

NebulaGraph 使用属性图（Property Graph）。顶点表示要被独立识别的对象，边表示有方向的关系。点和边都能携带属性。与没有模式限制的对象容器不同，常规用法要先定义点上的标签和边类型，明确属性名与类型。

| 概念 | 在数据库中表示什么 | 本文例子 |
|---|---|---|
| 图空间（Graph Space） | 隔离一组图数据及其模式和 VID 类型的命名空间 | `run_lab` |
| 顶点（Vertex） | 具有独立身份的对象 | 人员 P17、描述 M2、轨迹 T42 |
| 顶点标识（Vertex ID，VID） | 在图空间内唯一定位一个顶点 | 字符串 `"P17"` |
| 标签（Tag） | 顶点上的一组已定义属性 | `runner(display_name string)` |
| 边（Edge） | 从起点指向终点的一条关系实例 | M2 指向 T42 |
| 边类型（Edge Type） | 规定关系的名称和属性结构 | `links_track(proof_ref string)` |
| 排序值（Rank） | 同起点、同终点、同类型下区分平行边的 64 位整数 | 默认 0，可显式写 `@1` |
| 属性（Property） | 附着在 Tag 或边类型上的值 | 姓名、观测时刻、证据引用 |

#### 2.1 VID 的作用域比一张表更大

关系库里 `person.id=42` 和 `device.id=42` 通常毫无关系。如果将二者都写成同一图空间中的 VID `"42"`，即使使用不同 Tag，图上也只有一个顶点。这样“人使用设备”可能变成从自己指向自己的关系，所有经该点展开的路径都会受到污染。

一个顶点允许带多个 Tag。例如同一个真实的人同时具有学生和志愿者身份，用同一个 VID 配两个 Tag 可以有意义。反过来，同一姓名下可能有两个人，二者必须保留不同 VID。

```mermaid
flowchart TD
    subgraph Err["误把源表主键当成空间级身份"]
        A["人员表 42"] --> X["VID 42"]
        B["设备表 42"] --> X
    end
    subgraph Good["先分配业务身份"]
        C["人员表 42"] --> P["VID t1_person_42"]
        D["设备表 42"] --> V["VID t1_device_42"]
        P -->|使用| V
    end
```

**图 2　图空间内的 ID 冲突会改变拓扑。** 身份分配要同时处理两件事。不同种类的对象不能碰撞，同一真实对象在不同来源中的编号也要有机会汇合。可用主数据映射表将多组外部键解析到一个稳定 VID。不能直接用姓名、当前衣着等会改动的业务属性作为身份。

v3.8.0 的图空间支持 `INT64` 或 `FIXED_STRING(N)` 类型的 VID。一个空间选定一种。`N` 按字节计数，UTF-8 中文不会都只占一个字节。若用字符串，先算编码后的最大长度，约定大小写、转义、租户前缀和外部编号重复使用的范围。若用整数，确保编号由统一分配器或可靠映射生成。混用 `42` 和 `"42"` 可能直接触发类型错误。[数据模型](https://docs.nebula-graph.com.cn/3.8.0/1.introduction/2.data-model/)与[图空间参数](https://docs.nebula-graph.com.cn/3.8.0/3.ngql-guide/9.space-statements/1.create-space/)

#### 2.2 一条边究竟由什么唯一确定

在同一个图空间内，逻辑边的标识由四部分组成。

$$
K_{\mathrm{edge}}=(\mathrm{srcVID},\mathrm{edgeType},\mathrm{rank},\mathrm{dstVID})
$$

如果同一条轨迹被同一份报告中的两段原文分别提及，可以只保留一条关系，把两处原文放在证据表里。也可以使用不同 Rank 建两条平行边。选择依据是查询是否需要分别定位、删除和返回这两处依据。Rank 由应用赋值，默认 0。它不表示相似度，也不自动代表最新版本。

| 写入 | 与上一次的区别 | 写完后相同端点间的有效边 |
|---|---|---|
| `"S91"->"T42"@0:("X5")` | 首次写入 | 一条，依据 X5 |
| `"S91"->"T42"@0:("X6")` | 仅属性改变 | 仍为一条，依据变成 X6 |
| `"S91"->"T42"@1:("X7")` | Rank 改变 | 两条，分别保留 X6 和 X7 |

这张表只演示体现覆盖行为的独立样例，后面的主实验始终以 X5 为当前依据。若业务目标是每个批次重试都只留下同一条边，Rank 必须在重试之间稳定。临时用当前毫秒作为 Rank，反而会把一次请求重发变成多条事实。

#### 2.3 什么时候把关系建成独立顶点

设业务只关心张三在哪个班。`(P17)-[:belongs_to]->(Class3)` 已足够。如果要分别为一次入班行为添加审批人、通知书、有效期和撤销记录，就需要其他对象能指向“这次入班”本身。普通属性图的边连接顶点，不能把另一条边的终点直接设成这条边。此时可将入班行为建成 `Enrollment` 顶点。

事件同理。将“张三跑步”只存为一条从人指向场地的边，会遇到三个问题。场地未知时难以决定终点，多份描述没有统一的挂接对象，事后也难以给这一次跑步挂上更正依据。建立独立事件顶点后，可以分开表达“报告声称什么”和“平台确认了什么”。

```mermaid
flowchart TD
    M["描述 M1"] -->|支持| E["跑步事件 E7"]
    N["描述 M2"] -->|支持| E
    P["人员 P17"] -->|参与| E
    E -->|发生地点| L["场地 F1"]
    E -->|关联| R["运动记录 S91"]
    R -->|校验关系| T["轨迹 T42"]
```

**图 3　事件点为多方关系提供共同身份。** “衣着”若仅是短期观察，可放在描述或参与关系上。若要单独追踪一件具有资产编号的装备，则装备本身也有独立身份，可以建点。是否值得成为顶点，关键看它有没有自己的生命周期以及其他对象是否需要指向它。

### 3. 一条查询怎样在分布式系统里执行

从客户端看，连接 NebulaGraph 与连接普通数据库相似，都有服务地址、会话、执行和结果。服务端实际有三类进程。理解它们的职责后，很多“连接成功却什么都查不到”的问题就有了排查起点。

```mermaid
flowchart TD
    C["Java 客户端或 Console"] --> G["graphd　查询入口"]
    G <-->|模式与路由信息| M["metad　元数据服务"]
    G -->|读点与邻接| S1["storaged A"]
    G -->|读点与邻接| S2["storaged B"]
    S1 <-->|同一分片的副本复制| S2
    M -. "管理分片信息" .-> S1
    M -. "管理分片信息" .-> S2
```

**图 4　三类职责。** 图为调用关系示意，只画出两台存储节点之间一组副本的部分联系，不表示建议的副本数。客户端常规查询连到 `graphd`，默认端口 9669。`metad` 管理图空间、模式、分片及相关元数据，`storaged` 提供点、属性、邻居等存储访问。[架构总览](https://docs.nebula-graph.com.cn/3.8.0/1.introduction/3.nebula-graph-architecture/1.architecture-overview/)与 [Meta 服务](https://docs.nebula-graph.com.cn/3.8.0/1.introduction/3.nebula-graph-architecture/2.meta-service/)

#### 3.1 一条 nGQL 的四个阶段

以查找 M2 的共同轨迹为例。Graph 服务先把文本解析为抽象语法树（Abstract Syntax Tree，AST）。语法正确只能说明句子可以被解析。接着校验当前图空间里是否存在相应 Tag 与边，引用的列是否存在，变量在该位置是否可见。验证器还会生成初始执行计划。

计划阶段决定怎样取得起点、取哪些邻接、在哪里过滤或投影列。执行阶段分解为具体算子，请求相应分片，再合并结果。这解释了三个常见现象。拼错括号是解析错误，Tag 不存在是模式或作用域问题，返回空集合则可能是方向或过滤条件不符。对后一种情况反复重连通常没有意义。

```mermaid
flowchart TD
    Q["nGQL 文本"] --> A["解析语法树"]
    A --> V["验证模式与变量，生成初始计划"]
    M["已知 Schema"] --> V
    V --> P["选择与优化执行计划"]
    P --> E["调度执行算子"]
    E --> L["按 VID 取邻接"]
    E --> R["属性或索引访问"]
    L --> F["过滤、去重、投影"]
    R --> F
```

**图 5　从语言处理到存储访问。** 实际算子与执行顺序以执行计划为准，图中两条访问路径可以只使用其中一条。参考 [Graph 服务的解析、校验、计划和执行](https://docs.nebula-graph.com.cn/3.8.0/1.introduction/3.nebula-graph-architecture/3.graph-service/)。

#### 3.2 为什么查入边不需要自己反建一条业务边

考虑逻辑边 `M2 → T42`。NebulaGraph 的存储设计为出边和入边保留各自的访问记录。与 M2 相邻的出边按 M2 所在分片组织，入边按 T42 所在分片组织。两者可能恰好位于同一分片，也可能不同。应用看到的仍然是一条逻辑边。

```mermaid
flowchart TD
    L["逻辑边 M2 → T42"] --> A["M2 一侧的出边记录"]
    L --> B["T42 一侧的入边记录"]
    A --> X["由 M2 的 VID 决定分片"]
    B --> Y["由 T42 的 VID 决定分片"]
    F["从 M2 顺向走"] --> A
    R["从 T42 逆向走"] --> B
```

**图 6　存储的两个访问方向。** 若应用再写一条 `T42 → M2` 作为反向镜像，就多了一条需要自己维护的业务关系。只有当反向边表达独立业务事实时才有必要。

同一顶点的相关邻接集中于相应分片，因此一个“全平台所有跑步记录都连过去”的节点很容易形成热点。把集群从三台扩到六台，不能自动把这个点的单次大邻接展开拆成六份。此时更应检查模型、路径和筛选方式。

#### 3.3 分片、副本与事务保证的范围

分片（Partition）解决数据如何分布，副本（Replica）解决某个分片如何保有多份数据。图空间创建时设置分片数，v3.8.0 的该参数建立后不能简单在线改成另一个值。副本通过 Raft 维护一致性，生产配置常见三副本，测试可以使用单副本。只有一台可用存储主机时，不能把副本数写成三就获得三台机器的可用性。

Raft 保证的范围不能直接扩大成多个顶点、多条边和外部关系库一起提交的事务。官方[存储服务说明](https://docs.nebula-graph.com.cn/3.8.0/1.introduction/3.nebula-graph-architecture/4.storage-service/)解释了分片与副本，[系统建模建议](https://docs.nebula-graph.com.cn/3.8.0/8.service-tuning/3.system-design/)明确指出 v3.8.0 不提供关系库意义上的事务和隔离。因而一批跨对象写入失败时，必须考虑其中已有部分生效。

## 第二篇 用四条记录建一张能验证的图

### 4. 在独立图空间里建模

本实验用四条人物跑步描述、两名人物、一个场地、两条个人运动记录和两段轨迹构成最小数据集。可先在纸上推演，再在自己的 v3.8.0 测试环境运行。以下命令以 NebulaGraph Console 为例，使用兼容版本的客户端与已授权的测试账号。若本体服务已有自己的访问控制和迁移流程，正式图空间应遵循原有流程。

#### 4.1 建空间与验证连接

在 Shell 中设置好 `NEBULA_HOST` 和 `NEBULA_USER`，按测试环境修改端口。省略密码参数时 Console 提示输入，避免把口令写进命令历史。若集群要求 TLS，应使用该集群规定的连接参数。[连接说明](https://docs.nebula-graph.com.cn/3.8.0/2.quick-start/3.quick-start-on-premise/3.connect-to-nebula-graph/)和 [Console 参数](https://docs.nebula-graph.com.cn/3.8.0/nebula-console/)

```bash
nebula-console -addr "$NEBULA_HOST" -port 9669 -u "$NEBULA_USER"
```

在 Console 中执行查询。多行代码为可读性折行，如果当前客户端按行提交，请把同一条语句合为一行或按 Console 约定使用反斜杠续行。每条 nGQL 以分号结束。

```ngql
SHOW HOSTS;
SHOW SPACES;
```

用有权限的账号确认需要的存储主机在线，`run_lab` 尚未被任何业务使用。没有集群查看权限时，可由管理员提供独立图空间。下面只为测试创建单副本图。若已经有同名空间，先确认其用途和模式，选择其他未占用的实验名并同步修改后续 `USE`。

```ngql
CREATE SPACE run_lab(partition_num=5, replica_factor=1, vid_type=FIXED_STRING(64));
```

模式变更通过心跳传播。创建返回成功后立刻执行 `USE` 仍有可能失败。手册建议默认配置下等待两个心跳周期，约 20 秒。自动化部署应采用有超时的就绪探测，而非把固定等待时间视为无条件保证。

```ngql
DESCRIBE SPACE run_lab;
USE run_lab;
```

检查 VID 类型与预期一致。`USE` 改变当前会话的图空间，另开一个 Console 或借到新的会话后，需要重新选择图空间，或者使用已经绑定图空间的会话池。脚本中的 `CREATE SPACE`、写模式、建索引和使用索引之间要分阶段执行。

#### 4.2 定义标签与边类型

```ngql
CREATE TAG runner(display_name string);
CREATE TAG field_site(site_name string);
CREATE TAG run_log(log_code string);
CREATE TAG track_seg(segment_code string);
CREATE TAG obs(body_text string, observed_s int64, rev_no int64);

CREATE EDGE names_runner();
CREATE EDGE at_field();
CREATE EDGE in_run();
CREATE EDGE on_track();
CREATE EDGE links_track(proof_ref string);
```

`obs` 是一次来源描述，`observed_s` 保存观测时刻的 Unix 秒数，`rev_no` 是这个实验里的源修订号。为便于观察，正文直接放在 `body_text`。正式系统中常在图内保留受控摘要和原文引用，原始大文本、版本及证据范围交给来源库。`links_track` 的属性 `proof_ref` 把这条关联指向核验依据。

本实验没有把“跑步”建成全图共享的中间顶点，也没有把所有匿名人物都连到同一个“未知人”。前者会令所有记录彼此可达，后者会在数据层错误断言这些匿名人是同一人。

等待模式就绪后核对下列结果，预期有五个 Tag、五个 Edge Type，`obs` 有三个属性，`links_track` 有一个属性。

```ngql
SHOW TAGS;
SHOW EDGES;
DESCRIBE TAG obs;
DESCRIBE EDGE links_track;
```

如果用 `IF NOT EXISTS` 编写迁移脚本，再次执行时可以避免部分重名错误，但无法保证已存在的对象恰好有你期望的字段类型。部署后仍要比较实际定义。[CREATE TAG](https://docs.nebula-graph.com.cn/3.8.0/3.ngql-guide/10.tag-statements/1.create-tag/)与 [CREATE EDGE](https://docs.nebula-graph.com.cn/3.8.0/3.ngql-guide/11.edge-type-statements/1.create-edge/)

### 5. 先写入点与已知边，留一个尚未连通的部分

实验时间为上海时区 2026 年 12 月 26 日。`1798243320` 对应 08:02:00，`1798243335` 对应 08:02:15，`1798243350` 对应 08:02:30。这些是设备或报告关联的观测点，不能直接当作整场活动的开始与结束。

| 描述 | 来源额外提供的身份线索 | 观测时刻 |
|---|---|---|
| M1　张三跑步 | P17 和运动记录 S91 | 08:02:00 |
| M2　操场上有人跑步 | 一号操场 F1、轨迹 T42 | 08:02:15 |
| M3　穿花衣服的人跑步 | 轨迹 T42 | 08:02:30 |
| M4　李四也在一号操场跑步 | P18、运动记录 S92、F1、轨迹 T43 | 08:02:15 |

假设身份和轨迹编号已由来源适配器在正确的作用域内解析。轨迹在该设备会话内指向一个人的一次连续行为。真实数据有断轨、换人、设备重启时，需要进一步验证这种假设。

```ngql
INSERT VERTEX runner(display_name) VALUES "P17":("张三"), "P18":("李四");
INSERT VERTEX field_site(site_name) VALUES "F1":("一号操场");
INSERT VERTEX run_log(log_code) VALUES "S91":("S91"), "S92":("S92");
INSERT VERTEX track_seg(segment_code) VALUES "T42":("T42"), "T43":("T43");
INSERT VERTEX obs(body_text, observed_s, rev_no) VALUES
  "M1":("张三跑步", 1798243320, 1),
  "M2":("操场上有人跑步", 1798243335, 1),
  "M3":("穿花衣服的人跑步", 1798243350, 1),
  "M4":("李四也在一号操场跑步", 1798243335, 1);
```

先插入顶点，再插入边。空括号表示该边类型没有额外属性。下面共写入九条有向边。先留空 `links_track`，随后观察仅增加一条关联对结果的影响。

```ngql
INSERT EDGE names_runner() VALUES "M1"->"P17":(), "M4"->"P18":();
INSERT EDGE at_field() VALUES "M2"->"F1":(), "M4"->"F1":();
INSERT EDGE in_run() VALUES "M1"->"S91":(), "M4"->"S92":();
INSERT EDGE on_track() VALUES "M2"->"T42":(), "M3"->"T42":(), "M4"->"T43":();
```

```mermaid
flowchart LR
    M1["M1"] -->|names_runner| P["P17"]
    M1 -->|in_run| S["S91"]
    M2["M2"] -->|at_field| F["F1"]
    M2 -->|on_track| T["T42"]
    M3["M3"] -->|on_track| T
    M4["M4"] -->|at_field| F
    M4 -->|on_track| T2["T43"]
    M4 -->|in_run| S2["S92"]
    M4 -->|names_runner| P2["P18"]
```

**图 7　初始图有 11 个顶点、9 条逻辑边。** M1 有两条出边，却到不了 M2。M2 和 M4 共用 F1，M2 和 M3 共用 T42。可以先预判查询结果，再继续操作。

#### 5.1 最小写后验证

```ngql
FETCH PROP ON obs "M2", "M3"
YIELD id(vertex) AS obs_id, properties(vertex).body_text AS body;

GO FROM "M2" OVER on_track YIELD dst(edge) AS track_id;

GO FROM "T42" OVER on_track REVERSELY YIELD src(edge) AS obs_id;
```

预期第一条能读到 M2、M3 的正文，第二条得到 T42，第三条得到 M2 与 M3。这里不依赖任何属性索引。若第一条成功而第二条空，应检查边是否写入、类型和方向是否匹配。若第二条返回 T42，但 `FETCH PROP ON track_seg "T42" YIELD vertex;` 查不到对应顶点，需要检查悬挂边或 Tag 不符。

这组测试还说明了一个容易忽视的细节。`REVERSELY` 改变遍历方向，不会重写业务边的起点和终点。按照 `M2 → T42` 的定义，从 T42 反查需要读取原始边的 `src(edge)`。[GO 的入边示例](https://docs.nebula-graph.com.cn/3.8.0/3.ngql-guide/7.general-query-statements/3.go/)

## 第三篇 选对查询入口并控制代价

### 6. FETCH、GO、MATCH 和 LOOKUP 怎样选择

判断查询入口的最好方式，是先列出请求进来时已经知道什么。若已经拿到唯一 VID，全文搜索和属性索引通常都可以跳过。若手里只有一个观测时间范围，则需要另外的定位方法。

| 已知信息与目标 | 优先考虑 | 关键点 |
|---|---|---|
| 已知 VID，取指定 Tag 属性 | `FETCH PROP ON` | 指定 VID 类型、Tag 与输出 |
| 已知完整边键，取边属性 | `FETCH PROP ON` | 需要端点、边类型与正确 Rank |
| 已知一个或多个起点，按关系走若干步 | `GO` | 明确出边、入边、方向和返回值 |
| 须表达共同邻居、分叉或一条业务路径 | `MATCH` | 用带类型的路径和明确的起点 |
| 仅有已索引属性条件 | `LOOKUP ON` | 依赖合适且可用的索引 |
| 已知两端，希望探索可达路径 | `FIND PATH` | 给定边类型与最大跳数，避免无界展开 |

#### 6.1 从已知键读取对象

```ngql
FETCH PROP ON runner "P17"
YIELD properties(vertex).display_name AS runner_name;

FETCH PROP ON obs "M1", "M2", "M3", "M4"
YIELD id(vertex) AS obs_id, properties(vertex).observed_s AS seen_at;
```

第一条期望读到张三，第二条批量返回四个描述的 ID 与时间。同一个请求需要读取四个对象时，可以直接提交一组 VID，避免四次独立网络往返。批量结果应按返回 ID 关联，不能根据输入数组的位置猜测哪一条输出对应哪一个对象。

同一个顶点可以有多个 Tag。若有同名属性，优先明确要读取的 Tag 并分开投影。在 `MATCH` 中，典型属性写法是 `m.obs.observed_s`，其中 `m` 是变量，`obs` 是 Tag，`observed_s` 是字段。边只有一个类型，通过边变量 `x.proof_ref` 读属性即可。[FETCH 手册](https://docs.nebula-graph.com.cn/3.8.0/3.ngql-guide/7.general-query-statements/4.fetch/)

#### 6.2 把一个共同邻居查询拆成两次 GO

```ngql
GO FROM "M2" OVER on_track
YIELD dst(edge) AS track_id
| GO FROM $-.track_id OVER on_track REVERSELY
WHERE src(edge) != "M2"
YIELD DISTINCT src(edge) AS candidate_id;
```

`|` 把前一段的结果交给后一段。`$-.track_id` 引用前一段输出的 `track_id` 列。第一段产出 T42，第二段找出所有指向 T42 的描述，再排除 M2，剩余 M3。调试时先单独执行第一段，确认返回的是期望的那个 VID，再接管道。列名拼错或输出类型不匹配，会使后面根本拿不到有效的起点。

上面的查询把起点写死为 M2。若要同时处理多个描述，别再把 `"M2"` 当作所有行都通用的排除条件。要保留每一行起点与中间轨迹的配对，或换成模式匹配直接返回起点与候选对。把一批起点的邻居平铺后再做全局去重，很容易失去“谁通过谁找到谁”的信息。

原生 nGQL 语句常用 `YIELD`、管道和 `$-`，类 openCypher 的 `MATCH` 使用 `WHERE`、`RETURN`、`WITH` 等组织结果。两类语句的表达式与组合规则有差异。尤其不要把 `GO` 的管道列直接照搬进 `MATCH`，也不能假定其他图数据库中的 Cypher 扩展在 v3.8.0 都可执行。

#### 6.3 用 MATCH 看清路径，不让证据消失

```ngql
MATCH (a:obs)-[:at_field]->(f:field_site)<-[:at_field]-(b:obs)
WHERE id(a) == "M2" AND id(b) != id(a)
RETURN id(b) AS candidate_id, id(f) AS via_field,
       b.obs.body_text AS candidate_text;
```

这一次返回的是 M4、F1 和李四的描述。将此结果与第一章的同轨迹查询并列，就能看出为什么候选服务要保留 `via_field` 或 `via_track`。如果两次查询都只返回一个候选 ID 集合，后面的判断就要回图再找一次依据。

在 [v3.8.0 的 MATCH 文档](https://docs.nebula-graph.com.cn/3.8.0/3.ngql-guide/7.general-query-statements/2.match/)中，路径采用 Trail 语义，即允许重复顶点，但同一条边在一条匹配路径中不能反复使用。不要把这条行为泛化到所有遍历语句。写出不同 ID 的判断仍然有意义，因为两个顶点之间可以有不同 Rank 的平行边。

还有一个限定要说清楚。`DISTINCT` 去掉的是整行相同的投影。如果同一个候选分别经两条不同轨迹抵达，返回 `candidate_id, via_track` 会保留两行。做业务决策时通常按候选 ID 聚合，同时将路径依据收集到集合中。把实际路径数当作独立证据数，会高估重复来源。

### 7. 用一条边改变整张图能回答的问题

计时系统给出的对照记录 X5 表示，运动记录 S91 对应轨迹 T42。先运行下面的查询。若按前面的初始状态建图，预期为空。

```ngql
MATCH (a:obs)-[:in_run]->(s:run_log)-[x:links_track]->(t:track_seg)<-[:on_track]-(b:obs)
WHERE id(a) == "M1" AND id(b) != id(a)
RETURN DISTINCT id(b) AS candidate_id, id(s) AS via_run,
       id(t) AS via_track, x.proof_ref AS proof_id;
```

现在只写一条关系，不改动任何描述点的正文，再读回完整边键。

```ngql
INSERT EDGE links_track(proof_ref) VALUES "S91"->"T42"@0:("X5");
FETCH PROP ON links_track "S91"->"T42"@0 YIELD properties(edge).proof_ref AS proof_id;
```

重新执行该 `MATCH`，预期出现两行，顺序无保证。

| candidate_id | via_run | via_track | proof_id |
|---|---|---|---|
| M2 | S91 | T42 | X5 |
| M3 | S91 | T42 | X5 |

```mermaid
flowchart LR
    A["M1"] -->|in_run| S["S91"]
    S == "links_track，X5" ==> T["T42"]
    B["M2"] -->|on_track| T
    C["M3"] -->|on_track| T
```

**图 8　从 M1 出发，最后一步要沿入边走。** 这条路径支持“运动记录匹配到了同一条现场轨迹”的说法。若 X5 只代表同一场运动会，原样的图查询仍会返回两行，但业务上不能据此声称两份描述指向同一个人。数据库回答的是存储的关系，边的含义由本体和来源契约保证。

#### 7.1 探索路径与验证指定路径有什么差别

如果只知道 M1 和 M3，想在教学图里探索它们怎样连通，可以执行以下受限路径搜索。

```ngql
FIND SHORTEST PATH FROM "M1" TO "M3"
OVER in_run, links_track, on_track BIDIRECT
UPTO 3 STEPS YIELD path AS p;
```

在这组数据里，预期路径经过 S91、T42。`BIDIRECT` 允许沿两个方向走，使最后一段能逆着 `on_track` 抵达 M3。若放宽到任意边类型，可能出现另一条更短但业务上无意义的路径。探索时用最短路径找线索，在线判定则优先固定允许的关系序列与方向。[FIND PATH 手册](https://docs.nebula-graph.com.cn/3.8.0/3.ngql-guide/7.general-query-statements/6.find-path/)

把图里所有连通节点都视作同一事件会怎样？写入 X5 后，M4 可以经 F1 抵达 M2，再经 T42 抵达 M1。图上确实连通，然而 M4 的主体是李四。即便同一条路径在别的业务里非常有用，用于个人事件合并仍然会给出错误结论。

### 8. 没有 VID 时怎样定位起点

现在假设前端只给出“08:02:15 之后的 15 秒内有谁被观测到”。这个问题的入口是一个属性范围。先找描述 ID，再沿 `names_runner` 取已经识别的人员。两步不能合在统计口径里，因为没有姓名的描述也可能满足时间条件。

#### 8.1 建立原生属性索引

```ngql
CREATE TAG INDEX obs_seen_idx ON obs(observed_s);
```

等待模式传播，再执行下面两条命令。实验数据在索引创建前已经存在，需重建以覆盖存量数据。

```ngql
SHOW TAG INDEXES;
REBUILD TAG INDEX obs_seen_idx;
```

收到任务 ID 只表示任务已提交。间隔查询状态，确认目标索引的本次重建成功后再继续。

```ngql
SHOW TAG INDEX STATUS;
```

```ngql
LOOKUP ON obs
WHERE obs.observed_s >= 1798243335 AND obs.observed_s < 1798243350
YIELD id(vertex) AS obs_id, properties(vertex).observed_s AS seen_at;
```

区间为 `[08:02:15, 08:02:30)`，应得到 M2、M4。M3 恰好在右端点，不进入本轮。相邻查询从 08:02:30 开始就能把 M3 纳入，避免相邻窗口重复计数。若业务定义为“活动区间与窗口有交集”，则要检测活动开始早于窗口结束，并且活动结束晚于窗口开始，不能把观测时刻的条件直接照抄过去。

尝试在相同时间条件后接一次遍历。

```ngql
LOOKUP ON obs
WHERE obs.observed_s >= 1798243335 AND obs.observed_s < 1798243350
YIELD id(vertex) AS obs_id
| GO FROM $-.obs_id OVER names_runner
YIELD src(edge) AS obs_id, dst(edge) AS person_id;
```

预期只返回 M4、P18。M2 当时还没有 `names_runner` 出边。即使 X5 已经连通两边，普通的一跳遍历也不会自动推导并写出 `M2 → P17`。如果需要包含未指名的记录，可以保留第一段完整 ID 集合，在服务端按 ID 回填查询结果。

#### 8.2 三个容易混在一起的索引问题

**为什么 GO 能执行，LOOKUP 却报没有索引？** 前者已有起点，可以直接访问邻接。后者要根据属性寻找起点，需要相应的原生索引。反过来，v3.8.0 的 `MATCH` 支持全表扫描，因此无索引时能执行某个 `MATCH`，并不说明这条语句在大图上有可接受的代价。

**所有属性都应该建索引吗？** 每增加一个索引都会带来存储和写入维护成本。给只有两三个取值、单次命中几百万行的字段建立索引，未必有明显收益。先列高频查询的起点和选择性，再以计划和压测确认。若为 `string` 属性建原生索引，需要像 `runner(display_name(64))` 那样指定索引长度。属性索引不提供唯一性约束，也无法替代人物消歧。

**索引能否找到同义句？** 原生索引解决属性定位，官方的全文索引方案依赖 Elasticsearch。语义相近但措辞不同的文本可另建向量或混合索引，用命中的业务 ID 回查图。查询“哪个时间段的观测指到了某人”与查询“哪段话可能在说晨练”需要的索引不同。

本节参考 [索引介绍](https://docs.nebula-graph.com.cn/3.8.0/3.ngql-guide/14.native-index-statements/)、[创建索引](https://docs.nebula-graph.com.cn/3.8.0/3.ngql-guide/14.native-index-statements/1.create-native-index/)、[重建索引](https://docs.nebula-graph.com.cn/3.8.0/3.ngql-guide/14.native-index-statements/4.rebuild-native-index/)、[查看重建状态](https://docs.nebula-graph.com.cn/3.8.0/3.ngql-guide/14.native-index-statements/5.show-native-index-status/)与 [LOOKUP 的过滤限制](https://docs.nebula-graph.com.cn/3.8.0/3.ngql-guide/7.general-query-statements/5.lookup/)。

### 9. 读懂 EXPLAIN 和 PROFILE

若一个接口只返回 10 条记录，却读取了几百万条邻边，网络响应包很小也无法避免慢查询。排查时先把总开销拆成取得起点、展开邻接、读取属性、去重排序和传输结果几个部分。先问哪一步产生了最多中间结果，再决定如何改写。

```ngql
EXPLAIN MATCH (a:obs)-[:on_track]->(t:track_seg)<-[:on_track]-(b:obs)
WHERE id(a) == "M2" AND id(b) != id(a)
RETURN DISTINCT id(b) AS candidate_id, id(t) AS via_track;
```

`EXPLAIN` 输出计划但不执行目标语句。确认是安全且规模可控的只读查询后，再用 `PROFILE` 实际运行。

```ngql
PROFILE MATCH (a:obs)-[:on_track]->(t:track_seg)<-[:on_track]-(b:obs)
WHERE id(a) == "M2" AND id(b) != id(a)
RETURN DISTINCT id(b) AS candidate_id, id(t) AS via_track;
```

观察算子依赖、每段输出的 `rows`、执行开销 `execTime` 与包含调度和排队影响的 `totalTime`。同一语句的实际算子可能受版本、索引、统计信息与优化器设置影响，本文不虚构目标集群的执行计划。并发算子的总时间有重叠，不能把每个数字相加就断定端到端耗时。[EXPLAIN 与 PROFILE](https://docs.nebula-graph.com.cn/3.8.0/3.ngql-guide/17.query-tuning-statements/1.explain-and-profile/)

#### 9.1 算一遍邻接展开的数量级

假设查 20 个起点，每个起点平均有 100 条符合方向的边，下一层平均又有 50 条。暂时忽略重复和提前过滤，第二次展开就可能产生 $20\times100\times50=100{,}000$ 条路径。把第一种关系换成每个起点最多绑定一条的连续轨迹，第二层仍按 50 计算，候选路径降到约 1,000 条。这是工作量估算，绝非 v3.8.0 实测延迟。

```mermaid
flowchart TD
    S["同一批 20 个起点"] --> H["按宽泛关系展开"]
    S --> T["按单一轨迹展开"]
    H --> A["第一层约 2,000 条"]
    T --> B["第一层约 20 条"]
    A --> C["第二层约 100,000 条路径"]
    B --> D["第二层约 1,000 条路径"]
```

**图 9　路径选择会改变计算量，也可能改变召回范围。** 只有在业务允许时才能缩窄路径。若需覆盖无法绑定轨迹的描述，应另外建立低预算的补充通道，不能为了降耗丢掉它们。

当高连接度节点不可避免时，先评估能否通过业务日期、区域或有效期收窄。已有大量属性时先取必要 ID，候选稳定后再回表取正文。最后再检查是否有全量去重、排序或大对象反序列化。`LIMIT` 主要声明要多少结果，计划里前置展开是否已经受控需另行验证。稳定分页还要给定排序和唯一的次级排序键，处理读期间数据变化。[LIMIT 和 SKIP](https://docs.nebula-graph.com.cn/3.8.0/3.ngql-guide/8.clauses-and-options/limit/)与 [ORDER BY](https://docs.nebula-graph.com.cn/3.8.0/3.ngql-guide/8.clauses-and-options/order-by/)

## 第四篇 把图查询接入 Java 服务

### 10. 连接池管理什么，会话又保存什么

数据库客户端维持到 `graphd` 的网络连接。会话（Session）承载登录身份、当前图空间和会话上下文。应用每次只执行一句查询，也仍然需要在正确的空间和身份下执行它。把可变会话作为全局单例共享，可能引入上下文串用和并发排队。

| 方式 | 初始化时指定什么 | 每次业务调用做什么 | 适用场景 |
|---|---|---|---|
| `NebulaPool` 连接池 | Graph 服务地址和连接配置 | 取得 Session，选择图空间，执行，最终归还 | 希望明确控制会话，或做一次性诊断 |
| `SessionPool` 会话池 | 地址、固定空间、用户和口令等 | 使用池执行查询，按配置管理会话和重试 | 固定账号与空间的长期并发服务 |

[官方 Java 客户端文档](https://docs.nebula-graph.com.cn/3.8.0/14.client/4.nebula-java-client/)建议一个线程使用一个会话。[Java 客户端仓库](https://github.com/vesoft-inc/nebula-java)还说明了会话池的并发和重试机制。已经绑定到特定空间的会话池不应被当成任意切换租户空间的共享会话。应用在统一的数据访问层决定池与访问范围，避免由外部请求传入任意 `USE` 片段。

```mermaid
sequenceDiagram
    participant A as 应用
    participant P as NebulaPool
    participant S as Session
    participant G as graphd
    A->>P: 启动时初始化可复用的池
    A->>P: 为本次请求取得会话
    P-->>A: 已认证的 Session
    A->>S: USE run_lab
    S->>G: 选择当前图空间
    A->>S: 执行受限查询
    S->>G: 发出查询
    G-->>S: 状态与行数据
    S-->>A: ResultSet
    A->>S: finally 中 release
    A->>P: 应用结束时 close
```

**图 10　两种生命周期。** 短程序只有一个请求，所以最后关闭池。Web 服务应当在启动阶段初始化，按请求借还会话，在停止阶段关闭池。调用远端模型时先释放图会话，避免一次数秒的推理占用图连接。

### 11. 用 Java 查询同一轨迹的其他描述

示例是普通 Maven 工程中的一个独立入口，使用 JDK 17。依赖固定为 [Maven Central 上的 com.vesoft:client:3.8.1](https://central.sonatype.com/artifact/com.vesoft/client/3.8.1)，也可查看[客户端发行记录](https://github.com/vesoft-inc/nebula-java/releases/tag/v3.8.1)。这是示例的客户端版本，目标数据库仍为 v3.8.0。已有平台如使用其他兼容的 3.x 客户端，先核对依赖树和集成测试，不要求只为本实验统一升级。

在项目 `pom.xml` 的 `dependencies` 下加入以下依赖。

```xml
<dependency>
  <groupId>com.vesoft</groupId>
  <artifactId>client</artifactId>
  <version>3.8.1</version>
</dependency>
```

准备好第二篇的测试数据与只读账号。设置 `NEBULA_HOST`、`NEBULA_USER`、`NEBULA_PASSWORD` 三个环境变量，非默认端口可设置 `NEBULA_PORT`。用现有密钥管理方式注入口令，示例不打印口令。若环境要求证书或其他额外连接配置，先在客户端按部署规范配置。

#### 11.1 哪些内容可以由调用方改变

为了避免示例拼接任意 nGQL，本程序只接受教学图中的 `M` 加数字格式的 ID，其他标识符均由程序固定。`observed_s` 的比较值用 `executeWithParameter` 传入。v3.8.0 的 [Console 参数说明](https://docs.nebula-graph.com.cn/3.8.0/nebula-console/)明确提示 VID 和部分子句存在参数化限制。不能把 JDBC 占位符的经验推广到每个语法位置。下例用受限字面量处理 VID，不外推所有客户端在每种表达式中的具体能力。

生产中优先从已授权的实体映射拿到内部 VID。若真实 VID 允许任意 Unicode 或引号，不要简单放宽本例的字符集。应使用验证过的类型化序列化方案和针对实际语法位置的参数绑定测试。通过格式校验的 ID 仍然需要通过权限校验。

```java
import com.vesoft.nebula.client.graph.NebulaPoolConfig;
import com.vesoft.nebula.client.graph.data.HostAddress;
import com.vesoft.nebula.client.graph.data.ResultSet;
import com.vesoft.nebula.client.graph.data.ValueWrapper;
import com.vesoft.nebula.client.graph.net.NebulaPool;
import com.vesoft.nebula.client.graph.net.Session;

import java.util.List;
import java.util.Map;

public final class TrackLookup {
    private static String env(String name) {
        String value = System.getenv(name);
        if (value == null || value.isBlank())
            throw new IllegalArgumentException("missing " + name);
        return value;
    }

    private static ResultSet checked(ResultSet r) {
        if (!r.isSucceeded()) {
            throw new IllegalStateException("nGQL error " + r.getErrorCode()
                    + " / " + r.getErrorMessage());
        }
        return r;
    }

    private static String obsLiteral(String id) {
        if (!id.matches("M[0-9]{1,18}"))
            throw new IllegalArgumentException("invalid observation ID");
        return "\"" + id + "\"";
    }

    public static void main(String[] args) throws Exception {
        String id = obsLiteral(args.length == 0 ? "M2" : args[0]);
        int port = Integer.parseInt(System.getenv().getOrDefault("NEBULA_PORT", "9669"));
        if (port < 1 || port > 65535) throw new IllegalArgumentException("port");
        NebulaPoolConfig cfg = new NebulaPoolConfig();
        cfg.setMaxConnSize(4);
        NebulaPool pool = new NebulaPool();
        try {
            if (!pool.init(List.of(new HostAddress(env("NEBULA_HOST"), port)), cfg))
                throw new IllegalStateException("pool initialization failed");
            Session session = pool.getSession(env("NEBULA_USER"),
                                              env("NEBULA_PASSWORD"), false);
            try {
                checked(session.execute("USE run_lab;"));
                String query = """
                    MATCH (a:obs)-[:on_track]->(t:track_seg)<-[:on_track]-(b:obs)
                    WHERE id(a) == %s AND id(b) != id(a)
                      AND b.obs.observed_s >= $lowerEpoch
                    RETURN DISTINCT id(b) AS candidate_id, id(t) AS via_track
                    LIMIT 20;
                    """.formatted(id);
                Map<String, Object> params = Map.of("lowerEpoch", 1798243320L);
                ResultSet out = checked(session.executeWithParameter(query, params));
                for (int i = 0; i < out.rowsSize(); i++) {
                    ResultSet.Record row = out.rowValues(i);
                    ValueWrapper candidate = row.get("candidate_id");
                    ValueWrapper track = row.get("via_track");
                    if (!candidate.isString() || !track.isString())
                        throw new IllegalStateException("expected string VIDs");
                    System.out.println(candidate.asString() + " via " + track.asString());
                }
                System.out.println("rows=" + out.rowsSize());
            } finally {
                session.release();
            }
        } finally {
            pool.close();
        }
    }
}
```

代码保存为工程根目录下的 `TrackLookup.java`，无包声明。示例在 Linux 或 macOS 中可以利用 Maven 生成依赖类路径，再用 JDK 17 直接运行。Windows 下类路径分隔符和文件读取命令需要换成相应平台写法。

```bash
mvn dependency:tree -Dincludes=com.vesoft
mvn dependency:build-classpath -Dmdep.outputFile=nebula-classpath.txt
java -cp "$(cat nebula-classpath.txt)" TrackLookup.java M2
```

在初始样本中，忽略日志框架的输出，预期打印如下结果。程序不依赖 X5，查询基于 M2 与 M3 共用的 T42。

```text
M3 via T42
rows=1
```

改用 M4，T43 上没有另一个描述，预期 `rows=0`。改用不合规的 ID，应在连接前报参数错误。若打算把它改为正式接口，需补充授权、调用时限、链路日志、保护性并发上限和可判别的错误响应。示例中的 `LIMIT 20` 是体量保护示意，未排序，也没有为业务指定“最相似的 20 个”。

#### 11.2 为什么需要检查两层错误

一类失败发生在连接池、连接、认证或网络传输阶段，客户端可能抛出异常。另一类是服务器成功返回了响应，响应中的执行状态却是失败，例如图空间不存在或属性名拼错。只写 `try/catch` 而不检查 `isSucceeded()`，可能把语法错误呈现成“没有匹配事件”。

另外，`ResultSet` 的值是带类型的。实验中的 VID 是字符串，所以先检查 `isString()` 再取 `asString()`。换成整数 VID 的图空间，读取逻辑也必须变。可空属性需要分别处理空值、缺失和空字符串。最好只请求接口确实需要的列，为每列指定稳定别名，把数据库返回值转换成应用自己的数据传输对象（Data Transfer Object，DTO）后再交给业务层。

客户端调用方式可对照官方 [GraphClientExample](https://github.com/vesoft-inc/nebula-java/blob/master/examples/src/main/java/com/vesoft/nebula/examples/GraphClientExample.java)与 [ResultSet 源码](https://github.com/vesoft-inc/nebula-java/blob/master/client/src/main/java/com/vesoft/nebula/client/graph/data/ResultSet.java)。这两个链接指向持续变更的主分支。实际编译和行为应以工程锁定的 JAR 和 v3.8.0 测试集群验证为准。

## 第五篇 写入、修订与线上定制

### 12. INSERT、UPDATE 和 UPSERT 的选择

假定现场报告 M3 被更正为“穿白衣服的人跑步”。上游提供的是完整新版本，还是仅仅告诉我们一处文字改动？这个问题决定应该使用哪种写入语义。不要因为名字像 SQL 就假定边界行为完全一致。

| 操作 | 已存在 | 不存在 | 适用方式 |
|---|---|---|---|
| `INSERT VERTEX` | 相同 VID 和 Tag 的记录被覆盖，其他 Tag 独立 | 新建对应记录 | 投影完整状态，使用稳定 VID |
| `INSERT EDGE` | 相同四元组的边被覆盖 | 新建边 | 将关系设为给定状态 |
| `INSERT ... IF NOT EXISTS` | 已存在的相应记录跳过 | 新建 | 仅首次初始化，承担额外检查开销 |
| `UPDATE VERTEX` | 仅设置指定字段，可附加条件 | 不承担创建职责 | 修改已知存在的对象 |
| `UPSERT VERTEX` | 更新 | 走插入分支 | 了解默认值、插入语义与并发代价后使用 |

例如只有正文改动时，避免只用 `INSERT VERTEX obs(body_text)` 覆盖整个 Tag。未指定的属性可能变为默认值或空值，也可能因约束导致写入失败。CDC 投影可优先从权威记录重建完整当前值，再用稳定键覆盖。并发情况下还要防止旧的完整状态覆盖较新的状态。

#### 12.1 做一次有条件的更正

以下操作只修改实验图。先确认 M3 的 `rev_no` 为 1，再运行更新与回读。

```ngql
UPDATE VERTEX ON obs "M3"
SET body_text = "穿白衣服的人跑步", rev_no = 2
WHEN rev_no == 1
YIELD body_text AS revised_text, rev_no AS current_rev;

FETCH PROP ON obs "M3"
YIELD properties(vertex).body_text AS body,
      properties(vertex).observed_s AS seen_at,
      properties(vertex).rev_no AS current_rev;
```

预期正文改为白衣服，时间仍为 1798243350，修订号变为 2。重放同一条更新时，`WHEN rev_no == 1` 已不成立。务必检查最终版本，不能只看到执行请求成功就认为业务更正已发生。这个例子只保护该记录的更新条件，无法使外部证据表、其他边和事件点一同回滚。

`UPSERT` 还有一个容易误解的细节。目标点不存在时，即使 `WHEN` 不满足，也可能走插入路径并执行 `SET`。因此不能把 `WHEN` 当成阻止缺失对象被创建的通用保护。官方还建议在高并发场景慎用 `UPSERT`。参考 [INSERT VERTEX](https://docs.nebula-graph.com.cn/3.8.0/3.ngql-guide/12.vertex-statements/1.insert-vertex/)、[UPDATE VERTEX](https://docs.nebula-graph.com.cn/3.8.0/3.ngql-guide/12.vertex-statements/2.update-vertex/)和 [UPSERT VERTEX](https://docs.nebula-graph.com.cn/3.8.0/3.ngql-guide/12.vertex-statements/3.upsert-vertex/)。

#### 12.2 改关系时要显式处理旧端点

假设核验记录 X5 被撤销。如果只把 S91 指向另一个轨迹，旧的 `S91 → T42` 仍然存在，因为目的点是边标识的一部分。需要精确撤回旧的四元组。实验中先保存好 X5 的引用及旧端点，再执行下列操作。

```ngql
DELETE EDGE links_track "S91"->"T42"@0;

GO FROM "S91" OVER links_track YIELD dst(edge) AS track_id;

GO FROM "T42" OVER on_track REVERSELY YIELD src(edge) AS obs_id;
```

预期第一条查询没有邻居，第二条查询仍为 M2 与 M3。第 7 章的三跳查询也应重新变为空集。删除了把张三和轨迹联系起来的依据，不会删除现场的两个独立观测。若要重新运行第 7 章实验，按原有端点和 Rank 恢复 X5 即可。

在正式系统里，若有多份证据同时支持这条关系，先撤销目标证据，再判断是否还存在其他有效支持。仅当有效支持已经消失，才删除由本模块维护的关系。这里应有关系所有者、撤销依据和投影版本记录。

#### 12.3 删除顶点为何可能留下悬挂边

v3.8.0 可以写入端点尚未存在的边，默认的 `DELETE VERTEX` 也不会自动清理相关入边和出边。这类边称为悬挂边（Dangling Edge）。仅凭遍历读到一个 VID，不能证明目标顶点带有合法属性。[INSERT EDGE](https://docs.nebula-graph.com.cn/3.8.0/3.ngql-guide/13.edge-statements/1.insert-edge/)、[DELETE EDGE](https://docs.nebula-graph.com.cn/3.8.0/3.ngql-guide/13.edge-statements/4.delete-edge/)与 [DELETE VERTEX](https://docs.nebula-graph.com.cn/3.8.0/3.ngql-guide/12.vertex-statements/4.delete-vertex/)

以下为独立的可选实验，只创建和清理 `M900` 与 `T900` 两个临时对象。须确认测试空间内这两个 ID 尚未被使用。

```ngql
INSERT VERTEX obs(body_text, observed_s, rev_no)
VALUES "M900":("临时描述", 1798243320, 1);
INSERT VERTEX track_seg(segment_code) VALUES "T900":("T900");
INSERT EDGE on_track() VALUES "M900"->"T900":();

DELETE VERTEX "T900";
GO FROM "M900" OVER on_track YIELD dst(edge) AS track_id;
FETCH PROP ON track_seg "T900" YIELD vertex;
```

这里用 `GO` 只取边上的端点 ID，而不依赖终点的属性。预期仍可能观察到 T900 的边键，但无法从 `track_seg` 取得有效属性。接下来按明确的边键清理，再清理临时来源顶点。

```ngql
DELETE EDGE on_track "M900"->"T900"@0;
DELETE VERTEX "M900" WITH EDGE;
```

`WITH EDGE` 会尝试一并清理入边和出边。官方说明这个过程不保证原子完成，失败后仍要核对可能残留的边。对人员、组织、场地等共享顶点，删除前先计算影响范围。撤销一次观测通常只涉及相应的依据或成员关系，盲目删除整个人员点会影响所有使用者。

### 13. 在现有本体服务上做定制

应用希望增加“给我找出可能与这条描述同指的事件”接口。直接提供一个接收任意 nGQL 的端点，虽能很快做出原型，却把物理模型、访问范围、查询成本和返回字段都交给调用方。更合适的接口让调用方说明业务目的，服务内部决定实际访问路径。

#### 13.1 如何从本体定义找到真实的物理结构

先选一个已知的测试对象，从本体服务读出逻辑 ID、类型和版本。再根据服务映射或只读的模式查询，逐一确认下列问题。

| 需要确认 | 如何找证据 | 若不符合预期 |
|---|---|---|
| 业务对象怎样映射到 VID | 查看 ID 分配代码或映射表，用已知样本回查 | 通过服务提供的映射接口定位，不按姓名拼 ID |
| 属性和边怎样分配 | 比对本体定义、`DESCRIBE TAG`、`DESCRIBE EDGE` | 若外键只是一列，则先用索引或通过适配器补关系 |
| 关系是事件级还是活动级 | 查端点类型、关系定义和实际数据 | 集体活动关系仅用来找候选 |
| 是否有多个有效期或历史版本 | 查看边属性、Rank 策略和版本表 | 明确查询时点，排除无效版本 |
| 哪个服务持有写权限 | 查迁移程序、同步任务及冲突处理 | 定制经服务扩展点发布，避免原同步任务覆盖 |
| 数据隔离在哪里落实 | 核对空间、账号、租户过滤和访问控制 | 在起点、途中和结果层落实可见范围 |

最有价值的初次排查通常只需要三条真实路径。选一条确定应相连的正例、一条同名却不能相连的反例，以及一条已撤销的历史关系。分别查看正反方向与当前版本，确认这张图在表达哪一种事实。若本体中只有“张三参加运动会”这条活动级关系，无法仅凭图查询把当天某个匿名跑者自动认成张三。

#### 13.2 为业务返回候选及其路径

示例响应针对第 7 章写入 X5 之后、撤销之前的状态。下列是应用层 DTO 的 JSON 表达，并非 NebulaGraph 驱动的原始返回格式。

```json
{
  "sourceMention": "M1",
  "queryTemplate": "BY_VERIFIED_RUN_TRACK",
  "candidates": [
    {"mentionId":"M2","path":["M1","S91","T42","M2"],"evidence":["X5"]},
    {"mentionId":"M3","path":["M1","S91","T42","M3"],"evidence":["X5"]}
  ],
  "truncated": false
}
```

`truncated` 必须有可验证的依据。若业务上限是 20 个候选，可以按确定顺序取最多 21 个不同候选，找到第 21 个才声明截断。多路径时，先按候选 ID 归并或分页，再补齐该页的证据，防止同一候选的 20 条路径挤掉其他 19 个候选。若任一上游通道超时或被迫提前截断，返回部分结果的原因，不要声称已完整搜索。

对外响应必须按授权过滤证据内容。有权看到“存在候选”，未必有权查看报告人的原话或所有经过的实体。若要交给模型，服务只返回被授权的最小片段，并记录快照版本。原始 nGQL、内部密钥、任意查询权限都无须暴露给模型。

```mermaid
flowchart TD
    A["业务请求或模型工具调用"] --> B["验证主体、租户和用途"]
    B --> C["从白名单中选择路径模板"]
    C --> D["按可信 VID 查图"]
    C --> E["按时间和关键词补候选"]
    D --> F["回查权限、有效期和版本"]
    E --> F
    F --> H["候选 ID、路径依据和截断状态"]
    H --> J["规则或复核服务决定归属"]
```

**图 11　查询接口与判定接口分开。** 图查询给出候选和路径，判定服务负责确定是否归并。二者可以放在同一个 Java 进程中，也可以走现有本体服务的扩展接口。这一划分让错误诊断更直接。结果集中从未出现正确候选，应先排查图映射和召回。候选存在却被错误合并，则查判断逻辑与证据解释。

#### 13.3 写入请求超时之后

想象一个先向图写 X5、再把来源任务标记为完成的程序。图已经处理成功，但响应途中连接断开。应用只知道这次请求没有收到成功确认，无法断定服务端完全没有写入。若此时为它重新分配一个 Rank，就引入了第二条逻辑边。

建议在业务库用同一个事务登记要发布的目标状态和待投影任务。发件箱消费者按对象键串行读取最新版本，写入稳定 VID 和边键，并记录完成版本。已经撤销的旧事件即使消息晚到，也要重新核对可见版本。遇到超时时先回读目标或安全地重放“设为给定状态”的操作，不能对“计数加一”一类非幂等操作直接重试。

```mermaid
flowchart TD
    O["读取期望状态和任务版本"] --> V{"任务仍是当前版本？"}
    V -->|否| X["跳过旧版本或改投最新状态"]
    V -->|是| W["按稳定的点键和边键写图"]
    W --> K{"收到明确成功？"}
    K -->|是| R["记录投影完成版本"]
    K -->|超时或部分失败| F["回读点和预期边集合"]
    F -->|状态一致| R
    F -->|仍有差异| O
```

**图 12　重试的目标是让两边最终一致。** 图中回到起点并不表示无限循环。应设置退避、总时限和最大重试次数，超过预算转为异常任务并告警。持续对账检查缺失边、多余边和错误版本。模型推理、外部 HTTP 和执行计划分析均不应阻塞业务库长事务。

### 14. 从症状定位错误

排查原则是从最小可验证的事实开始。先看连接和会话是否正确，再验证具体 VID 和边，最后增加过滤、排序和推理逻辑。一个大查询里同时改变五个条件，很难知道究竟是哪一步让结果消失。

| 症状 | 先查什么 | 下一步 |
|---|---|---|
| Java 连不上，但服务器进程都在 | 应用实际使用的 Graph 地址、端口、证书与网络可达性 | 从同一运行环境用兼容 Console 验证，分开判断认证与网络问题 |
| 刚建好空间或 Tag 就报不存在 | 当前会话 `USE`、空间名、心跳传播与真实模式 | 在目标连接上做有限次数的就绪检查，防止错误重试掩盖拼写问题 |
| 插点提示 VID 类型或长度错误 | `DESCRIBE SPACE`，核对整数和字符串字面量、UTF-8 长度 | 修复统一的 ID 编码层，避免截断后碰撞 |
| 两个不同对象莫名连在一起 | 检查是否共享了 VID，或误把姓名用作唯一键 | 修正映射并重建受影响关系，复查已发布的业务结论 |
| 正向查到了，反向查询结果却总是自己 | 边方向和 `src(edge)`、`dst(edge)` 的含义 | 从单条边读回两端，再分别验证正向与逆向 |
| 能读到边的端点却读不到点详情 | 目标 Tag 是否存在，是否有悬挂边、错误作用域或未完成投影 | 按完整边键和原始来源补点或清理错误关系 |
| `MATCH` 有结果，`LOOKUP` 失败或漏旧数据 | 检查可用索引、字段顺序、重建任务状态 | 先做已知 VID 的交叉验证，再检查失败任务 |
| 每次同步后关系数量都增加 | 检查是否每次改变 VID、端点或 Rank | 对比两次输出的完整四元组，改成稳定键，按证据清理重复 |
| 点更新后别的属性变空 | 确认是不是用部分字段做了同 Tag 的覆盖插入 | 从权威快照补齐，选择完整覆盖或明确字段更新 |
| 输出只有十条，延迟却越来越高 | 执行计划、扩展层数、高连接度顶点和返回属性大小 | 从起点选择性和中间行数先下手，减少无关路径 |
| 服务运行一段时间才耗尽连接 | 借还会话配对、池等待时间、失败分支和模型等待 | 将释放放进 `finally`，分离模型与图连接的生命周期 |

#### 14.1 一次有价值的故障演练

选教学图的 M1 作为输入。先用 `FETCH` 证实 M1 存在，再用 `GO FROM "M1" OVER in_run YIELD dst(edge);` 验证 S91。然后检查 S91 的 `links_track`，最后从 T42 反查 M2、M3。如果 X5 已撤销，应当恰好在 S91 这一步停止，同时 T42 反查仍成功。

这个现象给出了可以证伪的诊断。若 T42 的反查也为空，问题已经超过“撤销关联”，要进一步检查关键边是否被误删。若 S91 仍能读出 T42，则再比较业务修订号、投影任务与图中实际边键，确认是队列积压、旧版本覆盖，还是删错 Rank。将这条测试加入集成测试，比只验证数据库端口能连接更有价值。

#### 14.2 上线前留下什么记录

为每个高频模板保留语义说明、起点与结果的样例、所需的索引、最大可展开范围以及一个生产等价规模下的执行计划。记录驱动版本、图空间、模式版本、耗时分位数、客户端等待时间、重试次数、截断率和投影积压。日志中只保留必要的诊断字段，避免记录完整敏感正文和口令。根据实际配置验证[身份认证](https://docs.nebula-graph.com.cn/3.8.0/7.data-security/1.authentication/1.authentication/)与[用户管理](https://docs.nebula-graph.com.cn/3.8.0/7.data-security/1.authentication/2.management-user/)，把只读查询、图投影写入和模式迁移分配给相应的权限范围。

最后做一项独立练习。新增 M5，假定它只共享场地 F1，文本写“有人在慢跑”，没有轨迹与人物。以 M2 为起点，共场地查询应增加 M5，同轨迹查询仍然只有 M3。若两条查询都增加了 M5，需要查是否错误创建了共享轨迹或将关系类型写成通配符。这个小改动可以检验自己是否已经分清属性相似、共享邻居和事件同一性。

---

**配套阅读**　[《从自然语言到本体与事件融合》](01-从自然语言到本体与事件融合.v1.md)继续讨论自由文本怎样成为描述点，哪些关系能用于判定同一事件，如何在 CDC 修订时撤销依赖，以及怎样控制模型和检索成本。本文所用的语句和预期结果以独立教学图为前提，不代表已在现有生产空间执行。

