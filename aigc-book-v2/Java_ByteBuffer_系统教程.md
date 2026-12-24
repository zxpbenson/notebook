# Java ByteBuffer 系统教程

## 目录

- [1. ByteBuffer 解决什么问题？](#1-bytebuffer-解决什么问题)
- [2. 核心设计：存储与视图分离](#2-核心设计存储与视图分离)
  - [2.1 四个关键状态](#21-四个关键状态)
  - [2.2 相对访问与绝对访问](#22-相对访问与绝对访问)
  - [2.3 状态转换：写入、翻转、读取、复用](#23-状态转换写入翻转读取复用)
- [3. 创建方式与存储类型](#3-创建方式与存储类型)
  - [3.1 先区分：对象、字节存储与操作系统内存](#31-先区分对象字节存储与操作系统内存)
  - [3.2 三种存储来源对比](#32-三种存储来源对比)
  - [3.3 DirectByteBuffer 与 Direct Memory](#33-directbytebuffer-与-direct-memory)
  - [3.4 Direct、mmap、零拷贝与 Direct I/O 的区别](#34-directmmap零拷贝与-direct-io-的区别)
- [4. 常用 API 速查](#4-常用-api-速查)
- [5. 共享同一份数据：duplicate、slice、只读视图](#5-共享同一份数据duplicateslice只读视图)
  - [5.1 多个独立读取游标](#51-多个独立读取游标)
  - [5.2 子区间视图](#52-子区间视图)
  - [5.3 并发读取的三种策略](#53-并发读取的三种策略)
- [6. 字节序与二进制协议](#6-字节序与二进制协议)
- [7. 文件 I/O：FileChannel 与 MappedByteBuffer](#7-文件-iofilechannel-与-mappedbytebuffer)
  - [7.1 普通通道读写：显式搬运数据](#71-普通通道读写显式搬运数据)
  - [7.2 文件映射：通过内存视图访问文件](#72-文件映射通过内存视图访问文件)
  - [7.3 映射模式与写入语义](#73-映射模式与写入语义)
  - [7.4 虚拟内存、页缓存与缺页](#74-虚拟内存页缓存与缺页)
  - [7.5 生命周期：关闭 channel 不等于解除映射](#75-生命周期关闭-channel-不等于解除映射)
  - [7.6 超大文件与分段映射](#76-超大文件与分段映射)
- [8. 增量协议解析：compact 的真正用途](#8-增量协议解析compact-的真正用途)
- [9. 典型陷阱](#9-典型陷阱)
- [10. 最佳实践：面向只读压缩 Trie / 索引](#10-最佳实践面向只读压缩-trie--索引)
  - [推荐架构](#推荐架构)
  - [绝对偏移读取示例](#绝对偏移读取示例)
- [11. 性能、内存预算与选型建议](#11-性能内存预算与选型建议)
  - [11.1 根据访问模式选择](#111-根据访问模式选择)
  - [11.2 直接内存、映射长度与 RSS 分开观察](#112-直接内存映射长度与-rss-分开观察)
  - [11.3 常见内存与延迟问题](#113-常见内存与延迟问题)
- [12. 与其他 Java API 的关系](#12-与其他-java-api-的关系)
  - [12.1 相关容器与 I/O API](#121-相关容器与-io-api)
  - [12.2 Java 22+：MemorySegment 与 Arena](#122-java-22memorysegment-与-arena)
- [13. 一页记忆卡](#13-一页记忆卡)
- [14. 延伸阅读（官方文档）](#14-延伸阅读官方文档)

> 面向有 Java 基础、关注二进制协议、索引结构、文件 I/O 和并发读取的开发者。以 Java 17+ 的稳定 API 为主；涉及新版 JDK 的特性会单独说明。

## 1. ByteBuffer 解决什么问题？

`ByteBuffer` 是 `java.nio` 中的字节缓冲区抽象：在一段连续的字节存储上，提供**有边界的读写视图**和**可移动的读写游标**。它主要解决：

- 在 `FileChannel`、`SocketChannel` 等 NIO API 与字节存储之间交换数据。
- 以 `byte`、`short`、`int`、`long`、`float`、`double` 等类型解释二进制数据。
- 使用 `position` / `limit` 管理批量写入、批量读取和增量消费。
- 用 `duplicate()`、`slice()` 创建**共享存储、独立游标**的视图，避免复制大块数据。
- 支持堆内存、直接内存，以及文件映射内存等不同的存储方式。

它不是自动扩容的容器，也不是线程安全的共享游标；更不是通用的对象序列化框架。

## 2. 核心设计：存储与视图分离

### 2.1 四个关键状态

| 属性 | 含义 | 约束 |
|---|---|---|
| `capacity` | 视图容量，创建后固定 | `0 <= capacity` |
| `limit` | 当前允许访问的上界（不包含） | `0 <= limit <= capacity` |
| `position` | 下一次相对读写的位置 | `0 <= position <= limit` |
| `mark` | 可选的已标记位置 | 若存在，`0 <= mark <= position` |

可视化：

```text
0                  position       limit              capacity
|----------------------|-------------|---------------------|
    已经过的位置           可相对读写       当前不可相对访问
```

注意：`limit` 是**独占上界**，不是最后一个有效下标。

### 2.2 相对访问与绝对访问

```java
ByteBuffer b = ByteBuffer.allocate(16);
b.putInt(42);         // 相对写：position 从 0 变为 4
b.putInt(0, 7);       // 绝对写：不改变 position
b.flip();
int x = b.getInt();   // 相对读：position 前进 4
int y = b.getInt(0);  // 绝对读：position 不变
```

绝对访问同样受 `limit` 约束；多字节访问要求整个值落在范围内。

### 2.3 状态转换：写入、翻转、读取、复用

```java
ByteBuffer b = ByteBuffer.allocate(16);
b.putInt(123);
b.putLong(456L);
b.flip();             // limit=12, position=0
System.out.println(b.getInt());
System.out.println(b.getLong());
b.clear();            // position=0, limit=capacity；不会清零内存
```

| 方法 | 作用 | 是否清除底层字节 |
|---|---|---|
| `flip()` | 写模式切换为读模式：`limit=position; position=0` | 否 |
| `clear()` | 准备从头覆盖：`position=0; limit=capacity` | 否 |
| `rewind()` | `position=0`，保留 `limit` | 否 |
| `compact()` | 把 `[position, limit)` 的剩余字节搬到起点，`position=剩余字节数; limit=capacity` | 会搬移字节，不等于清零 |
| `mark()` / `reset()` | 保存 / 恢复 `position` | 否 |

`flip()`、`clear()`、`rewind()` 和 `compact()` 会丢弃 mark；某些 position/limit 修改也可能使 mark 失效。

## 3. 创建方式与存储类型

### 3.1 先区分：对象、字节存储与操作系统内存

`ByteBuffer` 是访问视图，底层字节存储可以有不同来源。即使字节位于堆外，保存游标、边界等状态的 Java buffer 对象仍在 Java 堆上。

| 概念 | 所在层次 | 含义 |
|---|---|---|
| Java Heap（Java 堆） | JVM 内存管理 | 普通 Java 对象和数组所在区域，受 GC 管理 |
| Off-heap Memory（堆外内存） | 相对 Java 堆的分类 | Java 堆以外的内存统称；还包括线程栈、元空间、代码缓存、原生库分配等 |
| Direct Memory（直接内存） | Java NIO 常用术语 | 通常指直接缓冲区使用的原生内存；不能把它等同于所有堆外内存 |
| Virtual Memory（虚拟内存） | 操作系统 | 进程看到的地址空间；映射地址范围不代表相同大小的物理内存已驻留 |
| Page Cache（页缓存） | 操作系统 | 缓存文件页；普通缓冲文件 I/O 和文件映射通常都能利用它 |
| Memory-mapped File（内存映射文件，mmap） | 操作系统及 NIO API | 将文件区域映射到进程虚拟地址空间，通过内存访问读取或修改文件内容 |

**不要把三个名称当成互斥分类：`MappedByteBuffer` 继承 `ByteBuffer`，也是 direct buffer；但 `allocateDirect()` 分配原生内存与 `map()` 建立文件映射是不同的存储来源。** `isDirect()` 为 `true` 只能说明它是直接缓冲区，不能说明它一定映射了文件。

### 3.2 三种存储来源对比

```java
ByteBuffer heap = ByteBuffer.allocate(4096);
ByteBuffer direct = ByteBuffer.allocateDirect(4096);
byte[] bytes = new byte[4096];
ByteBuffer wrapped = ByteBuffer.wrap(bytes);
// 文件映射由 FileChannel.map(...) 创建，完整示例见第 7 节。
```

| 比较项 | Heap ByteBuffer | allocateDirect 创建的缓冲区 | 文件映射 MappedByteBuffer |
|---|---|---|---|
| 底层来源 | Java 堆中的 byte[] | 堆外原生内存 | 文件区域的虚拟内存映射 |
| 是否 direct | 否 | 是 | 是 |
| 是否自动关联文件内容 | 否 | 否，需调用 channel.read/write | 是，具体行为由映射模式决定 |
| 获取 byte[] | 可写堆缓冲区通常可以；先查 hasArray() | 不可以 | 不可以 |
| 创建成本 | 通常较低 | 通常较高，适合复用 | 建立映射有成本，小文件未必划算 |
| 主要场景 | 小块编解码、纯内存数据 | 通道大块 I/O、长期复用 | 文件上的随机访问、大型只读索引 |

只读堆视图也可能 `hasArray() == false`，因此“底层在堆上”不代表调用者能拿到数组。

### 3.3 DirectByteBuffer 与 Direct Memory

`DirectByteBuffer` 是 OpenJDK 中常见的实现类名称，业务代码应面向公开的 `ByteBuffer` API。`allocateDirect()` **并不创建文件映射**；写入 direct buffer 也不会自动保存到文件。

直接缓冲区允许 JVM 尽力直接对它执行原生 I/O，减少某些路径中 Java 堆数组与临时原生缓冲区之间的复制。它通常适合较大、存活较久且频繁参与通道 I/O 的缓冲区。

需要同时理解几个边界：

- 直接内存仍占用机器或容器的内存预算，并不是“免费内存”。
- GC 仍管理 buffer 对象的可达性；堆外字节不按普通 byte[] 的方式参与堆内回收和搬移。
- Java 17 的标准 ByteBuffer API 没有 `close()` 或显式释放直接内存的方法；通常由 JVM 在对象不可达后安排清理，时机不可由业务精确控制。
- `clear()` 只重置状态，不释放直接内存。高频 allocateDirect 然后丢弃容易带来分配、清理及延迟压力。
- 一个很小的 slice 也可能让整块大存储持续存活。缓存视图时要考虑其保留的底层内存。

### 3.4 Direct、mmap、零拷贝与 Direct I/O 的区别

“零拷贝”必须说明减少了哪一次复制。下面是常见操作系统上的**概念路径**，不是所有 JVM、文件系统和设备都保证相同实现。

| 路径 | 数据访问方式 | 仍需关注 |
|---|---|---|
| 普通 read 到 heap buffer | 文件页缓存 → 用户缓冲区；实现可能还需要临时原生缓冲区 → Java 数组 | 中间复制与临时缓冲区 |
| 普通 read 到 direct buffer | 文件页缓存 → 用户的直接缓冲区 | 通常仍有内核与用户缓冲区之间的复制 |
| mmap 后 get | 通过映射地址访问文件页；不必先 read 到独立用户缓冲区 | 地址转换、缺页、磁盘读取、CPU 缓存和 TLB |
| FileChannel.transferTo | 将文件区域交给目标通道；平台可能优化传输路径 | 目标类型、平台实现与部分传输 |

`allocateDirect()` 中的 direct **不是** Linux `O_DIRECT` 所指的 Direct I/O。后者涉及绕过页缓存等操作系统语义，不能通过分配 direct buffer 自动获得。mmap 也不意味着绕过页缓存、立即加载整个文件或访问永不阻塞。

## 4. 常用 API 速查

| 分类 | API | 要点 |
|---|---|---|
| 状态 | `position()` / `position(int)` | 查询或设置游标 |
| 状态 | `limit()` / `limit(int)` | 查询或设置可访问上界 |
| 状态 | `remaining()` / `hasRemaining()` | `limit-position` / 是否还有可读写字节 |
| 状态 | `flip()` / `clear()` / `rewind()` / `compact()` | 典型读写状态切换 |
| 基本类型 | `get()` / `put(byte)` | 单字节相对读写 |
| 基本类型 | `getInt()` / `putInt(int)` 等 | 多字节编解码 |
| 绝对访问 | `getInt(index)` / `putInt(index, value)` | 不改变 position |
| 批量访问 | `get(byte[])` / `put(byte[])` | 批量复制，注意剩余容量 |
| 视图 | `duplicate()` | 同一存储、独立 position/limit/mark |
| 视图 | `asReadOnlyBuffer()` | 同一存储、独立游标、禁止通过此视图写入 |
| 视图 | `slice()` / `slice(index, length)` | 指向子区间；新视图从 0 开始 |
| 字节序 | `order(ByteOrder)` | 多字节数值的端序 |
| 信息 | `isDirect()` / `isReadOnly()` / `hasArray()` | 判断缓冲区特征 |

**容易忽视：**`duplicate()`、`slice()`、`asReadOnlyBuffer()` 新视图的字节序按 Java `ByteBuffer` API 规范初始化为 `BIG_ENDIAN`，不要假设继承原视图的 `LITTLE_ENDIAN` 设置。需要时明确在每个视图上设置。

## 5. 共享同一份数据：duplicate、slice、只读视图

### 5.1 多个独立读取游标

```java
ByteBuffer writer = ByteBuffer.allocate(32).order(ByteOrder.LITTLE_ENDIAN);
writer.putInt(100).putLong(200L);
writer.flip();

ByteBuffer source = writer.asReadOnlyBuffer();
ByteBuffer r1 = source.duplicate().order(ByteOrder.LITTLE_ENDIAN);
ByteBuffer r2 = source.duplicate().order(ByteOrder.LITTLE_ENDIAN);

System.out.println(r1.getInt());  // 100
System.out.println(r2.getInt());  // 100，互不影响
System.out.println(r1.getLong()); // 200
System.out.println(r2.getLong()); // 200
```

`duplicate()` 不复制数据，视图各自维护状态。**只读视图不是不可变快照**：其他可写别名修改底层字节后，读取者仍可能观察到变化。

### 5.2 子区间视图

```java
ByteBuffer src = ByteBuffer.wrap(new byte[] {10, 20, 30, 40, 50});
ByteBuffer sub = src.slice(1, 3); // Java 13+；对应 20,30,40
System.out.println(sub.get(0));  // 20
System.out.println(sub.capacity()); // 3
```

兼容旧版本可使用 `duplicate()`，再设置 `position/limit` 后 `slice()`，避免修改原 buffer 的游标。

### 5.3 并发读取的三种策略

1. **优先：绝对读取**。只读数据、固定偏移访问时直接 `getInt(offset)`；不会修改 position，但必须保证底层内容不被并发修改。
2. **需要相对游标时：每次查询 `duplicate()`**。对象分配通常较轻，但在极高 QPS 下仍应通过基准测试评估。
3. **按线程或查询上下文复用视图**。可减少分配，但必须避免跨线程共享同一个可变游标，并在每次查询开始时明确恢复状态。

示例：

```java
final class IndexReader {
    private final ByteBuffer data;

    IndexReader(ByteBuffer completedData) {
        this.data = completedData.asReadOnlyBuffer()
                                 .order(ByteOrder.LITTLE_ENDIAN);
    }

    int readNodeType(int offset) {
        return data.getInt(offset); // 不修改共享游标
    }

    long readValueWithCursor(int offset) {
        ByteBuffer local = data.duplicate().order(ByteOrder.LITTLE_ENDIAN);
        local.position(offset);
        return local.getLong();
    }
}
```

对象安全发布与数据构建完成后的**不再写入**是线程安全的前提。若存在并发写入，必须另行设计同步或发布协议；`ByteBuffer` 本身不提供原子复合操作保证。

## 6. 字节序与二进制协议

```java
ByteBuffer b = ByteBuffer.allocate(8).order(ByteOrder.LITTLE_ENDIAN);
b.putInt(0x01020304);
b.flip();
// 底层字节：04 03 02 01
```

`ByteBuffer` 默认字节序为 `BIG_ENDIAN`。文件格式或网络协议必须明确端序，不能依赖运行机器的本机端序。`get()`/`put(byte)` 不涉及字节序；多字节类型才涉及。

自定义二进制结构建议记录字段偏移、长度、对齐、端序、版本与校验策略；读取不可信输入时先校验边界与长度，避免 `BufferUnderflowException` 和错误的偏移计算。

## 7. 文件 I/O：FileChannel 与 MappedByteBuffer

### 7.1 普通通道读写：显式搬运数据

```java
// 写文件：channel.write 可能只写入部分数据
try (FileChannel ch = FileChannel.open(path,
        StandardOpenOption.CREATE,
        StandardOpenOption.WRITE,
        StandardOpenOption.TRUNCATE_EXISTING)) {
    ByteBuffer out = ByteBuffer.allocate(16);
    out.putInt(123).putLong(456L).flip();
    while (out.hasRemaining()) {
        ch.write(out);
    }
}

// 读文件：read 可能只填充一部分，EOF 返回 -1
try (FileChannel ch = FileChannel.open(path, StandardOpenOption.READ)) {
    ByteBuffer in = ByteBuffer.allocate(12);
    while (in.hasRemaining()) {
        int n = ch.read(in);
        if (n < 0) throw new EOFException("文件内容不足 12 字节");
    }
    in.flip();
    System.out.println(in.getInt());
    System.out.println(in.getLong());
}
```

对于非阻塞通道，`read()` / `write()` 可能返回 `0`；应结合 Selector 或事件循环，避免无意义忙等。

### 7.2 文件映射：通过内存视图访问文件

下面以 Java 17 API 读取一个非空、长度不超过 Integer.MAX_VALUE 的索引文件。示例需要导入 java.nio、java.nio.channels、java.nio.file 及 java.io 中相应类型。

```java
static ByteBuffer mapReadOnly(Path path) throws IOException {
    try (FileChannel ch = FileChannel.open(path, StandardOpenOption.READ)) {
        long size = ch.size();
        if (size == 0 || size > Integer.MAX_VALUE) {
            throw new IOException("示例只支持非空且不超过 Integer.MAX_VALUE 的文件");
        }
        MappedByteBuffer mapped = ch.map(FileChannel.MapMode.READ_ONLY, 0, size);
        return mapped.asReadOnlyBuffer().order(ByteOrder.LITTLE_ENDIAN);
    }
}

ByteBuffer index = mapReadOnly(path);
if (index.remaining() < Integer.BYTES) {
    throw new IOException("索引头不足 4 字节");
}
int magic = index.getInt(0);
```

map 的位置参数是**文件偏移**；返回 buffer 的下标从 0 开始。若映射从文件偏移 4096 开始，buffer 的 get(0) 对应文件的第 4096 个字节。

刚映射完成时 position 为 0，limit 和 capacity 等于映射长度。数据已经是可访问的文件区域，**无需像 channel.read 后那样 flip()**；直接 flip 会把 limit 设为 0。不要对索引映射随意 compact：可写映射上的 compact 会搬移实际文件字节，只读映射则不支持写操作。

### 7.3 映射模式与写入语义

| 模式 | 视图能否写入 | 文件更新语义 | channel 打开权限 |
|---|---|---|---|
| READ_ONLY | 否 | 通过该映射只读 | READ |
| READ_WRITE | 是 | 修改可传播回文件 | READ + WRITE |
| PRIVATE | 是 | 写时复制；修改不回写原文件 | READ + WRITE（Java 17 FileChannel.map 的要求） |

PRIVATE 可理解为修改时产生私有页，但**不能当作创建时刻的稳定文件快照**；外部修改的可见性存在平台差异。READ_ONLY 同样只限制该视图，不能阻止其他线程、进程或通道修改文件。

READ_WRITE 示例假设文件已至少有 8 字节，且没有并发修改或截断：

```java
try (FileChannel ch = FileChannel.open(path,
        StandardOpenOption.READ, StandardOpenOption.WRITE)) {
    if (ch.size() < Long.BYTES) throw new IOException("文件不足 8 字节");
    MappedByteBuffer mapped = ch.map(FileChannel.MapMode.READ_WRITE, 0, 8);
    mapped.order(ByteOrder.LITTLE_ENDIAN);
    mapped.putLong(0, 123L);
    mapped.force(); // 请求将映射修改写回存储；并不是释放映射
}
```

普通文件写入后的持久化使用 FileChannel.force；通过映射修改的数据应使用 MappedByteBuffer.force，不能假设前者覆盖所有映射写入。force 对本地存储的保证与非本地文件系统不同，后者不能照搬本地持久化保证。force 也不提供事务、记录原子性或线程同步；索引格式的崩溃恢复、校验及版本提交仍需单独设计。

### 7.4 虚拟内存、页缓存与缺页

以 Linux 常见的文件映射路径为例：map 先建立文件区域与虚拟地址的关联，通常不会把整个文件复制到一块新分配的物理内存。访问某个页时，操作系统再处理所需映射和数据。

- **页已在页缓存中，但进程尚未建立对应页表项**：可能发生 minor page fault，通常无需为该页读取磁盘。
- **页不在内存中，访问需要从存储获取**：可能发生 major page fault，访问线程会等待，尾延迟可能显著增加。
- **热点页已有可用映射**：主要体现为普通内存访问，但仍受 CPU 缓存、TLB 与访问局部性影响。

因此，映射一个 20 GB 文件不等于立即占用 20 GB 物理内存；也不意味着服务器只需要很少内存。真正活跃的工作集、系统内存压力和文件访问分布会决定驻留及缺页表现。mmap 读取并不会以 channel.read 的形式出现在每次查询代码中，但仍可能触发实际 I/O。

| 专用 API | 用途 | 不应作出的假设 |
|---|---|---|
| load() | 尽力预加载映射页，可用于启动预热 | 不保证后续一直驻留；预热也会产生 I/O |
| isLoaded() | 提供当前驻留情况的提示 | 不是无缺页保证，也不是精确的内存监控 |
| force() / force(index, length) | 写回全部或指定范围的映射修改 | 不是解除映射，也不是提交事务 |

只读索引可以按热点逐步预热，避免每次启动都加载全部数据、挤出系统其他工作集。

### 7.5 生命周期：关闭 channel 不等于解除映射

建立映射之后，关闭 FileChannel 不会使已有映射立即失效。Java 17 标准 API 没有公开的 MappedByteBuffer.unmap 或 close；映射通常随相关对象不再可达而由 JVM 清理。仍被查询、缓存或局部视图引用的映射不能视为已释放。

实际设计应明确：

1. 映射期间禁止截断正在读取的文件；否则访问可能出现异常，具体行为不能当作稳定的错误处理接口。
2. 热更新使用不同版本文件：写完并校验新文件 → 建立新映射 → 安全切换引用 → 等旧查询结束 → 清理旧版本资源。
3. 原子切换当前索引引用不代表旧查询已经退出；需要查询引用计数、读侧临界区或其他明确的生命周期协议。
4. 删除和替换已映射文件的行为因 OS 而异，尤其要验证 Windows 的文件占用限制。旧版本删除需要失败重试和资源预算。
5. 不把 System.gc()、内部 Cleaner 或 Unsafe 强制释放作为常规业务协议。强制释放仍被视图使用的存储会破坏访问安全。

Java 22 的 FFM API 提供 Arena 管理的映射生命周期，见第 12 节；它更适合确实需要可控释放的设计，但仍要求先结束所有读者。

### 7.6 超大文件与分段映射

传统 ByteBuffer 使用 int 下标，Java 17 FileChannel.map 返回的单个映射长度不能超过 Integer.MAX_VALUE（约 2 GiB 减 1 字节）。即便文件偏移参数是 long，也不会让单个 buffer 变成长下标容器。

可选固定分段大小，例如 1 GiB，让每段各自映射，索引中保存 long 文件偏移：

```java
long segmentSize = 1L << 30;
long segmentId = fileOffset / segmentSize;
int localOffset = (int) (fileOffset % segmentSize);
// 先验证 fileOffset、segmentId 和段内字段边界，再访问对应 buffer。
```

多字节字段可能跨段。需要选择“格式布局保证字段不跨段”或“跨段时拼接读取”等明确策略；不能在段末直接 getLong，然后假定下一段会自动接续。最后一段的容量也可能小于固定分段大小。

## 8. 增量协议解析：compact 的真正用途

```java
ByteBuffer input = ByteBuffer.allocate(8192);
while (channel.read(input) >= 0) { // 仅作阻塞通道示意；生产代码须处理 0、EOF 和退出条件
    input.flip();
    while (input.remaining() >= Integer.BYTES) {
        input.mark();
        int len = input.getInt();
        if (len < 0 || len > 4096) throw new IOException("非法帧长度");
        if (input.remaining() < len) {
            input.reset(); // 连长度头一起保留，等待下次接收
            break;
        }
        ByteBuffer frame = input.slice(input.position(), len);
        // 同步处理 frame；若异步持有，必须考虑后续 compact 会覆盖底层字节
        process(frame);
        input.position(input.position() + len);
    }
    input.compact();
}
```

示例仅说明状态机：真实实现需明确 EOF 时残留半帧如何处理，并在读到 `0` 时避免空转；固定容量必须能够容纳最大完整帧。

## 9. 典型陷阱

| 陷阱 | 后果 | 正确做法 |
|---|---|---|
| `put()` 后忘记 `flip()` | 读到错误区间或无数据 | 写完转读前 `flip()` |
| 以为 `clear()` 会清零 | 旧数据仍在内存中 | 敏感数据需要显式覆盖 |
| 多线程共享相对读取游标 | position 竞争、读错数据 | 绝对读取或独立视图 |
| 以为 `duplicate()` 深拷贝 | 修改互相可见 | 要快照则真正复制字节 |
| 以为只读视图代表不可变数据 | 其他别名仍可写 | 构建后冻结并安全发布 |
| 忘记重新设置视图字节序 | 数值解析错误 | 创建视图后显式 `order(...)` |
| 以为一次 `read/write` 必定完成 | 截断读写 | 检查返回值并循环 |
| 将 `capacity` 当成有效数据长度 | 解析到未写入区域 | 以 `limit` / 协议长度为准 |
| 把 `slice()` 长期持有且复用原存储 | 数据被后续写入覆盖 | 管理生命周期或复制 |
| 假设所有 Buffer 都有数组 | `UnsupportedOperationException` 等 | 先判断 `hasArray()` |
| `getInt(offset)` 偏移越界 | `IndexOutOfBoundsException` | 校验 `offset <= limit - 4`，避免加法溢出 |
| 超大文件直接映射成单个 buffer | 容量受 `int` 索引约束 | 分段映射或采用支持长索引的其他 API |
| map 后立即 flip | limit 变成 0，读不到文件内容 | 映射完成后直接读取 |
| 以为关闭 channel 会 unmap | 映射仍存活，旧文件资源无法按预期释放 | 独立管理映射及读者生命周期 |
| 以为 direct 等于零拷贝或 Direct I/O | 性能预期错误 | 明确实际数据路径和平台语义 |
| 映射期间截断文件 | 已映射区域可能无法访问 | 使用独立版本文件更新 |
| 以为 load 会锁住全部页面 | 内存压力下仍可缺页 | 按工作集观察驻留与尾延迟 |

## 10. 最佳实践：面向只读压缩 Trie / 索引

### 推荐架构

```text
构建线程：编码 -> 校验 -> flip/映射完成 -> 安全发布
                                    |
                        共享只读 ByteBuffer
                         /        |        \
                    查询 A      查询 B      查询 C
                 绝对偏移读取 / 独立 duplicate 游标
```

- 在构建阶段完成写入；发布后视为不可变，禁止任何可写别名继续修改。
- 节点定位以**绝对偏移**为主，避免为了读取固定字段反复修改 position。
- 节点含变长编码时，可创建局部 `duplicate()` 维护解析游标。
- 对子节点偏移使用 `long` 做计算，先校验范围，再安全转换为 `int`；尤其注意相对偏移累加溢出。
- 字节序在格式规范中固定，并在每个新视图上显式设置。
- 不要预设 direct/mmap 一定更快：分别测量随机读、顺序读、缺页、GC 压力、吞吐和尾延迟。
- mmap 的数据是否常驻物理内存取决于 OS 页缓存；访问性能还受访问局部性、TLB、缺页和底层介质影响。
- 如果索引超过单个 ByteBuffer 的索引范围，使用分段文件映射，并明确跨段读取规则（见 7.6）。
- 内存构建的索引可选择 heap 或 direct；磁盘持久化且随机访问的索引可评估 mmap。direct 的数据仍需显式加载，mmap 的缺页可能发生在查询期间。
- 热更新采用独立版本文件并保留旧读者生命周期（见 7.5）；预算应包含新旧版本并存时的工作集和映射资源。

### 绝对偏移读取示例

```java
final class TrieView {
    private final ByteBuffer bytes;

    TrieView(ByteBuffer initialized) {
        bytes = initialized.asReadOnlyBuffer().order(ByteOrder.LITTLE_ENDIAN);
    }

    int childCount(int nodeOffset) {
        // 假设节点布局：offset+0 存 4 字节 childCount
        if (nodeOffset < 0 || nodeOffset > bytes.limit() - Integer.BYTES) {
            throw new IndexOutOfBoundsException("nodeOffset=" + nodeOffset);
        }
        return bytes.getInt(nodeOffset);
    }

    ByteBuffer cursorAt(int nodeOffset) {
        ByteBuffer cursor = bytes.duplicate().order(ByteOrder.LITTLE_ENDIAN);
        cursor.position(nodeOffset);
        return cursor;
    }
}
```

## 11. 性能、内存预算与选型建议

### 11.1 根据访问模式选择

| 场景 | 优先考虑 | 原因 |
|---|---|---|
| 小型二进制编解码 | Heap ByteBuffer | 简单、分配成本较低 |
| 与通道频繁交换大块数据 | Direct ByteBuffer | 可减少某些路径的中间复制；需实测 |
| 大型只读磁盘索引 | MappedByteBuffer | OS 负责映射与分页；关注随机缺页 |
| 只读固定偏移字段 | 绝对 `getXxx(offset)` | 无共享游标修改 |
| 复杂变长字段解析 | `duplicate()` | 独立游标，不复制数据 |
| 限定子结构访问范围 | `slice()` | 将索引原点和 limit 局部化 |
| 必须隔离修改 | 分配并复制 | 视图共享不能提供快照隔离 |

不要凭直觉断言 `duplicate()` “零成本”：它不复制底层数据，但通常仍涉及视图对象创建；是否被 JIT 消除取决于实际代码路径。微基准建议使用 JMH，并模拟真实查询分布和热/冷缓存状态。

### 11.2 直接内存、映射长度与 RSS 分开观察

-Xmx 限制 Java 堆，不是整个进程的内存上限。HotSpot 中 -XX:MaxDirectMemorySize 可用于限制 NIO 直接缓冲区分配，但不是所有堆外内存的总限额，也不能把它当作 mmap 文件长度或进程 RSS 的统一上限。具体默认值与记账方式应按实际 JDK 验证，不依赖未声明的默认配置。

| 指标 | 回答的问题 | 注意事项 |
|---|---|---|
| Java 堆使用量 | 对象与数组用了多少堆 | 无法反映全部堆外占用 |
| direct buffer pool | 直接缓冲区的容量与分配估计 | 不等于所有 native memory |
| mapped buffer pool | 映射缓冲区的容量与分配估计 | 映射容量不等于实际驻留物理内存 |
| 进程 RSS | 当前进程驻留了多少物理页 | 共享文件页可出现在多个进程 RSS 中，不宜简单相加 |
| 系统页缓存、缺页与容器内存 | 工作集是否受内存压力影响 | 容器的文件页记账需按平台观察 |

使用标准管理 API 查看 JVM 提供的 buffer pools：

```java
for (java.lang.management.BufferPoolMXBean pool :
        java.lang.management.ManagementFactory.getPlatformMXBeans(
                java.lang.management.BufferPoolMXBean.class)) {
    System.out.printf("%s: count=%d, capacity=%d, memoryUsed=%d%n",
            pool.getName(), pool.getCount(),
            pool.getTotalCapacity(), pool.getMemoryUsed());
}
```

这些值是估计，capacity 与 memoryUsed 也可能因对齐、分配器等因素不同。mmap 的实际驻留和缺页还应结合 OS 指标观察。Linux 可进一步查看 /proc/<pid>/smaps；HotSpot 的 Native Memory Tracking 可辅助分析 JVM 原生内存，但不能当作覆盖所有外部分配的完整账本。

### 11.3 常见内存与延迟问题

| 现象 | 优先排查 | 改进方向 |
|---|---|---|
| Java 堆正常，却出现 direct buffer memory OOM | direct 配额、未释放引用、频繁分配 | 有界复用、明确所有权、控制并发缓冲区数量 |
| 热更新后占用持续升高 | 旧映射、旧查询、ThreadLocal 或缓存中的视图 | 读者退出协议、限制并存版本、清理长期引用 |
| mmap 启动首批查询很慢 | 冷页缓存和 major faults | 合理预热，观察工作集与存储延迟 |
| mmap QPS 尚可，但 P99/P999 突增 | 内存压力、随机缺页、存储争用 | 测量尾延迟、改善局部性、减少工作集 |
| 映射容量很大，RSS 较小 | 页尚未驻留或已被回收 | 结合真实访问量判断，不能只看映射容量 |

基准至少区分冷启动、热缓存和内存压力下的状态；比较相同文件、查询分布、并发和内存预算。对压缩 Trie 而言，减少节点访问页数及改善局部性，常常比更换 buffer 类型更值得优先验证。

## 12. 与其他 Java API 的关系

### 12.1 相关容器与 I/O API

- `byte[]`：最直接的字节存储，适合小块处理；缺少内建游标、limit 和多类型端序访问。
- `DataInputStream` / `DataOutputStream`：面向流的基本类型编码，固定大端语义，适合顺序流式协议。
- `ByteArrayOutputStream`：可增长的字节输出容器；ByteBuffer 容量固定。
- `FileChannel` / `SocketChannel`：负责 I/O，ByteBuffer 负责交付字节与管理访问区间。
- `MemorySegment`（Foreign Function & Memory API，Java 22 正式版）：支持更丰富的生命周期管理和长索引内存访问；对于超大内存区域或外部内存交互值得单独研究。

### 12.2 Java 22+：MemorySegment 与 Arena

FFM API 在 Java 22 成为正式 API。MemorySegment 描述内存区域，支持 long 下标；Arena 管理相关区域的生命周期和线程访问规则。新版 FileChannel 提供返回 MemorySegment 的 map 重载，可将映射绑定到 Arena。

```java
// Java 22+；相应导入 java.lang.foreign.Arena、MemorySegment、ValueLayout。
try (java.lang.foreign.Arena arena = java.lang.foreign.Arena.ofConfined();
     FileChannel ch = FileChannel.open(path, StandardOpenOption.READ)) {
    long size = ch.size();
    if (size < Integer.BYTES) throw new IOException("文件不足 4 字节");
    java.lang.foreign.MemorySegment segment =
            ch.map(FileChannel.MapMode.READ_ONLY, 0, size, arena);
    int magic = segment.get(
            java.lang.foreign.ValueLayout.JAVA_INT_UNALIGNED
                    .withOrder(ByteOrder.LITTLE_ENDIAN), 0L);
}
// Arena 关闭后，不可再访问该映射或其视图。
```

ofConfined 适合单线程作用域；跨线程访问需考虑 ofShared，以及关闭前让全部读者退出。关闭 shared arena 不会自动等待业务查询完成。与 Java 17 的 GC 清理式映射相比，可关闭 Arena 提供明确的释放边界。

将超大 segment 转成 ByteBuffer 仍受 ByteBuffer 的 int 容量限制；需要先切片或直接使用 segment 的 long 下标 API。它与 ByteBuffer 在访问能力和生命周期方面存在差异，不应只把它理解成“更大的 ByteBuffer”。

## 13. 一页记忆卡

```text
allocate/wrap       -> Java 堆数组存储
allocateDirect      -> 原生直接内存；需显式 I/O
map                 -> 文件映射；访问可能触发缺页
load/isLoaded       -> 尽力预热 / 驻留提示
force               -> 映射写回；不等于释放
channel.close       -> 关闭通道；不等于解除映射
put                 -> position 前进
flip                -> 写完，准备读
get                 -> position 前进
rewind              -> 再从头读
clear               -> 准备覆盖（不清零）
compact             -> 保留未读字节，继续写
getInt(index)       -> 绝对读，不动 position
duplicate           -> 共享字节 + 独立游标
asReadOnlyBuffer    -> 共享字节 + 独立游标 + 此视图禁止写
slice               -> 共享某个子区间 + 新坐标系
order               -> 明确多字节端序
```

**最重要的设计原则：把 ByteBuffer 理解为“字节存储上的有状态视图”，而不是字节数组的别名。** 对于并发只读索引，优先使用不可变数据、安全发布和绝对偏移读取；只有确实需要顺序解析时再创建独立游标。

## 14. 延伸阅读（官方文档）

- [ByteBuffer API (Java 17)](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/nio/ByteBuffer.html)
- [Buffer API (Java 17)](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/nio/Buffer.html)
- [FileChannel API (Java 17)](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/nio/channels/FileChannel.html)
- [MappedByteBuffer API (Java 17)](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/nio/MappedByteBuffer.html)

- [BufferPoolMXBean API (Java 17)](https://docs.oracle.com/en/java/javase/17/docs/api/java.management/java/lang/management/BufferPoolMXBean.html)
- [Java 17 命令与 JVM 参数](https://docs.oracle.com/en/java/javase/17/docs/specs/man/java.html)
- [Linux 内存概念：虚拟内存、页缓存与缺页](https://docs.kernel.org/admin-guide/mm/concepts.html)
- [Arena API (Java 22)](https://docs.oracle.com/en/java/javase/22/docs/api/java.base/java/lang/foreign/Arena.html)
- [FileChannel API (Java 22，含 Arena 映射重载)](https://docs.oracle.com/en/java/javase/22/docs/api/java.base/java/nio/channels/FileChannel.html)
- [MemorySegment API (Java 22)](https://docs.oracle.com/en/java/javase/22/docs/api/java.base/java/lang/foreign/MemorySegment.html)
