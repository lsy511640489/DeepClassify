# LLM Wiki 知识图谱实现详解

> 本文档详细分析 [LLM Wiki](https://github.com/your-org/llm-wiki) 项目中知识图谱（Knowledge Graph）的完整实现，涵盖从数据构建、相关性计算、社区检测到可视化渲染的全链路。

---

## 目录

1. [概述](#概述)
2. [架构总览](#架构总览)
3. [图构建 —— wiki-graph.ts](#图构建--wiki-graphts)
4. [四信号相关性模型 —— graph-relevance.ts](#四信号相关性模型--graph-relevancets)
5. [图分析与洞察 —— graph-insights.ts](#图分析与洞察--graph-insightsts)
6. [图过滤 —— graph-filters.ts](#图过滤--graph-filtersts)
7. [图搜索 —— graph-search.ts](#图搜索--graph-searchts)
8. [可视化 —— graph-view.tsx](#可视化--graph-viewtsx)
9. [Web Worker 布局 —— graph-layout-worker.ts](#web-worker-布局--graph-layout-workerts)
10. [UI 集成](#ui-集成)
11. [关键设计决策与亮点](#关键设计决策与亮点)
12. [文件索引](#文件索引)

---

## 概述

LLM Wiki 的知识图谱是一个**自动从 Markdown Wiki 页面构建的概念关系图**。它读取 `wiki/` 目录下所有 `.md` 文件，提取页面间的 `[[wikilinks]]` 和前导数据（frontmatter），构建节点和边，运行社区检测，计算多信号相关性权重，最终通过力导向布局进行可视化。

### 核心理念

知识图谱不是手动维护的，而是 LLM 在撰写 Wiki 页面时自然产生的**副产品**——LLM 在页面中添加 `[[wikilinks]]` 交叉引用，图谱自动将这些引用转化为结构化的关系网络。

### 页面类型

每个 Wiki 页面通过 frontmatter 中的 `type` 字段分类：

| 类型 | 说明 |
|------|------|
| `entity` | 实体（人物、组织、术语等） |
| `concept` | 概念/抽象思想 |
| `source` | 源文档摘要 |
| `synthesis` | 综合/分析页面 |
| `query` | 查询结果（临时产物，默认不显示在图谱中） |
| `overview` | 概述页面 |

---

## 架构总览

整个知识图谱系统采用**分层管道架构**，数据自底向上流动：

```
硬盘上的 wiki/*.md 文件
        │
        ▼
┌─────────────────────────────────┐
│  wiki-graph.ts                  │  读取文件，解析 frontmatter 和 wikilinks
│  (图构建)                       │  构建节点和原始边，运行 Louvain 社区检测
└──────────────┬──────────────────┘
               │
               ▼
┌─────────────────────────────────┐
│  graph-relevance.ts             │  构建检索图，计算四信号相关性权重
│  (相关性模型)                   │  直接链接 / 源重叠 / Adamic-Adar / 类型亲和性
└──────────────┬──────────────────┘
               │
               ▼
┌─────────────────────────────────┐
│  graph-insights.ts              │  惊喜连接发现 / 知识缺口检测
│  (图分析)                       │
└──────────────┬──────────────────┘
               │
               ▼
┌─────────────────────────────────┐
│  graph-filters.ts               │  按类型/结构/孤立状态过滤节点
│  graph-search.ts                │  文本搜索节点
│  graph-visibility.ts            │  节点/边可见性辅助
└──────────────┬──────────────────┘
               │
               ▼
┌─────────────────────────────────┐
│  graph-view.tsx (React)         │  Sigma.js + ForceAtlas2 渲染
│  graph-layout-worker.ts         │  Web Worker 布局（大图）
│  (可视化)                       │  自适应渲染 / 交互 / 洞察面板
└─────────────────────────────────┘
```

每一层都可以独立测试，其中 `graph-filters`、`graph-search`、`graph-visibility` 都有对应的单元测试文件。

---

## 图构建 —— wiki-graph.ts

**文件路径:** `src/lib/wiki-graph.ts`  
**核心函数:** `buildWikiGraph(projectPath: string)`

### 数据结构

```typescript
interface GraphNode {
  id: string        // 文件名去掉 .md 后缀
  label: string     // 显示名称（来自 frontmatter title 或首个 H1）
  type: string      // 页面类型（entity/concept/source/synthesis/query/other）
  path: string      // 文件绝对路径
  linkCount: number // 入度 + 出度
  community: number // Louvain 社区 ID
}

interface GraphEdge {
  source: string    // 源节点 ID
  target: string    // 目标节点 ID
  weight: number    // 相关性权重（来自四信号模型）
}

interface CommunityInfo {
  id: number        // 社区编号（0, 1, 2...）
  nodeCount: number // 节点数
  cohesion: number  // 内聚性（社区内部边密度，0~1）
  topNodes: string[] // 连接数最多的前 5 个节点
}
```

### 构建流程

1. **列出文件** — 递归遍历 `{projectPath}/wiki/` 目录，展平所有 `.md` 文件
2. **解析内容** — 对每个文件：
   - `extractTitle()` — 优先从 frontmatter 的 `title:` 字段获取标题，其次为首个 `# H1`，最后用文件名
   - `extractType()` — 从 frontmatter 的 `type:` 字段获取，默认为 `"other"`
   - `extractWikilinks()` — 使用正则 `/\[\[([^\]|]+?)(?:\|[^\]]+?)?\]\]/g` 提取所有 `[[target]]` 和 `[[target|alias]]`
3. **过滤查询节点** — 移除 `type === "query"` 的节点（查询是临时产物，不属于知识结构）
4. **解析链接目标** — `resolveTarget()` 进行**不区分大小写、连字符与空格等价**的模糊匹配
5. **去重边** — 使用 `source:::target` 键去重，忽略方向重复
6. **计算权重** — 调用 `graph-relevance.ts` 的 `buildRetrievalGraph()` 和 `calculateRelevance()` 为每条边计算多信号权重
7. **社区检测** — 调用 `detectCommunities()` 运行 Louvain 算法

### Louvain 社区检测

```typescript
function detectCommunities(nodes, edges): { assignments, communities }
```

**实现细节：**

- 使用 `graphology-communities-louvain` 包，分辨率参数设为 `1`
- 构建无向加权图（`Graph({ type: "undirected" })`）
- **内聚性计算:** `cohesion = 社区内部实际边数 / n*(n-1)/2`（即完全图的边密度）
- 社区按规模降序排列，ID 重新编号为 0, 1, 2...
- 每个社区取连接数最多的前 5 个节点作为代表

---

## 四信号相关性模型 —— graph-relevance.ts

**文件路径:** `src/lib/graph-relevance.ts`  
**核心函数:** `buildRetrievalGraph()`, `calculateRelevance()`

这是整个图谱的**智能核心**——它不是简单地用二元的"有链接/无链接"来定义边，而是通过四个信号的综合打分来计算节点间的相关性权重。

### 数据结构

```typescript
interface RetrievalNode {
  readonly id: string
  readonly title: string
  readonly type: string
  readonly path: string
  readonly sources: readonly string[]    // frontmatter 中声明的源文档
  readonly outLinks: ReadonlySet<string> // 出链（该页面引用了谁）
  readonly inLinks: ReadonlySet<string>  // 入链（谁引用了该页面）
}

interface RetrievalGraph {
  readonly nodes: ReadonlyMap<string, RetrievalNode>
  readonly dataVersion: number           // 用于缓存失效
}
```

所有集合属性都是冻结的（`Object.freeze`），确保不可变性。

### 构建检索图（两遍扫描）

`buildRetrievalGraph(projectPath, dataVersion)` 采用**两遍扫描**：

1. **第一遍** — 读取所有 `.md` 文件，解析 frontmatter（`title`、`type`、`sources` 数组），提取 wikilinks
2. **第二遍** — 将 wikilinks 解析为节点 ID，构建出链/入链邻接表

支持两种 `sources` 格式：
- 块列表: `sources:\n  - doc1.pdf\n  - doc2.pdf`
- 内联数组: `sources: ["doc1.pdf", "doc2.pdf"]`

### 缓存机制

模块级变量 `cachedGraph` 按 `dataVersion` 缓存检索图。`dataVersion` 由 `wiki-store` 管理，每次 Wiki 写入时递增。版本不匹配时自动重建。

### 四信号权重

```typescript
const WEIGHTS = {
  directLink: 3.0,       // 直接链接
  sourceOverlap: 4.0,    // 源重叠
  commonNeighbor: 1.5,   // 共同邻居 (Adamic-Adar)
  typeAffinity: 1.0,     // 类型亲和性
}
```

#### 信号 1: 直接链接 (×3.0)

检查 A→B 或 B→A 是否有直接的 wikilink 连接。单向 +1，双向 +2，乘以 3.0。

#### 信号 2: 源重叠 (×4.0) ⭐ 最强信号

计算两个页面共享的 `sources[]` 条目数。例如，两个概念页面都引用了同一篇 PDF 论文，则它们高度相关。

**权重最高（4.0）** 反映了核心设计理念：**共享引用源的页面在概念上天然相关，比仅通过链接相连更强**。

#### 信号 3: 共同邻居 —— Adamic-Adar (×1.5)

```typescript
for (const neighborId of neighborsA) {
  if (neighborsB.has(neighborId)) {
    const degree = getNodeDegree(neighbor)
    adamicAdar += 1 / Math.log(Math.max(degree, 2))
  }
}
```

对共同邻居求和 `1/log(degree)`。**稀有共同邻居（低度数）**的权重远高于**枢纽节点（高度数）**——两个页面都链接到"Wikipedia"不如都链接到一个小众概念有意义。

#### 信号 4: 类型亲和性 (×1.0)

```typescript
const TYPE_AFFINITY: Record<string, Record<string, number>> = {
  entity:    { concept: 1.2, entity: 0.8, source: 1.0, synthesis: 1.0, query: 0.8 },
  concept:   { entity: 1.2, concept: 0.8, source: 1.0, synthesis: 1.2, query: 1.0 },
  source:    { entity: 1.0, concept: 1.0, source: 0.5, query: 0.8, synthesis: 1.0 },
  query:     { concept: 1.0, entity: 0.8, synthesis: 1.0, source: 0.8, query: 0.5 },
  synthesis: { concept: 1.2, entity: 1.0, source: 1.0, query: 1.0, synthesis: 0.8 },
}
```

关键设计：
- **同类型压低**: `entity-entity`=0.8, `source-source`=0.5, `query-query`=0.5 —— 防止同质节点过度聚集
- **跨类型鼓励**: `concept-entity`=1.2, `concept-synthesis`=1.2 —— 概念是不同类型间的天然桥梁
- **未知类型默认**: 0.5

### 获取相关节点

`getRelatedNodes(nodeId, graph, limit)` — 计算目标节点与图中所有其他节点的相关性，排序返回 top-N。

---

## 图分析与洞察 —— graph-insights.ts

**文件路径:** `src/lib/graph-insights.ts`

提供两种分析，帮助用户发现知识库中的有趣模式和薄弱环节。

### 惊喜连接 (Surprising Connections)

`findSurprisingConnections(nodes, edges, communities, limit=5)`

扫描所有边，寻找**非平凡的跨集群/跨类型连接**。四个信号产生"惊喜"分数：

| 信号 | 加分 | 说明 |
|------|------|------|
| 跨社区边 | +3 | 边连接不同 Louvain 社区的节点 |
| 跨类型边 | +2/+1 | "远距离"类型对（如 source↔concept）得 +2；普通不同得 +1 |
| 外围到枢纽 | +2 | 一端度数 ≤2，另一端 ≥ 最大度数的 50% |
| 弱边 | +1 | 权重 <2 但仍然存在的连接 |

- 排除结构页面（`index`、`log`、`overview`）
- 阈值：总分 ≥ 3 才会入选
- 去重键：`source.id:::target.id`（排序后）
- 按分数降序返回 top-N

### 知识缺口 (Knowledge Gaps)

`detectKnowledgeGaps(nodes, edges, communities, limit=8)`

三种检测模式：

| 类型 | 检测条件 | 建议 |
|------|----------|------|
| **孤立节点** | 度数 ≤1，非结构页面 | 建议添加 `[[wikilinks]]` 或扩展内容 |
| **稀疏社区** | 内聚性 <0.15，≥3 个节点 | 社区内部缺少交叉引用，建议添加链接 |
| **桥接节点** | 连接到 ≥3 个不同社区 | 关键枢纽页面，需确保维护良好 |

每个缺口都附带 `title`、`description`、`nodeIds` 和人类可读的 `suggestion`。

---

## 图过滤 —— graph-filters.ts

**文件路径:** `src/lib/graph-filters.ts`

### 过滤状态

```typescript
interface GraphFilterState {
  hiddenTypes: ReadonlySet<string>     // 隐藏的节点类型
  hiddenNodeIds: ReadonlySet<string>   // 手动隐藏的节点 ID
  hideStructural: boolean              // 隐藏结构页面（默认 true）
  hideIsolated: boolean                // 隐藏孤立节点（默认 false）
  maxLinks?: number                    // 最大链接数阈值
}
```

### 过滤管道

`applyGraphFilters(nodes, edges, filters)` 按优先级逐层过滤：

1. 手动隐藏的节点
2. 按类型隐藏的节点
3. 结构页面（`index`、`overview`、`log`、`schema`、`purpose`）
4. 孤立节点（度数 ≤0）
5. 超过最大链接数阈值的节点

每步过滤后，移除两端不都在可见集合中的边。

### 结构页面识别

`isStructuralGraphNode()` 同时通过 **ID** 和**文件路径**判断，适用于不同项目结构。

---

## 图搜索 —— graph-search.ts

**文件路径:** `src/lib/graph-search.ts`

`applyGraphSearch(nodes, edges, query)` — 简单的**空格分词 + 子串匹配**：

- 对每个节点，将 `label`、`id`、`type`、`path` 拼接为搜索文本
- 所有 token 必须同时匹配（AND 逻辑）
- 返回匹配节点及其间的边
- 返回 `matchedNodeIds` 集合用于高亮

---

## 可视化 —— graph-view.tsx

**文件路径:** `src/components/graph/graph-view.tsx` (~1560 行)

这是最复杂的组件，负责整个图谱的渲染和交互。

### 技术栈

| 库 | 版本 | 用途 |
|----|------|------|
| `@react-sigma/core` | v5 | Sigma.js 的 React 封装，提供 `SigmaContainer`、hooks |
| `sigma` | v3 | WebGL 渲染引擎 |
| `graphology` | v0.26 | 图数据结构 |
| `graphology-layout-forceatlas2` | v0.10 | ForceAtlas2 力导向布局算法 |
| `graphology-communities-louvain` | v2 | Louvain 社区检测 |

### 颜色系统

**按类型着色:**
```
entity → #60a5fa (蓝)    concept → #c084fc (紫)    source → #fb923c (橙)
query → #4ade80 (绿)      synthesis → #f87171 (红)  other → #94a3b8 (灰)
```

未知类型通过 `hash * 31 + charCode` 哈希映射到 8 色调色板。

**按社区着色:** 12 色循环调色板，每个社区一种颜色。

### 节点大小

```typescript
function nodeSize(linkCount, maxLinks, nodeCount, userScale) {
  const ratio = linkCount / maxLinks
  const size = BASE_NODE_SIZE + Math.sqrt(ratio) * (MAX_NODE_SIZE - BASE_NODE_SIZE)
  return size * graphDensityScale(nodeCount) * userScale
}
```

- 基础大小 8px，最大 28px
- 按 `sqrt(linkCount / maxLinks)` 缩放 —— 连接越多的节点越大
- `graphDensityScale` = `max(0.35, sqrt(150 / nodeCount))` —— 大图自动缩小节点
- 用户可通过 UI 滑块调整 0.5x~1.5x

### 边样式

- 宽度: `0.5 + normalizedWeight * 3.5`（范围 0.5~4.0px）
- 颜色: `rgba(100, 116, 139, alpha)`，alpha 从 40 到 220 按权重渐变
- 低优先级边（权重低于密度阈值）默认隐藏

### ForceAtlas2 布局参数

```typescript
const settings = forceAtlas2.inferSettings(graph)
forceAtlas2.assign(graph, {
  iterations: layoutIterations(nodes.length),
  settings: {
    ...settings,
    gravity: 1,
    scalingRatio: graphSpacing * (nodes.length > 400 ? 3 : 2),
    strongGravityMode: true,          // 强重力模式，将孤立组件拉向中心
    barnesHutOptimize: nodes.length > 50,  // N体问题优化
  },
})
```

- `strongGravityMode: true` 防止断开连接的组件漂出画布
- `barnesHutOptimize` 在超过 50 节点时启用 N 体问题近似算法

### 自适应渲染（5 个层级）

根据节点数量动态调整，确保从小图到大图都有流畅体验：

| 节点数 | 布局迭代 | 边可见阈值 | 标签密度 | 标签大小阈值 | 布局方式 |
|--------|---------|-----------|---------|------------|---------|
| ≤250 | 140 | 0 | 0.40 | 6 | 主线程 |
| 251-600 | 90 | 0 | 0.40 | 6 | 主线程 |
| 601-700 | 65 | 0 | 0.24 | 10 | 主线程 |
| 701-1200 | 65 | 0.05 | 0.24 | 10 | Web Worker |
| 1201-2500 | 40 | 0.10 | 0.14 | 14 | Web Worker |
| >2500 | 28 | 0.16 | 0.08 | 18 | Web Worker |

### 位置缓存

```typescript
const positionCache = new Map<string, { x: number; y: number }>()
let lastLayoutDataKey = ""
```

- 节点位置缓存在模块级 `Map` 中
- 只在 `graphDataKey()` 改变时重新布局（哈希包含排序后的节点 ID、边键+权重、间距参数）
- 切换颜色模式、缩放等操作不会触发重布局

### 交互处理

| 交互 | 行为 |
|------|------|
| **点击节点** | 在预览面板中打开对应 Wiki 页面 |
| **右键节点** | 显示上下文菜单，可"隐藏此节点" |
| **悬停节点** | 高亮该节点及其邻居，其他节点变暗 |
| **点击洞察项** | 高亮涉及的节点（放大、Z 轴提升、强制标签显示） |

### Sigma 关键设置

```typescript
settings={{
  defaultNodeType: "circle",
  renderEdgeLabels: false,
  hideEdgesOnMove: true,    // 拖拽/缩放时隐藏边，提升性能
  hideLabelsOnMove: true,   // 拖拽/缩放时隐藏标签
  stagePadding: 30,         // 画布内边距
}}
```

### 洞察面板

图谱右侧的侧边栏显示：
- **惊喜连接列表** — 每条显示分数和原因，可点击高亮
- **知识缺口列表** — 按类型分组，提供操作建议
- **消除按钮 (×)** — 将洞察键持久化到 `dismissedInsights` Set，后续不再显示
- **深度研究按钮** — 从缺口自动生成研究主题，调用 `optimizeResearchTopic()` → `queueResearch()` 发起研究

---

## Web Worker 布局 —— graph-layout-worker.ts

**文件路径:** `src/components/graph/graph-layout-worker.ts`

当节点数 ≥ 220（`WORKER_LAYOUT_NODE_THRESHOLD`）时，将 ForceAtlas2 布局计算卸载到 Web Worker。

### 工作流程

```
主线程                           Worker 线程
  │                                │
  ├─ postMessage({ nodes,           │
  │    edges, iterations,          │
  │    scalingRatio })             │
  │                               ├─ 接收数据
  │                               ├─ 构建 graphology.Graph
  │                               ├─ 运行 forceAtlas2.assign()
  │                               ├─ 提取所有节点位置
  │                               ├─ postMessage({ positions })
  │  ├─ 接收位置                    │
  │  ├─ 应用到主线程 graph          │
  │  ├─ sigma.refresh()            │
  │  └─ 缓存到 positionCache       │
```

- 通过 `message.key` 进行数据陈旧性检查（如果用户在 Worker 运行期间更改了数据，结果会被丢弃）
- Worker 创建失败时自动回退到主线程布局
- Worker 在 useEffect cleanup 中被 `terminate()`

---

## UI 集成

### 应用布局中的位置

```
┌──────────────────────────────────────────────────┐
│  更新横幅                                          │
├────┬────────────┬──────────────────┬──────────────┤
│    │            │                  │              │
│ 图标│  左侧面板  │  GraphView      │  研究面板     │
│ 侧栏│  (树/活动) │  (图谱可视化)   │  (可选)      │
│    │            │                  │              │
└────┴────────────┴──────────────────┴──────────────┘
```

- **图标侧边栏** (`icon-sidebar.tsx`): 包含 Network 图标的"Graph"按钮
- **内容区域** (`content-area.tsx`): `activeView === "graph"` 时渲染 `<GraphView />`
- **左侧面板**: 显示图谱时保持可见，用户可同时浏览文件树
- **右侧面板**: 研究面板可与图谱同时打开

### 数据刷新

1. Wiki 写入操作（摄取、编辑等）→ `wiki-store.bumpDataVersion()` 递增版本号
2. `GraphView` 的 `lastLoadedVersion` ref 与当前 `dataVersion` 比较
3. 版本不匹配 → 触发 `buildWikiGraph()` 重建 + 重新渲染

### 图谱 UI 控件

渲染在画布上方的覆盖层：

| 控件 | 功能 |
|------|------|
| 类型过滤器 | 复选框切换各节点类型的可见性 |
| 结构页面开关 | 显示/隐藏 index/log/overview 等 |
| 孤立节点开关 | 显示/隐藏无连接节点 |
| 最大链接数滑块 | 隐藏超级枢纽节点 |
| 节点大小滑块 | 0.5x ~ 1.5x |
| 间距滑块 | 布局散布程度（debounce 180ms） |
| 颜色模式 | 按类型 / 按社区 |
| 图例 | 左下角，显示当前颜色映射和节点计数 |
| 缩放控件 | 放大 / 缩小 / 重置 |
| 搜索框 | 实时文本过滤节点 |
| 刷新按钮 | 强制重建图谱 |
| 洞察面板 | 右侧可折叠面板 |

---

## 关键设计决策与亮点

### 1. 分层架构，职责清晰

每一层都是**纯函数**，接收数据返回数据，不依赖 UI。这带来了：
- 独立的单元测试（`graph-filters.test.ts`、`graph-search.test.ts`、`graph-visibility.test.ts`）
- 可在 Node.js 环境或 Web Worker 中独立运行
- 新分析模块可以无缝插入管道

### 2. 源重叠是最强信号（×4.0）

权重大于直接链接（×3.0），体现了设计哲学：**共享引用源的页面比仅通过链接相连的页面在概念上更相关**。两个页面都引用了同一篇论文，即使没有互链，它们也应该紧密关联。

### 3. 不可变缓存

`RetrievalGraph` 的所有集合都是只读/冻结的，按 `dataVersion` 缓存。这避免了在连续操作中重复构建昂贵的检索图，同时确保数据一致性。

### 4. 自适应渲染分级

针对 5 个节点数量区间定制参数，而不是一刀切。小图可以展示丰富细节，大图自动简化以保证流畅。这是一个少见的、在本地桌面应用中实现的图形缩放策略。

### 5. 位置缓存 + 数据键

节点位置跨渲染持久化。`graphDataKey()` 通过对排序后的节点 ID、边键和权重进行 FNV-1a 哈希来判断是否需要重新布局。切换颜色模式或缩放不需要重布局。

### 6. 异构性偏见

类型亲和性矩阵**压低同类型配对**（entity-entity=0.8, source-source=0.5），**鼓励跨类型配对**（concept-entity=1.2）。这防止了同质节点形成"回音室"集群。

### 7. 查询节点排除

类型为 `"query"` 的节点在构建普通图时被明确移除——它们是临时研究产物，不属于持久知识结构。但它们产生的实体/概念会被自动摄取。

### 8. 可消除的洞察

惊喜连接和知识缺口都有稳定的键（如 `source.id:::target.id`），用户消除后持久化到 `dismissedInsights` Set，后续加载不再出现。

### 9. Web Worker 回退

Web Worker 布局是大图的优化，但创建失败时自动回退到主线程——不会因 Worker 问题导致图谱无法显示。

### 10. Sigma 大小调整崩溃防护

当侧面板拖拽改变画布大小时，通过改变 `sigmaKey` 强制重新挂载 Sigma 容器，避免 WebGL 上下文崩溃（"could not find suitable program for node type circle"）。

---

## 文件索引

| 文件 | 说明 |
|------|------|
| `src/lib/wiki-graph.ts` | 核心图构建：节点/边提取、wikilink 解析、Louvain 社区检测 |
| `src/lib/graph-relevance.ts` | 检索图构建、四信号相关性计算、缓存管理 |
| `src/lib/graph-insights.ts` | 惊喜连接发现、知识缺口检测 |
| `src/lib/graph-filters.ts` | 节点/边过滤管道 |
| `src/lib/graph-search.ts` | 文本搜索过滤 |
| `src/lib/graph-visibility.ts` | 节点类型可见性辅助 |
| `src/lib/enrich-wikilinks.ts` | LLM 辅助的 wikilink 自动添加 |
| `src/lib/wikilink-transform.ts` | wikilink 渲染转换（`[[target]]` → Markdown 链接） |
| `src/components/graph/graph-view.tsx` | 图谱可视化主组件（Sigma.js + ForceAtlas2 + 洞察面板） |
| `src/components/graph/graph-layout-worker.ts` | ForceAtlas2 布局 Web Worker |
| `src/components/layout/icon-sidebar.tsx` | 图标侧边栏（含 Graph 导航按钮） |
| `src/components/layout/content-area.tsx` | 内容区域路由（graph → GraphView） |
| `src/stores/wiki-store.ts` | Wiki 状态管理（dataVersion 驱动图谱刷新） |
| `src/types/wiki.ts` | 核心类型定义（FileNode, WikiPage 等） |

### 测试文件

| 文件 | 说明 |
|------|------|
| `src/lib/__tests__/graph-filters.test.ts` | 图过滤单元测试 |
| `src/lib/__tests__/graph-search.test.ts` | 图搜索单元测试 |
| `src/lib/__tests__/graph-visibility.test.ts` | 可见性辅助单元测试 |

### 依赖包

```json
{
  "graphology": "^0.26.0",
  "graphology-communities-louvain": "^2.0.2",
  "graphology-layout-forceatlas2": "^0.10.1",
  "@react-sigma/core": "^5.0.6",
  "sigma": "^3.0.2"
}
```

---

> **总结:** LLM Wiki 的知识图谱是一个设计精良的多层系统。它从 LLM 自然产生的 wikilinks 中自动构建概念关系网络，通过四信号相关性模型（直接链接、源重叠、Adamic-Adar、类型亲和性）为边赋予语义权重，使用 Louvain 算法检测知识社区，并用 ForceAtlas2 力导向布局进行可视化。整个系统具备自适应渲染、位置缓存、Web Worker 卸载等性能优化，以及惊喜连接和知识缺口等分析功能，帮助用户理解和改进自己的知识库结构。
