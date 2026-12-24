# 从 CPU 指令集到语义检索：RAGFlow 与 Infinity 的架构及工作原理

> 版本：v2 · 2026-12-22（基于 2026-12-21 的 v1 修订）  
> 面向有 C、Go、Java、Linux 和数据库基础的后端工程师。从实际部署遇到的问题出发，理解 RAG 的理论、模型、数据库、硬件与运行机制。  
> 范围：整合本次关于 Embedding、模型产品线、RAGFlow 三类模型、Infinity CPU 指令集（x86 与 ARM）的全部技术讨论。实际镜像 tag、CPU 型号与错误日志尚未提供；本文的版本示例并非对本机的诊断。  
> 阅读目标：能够解释从上传文档到生成答案的完整链路，区分各层的职责，并独立进行初步的模型选型、容量估算与部署排查。

## 目录

- [第一篇　从外部知识到语义检索](#p1)
  - [第 1 章　为什么需要 RAG](#c1)
  - [第 2 章　Embedding：语义的向量表示](#c2)
  - [第 3 章　Infinity：向量存储与检索](#c3)
- [第二篇　RAGFlow 的体系结构](#p2)
  - [第 4 章　入库与查询的完整链路](#c4)
  - [第 5 章　Embedding、Rerank、Chat 的职责](#c5)
  - [第 6 章　模型兼容性与知识库生命周期](#c6)
- [第三篇　Infinity 的 CPU 硬件要求](#p3)
  - [第 7 章　指令集架构：x86-64 微架构级别与 ARM 架构版本](#c7)
    - [ARM 架构的配置类别与执行状态](#arm-profile)
    - [ARM 架构版本及指令集扩展](#arm-versions)
    - [ARM64 编译目标与跨架构对比](#arm-compile)
  - [第 8 章　SIMD 与向量计算加速](#c8)
    - [ARM 的 NEON、SVE 与 SVE2](#arm-simd)
  - [第 9 章　Docker、虚拟机与 CPU 兼容性排查](#c9)
    - [ARM64 的指令集检测与 Infinity 镜像选型](#arm-deploy)
- [第四篇　模型产品线与工程选型](#p4)
  - [第 10 章　四家厂商的 Embedding 产品线](#c10)
  - [第 11 章　国产开放权重模型及检索技术发展](#c11)
  - [第 12 章　资源成本与选型](#c12)
  - [第 13 章　部署与验证路线](#c13)
- [附录 A　回顾与自测](#a)
- [附录 B　参考资料](#b)

<a id="p1"></a>
# 第一篇　从外部知识到语义检索

<a id="c1"></a>
## 第 1 章　为什么需要 RAG

### 1.1 大语言模型与外部知识是两回事

大语言模型（Large Language Model，LLM）通过训练获得语言理解、生成及一定的推理能力。但其参数不等于实时、可维护的企业数据库。企业刚发布的内部技术规范、私有接口文档或自己编写的 Java 工程，未必存在于训练数据中。即使相关知识存在，模型也未必准确复述细节或提供出处。

假设企业有 100 GB 的技术文档，每次提问不可能将全部数据放入模型的上下文窗口（Context Window），也通常没有必要因此重新训练一个大模型。更经济的方式是先从大量知识中检索相关的一小部分，再将这些知识作为上下文交给大模型。

这就是检索增强生成（Retrieval-Augmented Generation，RAG）的基本思路。

```text
                        大量企业知识
                             │
                         检索相关内容
                             ▼
用户提出问题 ───► RAG 系统 ───► 相关知识片段 + 原始问题
                                      │
                                      ▼
                                大语言模型（LLM）
                                      │
                                      ▼
                                 有依据的回答
```

RAG 通常不必改变模型内部的参数，而是在推理时给模型提供需要的知识。文档更新可以通过更新知识库，而不是重新训练模型来实现。但 RAG 不能保证答案必然正确：若检索没有找到真正需要的信息，或模型误解了上下文，仍可能出错。

### 1.2 为什么传统关键词检索不够

对于熟悉 MySQL 全文索引（Full-text Index）的开发者，可以从倒排索引（Inverted Index）理解：搜索“epoll”，系统可以根据词项找到包含它的文档。

但如果用户问“Linux 如何同时处理大量网络连接”，相关片段可能只写了“epoll 实现 I/O 多路复用”。两者具有主题联系，却没有完全相同的关键词。传统检索可以通过分词、同义词词典、查询扩展改善效果，但很难列举出所有语言表达方式。我们希望系统根据语义而非仅根据字符或词项匹配，这便引出了语义检索（Semantic Search）。

<a id="c2"></a>
## 第 2 章　Embedding：语义的向量表示

### 2.1 Embedding 究竟是什么

嵌入（Embedding）是一种将数据表示为向量的技术。文本嵌入模型（Text Embedding Model）可以抽象成函数：

```text
Embed: Text → R^d
原始文本 ──► Embedding Model ──► [x1, x2, ... , xd]
```

d 是输出维度，每个元素通常是浮点数。一段长短不一的文本经过指定模型及其处理规则，可以被转换成固定维度的稠密向量（Dense Vector）。

| 输入文本 | 模型输出示意 |
| --- | --- |
| 如何提高 MySQL 查询性能 | [0.82, 0.35, -0.12, 0.76, …] |
| 数据库 SQL 查询优化方法 | [0.79, 0.38, -0.15, 0.73, …] |
| 路亚水滴轮如何选择 | [-0.23, 0.91, 0.62, -0.18, …] |

以上数值是虚构的。真正重要的不是输出数字，而是通过训练，让相关文本的向量在指定相似度度量下更接近。将字符串编码成 UTF-8 也会得到一串数字，但字节的数值距离通常不能直接表示语义。

```text
  语义空间 y
       ↑
       │      ● MySQL 查询性能
       │       ╲
       │        ● SQL 查询优化
       │
       │
       │                              ● 路亚水滴轮
       │
       └────────────────────────────────────────→ x

       同主题的文本相近；不相关主题可能相隔较远
```

图 2-1 是高维空间的二维概念示意，并非实际模型降维结果。实际模型通常输出数百至数千维。每一维也不是一个预先定义好的业务字段，例如并非第一维代表数据库、第二维代表钓鱼。语义信息通常分布于多个坐标及其组合关系。

### 2.2 从文本到向量的逻辑过程

常见文本编码模型可以分成三步：

1. 分词器（Tokenizer）将文本转换为 token 序列。
2. 编码网络结合 token 和上下文生成内部隐藏表示；同一个词在不同上下文中可能有不同表示。
3. 通过池化（Pooling）、特定 token 的输出或其他模型规定的方法，将序列表示转换成固定维度向量。部分模型还执行归一化、维度缩减等后处理。

```text
Text → Tokenizer → Token IDs → 编码网络 → 聚合/池化 → Embedding
```

不同模型的输入模板、查询/文档角色、池化和后处理可能不同。在工程中不必自行实现模型网络，但必须遵循它的 API 契约。

### 2.3 向量相似度

| 度量 | 含义 | 边界 |
| --- | --- | --- |
| 内积（Inner Product，IP） | 对应坐标相乘并求和 | 受向量方向与长度影响 |
| 余弦相似度（Cosine Similarity） | 衡量向量方向的一致程度 | 非零向量时取值 [-1,1] |
| 欧氏距离（Euclidean Distance，L2） | 两个空间点的距离 | 距离越小通常认为越近 |

对于非零向量 A、B：

$$
\cos(A,B)=\frac{A\cdot B}{\|A\|\|B\|}=\frac{\sum_{i=1}^{d}a_i b_i}{\sqrt{\sum_{i=1}^{d}a_i^2}\sqrt{\sum_{i=1}^{d}b_i^2}}
$$

设二维向量 A=(1,0)，B=(0.8,0.6)，C=(0,1)，三者长度均为 1，则 Cos(A,B)=0.8，Cos(A,C)=0。在该示例空间，B 比 C 更接近 A 的方向。当两个向量均归一化为单位向量时，余弦相似度等于内积。

相似度不是正确回答问题的概率，0.8 也不是所有模型普遍适用的阈值。分数分布应结合具体模型、数据集、任务与度量确定。

### 2.4 Embedding 与 Chat LLM

| 维度 | Embedding Model | Chat LLM |
| --- | --- | --- |
| 输入 | 文本，部分模型支持多模态 | 问题、提示词、上下文，部分支持多模态 |
| 输出 | 数值向量 | 自然语言或结构化生成结果 |
| 核心目的 | 表示和语义检索 | 理解、推理、生成 |
| 推理方式 | 通常一次编码取得向量 | 通常自回归生成 token |
| 典型实例 | BGE-M3、text-embedding-3-small | GPT、Claude、Gemini、DeepSeek 生成模型 |
| 在普通 RAG 流程中的调用 | 入库及查询 | 答案生成；也可能用于摘要、查询改写等 |
| 资源消耗 | 依模型及批量而定，通常低于大型生成模型 | 依模型规模及生成长度而定 |

即使模型底层可能存在共同的 Transformer 架构，二者也不是可直接互换的 API。

<a id="c3"></a>
## 第 3 章　Infinity：向量存储与检索

### 3.1 向量不是索引

Embedding 是语义特征提取过程；向量是生成的数据；向量索引是为提高检索效率而建立的数据结构。三者不能混为一谈。

假设 Linux 系统编程知识库中的文档被切成以下片段（Chunk）：

| Chunk ID | 文本 | Embedding Vector（虚构） |
| --- | --- | --- |
| 001 | fork 创建子进程 | [0.12, 0.83, …] |
| 002 | epoll 实现 I/O 多路复用 | [0.76, 0.21, …] |
| 003 | select 监听文件描述符 | [0.72, 0.25, …] |
| 004 | pthread 创建线程 | [0.15, 0.79, …] |
| 005 | mmap 实现内存映射 | [0.43, 0.18, …] |

实际记录还会包含数据集 ID、文档 ID、位置等元数据。本表仅是逻辑概念模型，并非 RAGFlow 内部的物理表结构。

当用户问“Linux 如何同时处理大量网络连接？”，系统取得查询向量并匹配候选向量。假设得到以下独立的演示结果（不是用表中省略后的坐标计算而得）：

```text
Chunk 002  epoll     ███████████████████  0.94
Chunk 003  select    █████████████████    0.87
Chunk 004  pthread   ██████████           0.51
Chunk 001  fork      ██████               0.32
Chunk 005  mmap      ████                 0.19
```

RAGFlow 可以选取相似度较高的片段，再提供给 LLM。

### 3.2 为什么需要向量索引

如果对每一条存储向量都计算一次距离，就形成精确的暴力搜索（Brute-force Search）。在数据量很大时，计算与读内存的成本会增长。

B+Tree 依赖键的有序性，而高维向量之间的空间距离很难通过单一、稳定的大小顺序表示。因此常见向量索引采用适合高维近邻搜索的结构。例如，分层可导航小世界图（Hierarchical Navigable Small World，HNSW）是一类近似最近邻（Approximate Nearest Neighbor，ANN）索引，将向量组织成多层邻接图，从上层快速接近目标区域，再在下层扩大候选范围。

```text
 HNSW 概念图（非 Infinity 实际索引数据）
 上层（稀疏）       A ───────────────── C
                   │                    │
 中层             A ───── B ──────── C ───── D
                  │       │          │       │
 底层（密集）     A──a──b──B──c──d──C──e──f──D
          上层粗定位 → 下层选择候选 → 计算向量距离
```

它通过牺牲一定精确性换取搜索效率，索引构建、搜索参数会影响召回率、内存和响应时间。向量索引减少候选计算数量，但每次距离计算仍需要计算设备执行，这也引出了第三篇的 SIMD 加速机制。

Infinity 是面向 AI 应用的数据库，支持稠密向量、稀疏向量、多向量、全文等检索能力；RAGFlow 实际使用哪类能力需看版本与配置。

### 3.3 为什么还需要全文检索

代码标识符、错误码、配置字段等词项的精确匹配具有意义。例如查询 EPOLLET 时，关键词匹配可能比宽泛的语义相似度更直接。混合检索（Hybrid Search）结合关键词检索和语义检索：

```text
                    用户查询
                   ╱        ╲
          关键词 / 全文检索   Embedding → 向量检索
                   ╲        ╱
                   候选结果融合
                        │
                 阈值过滤、排序
                        │
                  相关 Chunk 列表
```

具体系统可能使用加权分数、候选集合融合等方法。不同模型的原始分数不能默认直接比较或相加；需要考虑分数尺度和归一化。RAGFlow v1.1.0 Dataset 文档说明，无 Rerank 时可以组合关键词与向量余弦相似度，有 Rerank 时可以结合关键词和重排序分数。参见 [Notes and FAQs](https://ragflow.io/docs/v1.1.0/dataset_notes_and_faqs)。

<a id="p2"></a>
# 第二篇　RAGFlow 的体系结构

<a id="c4"></a>
## 第 4 章　入库与查询的完整链路

### 4.1 系统层次

RAGFlow 是一个开源 RAG 系统，负责文档理解与处理、检索编排和模型调用。Infinity 是 InfiniFlow 开发并可用于 RAGFlow 的文档检索引擎，Elasticsearch 等其他引擎也可按版本和配置选择。

```mermaid
flowchart TB
    U["用户 / 后端应用 / Agent"] --> R["RAGFlow：知识库管理、文档理解、检索与生成编排"]
    R --> E["Embedding：语义特征提取"]
    R --> D["Infinity 等文档引擎：存储、索引、检索"]
    R --> S["Rerank：相关性重排序（可选）"]
    R --> L["Chat LLM：理解、推理、生成"]
    E --> H["基础设施：CPU / GPU / 内存 / 磁盘 / 网络"]
    D --> H
    S --> H
    L --> H
```

以上为逻辑层次，并非部署拓扑。模型可运行在本地或通过远程 API 调用；其他元数据数据库、对象存储、缓存、消息组件等依具体版本和配置而定。

| 组件 | 层次 | 职责 |
| --- | --- | --- |
| RAGFlow | 应用与流程编排 | 文档解析、切片、数据集、检索和生成 |
| Embedding | 特征表示 | 将输入映射为向量 |
| Infinity | 存储与检索 | 持久化文本及索引数据，执行相似度、全文等检索 |
| Rerank | 精细排序 | 进一步评估问题与候选片段的相关性 |
| Chat LLM | 理解与生成 | 综合问题和检索片段生成答案 |
| CPU/GPU 等 | 基础设施 | 执行计算及访问数据 |

### 4.2 文档入库（Ingestion）

知识库中的 PDF 可能包含正文、图表、页眉页脚和扫描图片，一份 Markdown 可能有标题层级和代码块。因此，RAGFlow 首先需要解析文档，再根据策略切分内容。

```mermaid
flowchart TD
    F["PDF / Word / Markdown / 源代码等"] --> P["Document Parser：解析文本、布局与结构"]
    P --> C["Chunker：按策略切分"]
    C --> C1["Chunk 1"]
    C --> C2["Chunk 2"]
    C --> C3["Chunk 3"]
    C1 --> E["Embedding Model：批量生成向量"]
    C2 --> E
    C3 --> E
    E --> D["Infinity：文本、向量、元数据及索引"]
    C --> D
```

切片（Chunking）解决两个问题：适配模型输入长度，以及控制检索粒度。过短会使上下文丢失，过长可能混合多个主题，使单个向量难以很好表示具体问题，并增加处理成本。它与文档类型、任务及模型长度有关，不应固定为对所有文档都相同的值。

入库阶段通常批量调用 Embedding，持久化文档向量。Rerank 不需要对所有文档预先做排序。复杂解析、摘要、问题生成等功能也可能调用 LLM 或其他模型。

### 4.3 知识库查询（Retrieval & Generation）

```mermaid
flowchart TD
    Q["用户问题"] --> E["Embedding：问题 → 查询向量"]
    Q --> T["关键词 / 全文查询（按配置）"]
    E --> D["Infinity：召回"]
    T --> D
    D --> K["候选 Chunk（例如 Top 100）"]
    K --> CH{"启用 Rerank？"}
    CH -->|是| R["Rerank：评估问题与候选片段"]
    CH -->|否| S["沿用检索及混合排序结果"]
    R --> P["相关 Chunk（例如 Top 5）"]
    S --> P
    Q --> L["Chat LLM：问题 + 知识 + 会话上下文"]
    P --> L
    L --> A["生成答案及可追溯引用"]
```

Top 100 和 Top 5 仅是示意数量。查询向量必须与入库向量位于同一或明确兼容的空间，否则即使数学计算成功也可能得不到有意义的检索结果。流程图中的模型调用可以远程进行。

<a id="c5"></a>
## 第 5 章　Embedding、Rerank、Chat 的职责

### 5.1 为什么需要三个模型

| 模型 | 输入 | 输出 | 解决的问题 |
| --- | --- | --- | --- |
| Embedding（嵌入） | 一个问题或文档片段 | 向量 | 哪些知识可能相关？ |
| Rerank（重排序） | 问题与一个或一批候选文档 | 相关性分数或排序 | 哪些候选更能回答问题？ |
| Chat（对话生成） | 问题、检索结果、系统提示及上下文 | 生成文字或结构化内容 | 如何使用知识回答问题？ |

这实际上是一条由不同成本的算法组成的流水线。Embedding 和 Infinity 使大规模知识召回可行，Rerank 对召回质量进行精细化处理，Chat 最后将知识变成答案。

### 5.2 Embedding：大规模召回

假设数据库已保存 100 万个向量。用户提问时，查询只需要调用一次或按实际策略少量调用 Embedding，得到查询向量，然后可以通过索引和相似度计算寻找 Top-K。文档向量已经提前计算好，无需每次重新执行 100 万次模型推理。

这一过程属于召回（Recall）。它的目的是快速缩小候选范围，尽量覆盖真正相关的信息。召回可以使用向量检索、全文检索或两者结合。

### 5.3 Rerank：为什么相似度排序之后还要排序

Embedding 与 Rerank 的一个典型区别，可以通过双编码器（Bi-Encoder）与交叉编码器（Cross-Encoder）来理解。这不是对所有模型架构的绝对分类，而是常见实现的机制对照。

```text
             双编码器 Bi-Encoder
         用户问题                  文档片段
             │                        │
          独立编码                 独立编码
             │                        │
          查询向量 A               文档向量 B
             ╲                       ╱
               Similarity(A, B)
                       │
                 向量相似度分数

             交叉编码器 Cross-Encoder
          用户问题 + 候选文档片段
                       │
                  联合编码
      （考虑问题与文档中词语之间的相互关系）
                       │
                Relevance Score
                  相关性分数
```

双编码器为问题、文档分别生成表示，文档表示可以预先计算并建立向量索引。代价是问题与文档的交互受到向量压缩及相似度函数限制。它可能将主题类似但没有直接回答具体问题的内容排得很靠前。

交叉编码器通常将问题和候选片段一起输入模型，让模型直接考察二者之间的关系。例如，“ET 模式下为什么需要非阻塞 I/O”与“一般的 epoll 基础接口介绍”虽然主题非常接近，但后者未必解释为什么。联合编码有机会对这种区别做更精细的判断。

```text
用户问题：epoll 在 ET 模式下为什么需要使用非阻塞 I/O？

初次召回（Embedding 等）      重排序（Rerank）
1. epoll 基础接口       0.92  1. ET 模式与非阻塞 I/O  0.98
2. ET 模式与非阻塞 I/O  0.89  2. epoll 基础接口       0.73
3. Linux I/O 多路复用   0.86  3. Linux I/O 多路复用   0.52
```

示例分数为虚构，不同模型的评分尺度可能不同，不能直接将 0.98 与 0.92 解释为相同尺度上的提升。

为什么不用交叉编码器直接对全部 100 万个文档进行打分？因为其计算需要考虑问题与文档的配对关系，难以像双编码器那样把整个文档库的最终相关性计算提前完成。对所有候选逐个推理将带来巨大开销。所以通常先快速召回几十、几百个候选，再对其中的有限数量进行更细致的排序。

```text
        100 万个 Chunk
              │
      Embedding + Infinity
              ▼
       候选集 Top 100
              │
            Rerank
              ▼
       更相关的 Top 5
              │
            Chat
              ▼
            答案
```

Rerank 只能处理传给它的候选，如果正确答案已经在初次召回时被漏掉，通常无法通过重排序补救。扩大候选数量可能提高召回覆盖，但也会增加重排序成本。Rerank 是典型的精度—延迟取舍，因此不是所有 RAG 场景都需要。

RAGFlow v1.1.0 的 [Search Settings](https://ragflow.io/docs/v1.1.0/search_settings) 和 [Dataset FAQ](https://ragflow.io/docs/v1.1.0/dataset_notes_and_faqs) 均明确体现 Rerank 可选：不配置时仍可以通过已有的混合排序返回结果。

### 5.4 Chat：把相关片段变成答案

用户的意图并不只是得到若干文档片段，而是希望得到对问题的回答。因此，系统将相关 Chunk、原始问题和必要的会话上下文组装成模型输入，由 Chat LLM 分析、综合、组织表达。RAGFlow 还维护来源关联，以便返回可以追溯的引用。

若仅需要搜索结果，可能完全不需要生成型 Chat 模型；但普通的 RAG 知识库问答需要 Chat 模型负责生成。高级功能如查询改写、文档摘要、知识图谱抽取等也可能调用 LLM，不限于最终步骤。

### 5.5 面向接口的后端架构

用 Go 的接口设计来抽象职责，RAGFlow 类似一个编排层，调用能力不同的接口。以下是架构伪代码，不是 RAGFlow 源码，也不包含生产所需的鉴权、批量处理、超时重试、缓存、过滤和评分契约：

```go
type Chunk struct {
    ID        string
    Text      string
    Embedding []float32
}

type EmbeddingModel interface {
    Embed(ctx context.Context, text string) ([]float32, error)
}

type VectorStore interface {
    Insert(ctx context.Context, chunk Chunk) error
    Search(ctx context.Context, vector []float32, topK int) ([]Chunk, error)
}

type RerankModel interface {
    Rerank(ctx context.Context, query string, chunks []Chunk) ([]Chunk, error)
}

type ChatModel interface {
    Generate(ctx context.Context, prompt string) (string, error)
}
```

可以将各模型看作不同能力的服务接口。模型供应商可不同，调用协议也不一定一致，只要编排层有对应适配器。Infinity 不负责给文档做模型推理，Embedding 模型不是数据库，Chat 模型也不必直接扫描全部知识库。

<a id="c6"></a>
## 第 6 章　模型兼容性与知识库生命周期

### 6.1 为什么同样的向量维度还不够

不同 Embedding 模型通常经不同训练形成自己的表示空间。同一篇文档经过不同模型可能得到完全不同的向量坐标，即使它们都是 1024 维。

```text
     模型 A 的向量空间           模型 B 的向量空间
    ┌───────────────────┐      ┌───────────────────┐
    │   ● 文本 A         │      │   ● 文本 C         │
    │     ● 文本 B       │      │                   │
    │                   │      │                   │
    │          ● 文本 C  │      │          ● 文本 B  │
    │                   │      │           ● 文本 A │
    └───────────────────┘      └───────────────────┘
    A、B 在各自空间中都相近，但坐标系可能完全不同。
```

假设采用模型 A 将全部 100 万个 Chunk 向量化并保存，在查询时却使用不兼容的模型 B。向量长度相等，数据库或许可以接受并计算，但分数所依据的几何关系不是在同一个表示体系中学得的，语义排序就可能失去有效性。

通常，文档入库与问题查询必须使用同一模型及其相应的文档/查询预处理契约，或使用供应商明确设计为兼容且经过业务验证的模型。输出维度必须一致，但这仅是必要条件，不是充分条件。

一个值得关注的反例是 Voyage 的若干第四代通用模型：官方明确说明 voyage-4-large、voyage-4、voyage-4-lite、voyage-4-nano 的表示空间互相兼容。这允许某些非对称选型，但仍需选择相同输出维度、正确的输入类型与输出格式，并验证实际 RAGFlow 集成，不应将这种兼容性推广到没有明确保证的代码、多模态或其他模型。

### 6.2 更换组件的迁移成本

| 组件变化 | 是否通常需要重新向量化 | 原因 |
| --- | --- | --- |
| Chat 模型 | 否 | 在检索之后消费现有文档 |
| Rerank 模型 | 否 | 对查询时召回的文档重新排序 |
| Embedding 模型（不兼容） | 是 | 旧向量空间不能用于新查询空间 |
| Embedding 输出维度 | 通常是 | 向量字段和既有索引维度不匹配 |
| Chunk 切分规则 | 通常是 | 文本内容、粒度和对应向量发生变化 |
| 文档引擎或索引类型 | 不一定 | 如果向量仍兼容，可重新导入并建索引，无需重新推理；看导出能力和版本 |

RAGFlow 从 0.22.1 开始公开介绍了有数据的知识库更换 Embedding 时的兼容性检查：抽取少量已有 Chunk，用新模型重新编码后和旧向量比较，平均余弦相似度达到文档所述阈值时允许更换。该文档以 0.9 为阈值举例，具体实现应查看本机版本。该检查是启发式保护，不代表所有检索场景都已验证；实际还要运行代表性的检索测试。

迁移不兼容模型时，可以先对并行数据集使用新模型重新建立知识库，验证召回质量与容量，再切换业务流量。对于规模很大的数据集，这比直接覆盖旧知识库更有回退余地。

<a id="p3"></a>
# 第三篇　Infinity 的 CPU 硬件要求

<a id="c7"></a>
## 第 7 章　指令集架构：x86-64 微架构级别与 ARM 架构版本

### 7.1 CPU 指令集与软件的关系

指令集架构（Instruction Set Architecture，ISA）是软件和 CPU 硬件之间的接口。程序经过编译后，最终以该架构机器指令的形式运行。即使处于相同的 x86-64 或 AArch64 大架构下，不同 CPU 仍可能在标准版本、可选扩展指令和寄存器状态支持方面存在差异。

这与物理 Core、逻辑 CPU、缓存、Socket、NUMA 不是同一维度：这些概念描述计算资源和硬件拓扑；ISA 则描述软件可以使用的处理器指令及相关能力。

### 7.2 x86-64-v1 到 v4

为了让软件开发者可以面向统一的 CPU 特性集合编译，而不必为每个具体型号单独构建，x86-64 psABI 定义了累进的微架构级别（Micro-Architecture Levels）。

```text
┌──────────────────────────────────────────────────┐
│ x86-64-v4：v3 + 指定的 AVX-512 特性                │
│  ┌────────────────────────────────────────────┐  │
│  │ x86-64-v3：v2 + AVX/AVX2/FMA/BMI 等          │  │
│  │  ┌──────────────────────────────────────┐  │  │
│  │  │ x86-64-v2：v1 + SSE3/SSE4/POPCNT 等  │  │  │
│  │  │  ┌────────────────────────────────┐  │  │  │
│  │  │  │ x86-64 基线：基础指令、SSE/SSE2│  │  │  │
│  │  │  └────────────────────────────────┘  │  │  │
│  │  └──────────────────────────────────────┘  │  │
│  └────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────┘
```

| 基线级别 | 代表性新增特性（非全部基础级指令） |
| --- | --- |
| x86-64（也称 v1） | CMOV、CMPXCHG8B、FPU、MMX、SSE、SSE2 等 |
| x86-64-v2 | CMPXCHG16B、LAHF/SAHF、POPCNT、SSE3、SSSE3、SSE4.1、SSE4.2 |
| x86-64-v3 | AVX、AVX2、BMI1、BMI2、F16C、FMA、LZCNT、MOVBE、OSXSAVE |
| x86-64-v4 | AVX512F、AVX512BW、AVX512CD、AVX512DQ、AVX512VL |

更高的级别包含较低级别要求。对于 AVX 及 AVX-512，还需操作系统正确启用相关寄存器状态（例如通过 XCR0 检查），单靠 CPUID 的某个特性位不足以完整证明可用。准确的特性集合参见 [x86-64 psABI](https://gitlab.com/x86-psABIs/x86-64-ABI/-/blob/master/x86-64-ABI/low-level-sys-info.tex)。

这些级别不是 CPU 产品代数，也不是 Core i3、i5、i7 分类。知道 CPU 是 64 位并不能证明满足 v3。

### 7.3 为什么编译目标会成为运行条件

以 C 语言为例，在支持这些架构选项的 GCC 上可以分别编译：

```bash
gcc -O3 -march=x86-64-v2 main.c -o main-v2
gcc -O3 -march=x86-64-v3 main.c -o main-v3
```

编译器在 v3 目标下可以使用更高级指令对程序进行优化，而无需为每条路径都在运行时判断 CPU 是否支持这些扩展。若运行节点不支持这些指令，程序便可能无法运行。事实上，即使主程序本身使用低级别构建，其链接库、动态加载器、基础镜像中的运行时也可能具有更高要求。

另一种做法是基线构建加运行时分派（Runtime Dispatch）：根据 CPU 能力在标量、SSE、AVX 等实现中选择。它能兼顾兼容性与性能，但需要额外实现和测试。软件发行者也可以发布多个不同 CPU 基线的构建。

Infinity 官方 v0.7.4 二进制部署文档列出 x86_64 与 AVX2 要求。[Infinity Releases](https://github.com/infiniflow/infinity/releases) 中也有分为 x86_64-v2、v3、v4 的发布包；检索时 RAGFlow 主分支 Compose 采用带 x86_64-v3 后缀的 Infinity 开发版镜像。不能因此推断所有 Infinity 镜像均能在 v2 机器运行，也不能把单个版本的要求概括为全部版本。部署前应检查实际镜像 tag、对应发布说明和依赖要求。

<a id="arm-profile"></a>
### 7.4 ARM 架构的配置类别与执行状态

如果将 Infinity 部署到 ARM 服务器上，仍然需要考虑指令集兼容性。只不过不能再使用 x86-64-v2、v3 之类的特性集合判定 ARM CPU 的能力。ARM 通过架构配置类别（Architecture Profile）、架构版本（Architecture Version）以及具体指令集扩展（Instruction Set Extension）来规划处理器能力。理解这三者分别属于哪个层次，是进行软件选型的前提。

ARM 架构规范首先根据应用场景划分为 A、R、M 三类配置类别。

```mermaid
flowchart TB
    A["Arm Architecture"] --> P["A-Profile：Application（应用处理器）"]
    A --> R["R-Profile：Real-time（实时处理器）"]
    A --> M["M-Profile：Microcontroller（微控制器）"]
    P --> S["服务器、手机、桌面系统"]
    R --> T["实时控制、工业系统"]
    M --> U["低功耗嵌入式、MCU"]
    P --> V["Armv7-A / Armv8-A / Armv9-A"]
```

| 配置类别 | 全称 | 应用定位 |
| --- | --- | --- |
| A-Profile | Application Profile | 通用应用处理器，适合运行 Linux 等复杂操作系统 |
| R-Profile | Real-time Profile | 强调实时响应和确定性 |
| M-Profile | Microcontroller Profile | 面向微控制器、资源受限的嵌入式应用 |

A、R、M 并不是按性能高低划分的三个等级，而是面向不同场景的架构类别。本书关注的是 A-Profile，因为现代 ARM64 Linux 服务器、Apple M 系列桌面处理器、AWS Graviton 系列及 Neoverse 等通常属于这一体系。

Armv8-A 引入 64 位执行状态 AArch64 及其 A64 指令集。还存在 32 位执行状态 AArch32，使用 A32 或 T32 指令集；但具体处理器与操作系统是否支持 32 位执行，需要另行确认，不能因为处理器支持 AArch64 就假定必然能运行传统 32 位 ARM 程序。

```text
                  Armv8-A 架构
                  /          \
       AArch32 执行状态     AArch64 执行状态
          （32 位）            （64 位）
          /      \                │
        A32      T32              A64
        指令集    指令集          指令集
```

ARM64 是软件发行与平台描述中对 64 位 ARM 的常用名称，例如 Docker 的 linux/arm64；Linux 的 uname -m 通常报告 aarch64。它们在常规部署语境下指向同一类 64 位 ARM 平台，但都不是某个具体 ARM 架构版本或高级扩展的保证。

<a id="arm-versions"></a>
### 7.5 ARM 架构版本及指令集扩展

Armv8-A 出现后并非停留在一个固定不变的指令集合中，而是通过 Armv8.1-A、Armv8.2-A 等版本持续扩展，再发展到 Armv9-A 系列。这些版本会在前置基线的基础上增加指令和其他架构特性，同时还可能定义单独的可选扩展，以适应不同处理器设计。

```text
Armv7-A（常见 32 位 A-Profile）
    │
    ▼
Armv8-A（引入 AArch64）
    │
    ├── Armv8.1-A ── Armv8.2-A ── Armv8.3-A ── Armv8.4-A
    │                                                │
    │                                            Armv8.5-A
    │                                                │
    │                                            Armv8.6-A ── … ── Armv8.9-A
    │
    └── Armv9-A（与 Armv8.5-A 等基线有继承关系，并增加新能力）
            └── Armv9.1-A ── Armv9.2-A ── … 
```

注意：此图表达架构系列的演进关系，而不是一条严格单调的版本链。Armv9.0-A 并不直接继承 Armv8.9-A 的全部特性。例如 GCC 的 Armv9-A 默认编译目标包含 Armv8.5-A、SVE 与 SVE2；Armv9.1-A 又加入 BF16 和 I8MM。判断软件所需能力应看精确版本、扩展以及构建选项。

以下按 GCC 的 AArch64 目标选项及 ARM 架构资料整理有代表性的新增能力，而非完整的架构规范或所有可选特性清单。

| 架构版本 | 代表性能力 |
| --- | --- |
| Armv8.0-A（GCC：armv8-a） | A64、基础浮点与 Advanced SIMD |
| Armv8.1-A | LSE 原子操作、CRC 等 |
| Armv8.2-A | 浮点等架构增强；SVE 可作为扩展启用 |
| Armv8.3-A | 指针认证（Pointer Authentication，PAuth）等 |
| Armv8.4-A | 整数点积（Dot Product）、FP16 融合乘加等 |
| Armv8.5-A | 安全及指令能力增强 |
| Armv8.6-A | BFloat16（BF16）、8 位整数矩阵乘法（I8MM） |
| Armv9-A（也称 Armv9.0-A） | SVE、SVE2 等新一代向量处理能力 |
| Armv9.1-A | 在 Armv9-A 默认目标基础上增加 BF16、I8MM 等 |
| Armv9.4-A | SVE2.1 等增强能力 |

表中的能力既涉及架构演进，也涉及编译目标和可选扩展，不能将其理解为所有标称相应版本的硬件均具有表中所有扩展。例如 Armv8.2-A 可选 SVE，但仅凭支持 Armv8.2-A 不能断定 SVE 可用。不同厂商也可能在满足某个版本基线的同时实现更高版本中的某些特性。可参考 [GCC AArch64 Options](https://gcc.gnu.org/onlinedocs/gcc/AArch64-Options.html) 与 [ARM SVE 向量化说明](https://developer.arm.com/community/arm-community-blogs/b/servers-and-cloud-computing-blog/posts/a-case-study-in-vectorizing-haccmk-using-sve)。

<a id="arm-compile"></a>
### 7.6 ARM64 的编译目标与 x86-64 对比

在支持相应架构版本的 ARM64 GCC 上，可以将编译目标指定为不同的 A-Profile 基线：

```bash
gcc -O3 -march=armv8-a main.c -o main-v8
gcc -O3 -march=armv8.2-a main.c -o main-v82
gcc -O3 -march=armv8.6-a main.c -o main-v86
gcc -O3 -march=armv9-a main.c -o main-v9
```

还可以在架构目标上显式启用特定扩展：

```bash
# Armv8.2-A 基线上另外启用 SVE
gcc -O3 -march=armv8.2-a+sve main.c -o main-sve

# Armv8.2-A 基线上另外启用整数点积扩展
gcc -O3 -march=armv8.2-a+dotprod main.c -o main-dotprod

# 针对指定的处理器进行编译与调优
gcc -O3 -mcpu=neoverse-n1 main.c -o main-n1
```

这些命令用于说明编译目标选择，需要使用支持相应选项的 AArch64 编译器；若在 x86 主机编译 ARM64 目标，需相应交叉编译器及目标环境依赖。本次没有在实际 ARM 主机上编译或运行以上命令。

| GCC 参数 | 含义 |
| --- | --- |
| -march | 指定指令集架构及可使用的指令特性，决定生成代码的兼容性基线 |
| -mtune | 针对具体处理器的微架构进行调优，通常不改变 -march 所允许的指令范围 |
| -mcpu | 指定具体 CPU，通常同时影响指令选择和微架构调优 |

编译目标越高，编译器越有机会使用新指令改善计算吞吐，但二进制文件可能无法在不具备相应特性的处理器上运行。面向多款 CPU 分发时，可以选择较低的公共基线，或在基线之上通过运行时分派选择高级实现；面向已知的部署节点，也可以针对其 CPU 特性构建。

```text
维度                   x86 体系                     ARM 体系
─────────────────────────────────────────────────────────────────
指令集架构             x86-64                       A64（AArch64 状态）
特性/版本组织          x86-64-v1/v2/v3/v4           Armv8-A、Armv9-A 及子版本
扩展指令能力           SSE、AVX2、AVX-512            NEON、SVE、SVE2
具体 CPU 产品          Xeon、EPYC                   Apple M、Graviton
```

该图仅按概念层次对照。x86-64-v3 与 Armv8.3-A 不存在一对一的对应关系，数字 3 的含义完全不同。前者是 x86-64 psABI 的累进特性级别，后者是 ARM A-Profile 的架构版本。二者共同目的之一都是让软件能够明确表达其硬件兼容性要求。

<a id="c8"></a>
## 第 8 章　SIMD 与向量计算加速

### 8.1 一个具体的向量计算问题

从第 2、3 章可以知道，Infinity 需要频繁计算向量间的距离或相似度。对于两个 1024 维 Float32 向量，内积需要 1024 对元素的乘法与求和。余弦相似度还需要向量长度，若提前归一化，则可直接使用内积。

最简单的 C 语言实现为：

```c
#include <stddef.h>

float dot_product(const float *a, const float *b, size_t n) {
    float sum = 0.0f;
    for (size_t i = 0; i < n; i++) {
        sum += a[i] * b[i];
    }
    return sum;
}
```

这是算法示意，要求 a、b 指向至少 n 个有效 float 元素。编译器在某些优化和浮点语义条件下也可能自动向量化，不能仅凭代码中的 for 循环断定其生成了标量机器指令。

若有 100 万个 1024 维向量，精确遍历将涉及 10.24 亿个元素对的计算。HNSW 问题主要是如何减少需要比较的候选数量；SIMD 问题则是每次比较如何减少指令数量、提高计算吞吐量。两个优化层次相互独立，可以配合使用。

### 8.2 什么是 SIMD

单指令多数据（Single Instruction, Multiple Data，SIMD）通过一条指令在多个数据通道（lane）上执行同类运算。x86 CPU 的 SSE、AVX、AVX2、AVX-512 等扩展提供了相关能力；ARM64 也有 NEON、SVE、SVE2，见第 8.4 节。

```text
标量计算（示意，不代表 CPU 不能并行调度）
[a0] [a1] [a2] [a3] [a4] [a5] [a6] [a7]
  │    │    │    │    │    │    │    │
 ×b0  ×b1  ×b2  ×b3  ×b4  ×b5  ×b6  ×b7
  │    │    │    │    │    │    │    │
          分别计算各元素，然后汇总

256-bit SIMD（8 个 Float32 元素）
┌────┬────┬────┬────┬────┬────┬────┬────┐
│ a0 │ a1 │ a2 │ a3 │ a4 │ a5 │ a6 │ a7 │
└────┴────┴────┴────┴────┴────┴────┴────┘
                     × 单条向量指令
┌────┬────┬────┬────┬────┬────┬────┬────┐
│ b0 │ b1 │ b2 │ b3 │ b4 │ b5 │ b6 │ b7 │
└────┴────┴────┴────┴────┴────┴────┴────┘
                     ↓
一次操作得到 8 个乘积，之后仍需要累加与水平归约
```

| 扩展 | 典型向量寄存器宽度 | Float32 元素数量 |
| --- | ---: | ---: |
| SSE | 128 bit | 4 |
| AVX / AVX2 | 256 bit | 8 |
| AVX-512 | 512 bit | 16 |

AVX 提供 256 位浮点向量运算，AVX2 在此基础上进一步扩展整数向量操作；融合乘加（Fused Multiply-Add，FMA）将乘法和加法融合，通常只对组合结果执行一次舍入。例如用 FMA 向量指令可以在 8 个 lane 上执行类似 acc[i] += a[i] * b[i] 的计算。

不要把 8 个 lane 简单理解为应用性能一定提升 8 倍。加载数据、归约、内存带宽、缓存命中、CPU 指令吞吐、频率、索引访问模式等都会影响实际速度。FMA 和 SIMD 改变运算顺序也可能带来微小的浮点舍入差异。

### 8.3 C 语言对照实验

下例使用 x86 AVX/FMA intrinsic（编译器内建 SIMD 操作）实现一个带尾部处理的点积。要求支持 x86-64-v3 的真实运行 CPU 和 OS，以及具有相应 intrinsic 的 GCC 或 Clang。以独立文件 dot.c 保存：

```c
#include <immintrin.h>
#include <stddef.h>
#include <stdio.h>

static float dot_scalar(const float *a, const float *b, size_t n) {
    float sum = 0.0f;
    for (size_t i = 0; i < n; ++i) {
        sum += a[i] * b[i];
    }
    return sum;
}

static float dot_simd(const float *a, const float *b, size_t n) {
    __m256 acc = _mm256_setzero_ps();
    size_t i = 0;
    for (; n - i >= 8; i += 8) {
        __m256 va = _mm256_loadu_ps(a + i);
        __m256 vb = _mm256_loadu_ps(b + i);
        acc = _mm256_fmadd_ps(va, vb, acc);
    }

    float lanes[8];
    _mm256_storeu_ps(lanes, acc);
    float sum = 0.0f;
    for (size_t j = 0; j < 8; ++j) {
        sum += lanes[j];
    }
    /* 处理不足 8 个元素的尾部，避免越界读。 */
    for (; i < n; ++i) {
        sum += a[i] * b[i];
    }
    return sum;
}

int main(void) {
    float a[] = {1,2,3,4,5,6,7,8,9,10};
    float b[] = {2,2,2,2,2,2,2,2,2,2};
    const size_t n = sizeof a / sizeof a[0];
    printf("scalar = %.1f\n", dot_scalar(a,b,n));
    printf("simd   = %.1f\n", dot_simd(a,b,n));
    return 0;
}
```

```bash
gcc -O2 -march=x86-64-v3 -fno-tree-vectorize dot.c -o dot
./dot
objdump -d -M intel dot | grep -E 'vfmadd|vmovups'
```

预期两个输出都是 110.0，反汇编应可看到 SIMD/FMA 相关指令。-fno-tree-vectorize 是为了尽量保留标量对照（它不禁止显式 intrinsic）；编译器仍可能做其他优化甚至内联/常量折叠，不能将这个十元素示例作为性能基准。若要测量加速，需要足够大且运行时生成的数据、重复计时、误差控制和反汇编验证。生产实现还应考虑运行时 CPU 特性分派与浮点数数值稳定性。v1 编写时已在当时的 Linux 工作环境使用上述 GCC 参数进行编译与执行（另加 -Wall -Wextra），实际输出为 scalar = 110.0 和 simd = 110.0，反汇编看到了 vfmadd132ps 指令。此结果仅验证示例正确执行及 SIMD/FMA 指令确实出现，不代表用户部署主机已满足 v3，也不是性能测试。

<a id="arm-simd"></a>
### 8.4 ARM 的 NEON、SVE 与 SVE2

第 8.1 节的点积算法并不依赖 x86。无论 CPU 采用何种 ISA，两个向量的内积都需要求出对应元素的乘积并累加。差别在于底层处理器如何组织指令及寄存器，让相同算法可以批量计算。ARM 有自己的 SIMD 扩展，Infinity 在 ARM64 上运行时可以利用适合该架构的计算实现，但究竟使用了哪些实现需要查对应版本的源码、编译选项或反汇编。

#### 8.4.1 NEON：固定宽度向量计算

NEON（也称 Advanced SIMD，ASIMD）采用固定 128 位宽的向量寄存器。常见 AArch64 软件编译基线默认包含基础 Advanced SIMD。一个 128 位寄存器可以保存 4 个 Float32 元素，因此向量乘加指令可以并行处理这 4 个 lane。

```text
          ARM NEON（128 bit）
          ┌────┬────┬────┬────┐
          │ a0 │ a1 │ a2 │ a3 │
          └────┴────┴────┴────┘
                      × 分 lane 执行运算
          ┌────┬────┬────┬────┐
          │ b0 │ b1 │ b2 │ b3 │
          └────┴────┴────┴────┘
                      ↓
          ┌────┬────┬────┬────┐
          │ p0 │ p1 │ p2 │ p3 │
          └────┴────┴────┴────┘
                      ↓
                   累加归约
```

与第 8.2 节的 SSE、AVX 示意一样，这里展示的是批量运算，不等于实际硬件的吞吐率或完整点积指令数量。

#### 8.4.2 SVE：可伸缩向量扩展

SVE（Scalable Vector Extension，可伸缩向量扩展）是 ARM 的另一套向量指令扩展，而不是简单地将 NEON 寄存器变宽。它支持从 128 bit 到 2048 bit、以 128 bit 为步长的向量长度；某个 CPU 或运行环境实际提供的长度需要单独确认。其设计区别之一是向量长度无关编程（Vector-Length Agnostic，VLA）。

传统固定宽度 SIMD 实现常将循环步长与向量宽度绑定。例如 AVX-256 可按每轮 8 个 Float32 进行计算；NEON 可按每轮 4 个处理。如果想在具有不同硬件向量宽度的 SVE CPU 上运行同一份二进制程序，则可以使用 SVE 的长度无关指令、谓词和步进能力，让程序在执行时依据有效向量长度确定每轮处理多少个元素。

| 向量扩展 | 向量宽度 | 单个向量可容纳 Float32 元素数 |
| --- | ---: | ---: |
| x86 SSE / ARM NEON | 128 bit（固定） | 4 |
| x86 AVX / AVX2 | 256 bit（最大宽度） | 8 |
| x86 AVX-512 | 512 bit（最大宽度） | 16 |
| ARM SVE（举例） | 128 / 256 / 512 / 2048 bit | 4 / 8 / 16 / 64 |

```text
固定宽度 SIMD                           可伸缩向量 SVE（举例）
SSE / NEON  128  ■■■■                  同一份 VLA 代码
AVX         256  ■■■■■■■■                       │
AVX-512     512  ■■■■■■■■■■■■■■■■          查询可用向量长度
                                              │
                            ┌─────────────────┼───────────────────┐
                         128 bit           256 bit             512 bit
                         ■■■■              ■■■■■■■■            ■■■■■■■■■■■■■■■■
                         4 lane            8 lane              16 lane
```

每个方格代表一个 Float32 元素。2048 bit 对应 64 个元素，未在图中逐格绘制。支持不同 SVE 向量长度的 CPU 可以运行按 VLA 方式编写的同一份程序；具体 CPU 必须支持程序使用的所有 SVE 指令，操作系统还需要正确启用相关状态。若使用编译选项生成固定向量长度的 SVE 代码，则不能直接套用 VLA 的兼容性结论。

SVE 还支持按 lane 的谓词控制（Predication），可以标记本轮哪些元素有效。在向量长度不是数据长度整数倍时，这有助于编写尾部处理逻辑而不必越界读写。VLA 的意义在于降低软件与具体硬件向量宽度的绑定，而不意味着任意 SVE 代码都自动兼容所有处理器，也不能仅凭向量长度预测性能。

#### 8.4.3 SVE2 及其他专用扩展

SVE2 在 SVE 的基础上增加了更多操作能力，将适用范围进一步扩展至广泛的数据处理任务。SVE2 并不意味着必须有比 SVE 更宽的向量寄存器，其主要意义在于指令能力的进一步发展。

计算密集型软件还可能根据数据类型和任务利用点积（Dot Product）、BF16、整数矩阵乘法 I8MM 或 SME（Scalable Matrix Extension，可伸缩矩阵扩展）等特性。

| 功能类别 | x86 的代表性能力 | ARM 的代表性能力 |
| --- | --- | --- |
| 基础 SIMD | SSE | NEON（ASIMD） |
| 进一步向量计算 | AVX、AVX2、AVX-512 | SVE、SVE2 |
| 低精度浮点计算 | FP16、BF16 相关扩展 | FP16、BF16 相关扩展 |
| 矩阵运算 | AMX | SME |
| 加密算法加速 | AES-NI 等 | Cryptographic Extensions |
| 原子操作 | LOCK、CMPXCHG 等 | LL/SC、LSE 等 |

这是功能定位上的比较，不表示指令、向量宽度、性能或架构基线之间能够一一对应。并非每款 x86 CPU 都支持 AMX，也并非每款 ARM CPU 都支持 SVE2 或 SME；实际支持应由处理器及操作系统报告。

进一步阅读：[ARM 对 SVE/SVE2 与 NEON 的解释](https://developer.arm.com/community/arm-community-blogs/b/architectures-and-processors-blog/posts/sve-sve2-enablement-in-simd-library)、[ARM 关于 GCC 与 SVE 的说明](https://developer.arm.com/community/arm-community-blogs/b/tools-software-ides-blog/posts/getting-ready-for-sve-with-gcc-11)。

<a id="c9"></a>
## 第 9 章　Docker、虚拟机与 CPU 兼容性排查

### 9.1 Docker 为什么不能屏蔽缺失的 CPU 指令

```text
┌───────────────────────────┐
│ Infinity 进程             │ 执行二进制机器指令
├───────────────────────────┤
│ Docker 容器               │ 进程、文件系统、资源隔离
├───────────────────────────┤
│ Linux 内核                │ 管理运行与 CPU 状态
├───────────────────────────┤
│ 物理 CPU 或虚拟 CPU       │ 真正执行指令
└───────────────────────────┘
```

一般的 Linux 原生 Docker 容器不是 CPU 指令模拟器，直接使用宿主机的可用指令集。若程序执行了 CPU 不支持或操作系统未启用的指令，可能收到 SIGILL 信号，Shell 可能显示 Illegal instruction (core dumped)。有些运行时或动态链接器会在程序执行实际业务前直接检查 CPU 基线，并报告硬件不满足要求。

Docker Desktop 或 Kubernetes 运行在虚拟机时，需要关注虚拟 CPU（vCPU）实际上暴露的特性；物理 CPU 支持 AVX2 或 SVE 并不必然意味着虚拟机也可使用它。指定 linux/amd64 或 linux/arm64 平台本身不会补齐缺失的扩展指令，也不保证跨架构模拟环境足以满足需求。

### 9.2 逐层定位问题：物理机、虚拟机、容器、镜像

在实际 Infinity 所在 Linux 节点执行以下命令（如使用虚拟机，应分别确认物理宿主及虚拟机可用特性）：

```bash
uname -m
lscpu
grep -m1 -E '^(flags|Features)[[:space:]]*:' /proc/cpuinfo
docker compose config --images
docker compose ps
docker compose logs --tail=100 infinity
```

服务名 infinity 需和当前 Compose 一致。对于 x86-64，重点检查 v2 的 sse4_1、sse4_2、popcnt 等，v3 的 avx、avx2、fma、bmi1、bmi2 等。Linux 的 flag 名称不总与 psABI 表严格同名，例如 LZCNT 可能由 abm 表示，完整判断需综合特性与 OS 对 AVX 寄存器状态的支持，而非仅 grep avx2。

在较新 glibc 的 x86-64 系统，可以运行相应动态链接器的 --help，查看其 glibc-hwcaps 级别识别，例如 Debian/Ubuntu 常见路径：

```bash
/lib64/ld-linux-x86-64.so.2 --help
```

实际路径和功能依发行版及版本而异；glibc 的识别也是辅助信息，不替代目标程序的完整兼容性检查。对于反复崩溃的容器，可从同一节点的其他可运行容器或宿主机先检查 CPU 特性，不必强行启动有问题的二进制。

| 现象 | 优先检查 |
| --- | --- |
| 明确报告 CPU does not support x86-64-v3 | 镜像构建基线、节点或虚拟机特性 |
| Illegal instruction / SIGILL | 指令集、CPU 特性暴露、动态依赖；也可能是程序自身缺陷 |
| 镜像与节点 ISA 不同（如 ARM64 镜像与 amd64 节点） | 镜像架构、平台及模拟运行条件是否匹配 |
| aarch64 节点运行 ARM64 程序仍报 SIGILL | 实际 CPU/虚拟 CPU 是否支持二进制要求的 ARM 扩展，动态依赖是否兼容 |
| Infinity 正常但文档无法向量化 | Embedding 模型配置、长度、API 网络、配额 |
| 向量查询报维度不一致 | 数据集向量维度与模型输出契约 |
| 查询很慢且未崩溃 | 分别排查索引、CPU/内存、模型服务延迟、Rerank 候选规模 |

若确认为 CPU 基线问题，可选择官方提供并与当前 RAGFlow 版本兼容的较低基线构建、迁移到支持要求的节点，或切换到当前版本支持的其他文档引擎。若考虑自行编译，不能仅修改一个 -march 参数就假定整个依赖链兼容，需要检查编译和依赖配置并验证性能、功能。

更换 Embedding 服务并不能让本地 Infinity 突然支持缺失的指令。因此这两个部署问题分别属于基础设施兼容性与模型能力配置，不是同一个故障。

<a id="arm-deploy"></a>
### 9.3 ARM64 的指令集检测与 Infinity 镜像选型

#### 9.3.1 检测运行节点的 ARM CPU 特性

在真正执行 Infinity 容器的 ARM64 Linux 节点查看：

```bash
uname -m
lscpu
grep -m1 '^Features[[:space:]]*:' /proc/cpuinfo
```

uname -m 通常返回 aarch64，而 Features 字段比单纯的架构名称更有助于判断 CPU 扩展能力。假设某个运行环境报告如下特性（仅为示意，不是本次实测输出）：

```text
Features : fp asimd aes pmull sha1 sha2 crc32 atomics fphp asimdhp asimddp sve sve2
```

| Linux Feature 标志 | 对应的能力 |
| --- | --- |
| fp | 基础浮点运算 |
| asimd | Advanced SIMD / NEON |
| atomics | LSE 原子操作 |
| fphp | 标量半精度浮点能力 |
| asimdhp | Advanced SIMD 半精度浮点能力 |
| asimddp | Advanced SIMD 整数点积 |
| sve | 可伸缩向量扩展 |
| sve2 | 第二代可伸缩向量扩展 |
| i8mm | 8 位整数矩阵乘法 |
| bf16 | BFloat16 相关计算能力 |

如果开发需要兼容多类 ARM64 处理器的 C/C++ 基础库，可以在程序运行时通过 Linux 的 getauxval() 获取 AT_HWCAP 与 AT_HWCAP2 的硬件能力位。以基础 NEON 和 SVE 为例，HWCAP_ASIMD 与 HWCAP_SVE 分别表述相应的用户态能力，SVE2 使用 HWCAP2_SVE2 等标志。运行时先判断特性，再选择适合的实现，避免执行不受支持的高级指令。

```text
          应用启动 / 运行时能力检测
                         │
                  getauxval(HWCAP)
                         │
         ┌───────────────┼─────────────────┐
         │               │                 │
      基线实现        NEON 优化         SVE 优化
      保持兼容        已确认可用        已确认可用
```

这是运行时分派的概念示意。程序自身必须以能在目标机器运行的基线构建，高级代码应隔离到相应的函数或模块中，并且调用前进行正确的能力检测；否则可能在分派逻辑执行前就因不支持的指令失败。完整的 Linux ARM64 hwcaps 语义见 [ARM64 ELF hwcaps](https://docs.kernel.org/arch/arm64/elf_hwcaps.html)。

#### 9.3.2 在 Infinity 中如何选择镜像

截至 2026-12-22，Infinity 官方 Docker Hub 标签列表中可核实有如下相同版本的不同架构构建：

| 镜像 Tag（版本示例） | 平台与构建定位 |
| --- | --- |
| infiniflow/infinity:v0.7.5-x64-v2 | linux/amd64，x86-64-v2 |
| infiniflow/infinity:v0.7.5-x64-v3 | linux/amd64，x86-64-v3 |
| infiniflow/infinity:v0.7.5-x64-v4 | linux/amd64，x86-64-v4 |
| infiniflow/infinity:v0.7.5-arm64 | linux/arm64，ARM64 构建 |

资料：[Infinity Docker 镜像标签](https://hub.docker.com/r/infiniflow/infinity/tags)。

对于 ARM64 节点，AVX2 和 AVX-512 是 x86 扩展，不是 ARM64 原生程序的硬件要求；但 ARM64 镜像标签不等同于完整的 ISA 特性声明。该 ARM64 构建的精确编译基线、是否要求某个可选扩展以及动态依赖的具体最低要求，本次没有通过构建配置或反汇编确认。因此不应据此承诺所有 ARM64 设备都可以运行该镜像。以上 tag 只是公开的版本示例，不建议跳过当前 RAGFlow 与 Infinity 的兼容性矩阵直接替换线上版本。

实际排查时可以沿着下面的顺序进行：

```text
查看节点架构（uname -m）
          │
          ▼
确定镜像平台（amd64 / arm64）
          │
          ▼
核对具体镜像 tag、构建基线和依赖要求
          │
          ▼
确认实际运行 CPU / vCPU 的可用指令集及 OS 支持
          │
          ▼
启动服务并检查日志、健康状态与真实检索
```

这与 x86 的排查方法本质一致。低基线可以提高硬件兼容性；高基线或特定扩展可能带来更好的计算吞吐量。实际效果需要结合 Infinity 的计算内核、索引、内存访问及运行环境验证。

<a id="p4"></a>
# 第四篇　模型产品线与工程选型

<a id="c10"></a>
## 第 10 章　四家厂商的 Embedding 产品线

### 10.1 总览与时间范围

以下为截至 2026-12-21 查阅的主要公开 Embedding 产品线。不是所有历史模型的全集，也不是统一基准上的性能排名。产品名称、定价、可用区域、接口和状态可能变化，实际接入需以厂商及 RAGFlow 当前版本为准。

OpenAI 与 Google 各自提供 Embedding 产品线；Anthropic（Claude）官方明确不提供自研的公开 Embedding 模型，推荐第三方 Voyage AI（现属 MongoDB）。DeepSeek 官方公开 API 文档截至查阅时未列出独立的 Embedding 模型或 embeddings 接口。不能把此说法推广为其他服务商没有基于 DeepSeek 技术提供类似产品。

| 厂商/来源 | 模型 ID | 默认向量维度 | 主要定位 |
| --- | --- | ---: | --- |
| OpenAI | `text-embedding-3-small` | 1536 | 通用、低成本 |
| OpenAI | `text-embedding-3-large` | 3072 | 高精度、多语言 |
| Google | `gemini-embedding-001` | 3072 | 文本、多语言、代码 |
| Google | `gemini-embedding-2` | 3072 | 原生多模态 |
| Anthropic（Claude） | 无自研公开模型 | — | 官方推荐 Voyage AI |
| Voyage AI（第三方） | `voyage-4-large` | 1024 | 通用高质量、多语言 |
| Voyage AI（第三方） | `voyage-4` | 1024 | 质量与开销均衡 |
| Voyage AI（第三方） | `voyage-4-lite` | 1024 | 低延迟、低成本 |
| Voyage AI（第三方） | `voyage-4-nano` | 1024 | 开放权重、本地部署 |
| Voyage AI（第三方） | `voyage-code-4` | 1024 | 专门面向代码检索 |
| Voyage AI（第三方） | `voyage-multimodal-3.5` | 1024 | 多模态检索 |
| Voyage AI（第三方） | `voyage-context-4` | 1024 | 上下文感知切片检索 |
| DeepSeek | 未发现官方公开 Embedding API 模型 | — | 可用作 Chat 生成模型 |

补充修正：此前聊天表格将 voyage-4-nano 的默认维度标为 2048，官方文档实际给出的默认值为 1024，2048 为可选输出。OpenAI 官网 API 参考列出的输入上限为 8192 tokens；某些示例客户端使用更保守的 8191 上限，本文以 API 参考的 8192 为准。

### 10.2 OpenAI：第三代文本 Embedding

| 参数 | text-embedding-3-small | text-embedding-3-large |
| --- | ---: | ---: |
| 默认向量维度 | 1536 | 3072 |
| API 输入上限（单项 token） | 8192 | 8192 |
| 可调输出维度 | 支持 | 支持 |
| 多语言 | 支持 | 支持 |
| 原生图片、音频、视频 | 不支持 | 不支持 |
| 在线 API 输入价格（美元 / 百万 token） | 0.02 | 0.13 |
| 本地权重部署 | 不提供 | 不提供 |

价格为所查官网的标准输入价，不包括其他模型调用，批处理及后续调整以计价页为准。两款模型本身不是 Chat 模型，其正式 Embedding 端点为 /v1/embeddings。只需要验证 RAGFlow 整体流程时，small 是可以优先测试的选项，large 是否有意义需比较自己的检索数据。

资料：[OpenAI Vector Embeddings](https://developers.openai.com/api/docs/guides/embeddings)；[small](https://developers.openai.com/api/docs/models/text-embedding-3-small)；[large](https://developers.openai.com/api/docs/models/text-embedding-3-large)；[Embeddings API reference](https://developers.openai.com/api/reference/go/resources/embeddings/methods/create)。

### 10.3 Google Gemini：从文本走向原生多模态

| 参数 | gemini-embedding-001 | gemini-embedding-2 |
| --- | ---: | ---: |
| 默认/最大输出维度 | 3072 | 3072 |
| 最大序列长度 | 2048 tokens | 8192 tokens |
| 自定义输出维度 | 支持 | 支持 |
| 文本 | 支持 | 支持 |
| 图片、音频、视频 | 不支持 | 支持 |
| PDF 直接输入 | 不支持 | 支持（受 API 文件/页数限制） |
| 本地权重部署 | 不提供 | 不提供 |

gemini-embedding-2 将多种模态的数据映射进统一语义空间。其意义不只是“可以输入图片”，而是能尝试用文本查询找到对应的图像、文档、音频或视频，或者跨模态比较相似性。实际输入模态、请求长度、文件限制依接口；模型能力不等于 RAGFlow 当前版本的适配器一定调用全部模态。

```text
                多模态输入
  文本       图片        音频      视频        PDF
    ╲         ╲          │         ╱          ╱
       ┌───────────────────────────────┐
       │     Gemini Embedding 2        │
       └───────────────────────────────┘
                       │
                       ▼
             统一的语义向量空间
       ┌───────────────────────────────────────┐
       │  ● 海浪文字       ■ 海滩照片          │
       │     ▲ 海浪音频                        │
       │                                       │
       │                  ● 数据库文档         │
       │                    ■ 索引结构图       │
       └───────────────────────────────────────┘
```

不同图形代表不同模态，同一主题的数据可以靠近。此处也只是概念图，并非实际向量测量。RAGFlow 可以将 PDF 解析为文本再使用文本模型，即使不使用原生 PDF Embedding；如要保留图像内容或做跨模态检索，需要相应的解析、模型调用、存储与查询链路支持。

资料：[Google 文本 Embedding](https://docs.cloud.google.com/gemini/platform/models/embeddings/get-text-embeddings)；[Gemini Embedding 2](https://docs.cloud.google.com/gemini/platform/models/gemini/embedding-2)；[多模态 Embedding](https://docs.cloud.google.com/gemini/platform/models/embeddings/get-multimodal-embeddings)。

### 10.4 Anthropic 与 Voyage AI：检索领域的专门产品线

Claude 是 Anthropic 的生成式模型品牌，而非 Voyage 的 Embedding 品牌。Anthropic 文档推荐的 Voyage 是独立的模型供应商，现属 MongoDB。

| 模型 | 输入长度说明 | 默认维度 | 定位 |
| --- | --- | ---: | --- |
| voyage-4-large | 32,000 tokens | 1024 | 通用高精度、多语言 |
| voyage-4 | 32,000 tokens | 1024 | 通用品质及成本均衡 |
| voyage-4-lite | 32,000 tokens | 1024 | 低延迟、低成本 |
| voyage-4-nano | 32,000 tokens | 1024 | 开放权重 |
| voyage-code-4 | 32,000 tokens | 1024 | 源代码检索、Coding Agent |
| voyage-multimodal-3.5 | 32,000 tokens 上下文，并有模态限制 | 1024 | 文本和视觉等丰富内容 |
| voyage-context-4 | 每 Chunk 上下文窗口 32,000；整个上下文最多 120,000（有条件） | 1024 | 上下文感知切片向量化 |

上述模型的官方表通常还列出 256、512、2048 等可选维度。这里的长度是模型上下文参数，不等于一次批量请求允许无限数量文档；不同 API 有不同的请求总量和文件限制。

对开发人员而言，voyage-code-4 和 voyage-context-4 值得关注。前者专门考虑代码检索场景，适合代码知识库与 Coding Agent；后者试图改善 Chunk 脱离其上下文后语义模糊的问题，第 11 章会进一步解释。产品设计目标不代表在每个人的真实业务数据上都优于通用模型。

资料：[Anthropic Embeddings](https://platform.claude.com/docs/en/build-with-claude/embeddings)；[Voyage Text Embeddings](https://docs.voyageai.com/docs/embeddings)；[Voyage Multimodal Embeddings](https://docs.voyageai.com/docs/multimodal-embeddings)；[Voyage Contextualized Chunk Embeddings](https://docs.voyageai.com/docs/contextualized-chunk-embeddings)。

### 10.5 DeepSeek

截至本次查阅，DeepSeek 官方公开 API 的模型及接口文档不包含独立 Embedding 模型/端点。RAGFlow 完全可以使用 DeepSeek 作为 Chat 模型，同时使用 OpenAI、Voyage 或本地部署的 Qwen/BGE 进行 Embedding。

不要因为一个服务宣称兼容 OpenAI API 就假定它实现了 OpenAI 的全部端点。Chat Completions 与 Embeddings 是不同类型接口，需要分别确认。

资料：[DeepSeek Models & Pricing](https://api-docs.deepseek.com/quick_start/pricing/)；[DeepSeek Lists Models](https://api-docs.deepseek.com/api/list-models/)。

<a id="c11"></a>
## 第 11 章　国产开放权重模型及检索技术发展

### 11.1 Qwen 与 BGE

若用于私有化系统、中文企业内部知识库或代码检索，除了前述四家，还应考虑开放权重（Open-weight）模型。列出以下经官方模型卡核实的成熟示例，不宣称列尽国产最新产品。

| 模型 | 开发者 | 最大向量维度 | 模型上下文 | 本地部署 |
| --- | --- | ---: | --- | --- |
| Qwen3-Embedding-0.6B | 阿里巴巴 Qwen 团队 | 1024 | 32K tokens | 支持 |
| Qwen3-Embedding-4B | 阿里巴巴 Qwen 团队 | 2560 | 32K tokens | 支持 |
| Qwen3-Embedding-8B | 阿里巴巴 Qwen 团队 | 4096 | 32K tokens | 支持 |
| BGE-M3 | 北京智源人工智能研究院（BAAI） | 1024（稠密向量） | 8192 tokens | 支持 |

Qwen3-Embedding 支持多语言和代码，并提供可调整输出维度的能力。BGE-M3 可以输出稠密、稀疏及多向量表示；是否使用全部表示取决于模型服务、存储引擎和 RAGFlow 集成。Qwen3 也提供 Qwen3-Reranker-0.6B、4B、8B，可以用来验证重排序。

0.6B、4B、8B 指的是参数数量级，不是向量维数，也不等于实际运行内存。部署本地模型需要额外的推理框架、权重内存或显存、运行缓冲、批处理空间；不能只根据模型大小粗略判断机器是否能承担生产并发。使用 GPU 的服务还必须考虑驱动、容器运行时等兼容性。本地部署时也需确认许可和真实数据流向。

资料：[Qwen3-Embedding-8B 模型卡及系列列表](https://huggingface.co/Qwen/Qwen3-Embedding-8B)；[BGE-M3 模型卡](https://huggingface.co/BAAI/bge-m3)。

### 11.2 上下文感知的 Chunk Embedding

传统切片往往先独立取得每个 Chunk，再把它们分别编码。某段文档可能只写“该模式必须配合非阻塞 I/O 使用”，如果标题或上文已经被切到另一个片段，这个 Chunk 自身没有说明“该模式”指什么。

```text
原始文档
  Chunk 1：epoll 的 ET 模式
  Chunk 2：该模式必须配合非阻塞 I/O 使用
  Chunk 3：需要循环处理直到返回 EAGAIN

普通 Embedding：
  Chunk 1 → 向量 1
  Chunk 2 → 向量 2（缺少“该模式”的前文）
  Chunk 3 → 向量 3

上下文感知 Embedding：
  文档上下文 + Chunk 1/2/3
                 │
          考虑各片段所在语境
                 ▼
          向量 1、向量 2、向量 3
```

上下文感知模型尝试在保留逐片段向量的同时，让表示利用其所在文档的上下文，降低切片造成的语义歧义。传统系统也可以使用标题拼接、相邻片段重叠、父子 Chunk 或适当的查询扩展改善这个问题。这些方法并非完全等效，需比较检索质量、存储及模型调用成本。

<a id="c12"></a>
## 第 12 章　资源成本与模型选型

### 12.1 向量维度的成本

假设数据库以 Float32（32 位，即 4 字节）存储稠密向量，文本片段数为 N，维度为 d，则原始向量大小：

$$
S=N\times d\times 4\ \mathrm{bytes}
$$

以下按 1 GB=10^9 字节、1 GiB=2^30 字节计算。可以把聊天中的互动计算器转化为一张可手工复算的容量表：

| 向量维度 | 10 万 Chunk（GB） | 100 万 Chunk（GB） | 1000 万 Chunk（GB） | 100 万 Chunk（GiB） |
| ---: | ---: | ---: | ---: | ---: |
| 768 | 0.3072 | 3.072 | 30.72 | 2.86 |
| 1024 | 0.4096 | 4.096 | 40.96 | 3.81 |
| 1536 | 0.6144 | 6.144 | 61.44 | 5.72 |
| 2048 | 0.8192 | 8.192 | 81.92 | 7.63 |
| 2560 | 1.024 | 10.240 | 102.40 | 9.54 |
| 3072 | 1.2288 | 12.288 | 122.88 | 11.44 |
| 4096 | 1.6384 | 16.384 | 163.84 | 15.26 |

```text
100 万 Chunk，Float32 原始向量空间（GB）
 768  ████                   3.072
1024  █████                  4.096
1536  ████████               6.144
2048  ██████████             8.192
2560  █████████████         10.240
3072  ███████████████       12.288
4096  ████████████████████  16.384
```

以上只计算原始向量，不含原文、元数据、全文索引、HNSW 图边、缓存、副本、并发运行内存和存储引擎额外开销，也未考虑压缩与量化。数据库磁盘大小和内存使用量不必等于该数值。实际搜索每个候选的点积成本与维度相关，但实际延迟还与候选数、内存访问以及硬件有关。

如需快速手工计算其他数据量，可运行下面的 Python 示例，它只是容量公式而非服务部署脚本：

```python
N = 1_000_000
for d in (768, 1024, 1536, 2048, 2560, 3072, 4096):
    raw = N * d * 4
    print(f"{d:4d} dims: {raw/10**9:6.3f} GB, {raw/2**30:6.2f} GiB")
```

向量维度不是越高越好。更高维度可能包含更丰富的表达，但其质量还由训练数据、网络、目标任务、预处理等决定；不能仅凭维度推断模型性能。

### 12.2 初步模型选择

| 场景 | 建议先纳入测试的模型 | 判断依据 |
| --- | --- | --- |
| 快速验证 RAGFlow | text-embedding-3-small | 易接入、成本较低 |
| 高质量通用知识库 | text-embedding-3-large、voyage-4-large | 通用语义检索定位 |
| 中文企业知识库 | Qwen3-Embedding-4B、BGE-M3 | 多语言、可本地部署 |
| 源代码知识库 | voyage-code-4、Qwen3-Embedding 系列 | 代码检索定位 |
| 跨模态知识库 | gemini-embedding-2 | 多模态统一表示 |
| 较低资源本地部署 | Qwen3-Embedding-0.6B、BGE-M3 | 可下载权重；仍需要实测 |
| 私有化 | BGE-M3、Qwen3-Embedding 系列 | 本地模型与数据流可控 |
| 需要精细重排序 | Qwen3-Reranker 小模型起步或兼容的远程 Rerank | 在检索候选上验证收益与时延 |

上述是候选选型，并非性能排行榜，也不是保证当前镜像版本原生支持所有模型 ID。应先确认供应商认证方式、API 适配器、输入上限、输出维度、语言及数据出域要求，再根据业务集评估。

评估时尤其应区分：
- **召回质量：** 例如 Recall@K（相关文档中有多少被召回）。
- **排序质量：** 例如 nDCG@K（考虑相关性等级与排序位置）和 MRR（关注首个命中位置）。
- **生成质量：** 答案准确性、完整性、引用是否支撑结论。
- **运行成本：** 向量化吞吐、单次查询时延、P95/P99、费用、内存和索引存储。

应使用真实中文文档、错误码、代码片段、同义词、多文档问题等制作小规模测试集。用完全相同的查询比较有无 Rerank，再一次只改一个关键参数，避免把不同切片策略或不同 Chat 模型的影响误判为 Embedding 的差异。

<a id="c13"></a>
## 第 13 章　部署与验证路线

### 13.1 各能力允许跨厂商组合

```mermaid
flowchart TB
    A["RAGFlow：统一应用与流程编排"]
    A --> E["OpenAI Embedding 或本地 Qwen/BGE"]
    A --> I["Infinity：自建文档检索数据库"]
    A --> R["任意兼容 Rerank 服务（可选）"]
    A --> C["DeepSeek / GPT / Claude / Gemini Chat"]
```

例如 Chat 采用 DeepSeek，Embedding 采用 text-embedding-3-small，Infinity 本地部署。这四种角色没有必须使用同一供应商的绑定关系。在私有化环境中，若 Embedding、Rerank、Chat 任一调用远程 API，都会有发送文本或查询的潜在数据出域问题。需分别检查网络路径及数据治理约束；仅 Infinity 本地部署不能保证数据全部留在企业内网。

### 13.2 推荐的实施顺序

1. **确认硬件和基础组件。** 查看实际 CPU 架构及特性基线（x86-64 或 AArch64）、镜像 tag、服务日志、存储和内存；Infinity 能独立响应检索服务请求后，再排查应用。
2. **配置 Embedding 和 Chat。** 优先选 RAGFlow 已支持且可成功调用的模型。RAGFlow v1.1.0 官方配置说明将默认 LLM 和默认 Embedding 列为最低推荐配置；Rerank 有配置时可以设为默认，其他模态按需选择。
3. **创建一个小数据集。** 上传少量本人有权处理的文档，观察解析与 Chunk 内容，确认 Embedding 生成及索引建立成功。
4. **单独验证检索。** 在检索测试界面检查实际命中的 Chunk，不先依赖 Chat 模型输出判断检索质量。注意精确标识符与同义表达。
5. **检验生成。** 使用已知答案和源文档验证回答、引用与问题是否匹配；对知识库不存在的信息测试拒绝猜测或不确定表达。
6. **按需启用 Rerank。** 先保持其他参数不变，再测试排序是否改善及端到端延迟增加多少。
7. **评估规模并建立变更策略。** 记录 Embedding 模型 ID、版本、维度、解析和切片规则，观察服务指标，避免知识库投入生产后随意切换不兼容模型。

这不是一份特定版本的完整 Compose 文件。如果提供镜像 tag、CPU 型号、Compose 配置及报错日志，才能进一步给出与实际环境一致的部署调整方案。RAGFlow 的不同镜像与启动 profile 可能改变服务依赖。官方 Quickstart、Configurations、Configure Model Providers 应与部署版本匹配使用。

<a id="a"></a>
# 附录 A　回顾与自测

## A.1 最重要的心智模型

```text
应用层       RAGFlow：组织端到端流程
                 │
表示层       Embedding：使知识能被语义检索
                 │
检索层       Infinity：使知识能被高效检索
                 │
排序层       Rerank：在候选中优先选最相关的信息（可选）
                 │
生成层       Chat LLM：理解并利用知识生成回答

基础设施     CPU / GPU / 内存 / 磁盘 / 网络
             为上述组件提供实际运行条件
```

层次图描述的是各角色的主要作用，非绝对的物理上下级，也非所有阶段的完整顺序。例如入库与查询均使用 Embedding；关键词检索不一定需要与查询向量同样的前置处理。

| 术语 | 记忆点 |
| --- | --- |
| RAG | 先检索外部知识，再利用它生成答案 |
| Chunk | 文档中可单独检索的片段 |
| Embedding | 训练得到的语义空间表示 |
| 向量索引 | 加速近邻搜索的数据结构 |
| HNSW | 一种基于分层图的 ANN 索引 |
| Hybrid Search | 关键词与向量等检索能力的结合 |
| Bi-Encoder | 分别编码问题和文档，文档向量可预计算 |
| Cross-Encoder | 联合编码问题与候选，进行相关性评估 |
| Rerank | 重排序已召回候选，不能凭空恢复漏召回的内容 |
| Chat | 根据上下文生成答案 |
| ISA / SIMD | 机器指令能力与单指令多数据计算 |
| x86-64-v3 | 一组累进 CPU 特性基线，包括 AVX2 和 FMA，但不限于二者 |
| AArch64 / A64 | ARM 的 64 位执行状态及该状态下使用的指令集 |
| Armv8-A / Armv9-A | ARM A-Profile 架构版本，不是 x86-64 的微架构特性级别 |
| NEON / ASIMD | ARM 固定 128 位向量计算扩展 |
| SVE / SVE2 | ARM 可伸缩向量扩展及其增强指令能力 |
| HWCAP / HWCAP2 | Linux 向用户态程序报告硬件能力的标志集合 |

## A.2 自测问题

1. 为什么把 100 GB 文档上传到 RAGFlow 不等于训练一个自己的 Chat 模型？
2. 向量维度相同的两款 Embedding 模型为什么可能不能混合使用？
3. 1024 维 Float32 向量，在 100 万个 Chunk 时，仅原始向量消耗多少 GB？如果改用 3072 维呢？
4. 为什么 HNSW 与 SIMD 解决的不是同一个层面的问题？
5. 为什么不用 Cross-Encoder 对全部文档重排序？如果正解没有被召回，Rerank 能补救吗？
6. 容器镜像是 linux/amd64，但 v3 程序仍无法启动，可能的原因有哪些？
7. 如果只更换 DeepSeek Chat 为 Claude，是否要为整个知识库重新 Embedding？为什么？
8. 如果 Gemini Embedding 2 支持音频、视频和 PDF，是否代表现有 RAGFlow 部署自动获得跨模态检索？
9. Armv8.3-A 是否等价于 x86-64-v3？支持 AArch64 是否意味着支持 SVE？
10. NEON 与 SVE 在向量长度设计上有何不同？为什么同一份 SVE VLA 程序可能适配多种硬件？
11. ARM64 的 Infinity 镜像不能启动并出现 SIGILL，为什么不能只检查镜像架构？

**参考答案：** 1. 更新外部索引、在推理时提供上下文并不等于更新模型参数。2. 相同长度不保证语义空间兼容。3. 4.096 GB 与 12.288 GB，均不含索引等开销。4. HNSW 减少候选数量，SIMD 加速每次距离计算。5. 配对推理成本过高；无法恢复未提供给它的候选。6. CPU/虚拟 CPU 缺少特性、OS 未启用状态或依赖具备更高级别构建要求等。7. 通常不需要，因为生成模型消费现有检索结果。8. 不代表，解析、调用适配器、向量字段和查询流程也必须支持相应模态。9. 不等价，前者是 ARM 架构版本，后者是 x86 的特性基线；AArch64 不保证 SVE。10. NEON 固定为 128 位，SVE 可按运行环境使用不同的向量长度，支持按有效长度与谓词组织循环。11. arm64 只描述大的平台架构，实际二进制还可能依赖特定架构版本或扩展，必须检查 CPU、虚拟化、OS 和动态依赖。

<a id="b"></a>
# 附录 B　参考资料

下列为 v1 与 v2 查阅的公开资料（2026-12-21 至 2026-12-22）；文中各模型及特定版本结论应结合对应资料与实际运行环境理解。

- RAGFlow：[Quickstart](https://ragflow.io/docs)、[Model Providers 配置](https://ragflow.io/docs/v1.1.0/llm_api_key_setup)、[Search Settings](https://ragflow.io/docs/v1.1.0/search_settings)、[Dataset Notes and FAQs](https://ragflow.io/docs/v1.1.0/dataset_notes_and_faqs)、[版本 0.22.1 模型兼容性检查](https://ragflow.io/blog/ragflow-seamless-upgrade-from-0.21-to-0.22-and-beyond)、[主分支 Compose base](https://github.com/infiniflow/ragflow/blob/main/docker/docker-compose-base.yml)。
- Infinity：[项目主页及 README](https://github.com/infiniflow/infinity)、[v0.7.4 二进制部署](https://infiniflow.org/docs/deploy_infinity_server)、[Releases](https://github.com/infiniflow/infinity/releases)、[镜像 tags](https://hub.docker.com/r/infiniflow/infinity/tags)。
- 指令集：[x86-64 psABI 微架构特性定义](https://gitlab.com/x86-psABIs/x86-64-ABI/-/blob/master/x86-64-ABI/low-level-sys-info.tex)、[Red Hat 对 x86-64-v2 和 v3 的解释](https://developers.redhat.com/blog/2021/01/05/building-red-hat-enterprise-linux-9-for-the-x86-64-v2-microarchitecture-level)。
- ARM 架构与工具链：[Arm 架构与处理器介绍](https://developer.arm.com/community/arm-community-blogs/b/architectures-and-processors-blog/posts/arm-fundamentals-introduction-to-understanding-arm-processors)、[GCC AArch64 Options](https://gcc.gnu.org/onlinedocs/gcc/AArch64-Options.html)、[ARM SVE/SVE2 Enablement](https://developer.arm.com/community/arm-community-blogs/b/architectures-and-processors-blog/posts/sve-sve2-enablement-in-simd-library)、[GCC 11 与 SVE](https://developer.arm.com/community/arm-community-blogs/b/tools-software-ides-blog/posts/getting-ready-for-sve-with-gcc-11)、[Linux ARM64 ELF hwcaps](https://docs.kernel.org/arch/arm64/elf_hwcaps.html)。
- OpenAI：[Vector Embeddings](https://developers.openai.com/api/docs/guides/embeddings)、[small](https://developers.openai.com/api/docs/models/text-embedding-3-small)、[large](https://developers.openai.com/api/docs/models/text-embedding-3-large)、[API Reference](https://developers.openai.com/api/reference/go/resources/embeddings/methods/create)。
- Google：[Text Embeddings](https://docs.cloud.google.com/gemini/platform/models/embeddings/get-text-embeddings)、[Gemini Embedding 2](https://docs.cloud.google.com/gemini/platform/models/gemini/embedding-2)、[Multimodal Embeddings](https://docs.cloud.google.com/gemini/platform/models/embeddings/get-multimodal-embeddings)。
- Anthropic 与 Voyage AI：[Claude Embeddings](https://platform.claude.com/docs/en/build-with-claude/embeddings)、[Voyage Text Embeddings](https://docs.voyageai.com/docs/embeddings)、[Multimodal Embeddings](https://docs.voyageai.com/docs/multimodal-embeddings)、[Contextualized Chunk Embeddings](https://docs.voyageai.com/docs/contextualized-chunk-embeddings)。
- DeepSeek：[Models & Pricing](https://api-docs.deepseek.com/quick_start/pricing/)、[模型列表接口](https://api-docs.deepseek.com/api/list-models/)。
- 开放权重模型：[Qwen3 Embedding 系列模型卡](https://huggingface.co/Qwen/Qwen3-Embedding-8B)、[BGE-M3](https://huggingface.co/BAAI/bge-m3)。

> 图表说明：所有文本图、Mermaid 流程图、向量数值、相关性分数及候选规模均为说明机制的教学示意，而非实际基准测试结果；若 Markdown 阅读器不支持 Mermaid，可查看其源代码及相邻正文。聊天中的交互式容量计算器已转换成公式、表格和可运行的计算示例；ARM 的交互式 SVE 向量长度示意已转换为文本图与对比表，以使文档保持单文件和可移植性。
