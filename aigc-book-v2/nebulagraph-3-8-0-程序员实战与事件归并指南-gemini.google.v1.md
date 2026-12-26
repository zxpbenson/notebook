# NebulaGraph v3.8.0 程序员实战与事件归并指南

> **版本**：v1（2026-12-25）\
> **适用数据库版本**：NebulaGraph Community Edition v3.8.0（开源版）\
> **主力开发栈参考**：Java（`com.vesoft:client` 3.8.x）、PostgreSQL / MySQL、Redis、RAGFlow（`v0.27.2` + `infinity:v0.7.3-x64-v2`）

---

## 目录

* [前言与导读](#%E5%89%8D%E8%A8%80%E4%B8%8E%E5%AF%BC%E8%AF%BB)
  * [读者定位与前置基础](#%E8%AF%BB%E8%80%85%E5%AE%9A%E4%BD%8D%E4%B8%8E%E5%89%8D%E7%BD%AE%E5%9F%BA%E7%A1%80)
  * [学习目标](#%E5%AD%A6%E4%B9%A0%E7%9B%AE%E6%A0%87)
  * [分层阅读路线](#%E5%88%86%E5%B1%82%E9%98%85%E8%AF%BB%E8%B7%AF%E7%BA%BF)
  * [适用范围与版本边界](#%E9%80%82%E7%94%A8%E8%8C%83%E5%9B%B4%E4%B8%8E%E7%89%88%E6%9C%AC%E8%BE%B9%E7%95%8C)
* [1. 定位与边界：为什么是 NebulaGraph v3.8.0](#1-%E5%AE%9A%E4%BD%8D%E4%B8%8E%E8%BE%B9%E7%95%8C%E4%B8%BA%E4%BB%80%E4%B9%88%E6%98%AF-nebulagraph-v380)
  * [1.1 从关系型数据库的痛点说起](#11-%E4%BB%8E%E5%85%B3%E7%B3%BB%E5%9E%8B%E6%95%B0%E6%8D%AE%E5%BA%93%E7%9A%84%E7%97%9B%E7%82%B9%E8%AF%B4%E8%B5%B7)
  * [1.2 图数据库在 AI 平台本体服务里的角色](#12-%E5%9B%BE%E6%95%B0%E6%8D%AE%E5%BA%93%E5%9C%A8-ai-%E5%B9%B3%E5%8F%B0%E6%9C%AC%E4%BD%93%E6%9C%8D%E5%8A%A1%E9%87%8C%E7%9A%84%E8%A7%92%E8%89%B2)
  * [1.3 NebulaGraph v3.8.0 与常见存储组件对比](#13-nebulagraph-v380-%E4%B8%8E%E5%B8%B8%E8%A7%81%E5%AD%98%E5%82%A8%E7%BB%84%E4%BB%B6%E5%AF%B9%E6%AF%94)
  * [1.4 哪些事情不该交给 NebulaGraph v3.8.0](#14-%E5%93%AA%E4%BA%9B%E4%BA%8B%E6%83%85%E4%B8%8D%E8%AF%A5%E4%BA%A4%E7%BB%99-nebulagraph-v380)
* [2. 核心数据模型与分布式架构](#2-%E6%A0%B8%E5%BF%83%E6%95%B0%E6%8D%AE%E6%A8%A1%E5%9E%8B%E4%B8%8E%E5%88%86%E5%B8%83%E5%BC%8F%E6%9E%B6%E6%9E%84)
  * [2.1 核心数据模型：把本体落成点、边与属性](#21-%E6%A0%B8%E5%BF%83%E6%95%B0%E6%8D%AE%E6%A8%A1%E5%9E%8B%E6%8A%8A%E6%9C%AC%E4%BD%93%E8%90%BD%E6%88%90%E7%82%B9%E8%BE%B9%E4%B8%8E%E5%B1%9E%E6%80%A7)
  * [2.2 为什么这样设计：与关系型数据库的思维差异](#22-%E4%B8%BA%E4%BB%80%E4%B9%88%E8%BF%99%E6%A0%B7%E8%AE%BE%E8%AE%A1%E4%B8%8E%E5%85%B3%E7%B3%BB%E5%9E%8B%E6%95%B0%E6%8D%AE%E5%BA%93%E7%9A%84%E6%80%9D%E7%BB%B4%E5%B7%AE%E5%BC%82)
  * [2.3 三层分布式架构：Meta、Graph 与 Storage](#23-%E4%B8%89%E5%B1%82%E5%88%86%E5%B8%83%E5%BC%8F%E6%9E%B6%E6%9E%84metagraph-%E4%B8%8E-storage)
  * [2.4 一条查询请求是如何跑完的](#24-%E4%B8%80%E6%9D%A1%E6%9F%A5%E8%AF%A2%E8%AF%B7%E6%B1%82%E6%98%AF%E5%A6%82%E4%BD%95%E8%B7%91%E5%AE%8C%E7%9A%84)
* [3. 查询语言 nGQL 与本体建模用法](#3-%E6%9F%A5%E8%AF%A2%E8%AF%AD%E8%A8%80-ngql-%E4%B8%8E%E6%9C%AC%E4%BD%93%E5%BB%BA%E6%A8%A1%E7%94%A8%E6%B3%95)
  * [3.1 从 SQL 切换到图查询思维](#31-%E4%BB%8E-sql-%E5%88%87%E6%8D%A2%E5%88%B0%E5%9B%BE%E6%9F%A5%E8%AF%A2%E6%80%9D%E7%BB%B4)
  * [3.2 原生 nGQL 与 openCypher（MATCH）怎么选](#32-%E5%8E%9F%E7%94%9F-ngql-%E4%B8%8E-opencyphermatch%E6%80%8E%E4%B9%88%E9%80%89)
  * [3.3 高频 DDL 与 DML：建表、写入、更新与删除](#33-%E9%AB%98%E9%A2%91-ddl-%E4%B8%8E-dml%E5%BB%BA%E8%A1%A8%E5%86%99%E5%85%A5%E6%9B%B4%E6%96%B0%E4%B8%8E%E5%88%A0%E9%99%A4)
  * [3.4 高频图遍历：单跳、多跳、子图与路径](#34-%E9%AB%98%E9%A2%91%E5%9B%BE%E9%81%8D%E5%8E%86%E5%8D%95%E8%B7%B3%E5%A4%9A%E8%B7%B3%E5%AD%90%E5%9B%BE%E4%B8%8E%E8%B7%AF%E5%BE%84)
  * [3.5 索引机制与全文索引的真实代价](#35-%E7%B4%A2%E5%BC%95%E6%9C%BA%E5%88%B6%E4%B8%8E%E5%85%A8%E6%96%87%E7%B4%A2%E5%BC%95%E7%9A%84%E7%9C%9F%E5%AE%9E%E4%BB%A3%E4%BB%B7)
  * [3.6 本体服务常见建模模式](#36-%E6%9C%AC%E4%BD%93%E6%9C%8D%E5%8A%A1%E5%B8%B8%E8%A7%81%E5%BB%BA%E6%A8%A1%E6%A8%A1%E5%BC%8F)
* [4. 实战专题：CDC 零碎事件的消歧与归并完整 Solution](#4-%E5%AE%9E%E6%88%98%E4%B8%93%E9%A2%98cdc-%E9%9B%B6%E7%A2%8E%E4%BA%8B%E4%BB%B6%E7%9A%84%E6%B6%88%E6%AD%A7%E4%B8%8E%E5%BD%92%E5%B9%B6%E5%AE%8C%E6%95%B4-solution)
  * [4.1 问题复盘：为什么“张三跑步”和“穿花衣服的人跑步”会变成孤岛](#41-%E9%97%AE%E9%A2%98%E5%A4%8D%E7%9B%98%E4%B8%BA%E4%BB%80%E4%B9%88%E5%BC%A0%E4%B8%89%E8%B7%91%E6%AD%A5%E5%92%8C%E7%A9%BF%E8%8A%B1%E8%A1%A3%E6%9C%8D%E7%9A%84%E4%BA%BA%E8%B7%91%E6%AD%A5%E4%BC%9A%E5%8F%98%E6%88%90%E5%AD%A4%E5%B2%9B)
  * [4.2 为什么不能只靠 NebulaGraph v3.8.0 或直接塞进 RAGFlow](#42-%E4%B8%BA%E4%BB%80%E4%B9%88%E4%B8%8D%E8%83%BD%E5%8F%AA%E9%9D%A0-nebulagraph-v380-%E6%88%96%E7%9B%B4%E6%8E%A5%E5%A1%9E%E8%BF%9B-ragflow)
  * [4.3 总体架构：分层存储 + 粗筛召回 + LLM 精排 + 溯源归并](#43-%E6%80%BB%E4%BD%93%E6%9E%B6%E6%9E%84%E5%88%86%E5%B1%82%E5%AD%98%E5%82%A8--%E7%B2%97%E7%AD%9B%E5%8F%AC%E5%9B%9E--llm-%E7%B2%BE%E6%8E%92--%E6%BA%AF%E6%BA%90%E5%BD%92%E5%B9%B6)
  * [4.4 召回索引层选型对比（结合你的现有组件）](#44-%E5%8F%AC%E5%9B%9E%E7%B4%A2%E5%BC%95%E5%B1%82%E9%80%89%E5%9E%8B%E5%AF%B9%E6%AF%94%E7%BB%93%E5%90%88%E4%BD%A0%E7%9A%84%E7%8E%B0%E6%9C%89%E7%BB%84%E4%BB%B6)
  * [4.5 图模型与关系表设计：Evidence 层与 Canonical 层分离](#45-%E5%9B%BE%E6%A8%A1%E5%9E%8B%E4%B8%8E%E5%85%B3%E7%B3%BB%E8%A1%A8%E8%AE%BE%E8%AE%A1evidence-%E5%B1%82%E4%B8%8E-canonical-%E5%B1%82%E5%88%86%E7%A6%BB)
  * [4.6 两阶段归并流水线详解](#46-%E4%B8%A4%E9%98%B6%E6%AE%B5%E5%BD%92%E5%B9%B6%E6%B5%81%E6%B0%B4%E7%BA%BF%E8%AF%A6%E8%A7%A3)
  * [4.7 Java 工程集成与核心代码示意](#47-java-%E5%B7%A5%E7%A8%8B%E9%9B%86%E6%88%90%E4%B8%8E%E6%A0%B8%E5%BF%83%E4%BB%A3%E7%A0%81%E7%A4%BA%E6%84%8F)
  * [4.8 准实时触发、批处理与手工重放怎么选](#48-%E5%87%86%E5%AE%9E%E6%97%B6%E8%A7%A6%E5%8F%91%E6%89%B9%E5%A4%84%E7%90%86%E4%B8%8E%E6%89%8B%E5%B7%A5%E9%87%8D%E6%94%BE%E6%80%8E%E4%B9%88%E9%80%89)
  * [4.9 误合并回滚、幂等与并发安全](#49-%E8%AF%AF%E5%90%88%E5%B9%B6%E5%9B%9E%E6%BB%9A%E5%B9%82%E7%AD%89%E4%B8%8E%E5%B9%B6%E5%8F%91%E5%AE%89%E5%85%A8)
* [5. 性能特征与高频踩坑指南](#5-%E6%80%A7%E8%83%BD%E7%89%B9%E5%BE%81%E4%B8%8E%E9%AB%98%E9%A2%91%E8%B8%A9%E5%9D%91%E6%8C%87%E5%8D%97)
  * [5.1 VID 设计与分片倾斜坑](#51-vid-%E8%AE%BE%E8%AE%A1%E4%B8%8E%E5%88%86%E7%89%87%E5%80%BE%E6%96%9C%E5%9D%91)
  * [5.2 超级节点与多跳遍历爆炸](#52-%E8%B6%85%E7%BA%A7%E8%8A%82%E7%82%B9%E4%B8%8E%E5%A4%9A%E8%B7%B3%E9%81%8D%E5%8E%86%E7%88%86%E7%82%B8)
  * [5.3 Rank 语义误解：是覆盖还是多条边](#53-rank-%E8%AF%AD%E4%B9%89%E8%AF%AF%E8%A7%A3%E6%98%AF%E8%A6%86%E7%9B%96%E8%BF%98%E6%98%AF%E5%A4%9A%E6%9D%A1%E8%BE%B9)
  * [5.4 Schema 变更异步生效：刚建完就写报错](#54-schema-%E5%8F%98%E6%9B%B4%E5%BC%82%E6%AD%A5%E7%94%9F%E6%95%88%E5%88%9A%E5%BB%BA%E5%AE%8C%E5%B0%B1%E5%86%99%E6%8A%A5%E9%94%99)
  * [5.5 索引误区：LOOKUP、MATCH 与 GO 的边界](#55-%E7%B4%A2%E5%BC%95%E8%AF%AF%E5%8C%BAlookupmatch-%E4%B8%8E-go-%E7%9A%84%E8%BE%B9%E7%95%8C)
  * [5.6 事务与一致性边界：没有跨分片 ACID](#56-%E4%BA%8B%E5%8A%A1%E4%B8%8E%E4%B8%80%E8%87%B4%E6%80%A7%E8%BE%B9%E7%95%8C%E6%B2%A1%E6%9C%89%E8%B7%A8%E5%88%86%E7%89%87-acid)
  * [5.7 图空间隔离、TTL 与客户端连接池坑](#57-%E5%9B%BE%E7%A9%BA%E9%97%B4%E9%9A%94%E7%A6%BBttl-%E4%B8%8E%E5%AE%A2%E6%88%B7%E7%AB%AF%E8%BF%9E%E6%8E%A5%E6%B1%A0%E5%9D%91)
* [6. 进阶拓展与速查附录](#6-%E8%BF%9B%E9%98%B6%E6%8B%93%E5%B1%95%E4%B8%8E%E9%80%9F%E6%9F%A5%E9%99%84%E5%BD%95)
  * [6.1 在 Nebula 之上做定制的边界](#61-%E5%9C%A8-nebula-%E4%B9%8B%E4%B8%8A%E5%81%9A%E5%AE%9A%E5%88%B6%E7%9A%84%E8%BE%B9%E7%95%8C)
  * [6.2 SQL ↔ nGQL 思维与语法速查表](#62-sql--ngql-%E6%80%9D%E7%BB%B4%E4%B8%8E%E8%AF%AD%E6%B3%95%E9%80%9F%E6%9F%A5%E8%A1%A8)
  * [6.3 核心术语中英对照索引](#63-%E6%A0%B8%E5%BF%83%E6%9C%AF%E8%AF%AD%E4%B8%AD%E8%8B%B1%E5%AF%B9%E7%85%A7%E7%B4%A2%E5%BC%95)
  * [6.4 官方文档与延伸阅读](#64-%E5%AE%98%E6%96%B9%E6%96%87%E6%A1%A3%E4%B8%8E%E5%BB%B6%E4%BC%B8%E9%98%85%E8%AF%BB)

---

## 前言与导读

### 读者定位与前置基础

本文写给**具备关系型数据库与 Java 后端开发经验、正在构建专用 AI 平台，并需要接入甚至基于 NebulaGraph 做本体服务（Ontology Service）定制的程序员**。阅读前默认你熟悉 SQL、索引、事务、消息队列/异步任务以及基础的 HTTP/RPC 调用，但不需要你提前了解图论或图数据库内部实现。

全文围绕一个贯穿真实工程的约束展开：你的系统通过变更数据捕获（Change Data Capture, CDC）抽取数据并拆解入库 **NebulaGraph v3.8.0**，同时拥有 **RAGFlow**（`v0.27.2` + `infinity:v0.7.3-x64-v2`）承载非结构化私有知识，日常架构中还运行着 PostgreSQL、MySQL 和 Redis；每日事件增量不超过 4 位数（`< 10,000` 条/天）。

### 学习目标

读完这份文档后，你应当能够：

1. 清楚说出 NebulaGraph v3.8.0 在你的 AI 平台中该承担什么职责、不该承担什么职责；
2. 解释图空间、点、标签、边、边类型、点标识（Vertex ID, VID）、边秩（Rank）以及 Meta/Graph/Storage 三层架构如何协同工作；
3. 独立编写日常本体建模所需的 nGQL 语句，并在原生语法与 openCypher 兼容子集（`MATCH`）之间做出正确取舍；
4. 落地一套**无需额外堆重型集群**、能处理“张三跑步 / 操场上有人跑步 / 有个穿花衣服的人跑步”这类零碎相似事件消歧与归并的完整解决方案；
5. 在上线前主动规避 Schema 异步生效、Rank 覆盖、超级节点、无跨分片事务、客户端 Session 误用等高频工程坑。

### 分层阅读路线

为了避免一上来就被细节淹没，各章节按如下层次组织：

* **核心必懂（第 1–2 章）**：建立数据模型与分布式架构直觉。后面所有性能问题和踩坑原因几乎都能在第 2 章找到根源。
* **工程常用（第 3–5 章）**：第 3 章解决“怎么建模和查”，第 4 章直接给出你目前遇到的 CDC 事件归并完整 Solution，第 5 章整理上线后最容易翻车的坑与排查思路。
* **进阶拓展（第 6 章）**：上层定制 vs 底层改造的判断边界、速查表和术语索引，适合随手回查。

### 适用范围与版本边界

* 本文所有架构行为、语法特性与客户端说明均以 **NebulaGraph 开源版 v3.8.0**（2024 年 5 月发布，Apache 2.0 协议）为准。
* 涉及 5.x 或商业/企业版独有的能力（例如内置原生向量检索、更完整的 ISO GQL 支持）会在对比处明确标注，不会混入 v3.8.0 开源版保证中。
* 文中 Java 代码用于演示接入心智模型、连接池生命周期与归并流程骨架，**未在你的实际集群环境中编译运行验证**，上线前请按代码注释补齐异常处理、参数转义与监控埋点。

---

## 1. 定位与边界：为什么是 NebulaGraph v3.8.0

### 1.1 从关系型数据库的痛点说起

在传统的业务系统里，PostgreSQL 或 MySQL 已经足够好用。但当你开始做**本体服务（Ontology Service）**——比如追踪“某个事件涉及哪些人、发生在哪个地点、依据哪条规则、和另一件事有没有因果或归并关系”——关系型数据库很快会暴露出一个结构性短板：**多跳关系查询（Multi-hop Traversal）的成本随跳数指数级上升**。

原因在于关系型数据库本身没有直接存储“关系指针”。每一次 `JOIN` 本质上都是在运行时重新计算两张表的匹配关系（扫描索引或构建哈希表）。一两跳还能扛住，但一旦需求变成“找出张三 3 跳以内关联的所有异常事件以及它们引用的制度”，SQL 语句会膨胀成多层自连接，查询延迟随数据量急剧恶化。

图数据库（Graph Database）的出发点正好相反：它把\*\*“关系（Edge）”作为与“实体（Vertex）”同等地位的一等公民直接持久化在存储里\*\*，并在读取某个节点时就近定位它相连的边。遍历的性能主要取决于**局部邻域的大小（即你走过的点数和边数）**，而不是整张表有多大。

### 1.2 图数据库在 AI 平台本体服务里的角色

在一个典型的专用 AI 平台中，往往同时存在三种数据形态，各自需要不同的存储引擎：

* **关系型 / 文档型业务数据（PostgreSQL / MySQL）**：擅长强事务（ACID）、精确条件过滤、报表聚合与状态机流转。
* **非结构化私有知识（RAGFlow + Infinity）**：擅长把制度、规范、模板等文档切片（Chunking），通过词法（BM25）与语义向量（Embedding）混合检索，为大语言模型（Large Language Model, LLM）召回背景文本。
* **结构化本体与关联网络（NebulaGraph）**：擅长表达“类—实例—关系”的显式语义网络，完成高确定性的多跳推理、子图召回（Subgraph Retrieval）、血缘溯源与路径解释。

三者之间是互补关系，而不是互相替代。向量检索能告诉你“这两段话语义很像”，但它无法保证沿一条确定的业务链路走 4 跳还不丢步骤；图数据库能沿着 `MENTIONS`、`MERGED_INTO`、`BELONGS_TO` 精准展开子图，但它自己并不擅长回答“‘穿花衣服的人’和‘张三’是不是一回事”。

### 1.3 NebulaGraph v3.8.0 与常见存储组件对比

从程序员选型和日常运维的角度，下表按一致维度对比几类常见组件：

| 维度 | NebulaGraph v3.8.0（开源版） | PostgreSQL（含 `pgvector`） | Neo4j（单机社区版） | RAGFlow（`v0.27.2` + Infinity `v0.7.3`） |
| --- | --- | --- | --- | --- |
| **核心数据模型** | 强 Schema 属性图（Property Graph） | 关系表 + 扩展向量/JSON 列 | 无强 Schema 约束的属性图 | 文档 / 切片 / 向量 / 全文索引 |
| **分布式扩展能力** | 原生分布式、存算分离（Meta/Graph/Storage） | 主从/分区为主，图遍历无分布式原生优化 | 社区版单机；集群需企业版 | 面向 AI 检索的专用引擎 |
| **多跳图遍历** | **强**（邻接表本地化存储，适合深/宽遍历） | **弱**（依赖递归 CTE，多跳性能陡降） | **强**（免索引邻接，中小图体验极佳） | **不支持** |
| **语义向量检索** | **开源版不支持**（5.x 企业版支持） | **支持**（启用 `pgvector` 扩展即可） | 需较高版本/插件支持 | **强**（内置 Embedding + 混合检索） |
| **关键词全文检索** | 需外挂 ES + Raft Listener 集群 | 内置 `tsvector`（中文需扩展或转语义） | 需额外索引配置 | **强**（内置全文与混合召回） |
| **事务保证** | 仅保证单点/单边等局部原子性，无跨分片 ACID | **完整 ACID** | 完整 ACID | 面向检索最终一致 |
| **最适合的职责** | 本体实例图、多跳子图召回、事件证据链 | 状态机、归并台账、结构化粗筛与向量召回 | 中小规模知识图谱原型 | 静态规范、模板、企业私有文档知识库 |

*注：上表中的“强/弱”是对典型访问模式的定性比较，具体延迟仍受数据分布、硬件配置、索引设计与查询写法影响。*

### 1.4 哪些事情不该交给 NebulaGraph v3.8.0

理解边界能省掉大量无意义的定制工作。以下四类需求如果强行塞进 NebulaGraph v3.8.0，往往事倍功半：

1. **强一致的业务事务台账**：例如“扣除余额并同时创建订单节点和关联边，任意一步失败全部回滚”。NebulaGraph 没有跨分片多语句 ACID 事务，这类主状态机应留在 PostgreSQL/MySQL，图数据库作为下游查询/本体视图。
2. **模糊语义匹配与向量相似度召回**：v3.8.0 开源版没有向量引擎，不要把 Embedding 数组塞进节点属性指望 Nebula 帮你算余弦相似度——那会退化成全表扫描并把内存撑爆。
3. **无边关联的“大海捞针”式模糊查重**：例如“在 100 万条孤立的事件里找两段话是不是说的同一件事”。没有共享索引或语义向量做粗筛（Blocking），图数据库找不到入口点。
4. **频繁的大规模 OLAP 统计报表**：例如全库 `GROUP BY` 聚合分析、复杂窗口函数。这类计算更适合导出到关系库/数仓或通过 NebulaGraph Spark Connector 离线完成。

---

## 2. 核心数据模型与分布式架构

### 2.1 核心数据模型：把本体落成点、边与属性

NebulaGraph 采用**强模式（Schema-first）的属性图（Property Graph）模型**。所谓“强模式”，意思是你在往图里写入点或边之前，必须像关系型数据库建表一样，先明确定义它的类型和属性字段。

理解这套模型只需抓住 6 个核心概念：

1. **图空间（Graph Space）**：相当于关系型数据库里的 Database。不同图空间的数据物理和逻辑上隔离，拥有独立的 Schema、分片数（Partition Number）和副本因子（Replica Factor）。一条查询通常在单个图空间内执行。
2. **点（Vertex）**：图中的实体节点。每个点必须有一个在当前图空间内**全局唯一**的**点标识（Vertex ID, VID）**。在 v3.8.0 中，VID 的类型在创建图空间时确定，只有两种选择：`FIXED_STRING(N)` 或 `INT64`。
3. **标签（Tag）**：定义点的“类型”和属性结构，相当于关系库里的表结构。**一个关键特性是：同一个点（同一 VID）可以同时挂载多个 Tag**。例如一个人员节点可以同时拥有 `Person` 标签（姓名、工号）和 `Runner` 标签（运动偏好），避免用大宽表强行塞空列。
4. **边（Edge）**：连接两个点的有向关系，必须有**起点（src）和**终点（dst）。NebulaGraph 底层会同时存储出边（Outgoing Edge）和入边（Incoming Edge）两份记录，以便双向遍历都能保持 O(邻边数) 的局部读取效率。
5. **边类型（Edge Type）**：定义边的“关系类型”和属性结构。比如 `MENTIONS`、`MERGED_INTO`、`LOCATED_AT`。
6. **边秩（Rank）**：一个 `int64` 类型的整数，默认为 `0`。它的作用是**区分同一个起点、同一个终点、同一种边类型下的多条平行边**。换句话说，一条边在 NebulaGraph 里的真正唯一键是一个四元组：

   $$
   \text{Edge Key} = (\text{src\_vid}, \text{edge\_type}, \text{rank}, \text{dst\_vid})
   $$

这一点非常重要：如果你两次插入相同的 `(src, edge_type, dst)` 且都使用默认 `rank = 0`，第二次写入会**覆盖**第一次的属性；如果你希望保存“张三在不同时刻两次路过操场”这两条关系，就必须用不同的 `rank`（例如时间戳毫秒值）。

### 2.2 为什么这样设计：与关系型数据库的思维差异

把它们对照起来看，关系型数据库背景的程序员会更容易建立直觉：

| 关系型数据库（MySQL / PostgreSQL） | NebulaGraph v3.8.0 | 关键差异 |
| --- | --- | --- |
| Database | Graph Space（图空间） | Space 决定 VID 类型和分片数，建好后不可随意修改 |
| Table（表） | Tag（点标签）/ Edge Type（边类型） | 一个点可同时属于多个 Tag，无需 `JOIN` 多表 |
| Row（行） | Vertex（点）/ Edge（边） | 点没有自增主键，VID 必须由业务侧指定或生成 |
| Primary Key（主键） | VID（点）；`(src, type, rank, dst)`（边） | 边本身是四元组唯一，支持带 `rank` 的多条平行边 |
| Foreign Key（外键） | 无外键约束 | 插入一条边时，Nebula 默认**不检查**起终点是否已存在（见第 5 章坑点） |
| Column（列） | Property（属性） | 属性强类型；支持 `NOT NULL`、`DEFAULT`、`TTL` |

**特别留意“没有外键约束”这一点**：这是为了在分布式并发写入时免除跨分片检查的巨额开销。好处是写入吞吐高、可以先写边再补点；代价是应用层（或本体层）必须自己保证悬空边（Dangling Edge）的清理或校验。

### 2.3 三层分布式架构：Meta、Graph 与 Storage

NebulaGraph v3.8.0 不是像 SQLite 或早期 Neo4j 那样能嵌入 Java 进程运行的单机库，它是一个标准的\*\*存储与计算分离（Shared-Nothing Storage-Compute Separation）\*\*分布式系统，由三类独立进程组成：

```mermaid
flowchart LR
    Client["Java 应用 / 本体服务<br/>(nebula-java)"] --> GraphD["Graph 服务 (nebula-graphd)<br/>无状态查询层：解析/优化/执行"]
    GraphD <-->|"拉取 Schema / 路由 / 心跳"| MetaD["Meta 服务 (nebula-metad)<br/>元数据与集群协调 (Raft)"]
    GraphD -->|"按 VID 哈希路由读写分片"| StorageD["Storage 服务 (nebula-storaged)<br/>KV 存储层 (RocksDB + Raft)"]
    MetaD <-->|"心跳下发最新 Schema / 扩缩容"| StorageD
```

1. **Meta 服务（`nebula-metad`）**：集群的大脑，底层用 Raft 协议保证元数据高可用。它不存业务点边数据，只存“有哪些图空间、Tag/Edge 定义是什么、每个分片（Partition）的 Leader 在哪台机器上、用户权限、异步 Job 状态”。
2. **Graph 服务（`nebula-graphd`）**：**无状态的计算与查询层**。它接收 nGQL 语句，做词法/语法解析、查询计划生成、执行器调度（如把多跳遍历拆成多轮 RPC 発给 Storage）。因为无状态，业务流量大时可以直接横向加 `graphd` 节点并挂负载均衡。
3. **Storage 服务（`nebula-storaged`）**：**有状态的分布式存储层**，底层存储引擎是 RocksDB，分片间通过 Multi-Raft 协议同步副本（通常 3 副本）。点数据、出边、入边以及二级索引都按 **VID 的哈希值**切分到固定数量的 Partition 里存储。

### 2.4 一条查询请求是如何跑完的

理解三层分工后，就能看清为什么某些查询慢、某些变更会延迟。以“从张三出发找他 2 跳以内的事件”为例：

1. Java 客户端通过连接池把 nGQL 发给任意一个 `graphd`；
2. `graphd` **不每次问 Meta**，而是使用**本地缓存**的 Schema 和分片路由表（这些信息靠 `graphd`/`storaged` 与 `metad` 之间的定期心跳刷新，默认周期 10 秒）；
3. `graphd` 计算 `hash("person:zhangsan") % num_parts`，定位到存着张三的 Storage 分片 Leader，发出第 1 跳 RPC；
4. Storage 在本地 RocksDB 按前缀扫描出边，返回邻居 VID 列表；
5. `graphd` 去重后，再次按每个邻居 VID 的哈希路由，并行向多个 Storage 分片发出第 2 跳 RPC，最后汇总属性返回给客户端。

记住这个过程，后面讲 **Schema 异步生效、超级节点、索引性能差异**时，你一下就能想明白根本原因。

---

## 3. 查询语言 nGQL 与本体建模用法

### 3.1 从 SQL 切换到图查询思维

写 SQL 时，你的习惯是“声明你要的集合条件，数据库自己决定怎么 Join”。写 nGQL 时，更有效的思考方式是**流水线（Pipeline）式的三段论**：

1. **找起点（Seed）**：手里有精确 VID 就直接定位（最快）；只有属性值（如 `name == "张三"`）就走索引查找。
2. **沿边走（Traverse）**：明确指定要走几跳、沿什么边类型、什么方向（出边/入边/双向），并在每一跳尽早做过滤。
3. **取属性/聚合（Project / Aggregate）**：拿到终点或路径后，再投影需要的属性并限制返回数量（`LIMIT`）。

在原生 nGQL 里，这三步常常通过管道符 `|` 串起来，上一步的输出集合（`$-`）直接作为下一步的输入。

### 3.2 原生 nGQL 与 openCypher（MATCH）怎么选

NebulaGraph v3.8.0 同时支持两套语法风格：

* **原生 nGQL**：如 `GO`、`FETCH PROP ON`、`LOOKUP ON`、`GET SUBGRAPH`、`FIND PATH`。这是为 NebulaGraph 分布式执行模型量身定做的语法，执行路径非常透明，程序员一眼能看出是不是走了索引、从哪一跳开始。
* **openCypher 兼容子集**：主要是 `MATCH` 语句（如 `MATCH (p:Person)-[e:PARTICIPATES]->(ev:Event) RETURN p, ev`）。优点是可读性好、表达复杂拓扑模式直观，且熟悉 Neo4j 的人容易上手。

在工程里有两个实用原则：

1. **不要在同一条复合语句里混写原生 nGQL 管道和 `MATCH` 语义**（除非明确了解子句边界），官方和社区实践都建议拆开写或保持风格一致，避免语义歧义。
2. **已知精确 VID 的热路径查询优先用原生 `GO` / `FETCH` / `GET SUBGRAPH`**；探索性查询、需要匹配固定三角/菱形拓扑时用 `MATCH`（并务必保证起点有精确 `id(v)` 或可用索引）。

### 3.3 高频 DDL 与 DML：建表、写入、更新与删除

下面以一个简化的本体服务图空间为例（完整事件归并模型将在第 4 章展开）：

```ngql
-- 1. 创建图空间（VID 类型、长度与分片数一旦创建不可随意更改）
CREATE SPACE IF NOT EXISTS ontology_dev (
  partition_num = 10,
  replica_factor = 1,             -- 开发环境用 1；生产环境建议 3（高可用）
  vid_type = FIXED_STRING(64)     -- 业务上常放带前缀的字符串 ID，如 "frag:20261225_001"
);

-- 切换到该图空间（新建后需等待约 2 个心跳周期，默认 ~20 秒）
USE ontology_dev;

-- 2. 创建 Tag（实体类型）和 Edge Type（关系类型）
CREATE TAG IF NOT EXISTS Person (
  name string NOT NULL,
  role string DEFAULT "unknown",
  appearance string DEFAULT "",
  updated_at int64 DEFAULT 0
);

CREATE EDGE IF NOT EXISTS MENTIONS (
  mention_role string DEFAULT "actor",   -- actor / location / appearance
  confidence double DEFAULT 1.0
);

-- 3. 插入点（支持同时给一个点挂多个 Tag）
INSERT VERTEX Person(name, role, appearance, updated_at)
VALUES "person:zhangsan":("张三", "employee", "常穿花衣服", 1766670000000);

-- 4. 插入边（@0 表示 rank=0，省略时默认也是 0）
INSERT EDGE MENTIONS(mention_role, confidence)
VALUES "frag:001" -> "person:zhangsan"@0:("actor", 0.98);

-- 5. 局部更新 / 幂等写入（UPSERT：存在则更新，不存在则按默认值+更新值插入）
UPSERT VERTEX ON Person "person:zhangsan"
SET appearance = "常穿红花衬衫", updated_at = 1766670500000;

-- 6. 删除边（精确到四元组）；删除点（默认不同时删除关联边，需加 WITH EDGE）
DELETE EDGE MENTIONS "frag:001" -> "person:zhangsan"@0;
DELETE VERTEX "frag:001" WITH EDGE;
```

*注意 `DELETE VERTEX` 默认不会级联删边*。在 v3.8.0 里如果不加 `WITH EDGE`，删完点后它的关联边可能变成悬空边，导致后续遍历查出“有边无点属性”的脏结果。

### 3.4 高频图遍历：单跳、多跳、子图与路径

```ngql
-- 单跳/多跳出边遍历（原生 nGQL，最推荐用于在线热路径）
GO 1 TO 2 STEPS FROM "frag:001"
OVER MENTIONS REVERSELY BIDIRECT
YIELD src(edge) AS s, dst(edge) AS d, type(edge) AS rel, properties($$) AS props;

-- 已知一批 VID，批量拉取属性（替代 SQL 的 WHERE id IN (...)）
FETCH PROP ON Person "person:zhangsan", "person:lisi"
YIELD id(vertex) AS vid, Person.name AS name, Person.appearance AS appearance;

-- 提取以某个节点为中心的局部子图（做 GraphRAG / LLM 判同上下文补全非常顺手）
GET SUBGRAPH WITH PROP 2 STEPS FROM "frag:001"
BOTH MENTIONS, MERGED_INTO
YIELD VERTICES AS nodes, EDGES AS rels;

-- openCypher 风格匹配（表达力强，注意用 id(v) 或索引约束起点）
MATCH (f:EventFragment)-[m:MENTIONS]->(p:Person)
WHERE id(f) == "frag:001"
RETURN id(f) AS frag_id, p.name AS person_name, m.confidence AS conf;
```

### 3.5 索引机制与全文索引的真实代价

在 NebulaGraph v3.8.0 中，索引分为两类，它们的部署代价截然不同：

1. **原生二级索引（Native Index）**：存放在 Storage 服务自己的 RocksDB 里，无需额外组件。适合**精确等值匹配**、**数值/时间范围查询**和**字符串前缀匹配**（如 `name == "张三"` 或 `event_time >= ...`）。但它**不支持中缀模糊匹配**（例如查 `"%花衣服%"`），也不支持分词和语义相似度。
2. **全文索引（Full-text Index）**：支持通配、正则、分词和模糊搜索，但**v3.8.0 的全文索引并不是内置引擎，而是必须额外部署一套 Elasticsearch 集群 + 一套独立的 Raft Listener 进程**，由 Listener 异步订阅 Storage 的 Raft 日志写入 ES。对于日增不到 1 万条的规模，为了全文索引单独维护 ES + Listener 集群，运维复杂度远超收益。

### 3.6 本体服务常见建模模式

用 NebulaGraph 承接本体服务时，最常见的三种建模取舍如下：

* **类与实例怎么放？**：不要为每一个极细碎的业务子概念都新建一种 Tag（容易导致 Schema 膨胀和频繁 DDL）。通常把**顶层稳定的本体类**建成 Tag（如 `OntologyClass`、`Person`、`Location`、`EventFragment`、`CanonicalEvent`），具体子类或标签分类可以通过 `INSTANCE_OF` / `SUBCLASS_OF` 边连接到概念节点上，或者用属性字段区分。
* **什么时候把属性提升成节点？**：判据很简单——**“你需不需要从这个值反查其他实体，或者它自己有没有独立属性和关系？”**。比如“操场”，如果多个事件都会发生在这里，并且“操场”本身有名称、区域、别名等属性，它就应该是一个 `Location` 节点而不是字符串字段；如果只是“本次描述的原始文本”，放属性即可。
* **不要把不可变的原始记录和可变结论混在同一个节点上**：这正是下面第 4 章事件归并问题的核心破局点。

---

## 4. 实战专题：CDC 零碎事件的消歧与归并完整 Solution

### 4.1 问题复盘：为什么“张三跑步”和“穿花衣服的人跑步”会变成孤岛

回到你遇到的真实业务场景：数据源通过 CDC 持续推入原始记录，系统按本体定义识别后拆解入 NebulaGraph。但同一个真实事件经常以**多个残缺、措辞不同的版本**先后到达：

* 版本 A（t = 09:01）：`“张三跑步”` → 只拆出 `{主体: 张三, 动作: 跑步}`，缺地点、缺外观。
* 版本 B（t = 09:02）：`“操场上有人跑步”` → 只拆出 `{地点: 操场, 动作: 跑步}`，缺具体是谁。
* 版本 C（t = 09:03）：`“有个穿花衣服的人跑步”` → 只拆出 `{外貌描述: 穿花衣服, 动作: 跑步}`，缺姓名和地点。

从本体建模看，这三个片段都只填满了目标事件模型的部分槽位。如果系统机械地把每条 CDC 记录直接建成一个 `Event` 节点，图里就会出现三个互不相连的孤岛节点。你希望在后续流程里把它们**找出来、交给 AI 判断是不是同一件事、再合并成完整的本体事件**。

### 4.2 为什么不能只靠 NebulaGraph v3.8.0 或直接塞进 RAGFlow

**先看为什么只靠 NebulaGraph v3.8.0 不够：**

1. 语义鸿沟：它没有内置向量检索，词法上“张三”“有人”“穿花衣服的人”几乎没有公共字符，普通索引和全文索引都很难把 A 和 C 召回在一起。
2. 图孤岛悖论：图遍历依赖边，但归并之前它们还没连边。你不知道“张三平时穿花衣服”，除非你先把 C 作为候选抓出来，再顺着图去查“张三”的已知特征。
3. 运维代价不划算：即使退一步只做关键词“跑步”召回，v3.8.0 也要额外部署 ES + Raft Listener；而你手头其实已经有 PostgreSQL、MySQL、Redis 和 Infinity。

**再看为什么不建议直接混写进 RAGFlow 的通用知识库：** RAGFlow 的定位是**静态文档级知识库**（规范、模板、企业私有知识）。它围绕“上传文档 → 解析切片 → 相对低频更新 → 面向问答召回”优化。而 CDC 事件片段是\*\*高频流动、带结构化过滤字段（时间窗、状态、来源、动作）、需要不断改状态（`PENDING` → `MERGED` / `SPLIT`）\*\*的业务记录。如果混进同一个 RAGFlow 知识库：

* 普通用户问业务规范时，很容易误召回一堆“张三跑步”“操场上有人跑步”的碎片噪音；
* 你在 Nebula 里把 A、B、C 合并后，很难保持 RAGFlow 切片状态与 Nebula 图状态严格一致；
* 很难对 RAGFlow 切片做精确的复合条件过滤（比如 `status = 'PENDING' AND action = 'running' AND event_time BETWEEN ...`）。

### 4.3 总体架构：分层存储 + 粗筛召回 + LLM 精排 + 溯源归并

这套问题在数据工程中叫做**实体消歧与事件归并（Entity Resolution / Event Coreference）**。业界成熟且最适合你当前技术栈与数据规模（`< 10,000` 条/天）的方案，是\*\*“分层存储 + 两阶段归并（Blocking + Adjudication）”\*\*：

```mermaid
flowchart TB
    CDC["CDC 数据源<br/>(多版本零碎事件)"] --> Parser["本体识别与标准化服务 (Java)<br/>抽取部分槽位 + 生成事件描述文本 + 计算 Embedding"]

    Parser -->|"1. 写入原始证据节点"| Frag["NebulaGraph v3.8.0<br/>EventFragment (只追加不覆写)"]
    Parser -->|"2. 写入可筛选召回索引"| Idx["召回索引层 (推荐 PG + pgvector)<br/>存 frag_id / action / time / location / 文本 / 向量 / status"]

    Idx -->|"3. 粗筛 Blocking<br/>结构化过滤 + 向量/关键词 Top-K"| Pipeline["归并调度器 (Java + Redis 锁/防抖)"]
    Frag -->|"4. 子图上下文补全<br/>(GET SUBGRAPH: 已知人员特征等)"| Pipeline
    RAG["RAGFlow (v0.27.2 + Infinity)<br/>仅存静态规范/别名/企业私有规则"] -.->|"可选：补充领域规则/别名"| Pipeline

    Pipeline -->|"5. 精排判同 (结构化 JSON 输出)"| LLM["LLM 判同与属性融合"]
    LLM -->|"6. 确认合并 / 新建 / 挂起"| Writer["归并执行器 (Java)"]
    Writer -->|"更新 CanonicalEvent + 连 MERGED_INTO 边"| NebulaOut["NebulaGraph v3.8.0<br/>CanonicalEvent (规范事件层)"]
    Writer -->|"更新 status / canonical_id"| Idx
```

这个架构把每个组件都放回了最擅长的位置：

* **NebulaGraph v3.8.0**：保存不可变的原始证据层（`EventFragment`）、归并后的规范事件层（`CanonicalEvent`）以及它们和人物/地点/规则的关系网络，保证**全程可溯源、可解释、可回滚**。
* **召回索引层（Blocking 层）**：负责用低成本把“可能属于同一事件”的候选片段圈出来（把 $O(N^2)$ 两两比较降到 $O(N \cdot K)$），同时管理 `PENDING / MERGED / IGNORED` 状态和归并审计日志。
* **Redis**：负责小规模准实时触发时的**消息防抖（Debounce）**、**幂等去重**和**分布式互斥锁**，防止 A 和 B 同时被两个线程判定并重复创建两个 `CanonicalEvent`。
* **RAGFlow**：**保持纯净**，继续只存规范、模板、企业私有知识（例如“花衣服是张三的常见着装特征”这类背景知识或业务合并准则）。归并判同时可以按需向 RAGFlow 查规则，而不把动态事件塞进去污染它。

### 4.4 召回索引层选型对比（结合你的现有组件）

结合你现有的组件（PostgreSQL、MySQL、Redis、RAGFlow/Infinity）和**日增 `< 10,000` 条**的量级，你有 4 个可行选择：

| 方案 | 做法 | 优点 | 缺点与限制 | 推荐度 |
| --- | --- | --- | --- | --- |
| **A. 现有 PostgreSQL + `pgvector`** | 在 PG 建一张 `event_fragment_index` 表，用时间窗/动作/状态列 + `pgvector` 向量列 + `tsvector` 关键词做混合粗筛 | **最推荐**。不引入新组件；自带 ACID 状态机与归并审计日志；日增 1 万条、一年仅约 360 万行，PG 轻松扛住；Java JDBC/MyBatis 生态极熟 | 需确认现有 PG 实例允许安装/启用 `pgvector` 扩展 | **首选** |
| **B. 复用 Infinity (`v0.7.3`) 独立 Database** | 直连 RAGFlow 背后的 `infinity` 实例，新建与 RAGFlow 完全隔离的 Database/Table 存事件片段和向量 | 自带高性能向量+全文混合检索；无需给 PG 装扩展 | **风险点**：Infinity 处于快速演进期，且官方主推 Python SDK（Java 生态需调 HTTP/REST 或走一层轻量 Python Sidecar）；和 RAGFlow 共享进程资源，需注意内存与升级耦合 | 备选（若 PG 不能装扩展且团队接受 HTTP/Sidecar） |
| **C. RAGFlow 中建独立隔离 Dataset** | 在 RAGFlow 里单独建一个“事件碎片专用知识库”，不与规范库混用 | 几乎零底层改造，直接复用 RAGFlow 现有 API | 状态更新（合并/作废）笨重；难以做精确的时间窗/槽位 SQL 过滤；仍会有切片解析开销 | 仅适合早期快速验证 PoC |
| **D. NebulaGraph 外挂 ES + Raft Listener** | 按官方文档部署 Elasticsearch + Listener 建全文索引 | 与 Nebula 同步自动化 | **严重过重**。多维护两套集群却仍没有向量语义检索，解决不了“张三”与“穿花衣服的人”的语义鸿沟 | 不推荐 |

**结论很清晰**：在 `< 10,000` 条/天的量级下，**优先在现有 PostgreSQL 中启用 `pgvector` 作为召回与归并台账层**。它既最省运维，又最契合 Java 主栈。

### 4.5 图模型与关系表设计：Evidence 层与 Canonical 层分离

#### 1) NebulaGraph v3.8.0 Schema 设计

最关键的设计决策是：**绝不直接覆盖原始事件**。每次 CDC 来的片段都是一条只追加的证据（`EventFragment`），合并结果单独落在 `CanonicalEvent` 上。

```ngql
USE ontology_dev;

-- ===== 实体节点（共享本体维度） =====
CREATE TAG IF NOT EXISTS Person (
  name string NOT NULL,
  aliases string DEFAULT "",         -- 如 "老张,小张"
  appearance_hints string DEFAULT "" -- 如 "常穿花衣服"（可由历史归并/规则回填）
);

CREATE TAG IF NOT EXISTS Location (
  name string NOT NULL,
  aliases string DEFAULT ""          -- 如 "操场,西区田径场"
);

-- ===== 证据层：原始事件片段（不可变，只追加） =====
CREATE TAG IF NOT EXISTS EventFragment (
  source_system string NOT NULL,     -- CDC 来源系统
  source_record_id string NOT NULL,  -- 源表主键（用于幂等）
  raw_text string NOT NULL,          -- 如 "有个穿花衣服的人跑步"
  action_type string DEFAULT "",     -- 标准化动作，如 "running"
  event_time int64 NOT NULL,         -- 事件发生时间（毫秒时间戳）
  ingest_time int64 NOT NULL,        -- 入库时间
  status string DEFAULT "PENDING"    -- 镜像状态：PENDING / MERGED / SINGLETON
);

-- ===== 规范层：归并后的完整本体事件（可变，由归并器维护） =====
CREATE TAG IF NOT EXISTS CanonicalEvent (
  action_type string NOT NULL,       -- "running"
  summary string NOT NULL,           -- LLM 融合生成的规范描述
  event_time_start int64 NOT NULL,
  event_time_end int64 NOT NULL,
  confidence double DEFAULT 0.0,     -- 归并整体置信度
  merge_version int64 DEFAULT 1,     -- 每次合并/回滚递增，用于追溯
  status string DEFAULT "ACTIVE"     -- ACTIVE / SUPERSEDED / ROLLED_BACK
);

-- ===== 边定义 =====
-- 碎片提及了哪些已知实体（用于子图上下文补全）
CREATE EDGE IF NOT EXISTS MENTIONS (
  slot string DEFAULT "",            -- actor / location / appearance
  confidence double DEFAULT 1.0
);

-- 核心溯源边：哪个碎片被归并进了哪个规范事件
CREATE EDGE IF NOT EXISTS MERGED_INTO (
  reason string DEFAULT "",          -- LLM 给出的判同理由摘要
  score double DEFAULT 0.0,
  merged_at int64 NOT NULL,
  is_active bool DEFAULT true        -- 回滚时置 false 而非硬删，保留审计链
);

-- 规范事件最终确认的参与者和地点（由归并器从各碎片汇总提升）
CREATE EDGE IF NOT EXISTS HAS_ACTOR (
  role string DEFAULT "subject",
  confidence double DEFAULT 1.0
);
CREATE EDGE IF NOT EXISTS AT_LOCATION (
  confidence double DEFAULT 1.0
);
```

用这种模型落库后，“张三跑步（`frag:A`）”“操场上有人跑步（`frag:B`）”“有个穿花衣服的人跑步（`frag:C`）”会形成如下清晰的图谱结构：

* `frag:A` —`MENTIONS`→ `person:zhangsan`
* `frag:B` —`MENTIONS`→ `loc:playground`
* `frag:A`、`frag:B`、`frag:C` —`MERGED_INTO`→ `canon:E1001`
* `canon:E1001` —`HAS_ACTOR`→ `person:zhangsan`
* `canon:E1001` —`AT_LOCATION`→ `loc:playground`

下游任何 AI Agent 只要查 `canon:E1001`，既能直接拿到完整槽位，又能沿着 `MERGED_INTO` 反向追查每一条原始证据和 LLM 当时的合并理由。

#### 2) PostgreSQL 召回与归并台账表设计

```sql
-- 需先在 PG 执行: CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE event_fragment_index (
    frag_id          VARCHAR(64) PRIMARY KEY,      -- 与 Nebula EventFragment VID 完全一致
    source_system    VARCHAR(64) NOT NULL,
    source_record_id VARCHAR(128) NOT NULL,
    action_type      VARCHAR(64) NOT NULL DEFAULT '',
    event_time       BIGINT NOT NULL,              -- 毫秒时间戳，用于时间窗粗筛
    location_id      VARCHAR(64),                  -- 若已识别出地点则填入
    actor_ids        TEXT[],                       -- 若已识别出人物则填入
    raw_text         TEXT NOT NULL,
    embedding        vector(1024),                 -- 维度按你选用的 Embedding 模型调整
    canonical_id     VARCHAR(64),                  -- 归并后回填的 CanonicalEvent VID
    merge_status     VARCHAR(32) NOT NULL DEFAULT 'PENDING', -- PENDING/MERGED/SINGLETON/CONFLICT
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (source_system, source_record_id)       -- 保障 CDC 重放幂等
);

CREATE INDEX idx_frag_time_action ON event_fragment_index (action_type, event_time)
    WHERE merge_status IN ('PENDING', 'MERGED', 'SINGLETON');
CREATE INDEX idx_frag_embedding ON event_fragment_index
    USING hnsw (embedding vector_cosine_ops);      -- 万级/百万级下召回极快

-- 归并审计与回滚日志表
CREATE TABLE event_merge_audit (
    audit_id         BIGSERIAL PRIMARY KEY,
    canonical_id     VARCHAR(64) NOT NULL,
    frag_ids         TEXT[] NOT NULL,
    llm_decision     VARCHAR(32) NOT NULL,         -- SAME_EVENT / DIFFERENT / UNCERTAIN
    confidence       DOUBLE PRECISION NOT NULL,
    llm_reason       TEXT,
    prompt_snapshot  TEXT,                         -- 留存关键上下文，便于人工复核误判
    operator         VARCHAR(64) DEFAULT 'system',
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### 4.6 两阶段归并流水线详解

当新碎片 `frag:C`（“有个穿花衣服的人跑步”，`09:03`，`action=running`）到达时，**绝不直接和全库对比**，而是先在 PostgreSQL 里用\*\*“硬条件 + 软语义”\*\*捞出最多 10–20 个候选：

1. **硬条件过滤**：`action_type` 相同（或处于同一动作上位类）、`event_time` 落在业务允许的时间窗内（例如前后 ±30 分钟，具体视业务而定）。
2. **软语义召回**：按 `embedding <=> :vec` 余弦距离取 Top-K；如果同时包含地点/人物标签，可给予额外加权或单独做 `OR` 召回，避免语义向量被噪声干扰。

```sql
SELECT frag_id, canonical_id, raw_text, event_time, actor_ids, location_id,
       1 - (embedding <=> :query_vec::vector) AS cosine_sim
FROM event_fragment_index
WHERE frag_id <> :current_frag_id
  AND action_type = :action_type
  AND event_time BETWEEN :start_ms AND :end_ms
ORDER BY embedding <=> :query_vec::vector
LIMIT 15;
```

#### 第二阶段：上下文补全 + LLM 精排判同 + 写回归并

拿到候选 `frag:A`（“张三跑步”）和 `frag:B`（“操场上有人跑步”）后，关键一步是**回查 NebulaGraph 补全图上下文**！比如通过 `GET SUBGRAPH` 发现 `person:zhangsan` 的 `appearance_hints` 写着 `“常穿花衣服”`——这一条图里的背景事实，恰恰是连接 `frag:A` 和 `frag:C` 的决定性线索。如有必要，还可以同时向 RAGFlow 检索“运动事件判定规则 / 人物别名说明”。

然后把压缩后的候选列表与图上下文打包喂给 LLM，要求输出**严格的结构化 JSON**，包含三态结论：

* `SAME_EVENT`（置信度 ≥ 阈值，如 `0.80`）：执行合并，复用已有 `canonical_id` 或新建 `CanonicalEvent`。
* `DIFFERENT_EVENT`：保留独立，标记为 `SINGLETON`（等待后续新碎片再触发时仍可参与粗筛）。
* `UNCERTAIN`（置信度介于 `0.50`–`0.80` 或线索冲突）：标记 `CONFLICT` 进入人工复核队列，**不要强行自动合并**——在本体服务里，漏合并（False Negative）往往比错合并（False Positive）更容易修复。

### 4.7 Java 工程集成与核心代码示意

#### 1) Maven 依赖参考（NebulaGraph v3.8.0）

在 `pom.xml` 中引入与服务端版本匹配的官方 Java 客户端（`3.8.x`）：

```xml
<dependency>
    <groupId>com.vesoft</groupId>
    <artifactId>client</artifactId>
    <version>3.8.2</version> <!-- 与 NebulaGraph 3.8.0 服务端同属 3.8.x 系列 -->
</dependency>
```

#### 2) 连接池与 Session 安全封装（机制示意）

Java 客户端里最容易写错的就是**多线程共享同一个 `Session`** 或**忘记 `releaseSession`**。正确姿势是：`NebulaPool` 全局单例，每次请求从池里 `getSession`，用完在 `finally` 块中释放。

```java
// 机制示意：省略了 Spring 配置注入、重试与日志脱敏细节，生产使用需补齐
import com.vesoft.nebula.client.graph.NebulaPoolConfig;
import com.vesoft.nebula.client.graph.data.HostAddress;
import com.vesoft.nebula.client.graph.data.ResultSet;
import com.vesoft.nebula.client.graph.net.NebulaPool;
import com.vesoft.nebula.client.graph.net.Session;

import java.util.List;

public class NebulaGateway {
    private final NebulaPool pool = new NebulaPool();
    private final String spaceName;
    private final String user;
    private final String password;

    public NebulaGateway(List<HostAddress> addresses, String spaceName,
                         String user, String password) throws Exception {
        this.spaceName = spaceName;
        this.user = user;
        this.password = password;

        NebulaPoolConfig config = new NebulaPoolConfig();
        config.setMaxConnSize(32);     // 视并发量与 graphd 连接上限调整
        config.setTimeout(5000);       // 毫秒，防止慢查询拖垮线程池
        pool.init(addresses, config);
    }

    /** 每次执行单独获取并归还 Session；切勿跨线程共享 Session */
    public ResultSet execute(String nGql) throws Exception {
        Session session = null;
        try {
            session = pool.getSession(user, password, false);
            // 建议将 USE space 与查询合并，或为独立空间封装 SessionPool
            ResultSet rs = session.execute("USE " + spaceName + "; " + nGql);
            if (!rs.isSucceeded()) {
                throw new IllegalStateException("nGQL failed: " + rs.getErrorMessage());
            }
            return rs;
        } finally {
            if (session != null) {
                session.release();
            }
        }
    }

    /** Nebula Java 客户端不提供参数绑定，拼接字符串前必须转义防止语法错误/注入 */
    public static String escapeLiteral(String input) {
        if (input == null) {
            return "";
        }
        return input.replace("\\", "\\\\")
                    .replace("\"", "\\\"")
                    .replace("\n", "\\n")
                    .replace("\r", "\\r");
    }

    public void close() {
        pool.close();
    }
}
```

#### 3) 归并流水线编排骨架（Java 伪代码示意）

```java
// 伪代码示意：展示核心步骤、Redis 互斥锁与 Nebula/PG 双写顺序
public void processFragment(EventFragmentDTO frag) {
    // 1. 先按 (source_system, source_record_id) 幂等写入 PG 台账与 Nebula EventFragment（略）

    // 2. 用动作+时间桶做粗粒度分布式锁（日增<1万条时竞争极低，能彻底避免并发双建事件）
    long timeBucket = frag.eventTimeMs() / (30 * 60 * 1000L);
    String lockKey = "lock:event_merge:" + frag.actionType() + ":" + timeBucket;

    boolean locked = redisLock.tryLock(lockKey, 10, TimeUnit.SECONDS);
    if (!locked) {
        // 丢回延迟队列稍后重试，或交给定时批处理兜底
        retryQueue.enqueue(frag.fragId(), Duration.ofSeconds(15));
        return;
    }

    try {
        // 3. Blocking 粗筛（PG + pgvector）
        List<CandidateFrag> candidates = pgIndexRepo.findCandidates(
                frag.fragId(), frag.actionType(),
                frag.eventTimeMs() - WINDOW_MS, frag.eventTimeMs() + WINDOW_MS,
                frag.embedding(), 15);

        if (candidates.isEmpty()) {
            pgIndexRepo.markSingleton(frag.fragId());
            return;
        }

        // 4. 从 Nebula 补全候选碎片关联人物/地点的子图线索（如外貌特征、别名）
        String graphContext = nebulaContextLoader.loadSubgraphSummary(frag, candidates);

        // 5. 按需查询 RAGFlow 静态规范/别名知识（可选）
        String ruleContext = ragFlowClient.searchOntologyRules(frag.actionType());

        // 6. 调用 LLM 判同并解析结构化 JSON
        MergeDecision decision = llmJudge.judge(frag, candidates, graphContext, ruleContext);

        // 7. 先写审计日志（PG），再幂等写回 Nebula CanonicalEvent 与边，最后更新 PG 状态
        if (decision.isSameEvent() && decision.confidence() >= 0.80) {
            String canonicalId = decision.targetCanonicalId() != null
                    ? decision.targetCanonicalId()
                    : "canon:" + deterministicOrUuid();

            pgIndexRepo.insertAudit(canonicalId, decision);
            nebulaMergeWriter.upsertCanonicalAndLink(canonicalId, decision, frag);
            pgIndexRepo.markMerged(decision.allMergedFragIds(), canonicalId);
        } else if (decision.confidence() < 0.50) {
            pgIndexRepo.markSingleton(frag.fragId());
        } else {
            pgIndexRepo.markConflictForReview(frag.fragId(), decision);
        }
    } finally {
        redisLock.unlock(lockKey);
    }
}
```

### 4.8 准实时触发、批处理与手工重放怎么选

你的日增量在 **10,000 条以内（平均每分钟不到 7 条）**，完全不用担心并发吞吐。在这个量级下，我推荐采用\*\*“同一套归并处理器 + 两种触发入口”\*\*：

1. **准实时防抖触发（推荐日常使用）**：CDC 写入后把 `frag_id` 推进轻量队列，或者在 Redis 里按 `(action_type, time_bucket)` 做 30–60 秒的**防抖窗口（Debounce）**。好处是“张三跑步（09:01）”“操场上有人跑步（09:02）”“花衣服跑步（09:03）”往往挨得很近，稍等几十秒一起送给 LLM 一次判断，既省 Token 又提高准确率。
2. **定时批处理与手工重放（兜底必备）**：每小时或每天跑一次补偿任务，专门扫 PG 里 `merge_status = 'PENDING'` 或上次网络失败遗留的记录；同时暴露一个管理接口，支持按时间段或指定 `frag_id` 手工触发重算。

### 4.9 误合并回滚、幂等与并发安全

* **误合并回滚（Unmerge）**：因为 `EventFragment` 是只追加不可变的，回滚不需要重建原始数据。只需在 PG 查 `event_merge_audit` 找到被错误合并的碎片，在 Nebula 把对应 `MERGED_INTO` 边的 `is_active` 设为 `false`，重算或作废受影响的 `CanonicalEvent`（置 `status = 'ROLLED_BACK'`），再把相关碎片的 PG 状态重置为 `PENDING` 即可。
* **双写一致性补偿**：因为 PG 和 NebulaGraph 之间没有分布式 XA 事务，遵循\*\*“先写不可变审计日志 → 幂等写 Nebula（用固定 VID + `UPSERT`）→ 最后更新 PG 状态为 `MERGED`”\*\*的顺序。即使在写 Nebula 之后进程宕机、PG 状态还是 `PENDING`，下一次重跑因为 Nebula 是幂等的，也不会产生重复边或脏数据。

---

## 5. 性能特征与高频踩坑指南

这一章按“现象 → 底层原因 → 怎么排查 → 处理与代价”的逻辑，汇总 NebulaGraph v3.8.0 上线前最值得提前知道的 7 个坑。

### 5.1 VID 设计与分片倾斜坑

* **现象**：用 `FIXED_STRING(32)` 建了图空间，结果业务传进来一个 40 字节的 UUID/复合 ID，写入直接截断或报错；或者用递增整数当 VID 后担心热点。
* **原因**：`FIXED_STRING(N)` 按**字节数**而非字符数定长（一个中文 UTF-8 占 3 字节！），超出直接拒绝或导致冲突。另一方面，NebulaGraph 用 MurmurHash 对 VID 做哈希分片，因此递增 ID 一般不会导致单分片写热点，但过长字符串会显著放大存储和索引内存（边表会冗余存 src 和 dst 的 VID）。
* **处理与代价**：在创建 Graph Space 前确认最大字节长度，通常推荐 `FIXED_STRING(64)` 或使用统一的 64 位雪花/哈希 `INT64` ID（配合映射表）。不要用无界中文文本直接做 VID。

### 5.2 超级节点与多跳遍历爆炸

* **现象**：平时 50ms 的 2–3 跳查询，遇到某个特定节点突然飙到十几秒甚至触发 `graphd`/`storaged` OOM。
* **原因**：某些节点连接的边数量远超普通节点（比如本体里的顶层概念节点 `Action:Running` 或高频系统账号），形成**超级节点（Super Node / Dense Node）**。在 2 跳以上遍历时，访问点数按度数相乘急剧膨胀。
* **排查与处理**：
  * 查询时**永远不要**在生产接口里写无限制的 `GO 1 TO 5 STEPS ...`（不加 `LIMIT` / 边过滤）。
  * 在 `GO` 语句里配合 `SAMPLE`（采样）或每跳 `LIMIT` 限制扇出；
  * 区分“语义概念节点”和“业务实例关系”：不要把所有事件都直接连到一个 `Running` 节点上再去遍历所有同类事件——这类条件过滤应交给 PG 召回层，而不是从超级节点扇出。

### 5.3 Rank 语义误解：是覆盖还是多条边

* **现象**：业务逻辑插入了 3 条“张三访问操场”的边，查询时发现只剩 1 条，而且属性变成了最后一次的。
* **原因**：边唯一键是 `(src, edge_type, rank, dst)`。未显式指定 `@rank` 时默认都是 `0`，后写的会覆盖前写的。
* **处理**：需要保留多次关系历史时，显式写入 `@timestamp` 作为 `rank`；只需要保留“当前最新状态”时，保持 `rank=0` 反而天然幂等。

### 5.4 Schema 变更异步生效：刚建完就写报错

* **现象**：初始化脚本或单元测试里刚执行完 `CREATE TAG` / `CREATE EDGE`，紧接着下一行执行 `INSERT VERTEX`，报错 `TagNotFound` 或 `EdgeNotFound`。
* **原因**：第 2 章讲过，DDL 写入 `metad` 后，`graphd` 和 `storaged` 是通过**心跳**异步拉取新 Schema 的（默认 `heartbeat_interval_secs = 10`）。官方建议至少等待 \*\*2 个心跳周期（约 20 秒）\*\*后再读写新 Schema。
* **处理**：初始化脚本中加入轮询等待/重试逻辑（或 `Thread.sleep`）；生产环境尽量避免高频动态执行 `CREATE/ALTER TAG`，不要把“用户每新增一个业务字段就改一次 Nebula Schema”作为常规设计。

### 5.5 索引误区：LOOKUP、MATCH 与 GO 的边界

* **现象**：用 `LOOKUP ON EventFragment WHERE EventFragment.raw_text == "..."` 报 `IndexNotFound`，或者在 `LOOKUP` 查出结果后觉得很慢。
* **原因**：`LOOKUP` 和非 `id(v)` 起点的 `MATCH` **必须有对应的二级索引**才能执行；此外，如果你在建索引之前就已经写入了存量数据，新建索引不会自动回填历史数据，必须手动执行 **`REBUILD TAG INDEX <name>`** 异步任务。
* **处理与代价**：二级索引会带来写入放大（每次写点都要同步写索引键），只给真正作为查询入口的低基数/高筛选度字段建索引。已知 VID 时永远优先用 `FETCH` / `GO` 而非 `LOOKUP`。

### 5.6 事务与一致性边界：没有跨分片 ACID

* **现象**：一次写入 1 个点和 3 条边，中途因为网络抖动或字段格式错误失败，结果点进去了、边只进去 1 条。
* **原因**：NebulaGraph v3.8.0 保证单点/单边写入在 Raft 分片内的原子性，但**不提供跨点/跨边/跨分片的事务回滚**。
* **处理**：不要指望数据库替你回滚半成品。所有写入逻辑都应设计成**可重复执行的幂等操作**（固定 VID + `INSERT`/`UPSERT`），并把权威状态机或审计记录放在 PostgreSQL 里，用补偿任务处理失败重试。

### 5.7 图空间隔离、TTL 与客户端连接池坑

* **多租户不要无节制建 Graph Space**：每个 Graph Space 都会占用独立的 Meta 元数据、RocksDB Column Family 和 Raft 线程资源。几十个空间还好，如果每个租户都建一个独立空间且租户数上千，集群开销会失控。中多租户建议共享少量 Space，靠 `tenant_id` 前缀/属性与网关层权限隔离。
* **TTL（生存时间）不是实时删除**：配置 `ttl_duration` 后，过期数据在查询时会被过滤，但物理磁盘空间的回收要等到 RocksDB 的后台 Compaction 执行时才真正发生。
* **默认无外键校验导致的悬空边**：插入边 `A -> B` 时哪怕点 `A` 和点 `B` 还不存在也会成功；同样，`DELETE VERTEX` 不带 `WITH EDGE` 会留下悬空边。数据清理和导入顺序必须由应用层把关。
* **Java 客户端安全与转义**：Nebula Java 客户端发送的是纯 nGQL 字符串，**没有预编译占位符（PreparedStatement）**。用户输入和 CDC 原始文本必须严格转义（反斜杠、双引号、换行符），同时注意不要把包含敏感信息的完整 nGQL 原文直接打到异常日志里。
* **注意 CVE 与内网隔离**：生产部署 v3.8.0 时务必开启鉴权（`enable_authorize = true`），不要将 `graphd`/`metad`/`storaged` 端口直接暴露到公网，并关注官方安全补丁动态。

---

## 6. 进阶拓展与速查附录

### 6.1 在 Nebula 之上做定制的边界

你在开发专用 AI 平台时，可以把“定制”分成两个完全不同的层次来决策：

* **推荐：在应用层 / 本体服务层做定制（95% 的需求都在这里）**\
  包括本体元模型校验（阻止写入不符合定义的边）、多租户权限与查询模板改写、动态事件消歧归并流水线（第 4 章）、与 RAGFlow/向量库的 GraphRAG 编排、自定义业务规则推理。这一层用 Java 实现，迭代快、可测试、升级 Nebula 无负担。
* **谨慎：动 NebulaGraph 内核/源码**\
  NebulaGraph 内核由 C++ 编写，编译调试和后续版本维护成本极高。除非你的需求是底层存储引擎或 Raft 协议级的性能瓶颈，否则不要通过改源码来塞业务本体逻辑。如果未来确实需要“图 + 向量 + 全文”一站式原生查询，评估升级商业版/5.x 的综合成本通常也低于自己魔改 v3.8.0。

### 6.2 SQL ↔ nGQL 思维与语法速查表

| 常见意图 | SQL 习惯 | NebulaGraph v3.8.0（nGQL） |
| --- | --- | --- |
| 切换库 / 图空间 | `USE mydb;` | `USE ontology_dev;` |
| 按主键查一行/多行 | `SELECT * FROM person WHERE id IN ('a','b');` | `FETCH PROP ON Person "a", "b" YIELD properties(vertex);` |
| 按非主键字段查 | `SELECT * FROM person WHERE name = '张三';` | `LOOKUP ON Person WHERE Person.name == "张三" YIELD id(vertex);`（需先建索引） |
| 查 1 跳关联 | `SELECT * FROM edge JOIN b ON ...` | `GO FROM "a" OVER MENTIONS YIELD dst(edge), properties($$);` |
| 查 1–3 跳关联 | 多层自连接 / 递归 CTE | `GO 1 TO 3 STEPS FROM "a" OVER MENTIONS YIELD dst(edge);` |
| 查局部邻域子图 | 无直接对应语法 | `GET SUBGRAPH WITH PROP 2 STEPS FROM "a" BOTH MENTIONS YIELD VERTICES, EDGES;` |
| 存在更新否则插入 | `INSERT ... ON CONFLICT DO UPDATE` | `UPSERT VERTEX ON Person "a" SET name = "张三";` |
| 查看表/索引 | `SHOW TABLES;` / `SHOW INDEXES;` | `SHOW TAGS;` / `SHOW EDGES;` / `SHOW TAG INDEXES;` |
| 执行计划分析 | `EXPLAIN SELECT ...;` | `EXPLAIN GO ...;` 或 `PROFILE GO ...;`（实际执行并输出耗时） |

### 6.3 核心术语中英对照索引

| 中文 | English / 缩写 | 一句话说明 |
| --- | --- | --- |
| 图空间 | Graph Space | 逻辑与物理隔离的最高层级容器，类似 Database |
| 点 / 顶点 | Vertex | 图中的实体节点 |
| 点标识 | Vertex ID（VID） | 单个图空间内全局唯一的节点主键 |
| 标签 | Tag | 定义节点的类型和属性 Schema，一个节点可挂多个 |
| 边 / 边类型 | Edge / Edge Type | 节点间的有向关系及其属性 Schema |
| 边秩 | Rank | `int64`，用于区分同起点、同终点、同类型的多条平行边 |
| 变更数据捕获 | Change Data Capture（CDC） | 增量抽取上游数据库变更事件的机制 |
| 实体消歧与归并 | Entity Resolution（ER） | 识别并合并指向同一真实实体/事件的多条异构记录 |
| 粗筛 / 分块召回 | Blocking | 精排前用低成本规则/向量缩小候选比较范围的步骤 |
| 图检索增强生成 | GraphRAG | 结合图子图结构与 LLM 生成的检索增强范式 |
| 超级节点 | Super Node | 出入度远超平均水平、容易导致多跳遍历爆炸的热点节点 |
| 存算分离 | Storage-Compute Separation | 无状态计算层（Graph）与有状态存储层（Storage）独立部署扩缩 |

### 6.4 官方文档与延伸阅读

* [NebulaGraph v3.8.0 官方手册（英文）](https://www.google.com/search?q=https%3A%2F%2Fdocs.nebula-graph.io%2F3.8.0%2F)
* [NebulaGraph v3.8.0 全文索引与 ES/Listener 说明](https://docs.nebula-graph.io/3.8.0/3.ngql-guide/15.full-text-index-statements/1.search-with-text-based-index/)
* [NebulaGraph v3.8.0 Raft Listener 部署说明](https://docs.nebula-graph.io/3.8.0/4.deployment-and-installation/6.deploy-text-based-index/3.deploy-listener/)
* [NebulaGraph Java 客户端文档（v3.8.0）](https://docs.nebula-graph.com.cn/3.8.0/14.client/4.nebula-java-client/)
* [Maven Repository: `com.vesoft:client`](https://mvnrepository.com/artifact/com.vesoft/client)
* [InfiniFlow Infinity 官方文档](https://infiniflow.org/docs)
