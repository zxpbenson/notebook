# Java 的二十个版本：从 JDK 8 到 JDK 27

**修订版 v3 · 2026-11-09**

本书所覆盖的 Oracle 长期支持版本（Long-Term Support，LTS）为 **JDK 8、11、17、21、25**。其他章节同样逐版讲解。JDK 27 于 2026 年 9 月 15 日正式发布。支持周期以所用发行版为准。参见 [Oracle Java SE 支持路线图](https://www.oracle.com/java/technologies/java-se-support-roadmap.html)。

面向有开发经验、读得懂基本 Java 语法和集合操作的读者。全书按主版本递进，解释每版对上一版的主要增量。读完应能说明一项特性解决了什么成本、执行时状态怎样变化、从哪一版可用，以及升级后用什么证据判断是否奏效。各章以紧邻的上一个主版本为基准，JDK 8 以 JDK 7 为基准。讲解覆盖语言与语法简写、标准库新增类型与方法、JVM 和工具变化、默认值、弃用与移除。预览首次出现、后续调整和转正分别标明。正文选取有开发和迁移价值的变化，补丁版回移及完整 API 差异可从官方发布说明所列规范入口查阅。

<a id="contents"></a>

## 目录

- [阅读约定与核对口径](#readme)
- [前稿核对记录](#audit)
- [第一篇　从函数式接口到模块化部署](#part1)
  - [第 1 章　JDK 8（LTS）｜把行为交给标准库](#jdk-8)
    - [Lambda、方法引用与接口演进](#jdk-8-topic-1)
    - [Stream、Optional、CompletableFuture 与日期时间](#jdk-8-topic-2)
    - [看一次短路查找怎样运行](#jdk-8-topic-3)
    - [HotSpot 与工具](#jdk-8-topic-4)
    - [类型注解、参数名与 Map 默认方法](#jdk-8-changes-1)
  - [第 2 章　JDK 9｜模块边界进入编译和运行](#jdk-9)
    - [JPMS、模块映像与兼容编译](#jdk-9-topic-1)
    - [用三个阶段定位模块报错](#jdk-9-topic-2)
    - [不可修改集合、进程与内存访问](#jdk-9-topic-3)
    - [G1 与 Compact Strings](#jdk-9-topic-4)
    - [小语法变化与 Optional 的后续操作](#jdk-9-changes-1)
    - [takeWhile、dropWhile 和 filter 的分工](#jdk-9-changes-2)
  - [第 3 章　JDK 10｜省掉局部类型重复，减少运行时协调成本](#jdk-10)
    - [局部变量类型推断与集合快照](#jdk-10-topic-1)
    - [Full GC、线程握手和 AppCDS](#jdk-10-topic-2)
    - [小 API 与容器中的 CPU、堆预算](#jdk-10-changes-1)
  - [第 4 章　JDK 11（LTS）｜标准 HTTP 客户端与运行时诊断](#jdk-11)
    - [HttpClient 与常用文本操作](#jdk-11-topic-1)
    - [一次请求有两条失败路径](#jdk-11-topic-2)
    - [JFR、ZGC 与 Epsilon](#jdk-11-topic-3)
    - [字节码新增的两个能力](#jdk-11-changes-1)
    - [Predicate.not 让反向条件保留方法引用](#jdk-11-changes-2)
  - [第 5 章　JDK 12｜表达式开始进入 switch，GC 进一步细化](#jdk-12)
    - [switch 表达式的第一次预览](#jdk-12-topic-1)
    - [Shenandoah 与 G1 的两类成本](#jdk-12-topic-2)
    - [在日志里区分“回收完成”和“内存交还”](#jdk-12-topic-3)
    - [一次遍历同时得到两个统计值](#jdk-12-changes-1)
- [第二篇　表达式、数据建模与运行时边界](#part2)
  - [第 6 章　JDK 13｜从分支取值，并复用启动工作](#jdk-13)
    - [用 Path 打开 ZIP 文件系统](#jdk-13-changes-1)
  - [第 7 章　JDK 14｜选择结果、描述数据与定位失败](#jdk-14)
    - [@Serial 用于标记序列化约定](#jdk-14-changes-1)
    - [箭头标签和表达式可以分别使用](#jdk-14-changes-2)
  - [第 8 章　JDK 15｜文本块定型，低停顿收集器转正](#jdk-15)
    - [文本块第二轮能力落地与 CharSequence.isEmpty](#jdk-15-changes-1)
  - [第 9 章　JDK 16｜记录类、流作用域与本地通信](#jdk-16)
    - [记录类的约束是设计的一部分](#jdk-16-topic-1)
    - [工具、系统接口与 JVM](#jdk-16-topic-2)
    - [mapMulti 让一个输入发出零个或多个结果](#jdk-16-changes-1)
  - [第 10 章　JDK 17（LTS）｜封闭类型层次，收紧 JDK 内部访问](#jdk-17)
    - [在迁移中定位访问失败的库](#jdk-17-topic-1)
    - [把字节序列显示成十六进制](#jdk-17-changes-1)
- [第三篇　从预览到虚拟线程与原生互操作](#part3)
  - [第 11 章　JDK 18｜统一文本默认值，整理基础设施](#jdk-18)
    - [UTF-8 成为默认字符集](#jdk-18-topic-1)
    - [服务与诊断](#jdk-18-topic-2)
    - [Javadoc 代码片段和旧版本文档的区别](#jdk-18-changes-1)
  - [第 12 章　JDK 19｜虚拟线程与结构化并发首次同台](#jdk-19)
    - [平台线程在等待什么，载体又在等什么](#jdk-19-topic-1)
    - [线程等待用 Duration 表达，集合容量用元素个数表达](#jdk-19-changes-1)
  - [第 13 章　JDK 20｜为并发调用链传递有界上下文](#jdk-20)
    - [正则匹配快照也可按名称取组](#jdk-20-changes-1)
  - [第 14 章　JDK 21（LTS）｜虚拟线程与数据模式正式可用](#jdk-21)
    - [以任务为单位创建虚拟线程](#jdk-21-topic-1)
    - [给线程和下游分别做容量账](#jdk-21-topic-2)
    - [从类型检查到解构和穷尽分派](#jdk-21-topic-3)
    - [序列集合、分代 ZGC 与预览分支](#jdk-21-topic-4)
    - [为什么只回收年轻对象仍要记住老对象](#jdk-21-topic-5)
    - [有序 Map 的反向视图和端点操作](#jdk-21-changes-1)
  - [第 15 章　JDK 22｜FFM、未命名变量与多文件启动](#jdk-22)
    - [外部函数与内存 API（FFM）](#ffm)
    - [把 C 签名、内存范围与资源所有权对齐](#jdk-22-topic-2)
    - [从 JNI 包装层迁到 FFM 时，边界在哪里](#jdk-22-topic-3)
    - [未命名变量、多文件启动与 GC](#jdk-22-topic-4)
    - [未命名变量能省略什么，ListFormat 能表达什么](#jdk-22-changes-1)
- [第四篇　运行时完整性、启动优化与默认值演进](#part4)
  - [第 16 章　JDK 23｜从预览反馈修正设计](#jdk-23)
    - [基本类型模式、模块导入与文档](#jdk-23-topic-1)
    - [分代回收与撤回项](#jdk-23-topic-2)
    - [Instant.until 和目录监听的溢出行为](#jdk-23-changes-1)
  - [第 17 章　JDK 24｜字节码、流水线和虚拟线程的生产用法](#jdk-24)
    - [Class-File API](#jdk-24-topic-1)
    - [Stream Gatherers](#jdk-24-topic-2)
    - [选 Collector 还是 Gatherer，先看结果何时可交付](#jdk-24-topic-3)
    - [synchronized 如何与载体线程解耦](#jdk-24-topic-4)
    - [热启动、加密与完整性](#jdk-24-topic-5)
    - [Process.waitFor(Duration) 与虚拟线程调度诊断](#jdk-24-changes-1)
    - [用计数观察 Gatherer 的下游短路](#jdk-24-changes-2)
  - [第 18 章　JDK 25（LTS）｜减少启动样板，明确上下文边界](#jdk-25)
    - [入口、导入与构造器](#jdk-25-topic-1)
    - [ScopedValue 的动态作用域](#jdk-25-topic-2)
    - [运行时与预览](#jdk-25-topic-3)
    - [小程序 I/O 与 ZIP 资源关闭](#jdk-25-changes-1)
  - [第 19 章　JDK 26｜HTTP/3 与运行时完整性](#jdk-26)
    - [HttpClient 增加 HTTP/3](#jdk-26-topic-1)
    - [G1 与 AOT 对象缓存](#jdk-26-topic-2)
    - [final 字段、Applet 与试用 API](#jdk-26-topic-3)
    - [Process 可用 try-with-resources，Comparator 可直接选最值](#jdk-26-changes-1)
  - [第 20 章　JDK 27｜默认堆布局、后量子握手与诊断脱敏](#jdk-27)
    - [G1 和紧凑对象头成为更广泛的默认配置](#jdk-27-topic-1)
    - [用对照实验理解默认值变化](#jdk-27-topic-2)
    - [TLS 1.3 混合密钥交换](#jdk-27-topic-3)
    - [JFR 进程内脱敏](#jdk-27-topic-4)
    - [继续试用的五项能力](#jdk-27-topic-5)
    - [诊断生效的安全属性，清点两项移除](#jdk-27-changes-1)
- [跨版本演进索引](#tracks)
- [示例验证记录](#verification)

<a id="readme"></a>

## 阅读约定与核对口径

同一个版本号可能指 Java SE 规范，也可能指某个发行商的 JDK。`record` 属于语言，`HttpClient` 属于标准库，G1 的选择属于 HotSpot，LTS 属于供应商的支持策略。判断升级是否改变行为，先定位层次。源码、类文件与运行时还各有独立边界：在新 JDK 上运行旧程序、用新编译器为旧版本生成类文件，以及把代码改成新语法，是三件分别验证的事。

预览（Preview）有对应主版本的编译与运行要求。以 JDK 21 为例，常规流程是 `javac --enable-preview --release 21 Demo.java`、`java --enable-preview Demo`。用匹配版本的工具重编译再迁移。孵化（Incubator）通常通过 `--add-modules` 加入对应模块，如 `jdk.incubator.vector`。HotSpot 实验特性可能需要 `-XX:+UnlockExperimentalVMOptions`，具体以当版 JEP 为准。预览转正后应重新编译并移除只为该项预览加入的选项。

文中的代码段默认是对应章版本的方法体或类型声明片段，使用的标准库类型按正文给出的包导入。标为完整实验的示例另给文件、命令和预期。日志和启动选项以 HotSpot 为前提。性能示例给的是观察方法，结果随负载、平台、配置和发行版变化。

核对以各版 Oracle 发布说明、Java SE API 与语言更新为主，以 JEP 追溯意图、阶段和适用范围。参考入口见 [Oracle JDK 发布说明索引](https://www.oracle.com/java/technologies/javase/jdk-relnotes-index.html)、[Java 语言变化总表](https://docs.oracle.com/en/java/javase/27/language/java-language-changes-summary.html)、[OpenJDK JEP 索引](https://openjdk.org/jeps/0)。本书开头的[核对记录](#audit)单列了容易误判的口径，避免把某个参数首次出现当成该机制已经默认启用。

<a id="audit"></a>

## 前稿核对记录

| 版本 | 核对后的说法 |
| --- | --- |
| 9、27 | JDK 9 在服务端机器配置默认选 G1，JDK 27 扩展到先前会自动选择 Serial 的环境。显式指定 GC 仍然有效。 |
| 10、17 | JDK 10 带来实验性的 Java 实现 JIT；JDK 17 移除的是 HotSpot 随附的实验编译器与 AOT 工具，JVMCI 接口仍在，外部 GraalVM 另有发布。 |
| 11 | ZGC 与 Epsilon 都属于实验项。Epsilon 只分配而不回收，用于试验和特定短任务。 |
| 12 | Shenandoah 进入 OpenJDK 源码，实验功能是否随某一发行包提供，要以该发行包为准。 |
| 16、17 | JDK 16 默认强封装，仍可用全局开关恢复部分旧行为；JDK 17 该开关失去放行效果，按模块和包精确授权仍可用。 |
| 18 | UTF-8 是默认字符集政策，控制台 I/O 有单独规则，显式字符集继续有效。 |
| 20 | 官方 7 个 JEP 都是试用项。这个计数针对 JEP，发布说明还记录了正式的小型 API 改动。 |
| 21、23、24 | 分代模式先作为 ZGC 的可选项出现，再成为 ZGC 默认模式，最后移除 ZGC 非分代模式。三次变化都发生在选用 ZGC 的前提下。 |
| 21–23 | 字符串模板两次预览后撤回。JDK 23 的改动还包括移除旧 JRE/COMPAT 区域数据。 |
| 24 | `synchronized` 的常规阻塞不再固定载体线程，仍可能遇到原生调用等原因造成的固定。JNI、FFM 原生访问策略和 Unsafe 内存访问策略是不同的开关。 |
| 25、27 | 紧凑对象头在 25 转为正式的可选功能，到 27 才默认启用。JDK 25 的分代 Shenandoah 同样要区分功能转正与默认模式。 |
| 26、27 | JDK 26 的 `final` 变更是深度反射写入的默认告警，JDK 27 的结构化并发仍为第七次预览。 |

<a id="part1"></a>

## 第一篇　从函数式接口到模块化部署

<a id="jdk-8"></a>8

### 第 1 章　JDK 8（LTS）｜把行为交给标准库

*发布月份 2014-03 · Oracle LTS*

<a id="jdk-8-topic-1"></a>

#### Lambda、方法引用与接口演进

排序、过滤、异步回调都需要把一段行为交给另一个方法。Java 8 让编译器根据目标接口推断 Lambda 表达式的参数类型。目标接口须是函数式接口（Functional Interface），例如只有一个逻辑抽象操作的 `Function`。例如把 `String::trim` 赋给 `java.util.function.Function<String, String>` 时，目标类型说明它接收字符串并返回字符串。方法引用适合已经有名字的操作，`s -> s.trim()` 则容易插入额外判断。捕获的局部变量必须是 final 或 effectively final，捕获一个列表引用也不会冻结列表内容。Lambda 中的 `this` 沿用外层对象语义。

接口的默认方法（Default Method）解决库升级问题。给旧接口增加一个可继承实现，可以让已有实现类继续工作。`Iterable.forEach` 便能用已有迭代能力提供默认实现。两个无继承关系的接口提供同签名默认实现时，类要解决冲突。接口静态方法则通过接口名调用，如 `Comparator.comparing(...)`。可重复注解适合为一个声明标注多个角色，例如两个 `@Role`。类型使用注解可写在 `List<@NonNull String>` 中，但 `@NonNull` 的检查取决于注解及工具链，单靠语法不会自动产生运行时校验。

<a id="jdk-8-topic-2"></a>

#### Stream、Optional、CompletableFuture 与日期时间

流（Stream）用流水线描述遍历。以下方法体使用 `java.util.Arrays`、`java.util.List` 和 `java.util.stream.Collectors`。

```java
List<String> labels = Arrays.asList(" A ", "", " B ")
    .stream()
    .map(String::trim)
    .filter(s -> !s.isEmpty())
    .collect(Collectors.toList());
```

结果是 `[A, B]`。`map` 和 `filter` 先构造阶段，终止操作 `collect` 才拉动数据。短路操作可能跳过后续元素，因此别依赖 `map` 内的副作用。并行流把输入分拆并归并，只有拆分、计算成本与归并方式合适时才可能获益。归并规则必须允许重组，数据库查询一类阻塞工作还会受连接数约束。

`Optional` 把“查找可能没有结果”放进返回类型。`findUser(id).orElseGet(this::guest)` 只在空时调用 `guest`，`orElse(guest())` 会先求值。`CompletableFuture` 把依赖关系变成可组合的阶段。`loadId().thenCompose(this::loadProfile)` 让返回 Future 的查询展平，`thenApply` 则保留嵌套结果。指定线程池、超时及异常恢复策略依然属于调用方的设计，普通续接也没有“总是在新线程执行”的保证。

`java.time` 将时间线上的瞬间（`Instant`）、无时区的本地日期时间（`LocalDateTime`）和带区域规则的日期时间（`ZonedDateTime`）分开。例：`LocalDate.of(2024, 3, 10).atStartOfDay(ZoneId.of("America/New_York"))` 为纽约当地日期建立起点。按当地日历加一天与按时间线加 24 小时，在夏令时切换附近可能落在不同钟点。Base64 则把二进制变为文本，`Base64.getEncoder().encodeToString(bytes)` 便于传输，接收方可直接解码，保密需另有加密层。

<a id="jdk-8-topic-3"></a>

#### 看一次短路查找怎样运行

设输入是 ["  ", "alice", "bob"]，目标是找到第一个有效名字。命令式写法会在循环里去空格、判断空串、遇到结果就退出。用流写时，把这三个职责分别交给 `map`、`filter` 和 `findFirst`。下面保存为 `PipelineDemo.java`。源码兼容 Java 8，可在 JDK 8 用 `javac PipelineDemo.java` 后执行 `java PipelineDemo`，也可在 JDK 11 及以上直接执行 `java PipelineDemo.java`。

```java
import java.util.Arrays;

class PipelineDemo {
    public static void main(String[] args) {
        String name = Arrays.asList("  ", "alice", "bob").stream()
            .map(s -> {
                System.out.println("trim [" + s + "]");
                return s.trim();
            })
            .filter(s -> !s.isEmpty())
            .findFirst()
            .orElse("guest");
        System.out.println(name);
    }
}
```

第一条输入经过 `map` 得到空串，在 `filter` 被挡下。第二条一路通过，`findFirst` 已经能给出答案，第三条不会打印。这也解释了两个常见现象。仅构造流水线时不会出现打印。把 `findFirst` 换为 `collect` 时，本例需要处理三条记录。再在过滤前插入 `sorted`，即使只取第一条，排序通常也需要先收齐输入。选用 Stream 时，要分辨哪些操作逐条传递，哪些阶段需要保存或看完输入。上面打印是为了观察顺序流，业务逻辑应把对外写操作放在明确的消费边界。

异步流水线有另一条重要边界。假设 `loadId()` 返回 `CompletableFuture<Long>`，`loadProfile(long)` 返回 `CompletableFuture<Profile>`。`thenApply(this::loadProfile)` 外层完成表示“第二个查询已经发起并交出了它的 Future”，所以调用者仍要等内层。`thenCompose(this::loadProfile)` 的返回值直到资料查询也完成才给出结果。若首次查询失败，依赖它的第二次查询不会执行。可以把第二次查询改成失败，观察最终 Future 的异常来源。这个练习也能解释为什么在回调里直接 `join()` 看似同样能拿结果，却可能占住负责调度后续任务的线程。

<a id="jdk-8-topic-4"></a>

#### HotSpot 与工具

JEP 122 移除永久代（Permanent Generation），类元数据转移到本地内存管理的元空间（Metaspace）。如果插件反复重载却持续持有旧 ClassLoader，类仍无法卸载，元空间也会增长。遇到这个症状时同时查类加载器引用和本地内存预算，单调 Java 堆上限无法解释全部进程内存。Nashorn 可以经 `jjs` 试跑 JavaScript，`jdeps app.jar` 可以从字节码看静态依赖，反射拼出的类名则需要结合运行时验证。

<a id="jdk-8-changes-1"></a>

#### 类型注解、参数名与 Map 默认方法

Java 7 的注解主要描述声明。Java 8 扩大到类型使用位置，例如 `List<@NonNull String>` 可以表达元素约束，`@NonNull List<String>` 可以表达列表引用约束，具体含义由注解类型及检查工具定义。给同一个方法标两次 `@Role` 时，可以让 `Role` 通过 `@Repeatable(Roles.class)` 声明容器，再用 `getAnnotationsByType(Role.class)` 读取。只调用 `getAnnotation(Role.class)` 无法可靠取得所有重复项。定义、运行时保留策略和读取方式三者要配套。

反射框架以前经常只能看到 `arg0`、`arg1`。使用 `javac -parameters Account.java` 后，`Executable.getParameters()` 可以取得 class 文件中保存的参数名。运行时可检查 `isNamePresent()`，因为依赖可能在没加这个开关的条件下构建。把参数名当 JSON 字段名还意味着重命名会改变协议，公开接口要明确这种约束。

`Map.computeIfAbsent` 适合按键懒创建分组，`groups.computeIfAbsent("cn", key -> new ArrayList<>()).add(order)` 把“检查、创建、放入”表达为一次操作。映射函数返回 `null` 时不会建立映射。普通 `HashMap` 仍不能并发更新，换成 `ConcurrentHashMap` 也仅能保护映射操作，后面那个 `ArrayList.add` 需要自己的并发策略。对于计数，`counts.merge("cn", 1, Integer::sum)` 会在无值时放入 1，已有值时合并。

官方依据：[What's New in JDK 8](https://www.oracle.com/java/technologies/javase/8-whats-new.html)、[Java SE 8 API](https://docs.oracle.com/javase/8/docs/api/)、[JEP 122](https://openjdk.org/jeps/122)。 补充依据：[Java 8 语言增强](https://docs.oracle.com/javase/8/docs/technotes/guides/language/enhancements.html)、[Java 8 Map](https://docs.oracle.com/javase/8/docs/api/java/util/Map.html)。

<a id="jdk-9"></a>9

### 第 2 章　JDK 9｜模块边界进入编译和运行

*发布月份 2017-09*

<a id="jdk-9-topic-1"></a>

#### JPMS、模块映像与兼容编译

类路径按类名查找，库缺失常到实际执行某段路径时才暴露。Java 平台模块系统（Java Platform Module System，JPMS）增加可解析的依赖图。例如在 `module-info.java` 写 `module com.example.app { requires java.logging; }`，就把日志模块声明为依赖。编译器和运行时先解析依赖，再检查包是否导出。库可以在自己的 `module-info.java` 中写 `exports com.example.api;`，让其他模块使用该包的公开类型。框架若需深反射进入字段，还涉及 `opens`。把包导出和开放给反射是两个独立决策。

`jlink --add-modules java.base,java.logging --output image` 生成定制运行时，适合与应用一起部署。应用后来用到新模块时需要重建或扩大映像。多版本 JAR 允许将适用于新版本的类放在 `META-INF/versions/9/`，同一 API 的旧实现留在根目录，须设置 `Multi-Release: true`。`javac --release 8` 同时约束源码、字节码与可见平台 API，单独设置 `-target` 仍可能误引用运行环境没有的方法。JShell 适合快速尝试表达式，脚本化构建和打包另用常规工具。

接口私有方法可为多个默认方法复用逻辑，调用方看不到内部辅助方法。已有资源可写成 `try (input) { ... }`，前提是 `input` 为 final 或 effectively final，退出仍按资源管理规则关闭。

<a id="jdk-9-topic-2"></a>

#### 用三个阶段定位模块报错

假设客户端模块 `app` 调用 `lib` 的 `api.Parser`。代码能否链接，先看 `app` 是否读取 `lib`，再看 `lib` 是否导出 `api`。例如 `app` 声明 `requires lib;`、`lib` 声明 `exports api;`。如果 `Parser` 公开签名里还暴露 `model` 模块的类型，`lib` 可在确实打算把依赖纳入公共 API 时用 `requires transitive model;`，让读取 `lib` 的模块也读取 `model`。对只在 `Parser` 实现内部使用的依赖，普通 `requires` 足够。

然后考虑框架的操作。调用公开的 `Parser.parse` 通过了前两道边界。若框架要反射写入 `api.Parser` 的私有字段，还要给框架开放包，例如 `opens api to framework;`。删除 `opens` 后，公开调用仍能工作，深反射会在运行时遇到访问限制。删除 `exports` 则会让客户端普通源码的导入先失败。报错位置因此能区分“依赖没解析”“包未导出”“深反射未获准”三个阶段。第 10 章用这三个阶段分析升级时常见的反射异常。

用四个源文件复现依赖和导出。把下面的源码分别保存到注释标示的路径。两个 `module-info.java` 分属不同模块。

```java
// src/lib/module-info.java
module lib { exports api; }
```

```java
// src/lib/api/Parser.java
package api;
public class Parser {
    public static int parse(String value) {
        return Integer.parseInt(value);
    }
}
```

```java
// src/app/module-info.java
module app { requires lib; }
```

```java
// src/app/demo/Main.java
package demo;
import api.Parser;

public class Main {
    public static void main(String[] args) {
        System.out.println(Parser.parse("42"));
    }
}
```

在项目目录下用 JDK 9 或更高版本执行以下命令，预期输出 `42`。

```bash
javac -d out --module-source-path src -m lib,app
java --module-path out -m app/demo.Main
```

以下两轮改动都先删除本实验生成的 `out` 目录，再重新编译，避免读到上一次留下的类文件。第一轮只去掉 `requires lib;`，预期客户端不能读取该依赖。第二轮恢复 `requires`，改为去掉 `exports api;`，预期客户端不能访问该包。这样可从编译诊断确认读取关系和导出是两个条件。若想模拟反射边界，可把 `Parser` 的私有字段加入实验，再让客户端尝试 `trySetAccessible()`，仅添加定向 `opens api to app;` 并观察返回值如何改变。

<a id="jdk-9-topic-3"></a>

#### 不可修改集合、进程与内存访问

`List.of("a", "b")` 方便构造小型不可修改列表，`Set.of("a", "a")` 抛出异常，`Map.of("a", 1, "a", 2)` 同样拒绝重复键。工厂拒绝 `null`，内部元素仍可以是可变对象。`Map.of` 的迭代顺序不适合写入跨进程协议。

`ProcessHandle.current().pid()` 取得当前 PID，`children()` 可观察子进程；查询时子进程可能已退出。`StackWalker.getInstance().walk(frames -> frames.limit(3).count())` 只消费所需的栈帧，流的有效范围在回调内。`VarHandle` 把字段或数组元素的访问与内存顺序一起表达，例如生产者以 release 写就绪位，消费者以 acquire 读并看到写入后，可观察发布之前的关联写入。普通读写和原子复合更新应按协议选择，单靠把变量改用 VarHandle 访问不会使跨字段不变量自动成立。

`Flow` 为发布者、订阅者和订阅关系建立标准接口。订阅者 `request(1)` 后才获得相应需求额度，业务线程、缓冲上限和异常传播仍取决于具体实现。HTTP 客户端本版作为孵化模块提供，到 JDK 11 才成为 `java.net.http`。

<a id="jdk-9-topic-4"></a>

#### G1 与 Compact Strings

G1 把堆分成区域，通过预测回收成本挑选一组区域处理，目标是约束停顿。JDK 9 在原先符合服务端机器条件的配置默认选 G1，可用 `java -Xlog:gc -version` 看实际收集器。显式选其他 GC 仍然有效。紧凑字符串（Compact Strings）把能用 Latin-1 表示的字符串存为单字节元素，其他用 UTF-16 表示，节省常见西文数据的空间。`String.length()` 仍按 UTF-16 代码单元计算，一个补充字符仍可能占两个单位。

<a id="jdk-9-changes-1"></a>

#### 小语法变化与 Optional 的后续操作

Java 7 的资源声明通常写成 `try (InputStream in = open())`。Java 9 允许使用已经声明且 effectively final 的变量。以下方法体片段可放在声明了 `throws IOException` 的方法中。

```java
InputStream in = Files.newInputStream(path);
try (in) {
    System.out.println(in.read());
}
```

`try (in)` 只省略重新声明，退出时仍会关闭该资源。若上层把流作为“借用”参数传入，关闭责任需要另行约定。类似的小语法改进还有匿名类的菱形语法，例如 `new ArrayList<String>() {}` 可以在类型可推断时写成 `new ArrayList<>() {}`。使用菱形的匿名类新增非私有成员方法还受覆盖规则限制。单独的 `_` 从本版起成为关键字，旧的 `int _ = 1;` 需要改名。到 JDK 22，`_` 才在特定位置获得未命名绑定的新用途。

`Optional.stream()` 将空值映射为空流、存在值映射为单元素流。给定 `Stream<Optional<User>> results`，`results.flatMap(Optional::stream)` 直接取得所有查到的用户，省去先过滤再 `get()`。当所有结果都为空时，下游收到空流。如果“查无此人”需要独立审计，压平前先保留该状态。

<a id="jdk-9-changes-2"></a>

#### takeWhile、dropWhile 和 filter 的分工

对有序数据，`takeWhile` 读取满足条件的最长开头，`dropWhile` 丢弃这个开头。输入 `[1, 2, 0, 3]`，条件 `n > 0` 时，`takeWhile` 给出 `[1, 2]`，`dropWhile` 给出 `[0, 3]`。`filter` 则会检查每项，给出 `[1, 2, 3]`。若处理带头部的日志，`dropWhile` 适合在遇到第一条正文时结束跳过。若要删除任意位置的注释，应使用过滤。对无遇见顺序的流，不应依赖“开头”这个位置含义。有序并行时，判断最长前缀也可能增加协调成本。

官方依据：[JDK 9 GA 发布说明](https://www.oracle.com/java/technologies/javase/9-relnotes.html)、[Java SE 9 API](https://docs.oracle.com/javase/9/docs/api/overview-summary.html)、[JEP 261](https://openjdk.org/jeps/261)、[JEP 248](https://openjdk.org/jeps/248)、[JEP 254](https://openjdk.org/jeps/254)。 补充依据：[JEP 213](https://openjdk.org/jeps/213)、[Java 9 Optional](https://docs.oracle.com/javase/9/docs/api/java/util/Optional.html)、[Java 9 Stream](https://docs.oracle.com/javase/9/docs/api/java/util/stream/Stream.html)。

<a id="jdk-10"></a>10

### 第 3 章　JDK 10｜省掉局部类型重复，减少运行时协调成本

*发布月份 2018-03*

<a id="jdk-10-topic-1"></a>

#### 局部变量类型推断与集合快照

`var names = List.of("Ada");` 让编译器从初始化表达式推出 `List<String>`。变量的类型在编译时确定，随后无法赋成整数。`var x = null` 缺少可推断的类型，裸 Lambda 也缺少目标接口。`var map = new HashMap<>()` 常推成 `HashMap<Object, Object>`，因为左侧没有约束泛型实参。接口边界仍用显式参数与返回类型，推断在方法内部才最有价值。

`List.copyOf(source)` 得到不可修改的集合，后续修改源集合的元素集合不会反映在结果中。元素本身依旧共享引用。`Set.copyOf` 遇到重复元素保留其中一个，`Set.of` 则拒绝重复。`stream.collect(Collectors.toUnmodifiableList())` 在归并后交付不可修改列表，并拒绝 `null`。使用前应决定数据空值是要清洗、保留还是拒绝。

`var` 还会影响读者能从调用点看见的约束。`List<String> values = new ArrayList<>();` 的变量可接收任何 `List<String>` 实现，替换为 `var values = new ArrayList<String>();` 后，局部变量推断为 `ArrayList<String>`，再赋值一个 `LinkedList<String>` 会编译失败。如果代码有意让实现可替换，显式接口类型保存了这项设计。反过来，`var text = Files.readString(path)` 里返回类型清楚，适合保留推断，但该 API 从 JDK 11 才有。这里正好可以区分“语法支持从 10 开始”和“某个方法要到 11 才存在”。

<a id="jdk-10-topic-2"></a>

#### Full GC、线程握手和 AppCDS

G1 的 Full GC 后备路径改为并行，避免紧急全堆整理只有单个工作线程。并行的是停顿期间的工作，业务线程仍需等暂停结束。把升级前后的 `Pause Full` 次数和耗时分开统计，可以区分“更少触发”与“每次更短”。

线程局部握手（Thread-Local Handshakes）让部分 VM 操作在目标线程进入合适位置时执行回调，减少为这类操作统一停止所有线程的需要。采集特定线程状态可以受益，全堆操作仍可能需要全局安全点。AppCDS 扩展类数据共享到应用类，让重复启动相似类路径的 JVM 复用归档的类数据。可用类加载日志观察类来源，归档与运行时或类路径不匹配时需要重建。它解决启动阶段的加载工作，业务对象状态仍由应用建立。

实验性的 Graal JIT（JEP 317）可在支持的 HotSpot 上用 JVMCI 接入 Java 编写的编译器，适合用相同负载比较编译和预热。它属于该时期的实验分发，不能由此推断所有 JDK 都内置 Graal。JNI 头文件从 `javah` 改用 `javac -h out Native.java`，例如让构建系统编译时同步生成头文件。现有 C 实现仍需按声明维护 JNI 签名。

<a id="jdk-10-changes-1"></a>

#### 小 API 与容器中的 CPU、堆预算

`Optional.orElseThrow()` 增加无参数重载，适合缺值即失败的内部路径。`findAccount(id).orElseThrow()` 缺值时抛 `NoSuchElementException`。如果调用边界需要业务错误码，继续使用带异常工厂的重载，例如 `orElseThrow(() -> new UnknownAccount(id))`。

Linux 容器感知让 HotSpot 根据容器约束估计可用内存和处理器。例如在容器限制 1 GiB 内存、2 个 CPU 时，应用可对照 `Runtime.getRuntime().availableProcessors()` 和 `java -XshowSettings:vm -version` 的结果。按百分比计算堆上限时，线程栈、直接内存、元空间和 GC 本地结构也会占预算。进程总占用达到容器限制时，即使 Java 堆尚未用满，进程仍可能被系统终止。旧 JDK 是否识别特定 cgroup 版本，需要按发行版与补丁版本检查。

官方依据：[JDK 10 发布说明](https://www.oracle.com/java/technologies/javase/10-relnotes.html)、[Java SE 10 API](https://docs.oracle.com/javase/10/docs/api/overview-summary.html)、[JEP 286](https://openjdk.org/jeps/286)、[JEP 310](https://openjdk.org/jeps/310)、[JEP 307](https://openjdk.org/jeps/307)、[JEP 312](https://openjdk.org/jeps/312)、[JEP 317](https://openjdk.org/jeps/317)。 补充依据：[JDK 10 GA 详细发布说明](https://www.oracle.com/java/technologies/javase/10-relnote-issues.html)、[Java 10 Optional](https://docs.oracle.com/javase/10/docs/api/java/util/Optional.html)。

<a id="jdk-11"></a>11

### 第 4 章　JDK 11（LTS）｜标准 HTTP 客户端与运行时诊断

*发布月份 2018-09 · Oracle LTS*

<a id="jdk-11-topic-1"></a>

#### HttpClient 与常用文本操作

`java.net.http.HttpClient` 可在多次请求中复用。用 `HttpRequest.newBuilder(URI.create("https://example.com/")).GET().build()` 构造请求，再用 `client.send(request, HttpResponse.BodyHandlers.ofString())` 读取字符串响应。异步方法 `sendAsync` 返回 `CompletableFuture`，调用方应分别处理网络异常和 HTTP 失败状态，例如 404 仍可能是正常收到的响应。HTTP/2 需要和对端协商，WebSocket 有独立的构建接口。TLS 1.3 加入 JSSE，协商结果由双方支持和策略共同决定，协议升级无法替代证书验证。

`String.strip()` 按 Java 的 Unicode 空白规则处理两端，`isBlank()` 对空串及仅含该规则空白的字符串返回 true。`lines()` 适合逐行处理文本，`"ha".repeat(3)` 生成 `hahaha`。`Files.readString(path)` 默认按 UTF-8 将整个文件读入字符串，面向大文件可改为逐行消费，并管理读取器生命周期。

Lambda 参数可写 `(@SomeAnnotation var x, var y) -> x + y`，前提是注解允许出现在对应位置。多个参数的声明风格应一致。`java Hello.java` 走单文件源码启动流程，适合小实验，复杂工程的依赖、测试和产物仍由构建流程负责。

<a id="jdk-11-topic-2"></a>

#### 一次请求有两条失败路径

设服务返回 HTTP 503。连接、TLS、协议解析都可能成功，`send` 能交回响应，失败在应用协议层，由 `statusCode()` 判定。若 DNS 无法解析、连接断开或响应超时，调用可能抛异常，程序拿不到正常响应。一个可靠客户端会分别记录异常类型和状态码，然后按方法是否幂等、请求体是否可重放以及剩余超时决定是否重试。给 `connectTimeout` 赋值只约束建立新连接的相应环节，逐请求的超时另在 `HttpRequest.Builder.timeout` 设置。二者都不能替代业务级总时间预算。

排查慢请求时，先用上述区分知道自己在等什么，再用 JFR 将同一时段的 GC、执行采样、锁或 I/O 事件放在一起看。只看到一条长 GC 事件与一个长请求发生在同一分钟，还不足以建立因果。对齐请求起止与事件持续时间，再比较一批快、慢请求，才有机会区分共同停顿和单连接卡住。这个方法也说明为什么 JFR 与低延迟 GC 虽同属第 4 章，却分别回答“如何取证”和“怎样减少停顿”。

<a id="jdk-11-topic-3"></a>

#### JFR、ZGC 与 Epsilon

Java 飞行记录器（Java Flight Recorder，JFR）把分配、锁、执行采样等 JVM 事件写入记录。可用 `java -XX:StartFlightRecording=filename=run.jfr,duration=30s -jar app.jar` 录一段持续运行的进程。读取事件时按时间窗对齐 GC 与请求抖动，采样事件和精确计数要分别解读。

ZGC 在这一版以实验功能交付，用并发工作减少停顿，HotSpot 的可用平台与参数要按当版检查。实验性 Epsilon 只分配且不会回收，适合观察没有回收干扰时的分配开销，例如短时基准加 `-XX:+UnlockExperimentalVMOptions -XX:+UseEpsilonGC`。堆耗尽照样失败。升级另要处理 JAXB、JAX-WS、CORBA 等模块的移除。以 JAXB 为例，旧程序可能需要添加对应 API 和实现依赖。旧 `javax` 与后续 `jakarta` 名称的选择由依赖生态决定。

<a id="jdk-11-changes-1"></a>

#### 字节码新增的两个能力

巢式访问控制（Nest-Based Access Control）允许同一 nest 的类直接访问彼此的私有成员。源码里的外层类与嵌套类早已允许互访，旧编译器常通过生成合成桥接方法实现。可以用两个目标版本编译 `class Outer { private int value; class Inner { int read() { return value; } } }`，分别用 `javap -p -v` 检查外层及内部类，观察旧目标中的合成访问方法和新目标中的 `NestHost` / `NestMembers` 属性。它不会开放任意同包类的私有字段。字节码改写器移动或重命名类时，需要维持宿主与成员的对应关系。

动态常量（Dynamic Constants，`CONSTANT_Dynamic`）则让类文件用引导方法解析常量。字节码生成器可用 `ldc` 引用一个需要按运行时上下文初始化的常量，并让 JVM 在解析该常量时调用引导逻辑。这比在每个类中自行维护一套懒加载字段更容易表达链接语义。Java 源码中的 `static final` 有自己的规则，写下这个声明不会自动生成动态常量。支持到旧版类文件的工具还需准备旧目标的生成方式。

<a id="jdk-11-changes-2"></a>

#### Predicate.not 让反向条件保留方法引用

想过滤掉空白行，JDK 11 可以用 `lines.filter(Predicate.not(String::isBlank))`。旧写法 `lines.filter(line -> !line.isBlank())` 也很清楚。`Predicate.not` 的实际用途是把现有谓词反转后继续组合，避免为了加一个否定就拆开一套可复用条件。若输入里有 `null`，反转谓词不会补上空值策略。比如 `String::isBlank` 仍会在空引用上失败，应该先明确要丢弃空值还是报错。

官方依据：[JDK 11 GA 发布说明](https://www.oracle.com/java/technologies/javase/11-relnote-issues.html)、[Java SE 11 API](https://docs.oracle.com/en/java/javase/11/docs/api/index.html)、[JEP 321](https://openjdk.org/jeps/321)、[JEP 328](https://openjdk.org/jeps/328)、[JEP 333](https://openjdk.org/jeps/333)、[JEP 318](https://openjdk.org/jeps/318)。 补充依据：[JEP 181](https://openjdk.org/jeps/181)、[JEP 309](https://openjdk.org/jeps/309)、[Java 11 Predicate](https://docs.oracle.com/en/java/javase/11/docs/api/java.base/java/util/function/Predicate.html)。

<a id="jdk-12"></a>12

### 第 5 章　JDK 12｜表达式开始进入 switch，GC 进一步细化

*发布月份 2019-03*

<a id="jdk-12-topic-1"></a>

#### switch 表达式的第一次预览

`switch` 在这里可产生值。`int n = switch (day) { case "Sat", "Sun" -> 0; default -> 1; };` 在匹配分支求值后赋给 `n`。箭头分支不会落入下一分支，表达式还须覆盖可能输入。JDK 12 的块分支用当时的 `break value;`，下一版改成 `yield value;`。复现旧源码应使用相应版本，最终语法见[第 7 章](#jdk-14)。

`java.lang.constant` 提供符号描述（Symbolic Descriptor）。例如 `ClassDesc.of("java.lang.String")` 可以先表示一个类名，随后在明确的查找上下文中解析，适用于字节码和常量工具。描述存在与目标类已加载是不同状态。`Collectors.teeing` 把每个输入交给两套下游收集器，最后用合并器组合结果，例如同时计算订单总额与件数。`String.indent(2)` 按行调整缩进并规范行终止，处理文件内容时要留意结果可能有尾部换行。

<a id="jdk-12-topic-2"></a>

#### Shenandoah 与 G1 的两类成本

实验性 Shenandoah（JEP 189）把对象转移等工作更多移到并发阶段，目标是降低停顿对堆规模的敏感性。实验时确认发行版是否包含该收集器，再用当版实验选项和 `-XX:+UseShenandoahGC`。并发回收会与应用争抢 CPU，也需要留出分配空间。

G1 的混合回收同时处理年轻区和部分老年代区。JEP 344 允许在预计时间不足时跳过可选部分，避免为了完成整组工作持续超出目标。JEP 346 针对空闲时很久没有 GC 的情况，通过周期性回收机会让空闲堆更及时归还系统。对一个长时间闲置的服务，观察已提交堆与实际 RSS 的趋势，并区分堆外内存。CDS 默认归档改善开箱启动条件，JDK 自身引入 JMH 微基准套件，业务基准仍应自己设计预热与测量。ARM 端口调整移除额外的 arm64 端口，保留统一后的 AArch64 实现路线。

<a id="jdk-12-topic-3"></a>

#### 在日志里区分“回收完成”和“内存交还”

假设容器里的服务接收一批大请求，Java 堆从 512 MiB 增到 2 GiB。请求结束后对象不可达，下一次回收释放的是 JVM 堆内部的空间。已经向 OS 提交的内存可能还在 JVM 手里，所以“堆内已用降下去”和“容器 RSS 随之下降”可以发生在不同时间。把堆已用、堆已提交、容器 RSS 画在同一时间轴上，才看得到 JEP 346 试图缩短的是哪一段等待。若设定最小堆为 2 GiB，保持这部分容量本来就是配置要求。

另一个独立问题出现在忙碌阶段。G1 的混合回收可按预计成本挑选可选的老年代区域，估计偏低时会超出目标。JEP 344 允许在一部分工作结束后重新看时间预算，从而放弃尚未开始的可选部分。暂停目标是调度依据，单次停顿仍可能超过目标。下一章的 ZGC 内存归还同样涉及“对象已回收”和“已提交内存已交还”的区分，但它用自己的机制，参数也不同。

<a id="jdk-12-changes-1"></a>

#### 一次遍历同时得到两个统计值

`Collectors.teeing` 的两个下游收集器各自看见每个元素，最后由合并器组合其结果。比如同时求总额与条数，以下 JDK 12 片段从同一流得到字符串 `30/2`。

```java
String stats = Stream.of(10, 20).collect(Collectors.teeing(
    Collectors.summingInt(Integer::intValue),
    Collectors.counting(),
    (sum, count) -> sum + "/" + count));
```

这个例子要导入 `Stream` 和 `Collectors`。如果两路做的是最小值和最大值，两路收集结果都可能为空，应让合并函数处理空输入。它将两个规约组合在一个终止操作中，实际仍要执行两种累积逻辑。若要对每个滑动窗口先产出统计值，再让下游继续处理，可看 JDK 24 的 Gatherers。

官方依据：[JDK 12 GA 发布说明](https://www.oracle.com/java/technologies/javase/12-relnote-issues.html)、[JEP 325](https://openjdk.org/jeps/325)、[JEP 189](https://openjdk.org/jeps/189)、[JEP 344](https://openjdk.org/jeps/344)、[JEP 346](https://openjdk.org/jeps/346)、[JEP 341](https://openjdk.org/jeps/341)、[JEP 230](https://openjdk.org/jeps/230)、[JEP 340](https://openjdk.org/jeps/340)。 补充依据：[Java 12 Collectors](https://docs.oracle.com/en/java/javase/12/docs/api/java.base/java/util/stream/Collectors.html)。

<a id="part2"></a>

## 第二篇　表达式、数据建模与运行时边界

<a id="jdk-13"></a>13

### 第 6 章　JDK 13｜从分支取值，并复用启动工作

*发布月份 2019-09*

JDK 12 借用了 `break` 返回块结果，但 `break` 在循环中的职责是跳出控制结构。第二次预览引入 `yield`，使源码能直接区分取值和控制流。例：`int cost = switch (mode) { case "fast" -> 1; default -> { int base = 2; yield base * 3; } };`。箭头后的单表达式直接给值，块里的计算走到 `yield` 时才交出结果。遇到无法计算的分支也可以抛异常。

文本块（Text Block）首次预览，用于 SQL、JSON 等多行文本。把 `"""` 置于开头、另起一行写正文并将结束分隔符单独放在下一行，通常会保留内容末尾换行。字符串仍然是 `String`，编译器会处理附带缩进与转义，嵌入调用参数还需按目标格式或 API 绑定。

动态 CDS 允许应用退出时生成归档。以 HotSpot 为例，先用 `java -XX:ArchiveClassesAtExit=app.jsa -cp app.jar Main` 做一次代表性启动，再用 `java -XX:SharedArchiveFile=app.jsa -cp app.jar Main` 复用。训练未加载的类不会凭空出现在归档。对 ZGC，JEP 351 允许把长期闲置的已提交内存归还操作系统，受最小堆约束，设置 `-Xms` 等于 `-Xmx` 时可归还的空间自然受限。传统 `Socket` 与 `ServerSocket` 改用更易维护的底层实现，代码仍走原有 API。对于依赖未公开行为的库，应在真实连接、超时和关闭场景复测。

归档是否有收益，还取决于训练时走过哪些代码。以只访问健康检查就退出的训练为例，主程序和 HTTP 框架可能进入归档，首次真实请求才加载的 JSON 编解码类没有这条机会。观察时可以先看两次运行的类加载日志，再测从启动到第一条真实业务响应，而非只测打印“已启动”的时间。把这两类指标分开，后面的 JDK 24 AOT 类加载与链接就有了可对照的基线。

<a id="jdk-13-changes-1"></a>

#### 用 Path 打开 ZIP 文件系统

当工具需要在 ZIP 内读取文件时，JDK 13 为 `FileSystems.newFileSystem` 增加基于 `Path` 与环境参数的重载。调用者可以直接把归档当文件系统读取，省去构造 `jar:` URI 的步骤。以下是方法体片段，假设 `archive` 指向现有 ZIP，内含 `config/app.properties`。

```java
try (FileSystem zip = FileSystems.newFileSystem(archive, Map.of())) {
    String text = Files.readString(zip.getPath("/config/app.properties"));
    System.out.println(text);
}
```

关闭 `zip` 后，不能再通过它的路径做读取。要把内容交给别的处理阶段，可以在关闭前读取成独立字符串或字节数组。需要修改归档时要考虑失败恢复，文件系统关闭成功也没有承诺业务级事务。

官方依据：[JDK 13 GA 发布说明](https://www.oracle.com/java/technologies/javase/13-relnote-issues.html)、[JEP 354](https://openjdk.org/jeps/354)、[JEP 355](https://openjdk.org/jeps/355)、[JEP 350](https://openjdk.org/jeps/350)、[JEP 351](https://openjdk.org/jeps/351)、[JEP 353](https://openjdk.org/jeps/353)。 补充依据：[Java 13 FileSystems](https://docs.oracle.com/en/java/javase/13/docs/api/java.base/java/nio/file/FileSystems.html)。

<a id="jdk-14"></a>14

### 第 7 章　JDK 14｜选择结果、描述数据与定位失败

*发布月份 2020-03*

`switch` 表达式转正。用 `return switch (priority) { case 0, 1 -> "urgent"; default -> "normal"; };` 可以把分支覆盖和结果类型交给编译器检查，适合将状态映射成结果。枚举上可写完所有常量分支，由编译器检查穷尽性。传统 `switch` 语句仍能使用冒号标签和贯穿行为，重构时先确认旧分支是否有意贯穿。

记录类（Record Class）与 `instanceof` 类型模式首次预览。`record Point(int x, int y) {}` 把构造参数、访问器和相等语义绑定到组件声明。`if (obj instanceof String s)` 让成功测试同时产生转换后的绑定。前者解决数据载体样板，后者解决测试和转换重复。它们的正式规则见[第 9 章](#jdk-16)。文本块第二次预览，增加与空白和行尾有关的转义能力，到下一章转正。

有帮助的空指针异常（Helpful NullPointerExceptions）从触发失败的字节码推断表达式位置。像 `order.customer().address().zip()` 这样的链路，VM 可能说明是 `customer()` 的返回值为空，节省逐段查找。在 JDK 14 用 `-XX:+ShowCodeDetailsInExceptionMessages` 启用。应用主动 `throw new NullPointerException(...)` 时，消息仍由应用决定。JFR 事件流则允许在运行时消费事件，例如 `RecordingStream` 注册 `jdk.GarbageCollection` 处理器后启动。事件流适合持续观察，处理器应控制开销。

在多路 NUMA Linux 主机，G1 可让年轻区分配更贴近线程所在节点，示例使用 `-XX:+UseNUMA` 并以吞吐和远端访存指标观测。ZGC 增加 macOS、Windows 端口时仍是实验性。CMS 收集器移除，应检查服务启动脚本中的 `UseConcMarkSweepGC`。Pack200 工具与 API 同时移除，旧分发流程要改用常规归档或其他传输方式。

外部内存访问 API 开始孵化，为有生命周期和边界约束的堆外访问探路。`jpackage` 也开始孵化，用于打出本平台可安装的应用。持久内存方向增加非易失映射模式，例如通过 `ExtendedMapMode.READ_WRITE_SYNC` 建立相应映射，前提是平台和存储支持，文件格式的一致性协议仍由应用设计。

表达式化也改变了如何验证规则表。比如把订单状态枚举映射为动作，逐一枚举现有状态、不写兜底 `default`，以后增加状态并重新编译，编译器会指出待处理的映射。若先写了一个把所有未知状态当成成功的 `default`，增加状态后可能悄悄改变业务行为。适合保留 `default` 的情况，是输入空间本来就开放，例如外部传来的任意字符串，并且确有清楚的未知值策略。第 14 章的模式匹配会把这种穷尽检查从枚举扩展到某些封闭类型层次。

<a id="jdk-14-changes-1"></a>

#### @Serial 用于标记序列化约定

Java 原生序列化识别一些固定名称和签名的成员。若把 `readObject(ObjectInputStream)` 写错，方法仍可能编译成功，但序列化框架不会按预期调用。JDK 14 加入 `java.io.Serial`，用来标记预期属于序列化协议的字段和方法，例如 `@Serial private static final long serialVersionUID = 1L;`。这个注解给编译器和工具提供检查线索。它不会使类自动成为 `Serializable`，也不保证改过的对象布局能读取历史数据。对既有序列化格式还要做旧数据兼容测试。

<a id="jdk-14-changes-2"></a>

#### 箭头标签和表达式可以分别使用

`case X -> action()` 既可以出现在返回值的 `switch` 表达式里，也可用于只执行副作用的 `switch` 语句。这里是本版可运行的完整示例 `RateDemo.java`。执行 `java RateDemo.java`，预期输出 `2`。

```java
class RateDemo {
    enum Plan { FREE, TEAM }
    static int quota(Plan plan, boolean trial) {
        return switch (plan) {
            case FREE -> 1;
            case TEAM -> {
                int base = 4;
                yield trial ? base / 2 : base;
            }
        };
    }
    public static void main(String[] args) {
        System.out.println(quota(Plan.TEAM, true));
    }
}
```

这里故意不写 `default`。增加 `ENTERPRISE` 枚举常量后再编译，编译器会指出漏掉一个结果分支。若只写 `switch` 语句做日志记录，传统枚举语句可跳过某些分支而不给值。是否必须穷尽，取决于 `switch` 的形式和版本规则，箭头本身只负责分支的写法与执行边界。

官方依据：[JDK 14 GA 发布说明](https://www.oracle.com/java/technologies/javase/14-relnote-issues.html)、[JEP 361](https://openjdk.org/jeps/361)、[JEP 358](https://openjdk.org/jeps/358)、[JEP 349](https://openjdk.org/jeps/349)、[JEP 345](https://openjdk.org/jeps/345)、[JEP 352](https://openjdk.org/jeps/352)、[JEP 370](https://openjdk.org/jeps/370)。 补充依据：[Java 14 Serial](https://docs.oracle.com/en/java/javase/14/docs/api/java.base/java/io/Serial.html)、[JEP 361](https://openjdk.org/jeps/361)。

<a id="jdk-15"></a>15

### 第 8 章　JDK 15｜文本块定型，低停顿收集器转正

*发布月份 2020-09*

文本块（JEP 378）适合在源码内保留多行文本的可读结构。

```java
String sql = """
    SELECT id, name
    FROM account
    WHERE status = ?
    """;
```

编译器移除附带缩进，并在这个写法下保留最后一个换行。调整结束分隔符的位置会改变缩进或行尾结果。`?` 仍由 `PreparedStatement` 绑定。文本块处理 Java 字符串字面量的书写，SQL 注入由绑定参数等措施处理。密封类首次预览，目的是允许作者声明可扩展的子类型集合。记录类和 `instanceof` 模式匹配进入第二次预览。

隐藏类（Hidden Classes）服务于动态生成代码的框架。可以用 `MethodHandles.Lookup.defineHiddenClass(bytes, true)` 定义一段由框架持有的实现，例如运行时适配器。此类不会像普通命名类那样供其他类通过名称直接链接，框架应持有所需查找对象或句柄。EdDSA 加入标准加密实现，`Signature.getInstance("Ed25519")` 可以对消息签名和验签，签名证明消息与密钥的关系，消息本身仍可读。

ZGC 与 Shenandoah 脱离实验阶段，支持范围按发行版确认。分别用 `-XX:+UseZGC`、`-XX:+UseShenandoahGC` 选用，并比较分配速率、尾延迟和 CPU；生产可用仍需要工作负载验证。偏向锁默认关闭并弃用相关选项，因为维护偏向机制的复杂度与收益随应用而异。传统 DatagramSocket API 更换底层实现，升级时用超时、广播和组播用例回归。外部内存 API 继续孵化，RMI Activation 标记为待移除。Nashorn 及 `jjs` 移除，`javax.script` 仍是脚本引擎 SPI。Solaris、SPARC 移植移除，相关部署需换支持该平台的发行策略或迁移。

文本块的边界适合用精确输出观察。把 `System.out.print(sql.replace("\n", "\\n"))` 放在上一段 SQL 后，可以看到末尾的字面 `\n`。保持 SQL 行不动，只把结束的 `"""` 移到最后一行查询末尾，再比较输出。写给人看的文本，两种都可能接受。拿字符串做快照、协议帧或哈希输入时，这一个字符就可能改变结果。源码的排版和实际输出字节之间，仍要经过缩进处理、换行处理和明确字符集编码三步。

<a id="jdk-15-changes-1"></a>

#### 文本块第二轮能力落地与 CharSequence.isEmpty

文本块转正后，可用行尾反斜杠连接物理行，用 `\s` 明确保留一个空格。以下例子打印 `<foo bar >`。可以移除最后的 `\s` 再试，结束分隔符的位置则让这段字符串没有尾换行。

```java
String value = """
    foo \
    bar\s""";
System.out.println("<" + value + ">");
```

`CharSequence.isEmpty()` 是另一个小改动。接收 `CharSequence` 的方法现在可以用 `seq.isEmpty()` 判断零长度，包括传入的 `StringBuilder`。空格序列长度仍大于零，需要判断业务意义上的“空白”时要用相应规则。给泛用接口写工具方法时，也不要为取得 `isEmpty()` 而先调用 `toString()` 制造额外字符串。

官方依据：[JDK 15 GA 发布说明](https://www.oracle.com/java/technologies/javase/15-relnote-issues.html)、[JEP 378](https://openjdk.org/jeps/378)、[JEP 371](https://openjdk.org/jeps/371)、[JEP 339](https://openjdk.org/jeps/339)、[JEP 374](https://openjdk.org/jeps/374)、[JEP 377](https://openjdk.org/jeps/377)、[JEP 379](https://openjdk.org/jeps/379)。 补充依据：[Java 15 CharSequence](https://docs.oracle.com/en/java/javase/15/docs/api/java.base/java/lang/CharSequence.html)、[JEP 378](https://openjdk.org/jeps/378)。

<a id="jdk-16"></a>16

### 第 9 章　JDK 16｜记录类、流作用域与本地通信

*发布月份 2021-03*

<a id="jdk-16-topic-1"></a>

#### 记录类的约束是设计的一部分

常见 DTO 需要构造器、只读访问器、`equals`、`hashCode` 和 `toString`。只要这些行为应当随组件一起变化，记录类就能从一个声明生成它们。以下示例假设导入 `java.util.List`。

```java
record Request(String id, List<String> tags) {
    Request {
        if (id.isBlank()) {
            throw new IllegalArgumentException("blank id");
        }
        tags = List.copyOf(tags);
    }
}
```

紧凑构造器运行时，`id` 和 `tags` 是参数。构造器末尾由编译器把参数赋给组件字段。这里先复制集合结构，调用者之后增删原列表不会改变记录。若组件里的元素本身可变，还需决定是否复制元素。访问器叫 `id()`，使用 Bean 命名约定的工具要验证其 record 支持。涉及共享、缓存或哈希键时，深层可变状态尤其值得检查。

`instanceof` 模式匹配通过控制流决定变量何时可用。`if (!(obj instanceof String s)) return;` 后续能使用 `s`，因为程序走到那里已经排除了匹配失败路径。`obj instanceof String s && !s.isEmpty()` 也成立，因为只有左边匹配成功才会求值右边。把 `&&` 改为 `||` 后，右边可能在失败路径执行，变量缺少绑定。`null` 不匹配此模式。

记录类的一处隐蔽问题出现在数组。`record Packet(byte[] bytes) {}` 会把收到的数组引用存下，并经 `bytes()` 交回。同内容的两个独立数组通常也不会因为放进 record 就按内容相等。试着把两个这样的 `Packet` 放进 `HashSet`，或在构造后改写原数组，便能看到数据承诺与默认组件语义之间的差距。需要值语义时，可以改成具有内容相等合同的不可修改表示。若坚持用数组，应同时设计构造与访问器的防御性复制，并明确 `equals` 和 `hashCode` 如何处理内容。

再看 Unix 域套接字。它让两个本机进程以套接字方式传输字节，可以把本机控制面暴露在受文件权限控制的地址下。连接建立后，一次 `read` 可能只拿到应用消息的一部分，也可能读到多条消息的拼接。仍要设计长度前缀或其他帧边界，并规定断开时如何处理残帧。JDK 16 新增的是本地传输地址族，应用消息协议继续由通信双方负责。

<a id="jdk-16-topic-2"></a>

#### 工具、系统接口与 JVM

`stream.toList()` 返回不可修改列表，`stream.collect(Collectors.toList())` 对结果可修改性没有契约保证。想明确要可变列表可使用 `Collectors.toCollection(ArrayList::new)`。`UnixDomainSocketAddress.of("/tmp/example.sock")` 可用于 `StandardProtocolFamily.UNIX` 的套接字通道，适合本机进程间通信。示例路径要处理已有文件、权限与关闭后的清理。

`jpackage --input lib --main-jar app.jar --name Demo --type app-image` 为已有 JAR 创建应用映像，安装包仍受构建平台、系统工具和打包配置约束。Vector API 首次孵化，外部链接器 API 首次孵化，外部内存 API 第三次孵化。两套外部 API 后续会合并，正式代码见[第 15 章](#jdk-22)。密封类第二次预览。

JEP 396 默认强封装 JDK 内部包，但当版还能用 `--illegal-access=permit` 恢复一部分历史行为。升级时用失败堆栈定位真实包，再决定更新依赖或按需开放。Elastic Metaspace 更及时归还空闲元空间，仍要等待相应类加载器可卸载。ZGC 将线程栈处理移到并发阶段，减少停顿中随线程数增长的工作。加入 Alpine Linux 和 Windows/AArch64 移植。对值类型风格类的同步会触发相关诊断，例如避免拿 `Integer.valueOf(1)` 当锁对象。

<a id="jdk-16-changes-1"></a>

#### mapMulti 让一个输入发出零个或多个结果

用 `flatMap` 表示一对多时，每个输入会交回一个流。对于只展开很少元素的操作，`mapMulti` 允许用回调直接向下游交付。以下 JDK 16 片段只接收实际为字符串的元素，结果是 `[a, b]`。

```java
List<String> names = Stream.of("a", 1, "b")
    .<String>mapMulti((value, out) -> {
        if (value instanceof String name) {
            out.accept(name);
        }
    })
    .toList();
```

这个例子同时使用本版正式的 `instanceof` 模式匹配。`out` 只在这次回调里使用，不能保存到异步任务稍后调用。编译器推断不出目标类型时，像示例一样给 `mapMulti` 指定类型实参。另一个语言细节是内部类允许声明静态成员，例如 `class Outer { class Inner { record Key(int id) {} } }`。嵌套记录类隐式静态，`Key` 不会随外部实例捕获 `Outer.this`。

官方依据：[JDK 16 GA 发布说明](https://www.oracle.com/java/technologies/javase/16-relnote-issues.html)、[Java SE 16 Stream](https://docs.oracle.com/en/java/javase/16/docs/api/java.base/java/util/stream/Stream.html)、[JEP 395](https://openjdk.org/jeps/395)、[JEP 394](https://openjdk.org/jeps/394)、[JEP 380](https://openjdk.org/jeps/380)、[JEP 396](https://openjdk.org/jeps/396)、[JEP 387](https://openjdk.org/jeps/387)。 补充依据：[Java 16 Stream](https://docs.oracle.com/en/java/javase/16/docs/api/java.base/java/util/stream/Stream.html)、[JEP 395](https://openjdk.org/jeps/395)。

<a id="jdk-17"></a>17

### 第 10 章　JDK 17（LTS）｜封闭类型层次，收紧 JDK 内部访问

*发布月份 2021-09 · Oracle LTS*

密封类（Sealed Classes）用于作者能枚举直接子类型的领域。例：`sealed interface Result permits Ok, Failed {}`，令 `record Ok(int code) implements Result {}` 和 `record Failed(String reason) implements Result {}` 成为两个结果。记录类隐式为 final。普通直接子类要明确选择 `final`、`sealed` 或 `non-sealed`。`non-sealed` 会在其分支重新开放扩展。子类型的位置也受同模块约束，未命名模块时受同包约束。

`switch` 模式匹配首次预览，使这种封闭类型层次可用于穷尽检查。模式守卫与某些 `null` 规则在预览期经历变化，正式示例见[第 14 章](#jdk-21)。严格浮点语义恢复为始终采用，`strictfp` 对现代 Java 表达式失去历史上的区分作用。旧 x87 平台的扩展精度历史与十进制精确性是两回事。计算价格仍需选择 `BigDecimal` 或整数最小货币单位。

JEP 403 移除全局的反射放行能力。看到 `InaccessibleObjectException` 时先定位栈中的第三方库和具体包。短期可以在确认确有必要的情况下用 `--add-opens java.base/java.lang=ALL-UNNAMED` 对指定包授权。`--add-exports` 面向访问包中公开类型的边界，深反射进入非公开成员通常要 `--add-opens`。升级该依赖可以消除对内部字段布局的绑定。

新增统一随机数接口 `RandomGenerator`。可用 `RandomGeneratorFactory.of("L64X128MixRandom").create(42L)` 选择带种子的算法。密钥和令牌仍需要 `SecureRandom`。Apple Silicon 获得原生 macOS 移植，Metal 渲染管线改善图形后端，JNI 库也需匹配体系结构。Vector API 与合并后的外部函数与内存 API 继续孵化。Applet API 与 Security Manager 标记为待移除，RMI Activation 移除，普通 RMI 仍可使用。JEP 410 移除随 HotSpot 提供的实验性 AOT/JIT 实现，GraalVM 与 JVMCI 分开理解。

<a id="jdk-17-topic-1"></a>

#### 在迁移中定位访问失败的库

假设升级后错误指向某 JSON 库尝试访问 `java.time.LocalDate` 的私有字段。沿堆栈找触发反射的库和失败模块，确认它是否已有调用公开 API 的适配器。先更新依赖或注册适配器，再看异常是否消失。若必须暂时放行，开放的是 `java.base/java.time`，目标写成实际访问方模块，或者在类路径场景中用 `ALL-UNNAMED`。把修复后的程序在移除该参数的环境中运行一次，可以验证新依赖是否已经摆脱内部字段。如果异常改成 `IllegalAccessError`，还要重新判断失败的是字节码链接访问，还是反射检查，不能沿用同一处开放配置。

密封类型也有一条迁移边界。如果第三方会写新的 `Result` 子类，直接把公开接口改成密封接口会改变扩展合同。适合密封的是作者拥有全部变体的模型，例如内部规则 IR。插件体系可以留出明确的 `non-sealed` 扩展分支，这时分派代码就必须准备处理整个扩展分支。选择边界时先看谁有权新增变体，再决定是否借用穷尽检查。

<a id="jdk-17-changes-1"></a>

#### 把字节序列显示成十六进制

`HexFormat` 适合显示校验和、网络帧或文件头。JDK 17 可用 `HexFormat.ofDelimiter(" ").withUpperCase().formatHex(new byte[]{(byte) 0xAB, 0x05})` 得到 `AB 05`，用同一格式的 `parseHex` 得到原字节。这里每个字节固定两位，包括前导零。直接循环调用 `Integer.toHexString` 会碰到符号扩展和补零问题。十六进制只改变表示，输出私钥或令牌的十六进制文本仍会泄露原值。

官方依据：[JDK 17 GA 发布说明](https://www.oracle.com/java/technologies/javase/17-relnote-issues.html)、[JEP 409](https://openjdk.org/jeps/409)、[JEP 403](https://openjdk.org/jeps/403)、[JEP 306](https://openjdk.org/jeps/306)、[JEP 356](https://openjdk.org/jeps/356)、[JEP 410](https://openjdk.org/jeps/410)。 补充依据：[Java 17 HexFormat](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/HexFormat.html)。

<a id="part3"></a>

## 第三篇　从预览到虚拟线程与原生互操作

<a id="jdk-18"></a>18

### 第 11 章　JDK 18｜统一文本默认值，整理基础设施

*发布月份 2022-03*

<a id="jdk-18-topic-1"></a>

#### UTF-8 成为默认字符集

JEP 400 解决同一段源码在不同操作系统或区域配置下读出不同文本的问题。旧代码如果用 `new FileReader(path.toFile())` 读取 GBK 文件，升级后默认按 UTF-8 解码，可能抛出解码异常或读出替换字符，具体取决于读取 API。对于约定为 GBK 的文件，写成 `Files.newBufferedReader(path, Charset.forName("GBK"))`。控制台 I/O 有自己的编码规则，标准输出的显示也会受终端影响。另一个容易混淆的点是 `Files.readString(path)` 早在 JDK 11 就明确默认 UTF-8，本次政策主要影响过去依赖默认字符集的 API。

在排查乱码时，可先拿最小样本区分文件内容与解码结果。字符“中”的 GBK 字节是十六进制 `D6 D0`，UTF-8 是 `E4 B8 AD`。下面的 `EncodingDemo.java` 使用同一组字节走两条解码路径。在 JDK 18 及以上执行 `java EncodingDemo.java`，终端编码不合适时仍可用第二行的异常名判断结果。

```java
import java.nio.ByteBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.Charset;
import java.nio.charset.StandardCharsets;

class EncodingDemo {
    public static void main(String[] args) throws Exception {
        byte[] legacy = {(byte) 0xD6, (byte) 0xD0};
        System.out.println(Charset.forName("GBK").decode(ByteBuffer.wrap(legacy)));
        try {
            StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(legacy));
        } catch (CharacterCodingException e) {
            System.out.println(e.getClass().getSimpleName());
        }
    }
}
```

预期先得到“中”，再得到 `MalformedInputException`。这里显式选择两种解码器，实验与本机默认字符集无关。若换成允许替换错误字节的 API，错误可能变成文本中的替换字符。迁移旧文件格式时，应从文件来源确认合同，再指定编码。把整个进程默认值改回旧行为只能缓解某些依赖默认值的路径。

<a id="jdk-18-topic-2"></a>

#### 服务与诊断

`jwebserver -b 127.0.0.1 -p 8000 -d ./public` 可临时提供静态文件，适用于本机开发验证。它的定位是简单服务器，应用路由、认证、TLS 与公网部署需要有相应功能的服务。Javadoc `{@snippet : int answer = 42;}` 帮助把代码示例作为文档元素表达，也可引用外部文件。示例能否编译依然由项目测试和文档构建决定。

核心反射改用方法句柄（Method Handle）作为实现基础，应用仍通过 `Method.invoke` 等 API 使用。基准里将反射对象保存在 `static final` 字段与每次动态取出可能产生不同优化结果。地址解析 SPI 允许部署 `InetAddressResolverProvider` 定制 `InetAddress` 解析，例如在测试中把服务名映射到本机。连接超时与 DNS 缓存策略仍应各自处理。

终结机制（Finalization）标记为待移除。文件描述符的可控释放应放在 `try-with-resources` 中，令关闭发生在控制流离开作用域时。`Cleaner` 可用于某些后备清理，时间仍由可达性与运行时调度决定。FFM 第二次孵化，Vector API 第三次孵化，`switch` 模式匹配第二次预览。

<a id="jdk-18-changes-1"></a>

#### Javadoc 代码片段和旧版本文档的区别

早期写文档时常用 `<pre>{@code ...}</pre>`。JDK 18 的 `@snippet` 可直接描述多行示例，也能从外部文件取指定区域。例如下面的方法文档可由 JDK 18 及以上的 `javadoc` 处理。

```java
/**
 * 规范化标签。
 * {@snippet :
 *     String key = " ABC ".strip().toLowerCase(java.util.Locale.ROOT);
 *     System.out.println(key); // 输出 abc
 * }
 */
public static String normalize(String label) {
    return label.strip().toLowerCase(java.util.Locale.ROOT);
}
```

文档生成器展示的是片段，应用测试仍要验证代码能编译和运行。较长示例适合引用能独立编译的文件，避免正文与真实用例各维护一份。这里的 `Locale.ROOT` 也有目的，它让大小写规则适合内部键，用户可见文本则可能需要具体语言区域。

官方依据：[JDK 18 GA 发布说明](https://www.oracle.com/java/technologies/javase/18-relnote-issues.html)、[JEP 400](https://openjdk.org/jeps/400)、[JEP 408](https://openjdk.org/jeps/408)、[JEP 413](https://openjdk.org/jeps/413)、[JEP 416](https://openjdk.org/jeps/416)、[JEP 418](https://openjdk.org/jeps/418)、[JEP 421](https://openjdk.org/jeps/421)。 补充依据：[JEP 413](https://openjdk.org/jeps/413)。

<a id="jdk-19"></a>19

### 第 12 章　JDK 19｜虚拟线程与结构化并发首次同台

*发布月份 2022-09*

传统 Java 平台线程（Platform Thread）通常映射到一个 OS 线程。等待远程 I/O 的请求不消耗大量 CPU，却可能占据线程池中的一个线程。异步回调能释放等待时的线程，代价是把一个请求的顺序控制流拆到多个阶段。虚拟线程（Virtual Thread）试图保留顺序写法，同时由 JVM 把大量 Java 线程调度到较少的载体线程（Carrier Thread）。

典型过程是请求的虚拟线程挂载到载体，执行 Java 代码，遇到受支持的阻塞操作时卸载，让载体执行其他任务。I/O 就绪后再将虚拟线程调度上载体。JDK 19 的首次预览可用 `Thread.startVirtualThread(task)` 创建，用 `join()` 等待退出。受支持的等待与原生阻塞不同，计算密集循环仍消耗 CPU 时间。完整程序见[第 14 章](#jdk-21)，锁持有期间的调度限制见[第 17 章](#jdk-24)。

结构化并发（Structured Concurrency）以孵化 API 出现。设一个请求要并行查用户和订单，普通独立提交后，用户查询失败时仍需要显式找出订单任务并取消。结构化任务作用域让父任务创建两个子任务、等待汇合，再按作用域策略处理失败和取消。取消是协作协议，忽略中断的数据库驱动仍可能拖住退出。它解决的是任务生命周期，虚拟线程解决的是线程使用成本，两者可以组合。

记录模式（Record Patterns）首次预览，让数据拆解与匹配发生在同一步，例如匹配 `Point(int x, int y)` 即获得两个坐标。`switch` 模式匹配第三次预览，本版采用 `when` 守卫。FFM 进入首次预览，统一描述原生调用与外部内存。Vector API 第四次孵化，用于显式表达向量运算。新增 Linux/RISC-V 移植，原生依赖还须匹配该指令集和 ABI。

<a id="jdk-19-topic-1"></a>

#### 平台线程在等待什么，载体又在等什么

以 TCP 读为例。底层暂时没有数据时，受支持的 JDK 阻塞路径可以登记等待，使虚拟线程暂停，然后把载体交回调度器。TCP 数据就绪时，虚拟线程重新变得可运行，恢复时可落到另一条载体。业务方法仍从同一个 `read` 调用后继续执行，异常处理与局部变量保留顺序代码的写法。调度器回收的是载体使用权，等待中的虚拟线程及其状态仍然存在。

把 `read` 换成持续 20 毫秒的纯 CPU 运算，虚拟线程依旧需要载体和核心执行这 20 毫秒。把 `read` 换成长期阻塞的本地调用，则可能连载体也被占住。由此可以判断什么服务先受益：大量并发连接大部分时间都在等待受支持的 I/O。接着再区分资源瓶颈。如果所有请求都等同一个只有 32 个连接的连接池，虚拟线程能让等待更便宜，但无法为数据库增加第 33 个并发查询名额。

<a id="jdk-19-changes-1"></a>

#### 线程等待用 Duration 表达，集合容量用元素个数表达

`Thread.sleep(Duration.ofMillis(250))` 把时间与单位组合在一个值中。`worker.join(Duration.ofSeconds(2))` 返回是否在期限内终止，可以在返回 false 时记录状态并选择后续动作。超时只结束等待，工作线程可能还在运行。和传统的 `join(0)` 不同，Duration 重载的零时长只是检查状态，迁移时不要把两种语义混在一起。

`HashMap.newHashMap(1000)` 接收预计映射数。以前传 `new HashMap<>(1000)` 表示初始容量参数，按默认装载因子推算，插入约一千项前仍可能发生扩容。使用元素个数工厂省去调用方按负载因子倒推容量。它不限制最大元素数。估计值过大也可能让迭代、分配和缓存表现变差，适合用于确实知道上界或数量级的批处理。

官方依据：[JDK 19 GA 发布说明](https://www.oracle.com/java/technologies/javase/19-relnote-issues.html)、[JEP 425](https://openjdk.org/jeps/425)、[JEP 428](https://openjdk.org/jeps/428)、[JEP 405](https://openjdk.org/jeps/405)、[JEP 427](https://openjdk.org/jeps/427)、[JEP 424](https://openjdk.org/jeps/424)、[JEP 422](https://openjdk.org/jeps/422)。 补充依据：[Java 19 Thread](https://docs.oracle.com/en/java/javase/19/docs/api/java.base/java/lang/Thread.html)、[Java 19 HashMap](https://docs.oracle.com/en/java/javase/19/docs/api/java.base/java/util/HashMap.html)。

<a id="jdk-20"></a>20

### 第 13 章　JDK 20｜为并发调用链传递有界上下文

*发布月份 2023-03*

服务器常要把请求 ID 或认证上下文传给深层调用。使用 `ThreadLocal` 时，设置值与清除值分离，线程复用时遗漏清除会让下一次请求读到旧上下文。作用域值（Scoped Values）在本版首次孵化，改由一个明确的动态作用域控制绑定。执行某段操作前绑定请求 ID，操作调用的下层方法可以读取它，操作退出后先前绑定恢复。对具备相应结构的子任务可继承绑定，普通线程池提交任务不会因此自动传播上下文。正式代码和可变对象边界见[第 18 章](#jdk-25)。

其余 JEP 延续上一轮试用。虚拟线程、记录模式、FFM 分别第二次预览，`switch` 模式匹配第四次预览，结构化并发第二次孵化，Vector API 第五次孵化。该版 `switch` 继续明确覆盖和运行时匹配失败的规则，记录模式则扩展泛型推断等能力。它们各有版本边界。做历史代码复现时，应按 JEP 的当版接口和编译器执行，不能直接拿 JDK 21 的类文件回跑。

把请求上下文放在动态作用域里，可以顺着一次嵌套调用推演。外层用 `req-1` 绑定，审计调用临时绑定 `req-1/audit`，审计方法和它调用的方法读到内层值。离开审计调用后，外层处理器再次读取就是 `req-1`。即使审计抛异常，这个恢复也由作用域退出完成。若提交 Runnable 给无关的工作线程，执行时已经跨出原调用边界，此时应显式传参，或使用具有相应继承规则的结构化子任务。理解这个区别，就能判断 `ScopedValue` 在同步请求链和异步消息消费者中的作用范围。

<a id="jdk-20-changes-1"></a>

#### 正则匹配快照也可按名称取组

`Matcher` 一直能用命名组匹配。JDK 20 扩展的是 `MatchResult` 接口，让保存下来的匹配结果也能按名称读取。以下片段使用 `java.util.regex` 包，结果打印 `42`。

```java
Matcher matcher = Pattern.compile("id=(?<id>\\d+)").matcher("id=42");
if (matcher.find()) {
    MatchResult snapshot = matcher.toMatchResult();
    System.out.println(snapshot.group("id"));
}
```

用 `MatchResult` 把这次匹配交给下一层时，可避免下一次移动 `Matcher` 改变所读结果。选择命名组可以减少插入新分组导致的编号错误。名称不存在会报错。可选组声明存在但本次未匹配时，`group(name)` 可返回 `null`。这两种情况分别代表代码错误和输入形态，应区别处理。

官方依据：[JDK 20 GA 发布说明](https://www.oracle.com/java/technologies/javase/20-relnote-issues.html)、[JEP 429](https://openjdk.org/jeps/429)、[JEP 432](https://openjdk.org/jeps/432)、[JEP 433](https://openjdk.org/jeps/433)、[JEP 434](https://openjdk.org/jeps/434)、[JEP 436](https://openjdk.org/jeps/436)、[JEP 437](https://openjdk.org/jeps/437)、[JEP 438](https://openjdk.org/jeps/438)。 补充依据：[Java 20 MatchResult](https://docs.oracle.com/en/java/javase/20/docs/api/java.base/java/util/regex/MatchResult.html)。

<a id="jdk-21"></a>21

### 第 14 章　JDK 21（LTS）｜虚拟线程与数据模式正式可用

*发布月份 2023-09 · Oracle LTS*

<a id="jdk-21-topic-1"></a>

#### 以任务为单位创建虚拟线程

以下完整实验使用 JDK 21，将代码保存为 `VirtualDemo.java`，执行 `java VirtualDemo.java`。用休眠代替等待远程响应，生产应用中应配置真实 I/O 的超时。

```java
import java.util.concurrent.Executors;

class VirtualDemo {
    public static void main(String[] args) throws Exception {
        try (var executor = Executors.newVirtualThreadPerTaskExecutor()) {
            var left = executor.submit(() -> fetch("user"));
            var right = executor.submit(() -> fetch("orders"));
            System.out.println(left.get() + " + " + right.get());
        }
    }

    static String fetch(String item) throws InterruptedException {
        Thread.sleep(30);
        return item + ":" + Thread.currentThread().isVirtual();
    }
}
```

预期输出 `user:true + orders:true`。两个任务都先提交，随后才按结果顺序等待。若先 `submit(...).get()` 再提交第二个，会把等待串起来。每任务一个虚拟线程也不控制外部并发。数据库只有 40 个连接时，仍应通过连接池或信号量控制访问。CPU 密集任务的有效并行度仍受可用核心数限制。虚拟线程正式推出后，线程局部变量受支持，但大量线程各自缓存重量级对象会放大内存成本。本例使用普通 Executor，子任务的失败不会自动执行结构化并发的取消策略。

<a id="jdk-21-topic-2"></a>

#### 给线程和下游分别做容量账

稳定系统里，平均在途数约等于平均吞吐乘以平均在途时间。假设每秒 2,000 个请求，平均在途 200 毫秒，需要容纳约 400 个并发请求。这可以解释固定 100 个平台线程为何容易排队。现在假设每个请求还需独占数据库连接 100 毫秒，池里只有 40 个连接。即使 JVM 轻松挂起 400 个虚拟线程，数据库这一步的理想上限也只有约 400 次每秒，还没计入其他开销。上层允许更多任务进入只会增长等待队列。压测时同时测业务耗时、池等待与 CPU 使用，才能看出从线程池限制转移到了哪一层。

下面把容量账中的许可约束写成完整实验。保存为 `PermitDemo.java`，用 JDK 21 执行 `java PermitDemo.java`。程序打开一批工作任务共用的启动门，避免把提交顺序误当成线程能力。许可用完后，其余任务等待。

```java
import java.util.ArrayList;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.Semaphore;
import java.util.concurrent.atomic.AtomicInteger;

class PermitDemo {
    public static void main(String[] args) throws Exception {
        int capacity = args.length == 0 ? 2 : Integer.parseInt(args[0]);
        if (capacity < 1 || capacity > 4) {
            throw new IllegalArgumentException("capacity must be 1..4");
        }
        var permits = new Semaphore(capacity);
        var start = new CountDownLatch(1);
        var firstWave = new CountDownLatch(capacity);
        var active = new AtomicInteger();
        var peak = new AtomicInteger();
        var jobs = new ArrayList<Future<Void>>();
        try (var executor = Executors.newVirtualThreadPerTaskExecutor()) {
            for (int i = 0; i < 4; i++) {
                jobs.add(executor.submit(() -> {
                    start.await();
                    permits.acquire();
                    try {
                        int now = active.incrementAndGet();
                        peak.accumulateAndGet(now, Math::max);
                        firstWave.countDown();
                        firstWave.await();
                        Thread.sleep(20);
                    } finally {
                        active.decrementAndGet();
                        permits.release();
                    }
                    return null;
                }));
            }
            start.countDown();
            for (var job : jobs) {
                job.get();
            }
        }
        System.out.println("peak=" + peak.get());
    }
}
```

默认输出 `peak=2`，执行 `java PermitDemo.java 1` 输出 `peak=1`。`firstWave` 在这里让首批获得许可的任务都进入后再继续，使示例的峰值可以复现。生产代码无须等待首批填满。把限流许可放在实际需要占用下游资源的那一段，先获得许可，后调用数据库，最终释放。若一次请求还会花时间解析输入，就应避免为解析阶段占用连接名额。

<a id="jdk-21-topic-3"></a>

#### 从类型检查到解构和穷尽分派

以下完整实验保存为 `Pricing.java`，执行 `java Pricing.java`。密封接口给编译器一个封闭的类型集合，记录模式从记录组件提取值。

```java
class Pricing {
    sealed interface Item permits Single, Bundle {}
    record Single(int cents) implements Item {}
    record Bundle(Single first, Single second) implements Item {}

    static int price(Item item) {
        return switch (item) {
            case null -> throw new IllegalArgumentException("missing item");
            case Single(int cents) when cents < 0 ->
                throw new IllegalArgumentException("negative price");
            case Single(int cents) -> cents;
            case Bundle(Single(int a), Single(int b)) ->
                Math.addExact(price(new Single(a)), price(new Single(b)));
            case Bundle ignored ->
                throw new IllegalArgumentException("missing bundle component");
        };
    }

    public static void main(String[] args) {
        System.out.println(price(new Bundle(new Single(120), new Single(80))));
    }
}
```

预期输出 `200`。第一条 `Single` 分支先解构，再判断 `when`，守卫失败后继续尝试下一个匹配分支。若把无守卫的 `Single` 放在前面，编译器会拒绝后面被覆盖的分支。嵌套记录模式中的 `Single(...)` 匹配不到 `null`，所以这里单独给非法 Bundle 兜底。源码穷尽性也依赖编译时看到的类型集合，若跨版本更换密封接口或枚举的定义，应重新编译和测试消费端。

把上面的模式匹配例子改成一棵规则 IR。类型可以是 `And`、`Compare` 和 `FieldRef`，每个节点有自己的组件与检查方式。写格式化器时，先匹配节点形状，再在 `And` 分支递归访问左右子节点。加入 `Or` 后重新编译，漏写 `Or` 分支会出现在格式化器处。模式匹配提供的是分派和解构，遍历顺序、短路求值、共享节点去重仍由执行器决定。比如同一个 `Compare` 对象被两条规则引用，普通递归会访问两次。若要一次计算、跨规则复用，需要明确节点身份、事件级缓存和副作用约束。

<a id="jdk-21-topic-4"></a>

#### 序列集合、分代 ZGC 与预览分支

序列集合（Sequenced Collections）为具有确定遇见顺序的集合统一首尾访问。`SequencedCollection<String> names = new ArrayList<>(List.of("a", "b"));`，`names.reversed().getFirst()` 得到 `b`。`reversed()` 返回视图，通常会反映原集合的变化，写入能力仍由底层决定。对应的 `SequencedSet` 与 `SequencedMap` 统一了集合和映射层级里的顺序语义。有排序规则的集合可能拒绝显式指定首尾位置的插入。

分代 ZGC 是选项。JDK 21 HotSpot 可用 `-XX:+UseZGC -XX:+ZGenerational` 启用，把更多回收工作放在存活率低的年轻对象区域。跨代引用需要记录，相应屏障与额外元数据也有成本。密钥封装机制（Key Encapsulation Mechanism，KEM）提供在公钥机制下建立共享密钥的 API，例如通过 `KEM.getInstance("DHKEM")` 取得实现，双方随后才用共享秘密派生会话密钥并保护数据。JEP 451 对动态加载 Agent 发出告警，启动时用 `-javaagent` 指定的方式另有规则。Windows 32 位 x86 移植标记为待移除。

字符串模板、未命名变量和模式 `_`、简化源码与实例 `main` 首次预览。字符串模板曾能写 `STR."Hi \{name}"`，模板处理器决定如何使用字面片段和表达式值，拼接本身不会自动产生 SQL 参数绑定。`ScopedValue` 与结构化并发进入预览，FFM 第三次预览，Vector API 第六次孵化。

<a id="jdk-21-topic-5"></a>

#### 为什么只回收年轻对象仍要记住老对象

设一个长寿命缓存对象位于老年代。收到请求后，它的某个字段指向刚分配的年轻对象。GC 若只遍历年轻区域，会漏掉从缓存指入年轻对象的这条边。可行做法是让应用写引用时执行写屏障（Write Barrier），把可能存在跨代引用的位置记下来。年轻代回收时，GC 从根和这些额外位置追踪，发现缓存仍持有年轻对象，于是保留它。分代回收省去的是每次遍历大部分老对象的成本，代价包括应用写引用时的额外工作，以及保存这些记录的内存。G1 和分代 ZGC 都需解决跨区域或跨代引用问题，实际记录和处理方式由各自实现决定。

因此可以预期两类负载的表现有差别。每个请求分配许多临时对象且很快释放，年轻代回收通常有较多可回收空间。若请求持续把新对象装进长寿命数据结构，年轻对象活得更久，引用记录与存活对象处理的成本会升高。用同一 GC 配置比较分配速率、年轻代回收频率及其回收量，再看尾延迟。这比仅看“使用了分代”更能解释实际变化。官方机制参考见 [G1 调优指南](https://docs.oracle.com/en/java/javase/21/gctuning/garbage-first-g1-garbage-collector1.html) 与 [JEP 439](https://openjdk.org/jeps/439)。

<a id="jdk-21-changes-1"></a>

#### 有序 Map 的反向视图和端点操作

有序集合接口的变化不止是 `List.getFirst()`。当业务要求保留遇见顺序时，JDK 21 可明确接收 `SequencedMap`，用相同操作访问映射首尾。以下方法体片段使用 `java.util.LinkedHashMap` 与 `SequencedMap`。

```java
SequencedMap<String, Integer> tasks = new LinkedHashMap<>();
tasks.putLast("normal", 1);
tasks.putFirst("urgent", 2);
System.out.println(tasks.firstEntry().getKey());
System.out.println(tasks.reversed().firstEntry().getKey());
```

输出依次为 `urgent` 和 `normal`。反向结果是视图，后续写入原映射时会反映新顺序。需要独立快照时应复制。换成按键排序的映射时，顺序由比较规则决定，位置式插入可能抛出 `UnsupportedOperationException`。因此参数类型即使是 `SequencedMap`，调用方仍应确认具体实现支持哪些可选修改操作。

官方依据：[JDK 21 GA 发布说明](https://www.oracle.com/java/technologies/javase/21-relnote-issues.html)、[JDK 21 虚拟线程指南](https://docs.oracle.com/en/java/javase/21/core/virtual-threads.html)、[JEP 444](https://openjdk.org/jeps/444)、[JEP 440](https://openjdk.org/jeps/440)、[JEP 441](https://openjdk.org/jeps/441)、[JEP 431](https://openjdk.org/jeps/431)、[JEP 439](https://openjdk.org/jeps/439)、[JEP 452](https://openjdk.org/jeps/452)、[JEP 451](https://openjdk.org/jeps/451)。 补充依据：[Java 21 SequencedMap](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/SequencedMap.html)。

<a id="jdk-22"></a>22

### 第 15 章　JDK 22｜FFM、未命名变量与多文件启动

*发布月份 2024-03*

<a id="ffm"></a>

#### 外部函数与内存 API（FFM）

外部函数与内存 API（Foreign Function & Memory API，FFM）把跨原生边界分成两部分。`MemorySegment` 表示一段可访问范围和生命周期。`Linker` 将原生符号与函数描述关联起来，再提供方法句柄。访问外部内存时，Java 可以检查偏移、大小、对齐和作用域。调用原生代码时，原生函数仍按本机 ABI 解释指针与参数，所以原型、所有权和生命周期要由绑定者保证。

以下是完整的 JDK 22 实验，保存为 `ArenaDemo.java`，执行 `java ArenaDemo.java`。这段代码只访问通过 Arena 分配的内存。

```java
import java.lang.foreign.Arena;
import java.lang.foreign.MemorySegment;
import java.lang.foreign.ValueLayout;

class ArenaDemo {
    public static void main(String[] args) {
        try (Arena arena = Arena.ofConfined()) {
            MemorySegment slot = arena.allocate(ValueLayout.JAVA_INT);
            slot.set(ValueLayout.JAVA_INT, 0, 42);
            System.out.println(slot.get(ValueLayout.JAVA_INT, 0));
        }
    }
}
```

预期为 `42`。关闭后读同一段会因作用域失效而失败。把长度为四字节的段从偏移四处再读一个 `int` 会越界。受限 Arena 只允许其所属线程访问。如果将指针交给 C 代码并由 C 代码留存，Java 中的边界检查无法拦截 C 的越界访问，Arena 何时关闭必须和原生端合同一致。

原生调用的机制示意可以用 C 原型 `int abs(int value)`。用 `Linker.nativeLinker()` 和默认符号查找取得地址，以 `FunctionDescriptor.of(ValueLayout.JAVA_INT, ValueLayout.JAVA_INT)` 描述签名，再创建 downcall 句柄。示例要以目标系统确实可查到该符号、对应 ABI 使用同样 C `int` 布局为前提。对于自有共享库，另行处理库加载、符号查找、原生访问授权和错误码。Java 字符串进入 C 时还要有明确编码、末尾 NUL 和分配所有权。

<a id="jdk-22-topic-2"></a>

#### 把 C 签名、内存范围与资源所有权对齐

只测试 `set/get` 能确认 Java 一侧的边界检查。把指针交给 C 时，必须再回答谁分配、谁释放，以及 C 会持有指针多久。以 C 的 `strlen(const char*)` 为例。Java 先构造带尾零的 UTF-8 字节串。C 通过指针找到第一个 NUL，返回的是字节数。字符串“中”在 Java 中长度为 1，编码成 UTF-8 后，`strlen` 返回 3。若输入中间含 NUL，C 只看见前缀。若忘了尾零，C 可能越过缓冲区读内存。单从一个 Java `String` 参数看不出这些合同，因此需要把编码和原生生命周期写在绑定接口上。

下例给出完整的绑定步骤。适用于 **JDK 22、Linux x86-64**，要求标准 C 函数可由本机 Linker 查找。保存为 `NativeLength.java`，用 `java --enable-native-access=ALL-UNNAMED NativeLength.java` 执行。本例对应 Linux x86-64 上 `size_t` 的 64 位返回布局，移植到其他 ABI 前应重新核对 C 类型布局。

```java
import java.lang.foreign.Arena;
import java.lang.foreign.FunctionDescriptor;
import java.lang.foreign.Linker;
import java.lang.foreign.MemorySegment;
import java.lang.foreign.ValueLayout;

class NativeLength {
    public static void main(String[] args) throws Throwable {
        Linker linker = Linker.nativeLinker();
        MemorySegment symbol = linker.defaultLookup().find("strlen").orElseThrow();
        var strlen = linker.downcallHandle(symbol,
            FunctionDescriptor.of(ValueLayout.JAVA_LONG, ValueLayout.ADDRESS));
        try (Arena arena = Arena.ofConfined()) {
            MemorySegment text = arena.allocateFrom("中");
            long bytes = (long) strlen.invokeExact(text);
            System.out.println(bytes);
        }
    }
}
```

预期输出 `3`。`allocateFrom` 负责 UTF-8 编码与终止字节，`FunctionDescriptor` 负责描述 ABI，Arena 则在调用结束后释放分配。三项责任不同。将来若绑定返回一个由 C 分配的地址，必须遵守原生库规定的释放方式。若 C 将指针保存供异步调用，就要把 Arena 的存活范围延长到 C 确认归还为止。单独给 `MemorySegment` 赋值不会转移释放责任。

<a id="jdk-22-topic-3"></a>

#### 从 JNI 包装层迁到 FFM 时，边界在哪里

假设已有一个 C 共享库，公开 `int score(const unsigned char *data, int length)`。JNI 的常见路径是 Java 声明 `native` 方法，再用一个 C 包装函数接收 `JNIEnv*` 和 Java 数组，取得数据、调用 `score`，最后按 JNI 规则释放。使用 FFM 时，Java 侧通过符号查找找到 `score`，以 `FunctionDescriptor.of(ValueLayout.JAVA_INT, ValueLayout.ADDRESS, ValueLayout.JAVA_INT)` 描述原型，通过方法句柄传入原生内存段与长度。已有 C 函数能直接调用时，包装层可以省掉，C 调用的 ABI 仍要与声明一致。

想用它做批量匹配时，先明确 C 是否只在调用期间借用 `data`。如果是同步借用，可以在 Arena 内分配、复制数据，调用返回后退出作用域。如果 C 存下指针交给工作线程，返回时释放就可能造成原生端的悬空指针。应由原生 API 提供完成或释放协议，再决定 Arena 何时关闭。还要区分 `data` 的实际容量和传进去的 `length`。Java 可以检查自身对段的访问，C 一侧会照它收到的长度工作。对 FFM 的性能测试也应算上 Java 数组到原生内存的复制成本。单次只交几个字节时，批量调用有时比替换绑定方式更能改善整体吞吐。

<a id="jdk-22-topic-4"></a>

#### 未命名变量、多文件启动与 GC

`_` 正式用于声明有意不引用的变量或模式，例如 `catch (NumberFormatException _) { return 0; }`。这个写法仍会求值初始化表达式，也仍会捕获异常。源码把错误吞掉之前，要决定错误是否应计数或上报。

`java Main.java` 可以从同一源码树发现依赖源码，例如同目录中的 `Helper.java`。这适合多文件演示，模块化发布和依赖版本仍由构建配置管理。G1 的区域固定让 JNI 临界区只固定相关区域，GC 在其他区域仍可进行。长期持有关键数组会降低相关区域可回收性，临界区仍应短小。

Class-File API 和 Stream Gatherers 首次预览，到 JDK 24 转正。灵活构造器首次预览，允许在 `super(...)` 前先做一部分计算。到 JDK 23 的第二次预览，规则进一步允许在受限条件下提前初始化本类字段。字符串模板、实例 `main`、`ScopedValue`、结构化并发第二次预览，Vector API 第七次孵化。

<a id="jdk-22-changes-1"></a>

#### 未命名变量能省略什么，ListFormat 能表达什么

记录模式中有时只关心某一项。例如 `record Event(long time, String payload) {}`，分支 `case Event(_, String payload) -> payload` 表示忽略时间并读取消息。`_` 不创建可引用的绑定。同一个作用域可出现多个 `_`。若想访问被忽略的值，必须给它一个真实名字。嵌套模式的匹配条件仍然存在。若业务只接受非空消息，可加 `when payload != null` 并给其余输入定义分支。外层 `Event(...)` 匹配要求事件本身是非空记录对象。另一个用途是 `catch (NumberFormatException _)`，只有在确实不消费异常对象时才适合使用。

面向用户的列表自然语言格式不能一律写成 `String.join(", ", names)`。JDK 22 可用 `ListFormat.getInstance(Locale.US, ListFormat.Type.STANDARD, ListFormat.Style.FULL).format(List.of("A", "B", "C"))` 输出面向该语言区域的列表。机器协议仍应采用 JSON 数组等结构化表示，区域数据更新可能改变标点、连接词和空格。显示文本也不适合当跨版本持久化键。

官方依据：[JDK 22 GA 发布说明](https://www.oracle.com/java/technologies/javase/22-relnote-issues.html)、[Java SE 22 外部函数与内存包](https://docs.oracle.com/en/java/javase/22/docs/api/java.base/java/lang/foreign/package-summary.html)、[JDK 22 FFM 指南](https://docs.oracle.com/en/java/javase/22/core/foreign-function-and-memory-api.html)、[JEP 454](https://openjdk.org/jeps/454)、[JEP 456](https://openjdk.org/jeps/456)、[JEP 458](https://openjdk.org/jeps/458)、[JEP 423](https://openjdk.org/jeps/423)。 补充依据：[JEP 456](https://openjdk.org/jeps/456)、[Java 22 ListFormat](https://docs.oracle.com/en/java/javase/22/docs/api/java.base/java/text/ListFormat.html)。

<a id="part4"></a>

## 第四篇　运行时完整性、启动优化与默认值演进

<a id="jdk-23"></a>23

### 第 16 章　JDK 23｜从预览反馈修正设计

*发布月份 2024-09*

<a id="jdk-23-topic-1"></a>

#### 基本类型模式、模块导入与文档

基本类型模式首次预览，扩展 `instanceof` 和 `switch` 对基本类型的支持。一个用途是做精确窄化：设 `int value = 128`，测试 `value instanceof byte b`，只有值能以 `byte` 精确表示时才绑定 `b`。这个输入失败，`127` 成功。直接写 `(byte) 128` 则得到截断后的值。这类模式的目标是让分支显式处理信息丢失，精确转换和覆盖规则仍在后续预览中修订。

模块导入（Module Import Declarations）首次预览。`import module java.base;` 让源码可用简单名引用导入范围内的公开类型。它简化名字导入，模块依赖的可读性和包访问规则仍按 JPMS 决定。如果两个导入带来同名类型，使用明确的类型导入或全限定名来消歧。实例 `main` 进入第三次预览，灵活构造器体第二次预览，正式形态见[第 18 章](#jdk-25)。

Markdown 文档注释为正式特性。连续的 `///` 行可用 Markdown 列表、行内代码和链接描述方法契约。Javadoc 最终仍生成文档，跨类型链接及段落输出建议在构建中实际检查。`/** ... */` 继续支持。

<a id="jdk-23-topic-2"></a>

#### 分代回收与撤回项

使用 ZGC 时，本版默认分代模式。复现旧模式的对照可以在本版显式加 `-XX:-ZGenerational`，这个过渡能力到 JDK 24 移除。`sun.misc.Unsafe` 内存访问方法标为待移除。对象字段上的原子操作可评估 `VarHandle`，原生内存的分配和访问可评估 FFM。替换前先分清旧代码是否依赖无检查访问、原始地址或特殊发布顺序。

字符串模板在两版预览后撤回，编译迁移时应替换使用模板语法的源码，`--enable-preview` 在本版无法使其恢复。旧 JRE/COMPAT 区域数据也被移除。若业务把日期、人名或货币格式的旧字符串写成测试快照，应在指定 `Locale` 下核对 CLDR 输出。

Class-File API 与 Stream Gatherers 第二次预览，结构化并发、`ScopedValue` 第三次预览，Vector API 第八次孵化。继续预览的历史状态应与后续转正时间一并记录，尤其是库的对外源码和二进制合同。

基本类型模式的核心是“这个值能不能无损转换”。类型与值在这里承担不同职责。对于 `int` 到 `long`，任意输入都可精确表示。对于 `int` 到 `byte`，只有 [-128, 127] 区间内的值可精确表示。所以把模式用于解析网络字段时，应该先想清楚是在验证范围，还是协议本来就定义截断或按位解释。测试至少覆盖 `-129`、`-128`、`127`、`128` 四个边界。若改成传统强制类型转换，`128` 会变成 `-128`，代码仍能继续运行，但丢失了“这个字段超出范围”的信息。预览中的语法和覆盖规则以对应版本为准。

<a id="jdk-23-changes-1"></a>

#### Instant.until 和目录监听的溢出行为

JDK 23 加入 `Instant.until(Instant)`，直接返回 `Duration`。例如 `Instant.EPOCH.until(Instant.EPOCH.plusMillis(1500))` 得到 `PT1.5S`。旧式 `until(end, ChronoUnit.SECONDS)` 返回整单位数，会舍掉不足一秒的部分。业务如果需要毫秒精度，应先保留 `Duration`。测一段程序耗时通常使用单调时钟 `System.nanoTime()`，两个墙钟时刻的差值受系统时间调整影响。

`WatchService` 也有一项运行时调整。JDK 23 可通过 `-Djdk.nio.file.WatchService.maxEventsPerPoll=1024` 调整内部缓冲所允许的待处理事件上限。想象批量解压时目录瞬间出现大量文件，消费者来不及取走事件就可能收到 `OVERFLOW`。此时增大缓冲可降低部分溢出，正确性仍要靠全量重扫恢复。收到溢出事件后把当前目录状态重新和索引对齐，通常比继续按旧事件序列推导更可靠。

官方依据：[JDK 23 GA 发布说明](https://www.oracle.com/java/technologies/javase/23-relnote-issues.html)、[JEP 455](https://openjdk.org/jeps/455)、[JEP 476](https://openjdk.org/jeps/476)、[JEP 467](https://openjdk.org/jeps/467)、[JEP 474](https://openjdk.org/jeps/474)、[JEP 471](https://openjdk.org/jeps/471)。 补充依据：[JDK 23 GA 发布说明](https://www.oracle.com/java/technologies/javase/23-relnote-issues.html)。

<a id="jdk-24"></a>24

### 第 17 章　JDK 24｜字节码、流水线和虚拟线程的生产用法

*发布月份 2025-03*

<a id="jdk-24-topic-1"></a>

#### Class-File API

字节码工具需要随类文件格式演进。JDK 自带的 Class-File API 可以解析、构建和转换类文件，并随该版类文件格式演进。以下是 JDK 24 方法体片段，`bytes` 来自一个该版能解析的类文件，类型导入自 `java.lang.classfile`。

```java
ClassModel model = ClassFile.of().parse(bytes);
for (MethodModel method : model.methods()) {
    System.out.println(method.methodName().stringValue());
}
```

这段程序读取方法名，类文件的构造器会出现为 `<init>`。解析字节不会触发类初始化。构建或改写方法时需要同时考虑控制流、栈状态和验证。运行工具的 JDK 版本依然限制它理解的格式，目标运行时也仍需能够加载生成的类文件。

<a id="jdk-24-topic-2"></a>

#### Stream Gatherers

Collector 位于末端，Gatherer 位于中间。对“每三个元素为一组，随后分别求和”的任务，Gatherer 可逐组向下游发出结果，后面继续组合普通 Stream 操作。下例使用 `java.util.stream.Stream` 与 `java.util.stream.Gatherers`。

```java
var sums = Stream.of(1, 2, 3, 4, 5)
    .gather(Gatherers.windowFixed(3))
    .map(group -> group.stream().mapToInt(Integer::intValue).sum())
    .toList();
```

结果是 `[6, 9]`，末尾的短窗口仍会发出。滑动窗口 `windowSliding` 的重叠语义不同。自定义 Gatherer 时，状态属于该阶段，处理函数应遵循下游拒收信号。要在并行中归并局部状态，还需有正确的结合方式。无限流上能否产生结果，取决于阶段是否必须先读完整输入。

<a id="jdk-24-topic-3"></a>

#### 选 Collector 还是 Gatherer，先看结果何时可交付

把传感器读数 `[1,2,3,4,5]` 分成大小为 3 的窗口。固定窗口的第一组读到 3 就可向下游交付，第二组等上游结束才确定只剩两项。将终止操作换成 `findFirst` 后，顺序流在这个例子中只需第一组。Collector 若负责整批分组，后面的操作拿到的是已经完成收集的结果。两者的差别是下游能否在中途收到产物，它关系到短路、无界输入和状态大小。

字节码工具也要区分读取模型和改变执行行为。`parse` 返回模型供工具读结构，例如找到被标注的方法。改写指令时，后续还要考虑分支目标、异常表和栈上的类型。比如把方法调用从 `int f()` 替换为 `long f()`，原来消费 `int` 的指令不会随字符串替换自动变得合法。验证改写应既用 `javap -v` 检查描述符和指令，也在目标 JDK 上加载并执行正常与异常路径。对框架生成器尤其要明确最低 class 文件版本。

<a id="jdk-24-topic-4"></a>

#### synchronized 如何与载体线程解耦

在旧版，虚拟线程持有 Java 监视器（Monitor）时遇到某些阻塞，往往连同载体一起等待。多个慢请求都进入类似路径时，载体可能被耗尽。JEP 491 调整监视器与虚拟线程的协作，使进入或持有监视器时发生的常规阻塞可以卸载载体线程。可以让多个虚拟线程在各自的独立锁内执行 `Thread.sleep`，用 JFR 观察升级前后的固定事件。如果所有任务竞争的是同一把锁，业务临界区仍然串行。原生代码调用等路径仍可能固定载体，遇到长等待时要看实际事件栈。

如果慢的是所有请求抢同一把业务锁，升级后锁仍只允许一条线程进入。若慢的是成百上千条虚拟线程各自持有不同锁、同时阻塞并占住载体，JDK 24 的改动才直接影响这部分等待。对照实验可令每个任务拥有独立锁且锁对象逃逸到多个线程可见的结构，再在锁内等待。这样能避免编译器消除无可见竞争的锁。观察 JFR 固定事件和在途任务数量。用共享锁再跑一次，可以验证监视器调度改进不会改变互斥语义。

<a id="jdk-24-topic-5"></a>

#### 热启动、加密与完整性

AOT 类加载与链接（JEP 483）从代表性训练运行记录类加载活动，再在生产启动中复用预处理结果。它降低启动时反复加载和链接同一批类的成本。用相同应用、相同参数和负载比较到首个成功请求的时间，缓存对类路径和运行条件有约束。G1 的延后屏障展开把部分写屏障实现细节移到更晚的编译阶段，降低编译器在较早阶段处理这些细节的成本。ZGC 移除非分代模式。

ML-KEM 提供后量子密钥封装，ML-DSA 提供后量子签名。例如分别从 `KEM.getInstance("ML-KEM")` 和 `Signature.getInstance("ML-DSA")` 进入对应 API。握手建立共享秘密与验证签名是不同的协议操作，JDK 支持算法也不意味着 TLS 已启用对应协商组。

Security Manager 永久禁用，原来依赖其策略隔离插件的程序需要把权限边界放到另有隔离机制的部署单元。对 JNI/FFM 原生访问，按实际调用模块处理 `--enable-native-access` 授权。对 `Unsafe` 内存访问，告警归 `--sun-misc-unsafe-memory-access` 策略控制。排查时应按警告指出的调用者定位实际依赖。Windows 32 位 x86 移植移除，其余 32 位 x86 移植标记为待移除。符合发行条件时 `jlink` 可从运行映像链接，省去 JMOD 文件。

紧凑对象头与分代 Shenandoah 在本版仍是实验项。密钥派生函数 API 首次预览。基本类型模式、灵活构造器体、模块导入、简化源码与实例 `main`、`ScopedValue` 和结构化并发继续预览，Vector API 第九次孵化。

<a id="jdk-24-changes-1"></a>

#### Process.waitFor(Duration) 与虚拟线程调度诊断

JDK 24 增加 `process.waitFor(Duration.ofSeconds(2))`，把超时单位绑定到类型。若结果是 false，子进程仍可能存活。超时策略可以先请求 `destroy()`，等待一小段时间，再按场景选择 `destroyForcibly()`。如果子进程 stdout 和 stderr 使用管道，也要持续消费或重定向。否则子进程可能阻塞在写输出上，单看 Java 等待超时很难区分计算慢与管道已满。

HotSpot 新增虚拟线程调度器的 MXBean 和 `jcmd PID Thread.vthread_scheduler`、`jcmd PID Thread.vthread_pollers`。前者面向调度器，后者帮助观察 I/O 轮询。在线诊断可先用 `jcmd PID help` 确认目标 JVM 提供这些命令，再和线程转储、JFR、业务排队指标一起分析。看见任务排队时仍要定位具体资源。调度器排队、连接池等待和共享监视器互斥需要不同证据。

<a id="jdk-24-changes-2"></a>

#### 用计数观察 Gatherer 的下游短路

如果目标只是找第一批 3 个事件，就没有理由等待整个来源读完。以下片段可放在 JDK 24 的方法体里，导入 `AtomicInteger`、`Stream` 和 `Gatherers`。用无限顺序流作输入，更容易看到程序依赖的是下游停止信号。

```java
var reads = new AtomicInteger();
var first = Stream.generate(reads::incrementAndGet)
    .gather(Gatherers.windowFixed(3))
    .findFirst()
    .orElseThrow();
System.out.println(first);
System.out.println(reads.get());
```

该顺序示例得到 `[1, 2, 3]`，读取计数为 `3`。如果将终止操作改成收集全部，就不会自然终止。滑动窗口和固定窗口也要分开。固定窗口消费 `[1,2,3]` 后从 `4` 开始下一组，长度为 3 的滑动窗口下一组从 `2` 开始。窗口重叠会影响下游统计和总输出量，应按业务定义选择。

官方依据：[JDK 24 GA 发布说明](https://www.oracle.com/java/technologies/javase/24-relnote-issues.html)、[JEP 484](https://openjdk.org/jeps/484)、[JEP 485](https://openjdk.org/jeps/485)、[JEP 491](https://openjdk.org/jeps/491)、[JEP 483](https://openjdk.org/jeps/483)、[JEP 486](https://openjdk.org/jeps/486)、[JEP 472](https://openjdk.org/jeps/472)、[JEP 498](https://openjdk.org/jeps/498)。 补充依据：[JDK 24 GA 发布说明](https://www.oracle.com/java/technologies/javase/24-relnote-issues.html)、[Java 24 Gatherers](https://docs.oracle.com/en/java/javase/24/docs/api/java.base/java/util/stream/Gatherers.html)。

<a id="jdk-25"></a>25

### 第 18 章　JDK 25（LTS）｜减少启动样板，明确上下文边界

*发布月份 2025-09 · Oracle LTS*

<a id="jdk-25-topic-1"></a>

#### 入口、导入与构造器

紧凑源码文件（Compact Source Files）让一段独立小程序省去显式顶层类壳。将以下代码保存为 `Hello.java`，在 JDK 25 用 `java Hello.java` 启动，预期输出 `hello`。

```java
void main() {
    System.out.println("hello");
}
```

程序仍会被编译成类。传统 `public static void main(String[] args)` 仍有效。实例入口需要满足实例化规则，工程中可以按程序规模使用普通具名类。模块导入正式推出，例如 `import module java.base;`。它引入模块所导出且符合可读性条件的公开类型名，同名类型仍需消歧。紧凑源码文件还有自己的隐式导入规则。

灵活构造器体（Flexible Constructor Bodies）让构造器在调用父构造器前验证参数、计算局部值，也能在规则允许时初始化本类字段。以下两个类型可在同一包中声明。

```java
class Account {
    Account(String id) {}
}

class PremiumAccount extends Account {
    PremiumAccount(String id) {
        String normalized = id.strip();
        if (normalized.isEmpty()) {
            throw new IllegalArgumentException("empty id");
        }
        super(normalized);
    }
}
```

`id` 为空引用时这个示例会在 `strip()` 失败，生产代码应按合同明确处理。前置阶段仍受早期构造上下文约束，避免读取未初始化的实例状态或让当前实例提前逸出。父类构造器如果调用可覆盖实例方法，子类部分状态仍可能处在初始化过程中。

<a id="jdk-25-topic-2"></a>

#### ScopedValue 的动态作用域

下面是 JDK 25 正式 API 示例。将其保存为 `ContextDemo.java` 并执行 `java ContextDemo.java`，预期先输出 `req-42`，再输出 `false`。`ScopedValue` 位于 `java.lang`。

```java
class ContextDemo {
    static final ScopedValue<String> REQUEST_ID = ScopedValue.newInstance();

    static void log() {
        System.out.println(REQUEST_ID.get());
    }

    public static void main(String[] args) {
        ScopedValue.where(REQUEST_ID, "req-42").run(ContextDemo::log);
        System.out.println(REQUEST_ID.isBound());
    }
}
```

绑定只覆盖 `run` 执行期间的动态调用链。嵌套绑定退出后会恢复外层值。`get()` 要求当前有绑定，异步任务的提交边界需要单独设计。绑定的引用在其作用域内不能被原地替换，但若引用指向一个可变集合，集合内容依然可变。用不可变请求上下文可减少跨任务协调。

上下文适合放什么，取决于谁能修改它。把 `REQUEST_ID` 改成指向一个可变 `HashMap`，外层与能看到绑定的子任务拿到的是同一个引用。绑定在退出时恢复，Map 已经发生的改动不会回滚，跨线程改动仍需同步。把请求上下文定义为只有不可变组件的记录类，子任务就可以读相同上下文，任务结果则通过返回值交给父任务合并。对已经由显式参数表达清楚的业务输入，保留参数能让依赖直接显示在方法签名上。作用域值主要减少跨多层传递的请求元数据。

<a id="jdk-25-topic-3"></a>

#### 运行时与预览

密钥派生函数 API（Key Derivation Function，KDF）转正，例如 `KDF.getInstance("HKDF-SHA256")` 可在参数中纳入输入密钥材料、盐和用途信息。不同用途应有明确分离，低熵密码的处理需采用专门的密码派生方案。

紧凑对象头转为正式可选项，需显式使用 `-XX:+UseCompactObjectHeaders`。分代 Shenandoah 转正，仍按当版使用 `-XX:+UseShenandoahGC -XX:ShenandoahGCMode=generational` 选择。AOT 命令行简化支持更直接的缓存工作流，并能在训练期收集方法性能画像供后续 JIT 使用。训练负载偏离生产时，收益也会随之变化。JFR 增加协作采样与方法计时和追踪，CPU 时间分析仍为实验特性。采样用于判断热点分布，启用指定方法计时可看选定方法的持续时间，两类证据对应不同问题。移除余下的 32 位 x86 移植。

Stable Values 首次预览，用于需要延迟建立且建立后保持稳定的值。PEM 编解码首次预览，用来在密钥、证书对象和 PEM 文本表示间转换。基本类型模式第三次预览，结构化并发第五次预览，Vector API 第十次孵化。

<a id="jdk-25-changes-1"></a>

#### 小程序 I/O 与 ZIP 资源关闭

紧凑源码文件可以把交互写得更短。把以下示例保存为 `HelloUser.java`，用 JDK 25 在终端执行 `java HelloUser.java`。输入 `Ada` 时输出 `你好，Ada`。

```java
void main() {
    String name = IO.readln("姓名：");
    if (name != null && !name.isBlank()) {
        IO.println("你好，" + name);
    }
}
```

`IO` 是本版的标准 API，在 `java.lang` 下。读取可能遇到输入结束，示例因此先判空。它还可能预读字节，同一个程序应避免混用 `IO.readln` 与直接读 `System.in`。服务端仍应使用请求和响应接口。不要拿终端读行代替网络协议解析。

JDK 25 还让 `Inflater` 和 `Deflater` 实现 `AutoCloseable`。例如 `try (var inflater = new java.util.zip.Inflater()) { /* 解压 */ }` 会在退出时释放相关资源。压缩循环仍要正确处理输入耗尽、字典需求、输出缓冲和 `DataFormatException`。若解压器由更上层统一持有，就把关闭责任留在拥有它的一层。

官方依据：[JDK 25 GA 发布说明](https://www.oracle.com/java/technologies/javase/25-relnote-issues.html)、[JEP 511](https://openjdk.org/jeps/511)、[JEP 512](https://openjdk.org/jeps/512)、[JEP 513](https://openjdk.org/jeps/513)、[JEP 506](https://openjdk.org/jeps/506)、[JEP 510](https://openjdk.org/jeps/510)、[JEP 519](https://openjdk.org/jeps/519)、[JEP 521](https://openjdk.org/jeps/521)。 补充依据：[Java 25 IO](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/lang/IO.html)、[JDK 25 GA 发布说明](https://www.oracle.com/java/technologies/javase/25-relnote-issues.html)。

<a id="jdk-26"></a>26

### 第 19 章　JDK 26｜HTTP/3 与运行时完整性

*发布月份 2026-03*

<a id="jdk-26-topic-1"></a>

#### HttpClient 增加 HTTP/3

HTTP/3 把 HTTP 语义放在 QUIC 上，QUIC 通常经 UDP 传输。多条流能独立交付，一个流的包丢失不会像 TCP 字节流那样阻塞所有后续字节的交付。收益取决于连接、网络和请求模式。以下是 JDK 26 方法体片段，导入 `java.net.URI` 和 `java.net.http` 中的相关类型，运行前把 URL 换成实际支持 HTTP/3 的端点。

```java
try (HttpClient client = HttpClient.newBuilder()
        .version(HttpClient.Version.HTTP_3)
        .build()) {
    var request = HttpRequest.newBuilder(URI.create(url)).GET().build();
    var response = client.send(request, HttpResponse.BodyHandlers.discarding());
    System.out.println(response.version());
}
```

指定版本表达偏好，响应版本才是本次交换的结果。服务发现、UDP 可达性、TLS 配置以及代理会影响结果。JDK 实现可通过 `HttpOption.H3_DISCOVERY` 控制发现方式。代理情况下要按当版实现判断是否回退或失败。测量时应分别验证连接确实使用 HTTP/3 和性能有无改善。

HTTP/3 的协议优点要结合请求形态看。一个 TCP 连接承载多条 HTTP/2 流时，如果中间某段 TCP 字节丢失，接收端在缺口补齐前难以把后续字节交给 HTTP 层。QUIC 可以把不同流的交付顺序分开，因此另一条流已完整到达的数据有机会先交付。所有流仍共享连接的拥塞控制，链路恶化仍可能让整个连接变慢。把实验分成“协议协商成功率”“正常链路的延迟”“有丢包时不同流的尾延迟”，才看得出问题是部署回退还是传输行为。比较时应复用连接并固定代理、请求体大小与并发度。

<a id="jdk-26-topic-2"></a>

#### G1 与 AOT 对象缓存

JEP 522 通过重做卡表（Card Table）相关协议减少 G1 收集器与应用线程之间的同步。应用写入引用时，写屏障为相关堆区域留下标记，GC 通过标记收集可能存在跨区引用的位置。新设计以额外结构让应用标记和 GC 处理更少争用同一份数据。重引用写入的负载可能获益，具体还需比较吞吐、停顿与内存。

JEP 516 让提前准备的 Java 对象使用不依赖具体 GC 内部布局的归档形式，在启动时重新装入，因此 AOT 对象缓存可用于包括 ZGC 在内的收集器。它降低重复启动和预热时的一部分工作，应用仍运行在 HotSpot 上，归档也不会保存任意生产请求的业务状态。验证时分别比较启用缓存和无缓存的同一程序，并分开记录启动与稳态指标。

<a id="jdk-26-topic-3"></a>

#### final 字段、Applet 与试用 API

JDK 26 默认对经深反射写入 `final` 实例字段的非法变更发出警告。例如序列化框架在对象创建后用 `Field.set` 改写不可变 DTO 的字段，就可能触发该策略。允许访问字段与允许修改其 final 值分属不同边界，`setAccessible(true)` 只涉及访问检查。用 `--illegal-final-field-mutation=deny` 可以提前发现依赖这种写法的路径。确需适配时，根据发布说明给实际执行写入的模块精确授权，并满足开放包条件。Applet API 在此版移除。仍引用 `java.applet.Applet` 的旧源码和依赖需要单独迁移。

Stable Values 修订为惰性常量（Lazy Constants），第二次预览。它表达在首次取值时计算、随后保持稳定的内容，适合某个分支才用到的解析表。与在字段声明时立即加载相比，这样能把工作推迟到真实使用点，首次访问也要承担初始化耗时。第三次预览的代码见下一章。结构化并发第六次预览，基本类型模式第四次预览，PEM 编解码第二次预览，Vector API 第十一次孵化。

反射写 `final` 的迁移也可沿两道检查走。先判断调用者是否能深反射访问目标字段。然后看执行写入的模块有没有修改 final 的授权。给数据对象所在的模块开放包，只解决第一层。反过来给序列化库授权修改 final，也不会顺带打开任何包。准备迁移时可以在测试环境打开 `deny` 找到路径，再把初始化移回构造器、工厂或库支持的绑定入口。这样对象在交给其他线程之前，初始化合同有一个明确的完成点。

下面是观察反射策略的最小程序。保存为 `FinalWriteDemo.java`，用 JDK 26 分别执行 `java FinalWriteDemo.java` 和 `java --illegal-final-field-mutation=deny FinalWriteDemo.java`。第二次使用拒绝模式，预期抛出 `IllegalAccessException`。第一次的默认模式允许这次写入并发出警告，反射读取结果为 `2`。

```java
class FinalWriteDemo {
    static final class Settings {
        private final int retries;

        Settings(int retries) {
            this.retries = retries;
        }
    }

    public static void main(String[] args) throws ReflectiveOperationException {
        var settings = new Settings(1);
        var field = Settings.class.getDeclaredField("retries");
        field.setAccessible(true);
        field.setInt(settings, 2);
        System.out.println(field.getInt(settings));
    }
}
```

这里使用普通类的实例字段。记录类的 final 组件、静态 final 字段另有既有约束，改用这些对象会测到不同规则。示例从同一字段反射读取以观察写入，实际程序仍应在发布对象前按构造合同建立值。

<a id="jdk-26-changes-1"></a>

#### Process 可用 try-with-resources，Comparator 可直接选最值

JDK 24 可以用 Duration 等待。JDK 26 再让 `Process` 实现 `AutoCloseable` 和 `Closeable`。两次变化处理不同的生命周期问题。等待重载控制等多久，关闭方法管理进程与相关流。下面假设 `command` 是可信命令的参数列表，子进程输出直接继承父进程，避免示例还要自己排空管道。

```java
try (Process process = new ProcessBuilder(command).inheritIO().start()) {
    if (!process.waitFor(java.time.Duration.ofSeconds(2))) {
        System.err.println("child did not finish before timeout");
    }
}
```

退出块会调用 `close()`，确保进程终止并释放资源。若应用有明确的终止时限，仍要核对关闭过程和子进程树。父进程关闭也不能替代子进程自身的数据落盘协议。

`Comparator.min(a, b)` 和 `max(a, b)` 可复用排序规则直接比较两个对象。若比较器是 `Comparator.reverseOrder()`，那么 `min(2, 7)` 会按该比较器的顺序选 `7`。方法名描述的是比较器顺序，代码使用倒序或空值优先规则时尤其应测试边界。

官方依据：[JDK 26 GA 发布说明](https://www.oracle.com/java/technologies/javase/26-relnote-issues.html)、[JDK 26 HttpClient](https://docs.oracle.com/en/java/javase/26/docs/api/java.net.http/java/net/http/HttpClient.html)、[JEP 517](https://openjdk.org/jeps/517)、[JEP 522](https://openjdk.org/jeps/522)、[JEP 516](https://openjdk.org/jeps/516)、[JEP 500](https://openjdk.org/jeps/500)、[JEP 526](https://openjdk.org/jeps/526)。 补充依据：[Java 26 Process](https://docs.oracle.com/en/java/javase/26/docs/api/java.base/java/lang/Process.html)、[JDK 26 GA 发布说明](https://www.oracle.com/java/technologies/javase/26-relnote-issues.html)。

<a id="jdk-27"></a>27

### 第 20 章　JDK 27｜默认堆布局、后量子握手与诊断脱敏

*发布月份 2026-09*

<a id="jdk-27-topic-1"></a>

#### G1 和紧凑对象头成为更广泛的默认配置

未指定 GC 时，HotSpot 从本版起默认选择 G1，涵盖此前会自动选 Serial 的环境。对于小内存容器或受限 CPU 环境，用 `java -Xlog:gc -version` 观察实际选择，再在相同资源配额下对照启动时间、RSS 与吞吐。可以用 `-XX:+UseSerialGC` 做同版本对照。显式选择 ZGC 或其他 GC 的应用继续按对应选项运行。

紧凑对象头（Compact Object Headers）把 HotSpot 对象头中的标记和类标识压入更紧凑的布局。在支持的 64 位配置中，对象头为 64 位。举例，两个实例字段合计八字节，若旧布局的对象头为十二字节、按八字节对齐且字段布局没有额外空隙，实例总大小可能是二十四字节。新布局下八字节对象头加八字节字段可落在十六字节。真实对象大小还取决于字段排列、填充、数组长度字段和对齐。大量小对象较容易体现收益。基于固定头布局读内存的诊断或内部工具应复测，`-XX:-UseCompactObjectHeaders` 可作为同版本对照。

<a id="jdk-27-topic-2"></a>

#### 用对照实验理解默认值变化

新默认同时改了收集器选择和对象头，直接比较 JDK 26 与 27 的总 RSS 很难归因。对一个没有固定 GC 的小容器，可先在 JDK 27 固定 GC，再比较紧凑对象头启用与关闭，最后保持对象头配置相同，比较 G1 与 Serial。每轮固定堆大小、对象数量、JVM 预热条件和容器配额。对象直方图适合观察实例数量与堆占用，进程 RSS 还包含线程栈、类元数据和 GC 的本地结构。两组数据回答不同问题。

例如只保留大量相同小对象，许多实例可能因为对齐边界改变而缩小。换成少量巨型数组，元素数据占主导，头部变化占比很小。另一个常见结果是单对象缩小后，应用仍让堆保持原有已提交容量，因此 RSS 当场看不出同等下降。第 5 章区分的已用、已提交和进程驻留在这里依然适用。

<a id="jdk-27-topic-3"></a>

#### TLS 1.3 混合密钥交换

JDK 24 已提供单独的 ML-KEM 算法，JDK 27 把后量子密钥交换接入 TLS 1.3。SunJSSE 默认优先使用 `X25519MLKEM768`，组合传统 X25519 椭圆曲线密钥协商与 ML-KEM-768。双方协商同一组并组合两部分秘密，再进入 TLS 密钥派生流程。使用 JDK 27 的客户端连接实际支持的对端，必要时用 `-Djavax.net.debug=ssl:handshake` 检查协商结果。查看默认组可以用 `java -XshowSettings:security:tls -version`。自定义组列表、第三方 TLS 提供者和旧对端都会影响结果。该变化属于密钥交换，服务器证书签名算法应独立判断。

握手排查时要分别看客户端声明支持哪些组、实际给了哪些 key share，以及最终协商了哪一组。把默认组列表打印出来只能确认配置。和支持的对端完成握手后，还要看实际选择。把对端换成只支持传统组的实现再观察，连接仍可能成功并使用传统组。若组织要求强制使用混合组，策略要落实到双方允许的组以及握手监测。证书验证则继续验证服务器身份。密钥交换负责建立双方共享的秘密，证书和签名负责证明对端身份。

<a id="jdk-27-topic-4"></a>

#### JFR 进程内脱敏

JFR 在敏感数据写出前对命令行参数、初始环境变量和初始系统属性做脱敏。默认有筛选规则，也可通过 `-XX:FlightRecorderOptions:redact-key=+dburl` 添加业务键的过滤条件。验证时使用虚构凭据，运行一段记录，再检查导出的相关事件。默认规则只覆盖一定范围，业务自定义事件、普通日志和其他诊断产物要按各自路径处理。

<a id="jdk-27-topic-5"></a>

#### 继续试用的五项能力

惰性常量进入第三次预览。JDK 27 的 `java.lang.LazyConstant` 可用 `static final LazyConstant<Set<String>> REGIONS = LazyConstant.of(() -> Set.of("us", "eu"));`，调用 `REGIONS.get()` 后才计算内容。成功初始化后后续读取取得同一内容。使用 `Set.of` 让集合结构也不可修改。计算函数抛出未检查异常时，JDK 27 的预览 API 会进入错误状态，后续读取不会自动重试，因此不适合当作远程配置重试机制。

结构化并发进入第七次预览。下面是 JDK 27 方法体片段，导入 `java.util.concurrent.StructuredTaskScope`，方法声明可以传播 `InterruptedException`，编译和运行都开启当版预览。

```java
try (var scope = StructuredTaskScope.open()) {
    var user = scope.fork(() -> "Ada");
    var orderCount = scope.fork(() -> 3);
    scope.join();
    System.out.println(user.get() + ": " + orderCount.get());
}
```

两项都成功时输出 `Ada: 3`。这个默认作用域的 `join` 等待全成功或处理失败。子任务失败时应在请求边界映射异常，剩余子任务的取消需要被调用代码配合。其他 `Joiner` 可以表达取首个成功结果等策略。显式从子任务读结果应放在成功汇合之后。作用域结束前会等待已启动任务结束，I/O 超时仍需在业务路径配置。

基本类型模式进入第五次预览，判断窄化是否精确及分支是否被覆盖的规则继续演进。PEM 编解码进入第三次预览，把 `-----BEGIN CERTIFICATE-----` 等文本包装与证书对象之间的转换纳入标准 API 设计，解析成功仍需验证信任链。Vector API 第十二次孵化。典型路径用 `IntVector.SPECIES_PREFERRED` 选向量形状，逐批读取和计算，再用掩码或标量处理尾部。每批宽度与平台有关，计算结果和性能都应与标量基线对照。

<a id="jdk-27-changes-1"></a>

#### 诊断生效的安全属性，清点两项移除

`jcmd PID VM.security_properties` 是 JDK 27 新增的运行时诊断命令。排查安全配置时，可将它的输出与应用启动配置对照，确认运行进程的 Java 安全属性。`VM.system_properties` 查的是系统属性，两个入口看到的是不同的配置空间。打印配置只能确认当前值，TLS 最终协商结果仍需从实际连接验证。

Linux 进程创建中的 `VFORK` 选项在 JDK 25 弃用，到 JDK 27 移除。若旧部署显式传了 `-Djdk.lang.Process.launchMechanism=VFORK`，应在目标环境复测子进程启动，并检查发行版的默认 `POSIX_SPAWN` 路径。另一项移除是 `ThreadPoolExecutor.finalize()`。管理线程池的代码应明确调用 `shutdown()` 并按需求等待，而不是把生命周期交给对象回收。用 JDK 21 及以上的 `ExecutorService` 做作用域式管理时，还要考虑退出时等待运行中任务的行为。

官方依据：[JDK 27 GA 发布说明](https://www.oracle.com/java/technologies/javase/27-relnote-issues.html)、[JDK 27 迁移指南](https://docs.oracle.com/en/java/javase/27/migrate/significant-changes-jdk-27-release.html)、[JEP 523](https://openjdk.org/jeps/523)、[JEP 534](https://openjdk.org/jeps/534)、[JEP 527](https://openjdk.org/jeps/527)、[JEP 536](https://openjdk.org/jeps/536)、[JEP 531](https://openjdk.org/jeps/531)、[JEP 533](https://openjdk.org/jeps/533)。 补充依据：[JDK 27 GA 发布说明](https://www.oracle.com/java/technologies/javase/27-relnote-issues.html)。

<a id="tracks"></a>

## 附录　跨版本演进索引

| 能力 | 首次出现或试用 | 正式可用或默认值变化 |
| --- | --- | --- |
| `switch` 表达式 | [12](#jdk-12) 预览，[13](#jdk-13) 引入 `yield` | [14](#jdk-14) 转正 |
| 文本块 | [13](#jdk-13) 预览 | [15](#jdk-15) 转正 |
| 记录类、`instanceof` 模式 | [14](#jdk-14) 预览 | [16](#jdk-16) 转正 |
| 密封类 | [15](#jdk-15) 预览 | [17](#jdk-17) 转正 |
| `switch` 模式匹配、记录模式 | [17](#jdk-17)、[19](#jdk-19) 各自预览 | [21](#jdk-21) 同版转正 |
| 虚拟线程 | [19](#jdk-19) 预览 | [21](#jdk-21) 转正，[24](#jdk-24) 改善监视器固定 |
| FFM | [14](#jdk-14) 外部内存孵化，[16](#jdk-16) 外部链接器孵化 | [22](#jdk-22) 合并后的 API 转正 |
| Class-File API、Stream Gatherers | [22](#jdk-22) 预览 | [24](#jdk-24) 转正 |
| `ScopedValue` | [20](#jdk-20) 孵化 | [25](#jdk-25) 转正 |
| 结构化并发 | [19](#jdk-19) 孵化 | [27](#jdk-27) 仍为预览 |
| 紧凑对象头 | [24](#jdk-24) 实验 | [25](#jdk-25) 可选，[27](#jdk-27) 默认 |
| 后量子加密 | [24](#jdk-24) 交付 ML-KEM 与 ML-DSA | [27](#jdk-27) TLS 1.3 混合密钥交换 |

在规则引擎一类系统中，可以沿这些演进线按层评估。用 `sealed` 加 `record` 约束 IR 节点层次，再用 `switch` 模式匹配检查转换器是否覆盖全部节点。用 Class-File API 生成执行器之前，先明确产物需要在哪个 JDK 运行。用虚拟线程提高等待外部服务时的并发量之前，先测单条规则的 CPU 成本和外部连接预算。三项改动分别作用于建模、代码生成和等待调度，验证指标也应分别选取。

<a id="verification"></a>

## 示例验证记录

本次修订在 OpenJDK 21.0.13 上运行了流的短路示例 `PipelineDemo`、字符集示例 `EncodingDemo`、虚拟线程示例 `VirtualDemo` 与 `PermitDemo` 和模式匹配示例 `Pricing`，输出均符合正文。模块实验输出 `42`，移除 `requires` 和 `exports` 后也分别复现了预期的两种诊断。`NativeLength` 面向 JDK 22、Linux x86-64，按该版 FFM 文档核对，未在 JDK 22 实机执行。其他版本的片段和部署实验按对应文档核对，未逐一运行。

本版补充的示例中，资源声明、teeing、ZIP 文件系统、switch 表达式、文本块转义、mapMulti、MatchResult 命名组和有序 Map 已使用对应源码版本选项编译，并在 OpenJDK 21.0.13 上执行通过。该环境未安装历史版本的 API 签名库，首次提供的版本另以对应 API 文档核对。JDK 22 及以后新增的示例按对应版本文档核对，未在目标运行时执行。
