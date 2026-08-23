# 系统架构

## 1. 架构原则

- 先完成模块化单体，不在 MVP 阶段拆微服务。
- Agent 负责需要语义判断和非确定性推理的部分；权限、过滤、计分、事务等由普通代码负责。
- 所有模型输出先通过结构化 Schema 校验，再进入领域服务。
- LangGraph 是流程编排层，不直接承载所有业务规则。
- 外部依赖通过端口与适配器隔离，便于测试和替换。
- 每个业务切片端到端完成后再扩展下一片。

## 2. 逻辑架构

```mermaid
flowchart TB
    Web[React Web]
    API[FastAPI API/BFF]
    Auth[认证与权限]
    Domain[领域服务]
    Graph[LangGraph 编排]
    Agents[五个 Agent 节点]
    Tools[工具层]
    DB[(PostgreSQL)]
    Vector[(pgvector)]
    Queue[(Redis/任务队列)]
    LLM[LLM/Embedding Provider]
    Obs[日志、指标、Trace]

    Web --> API
    API --> Auth
    API --> Domain
    API --> Graph
    Graph --> Agents
    Agents --> Tools
    Tools --> Domain
    Domain --> DB
    Tools --> Vector
    Graph --> Queue
    Agents --> LLM
    API --> Obs
    Graph --> Obs
    Tools --> Obs
```

## 3. 模块划分

### Web 前端

- `app`：路由、布局、Provider、错误边界。
- `features/auth`：登录、会话和权限展示。
- `features/profile-goals`：画像和目标。
- `features/plans`：计划生成、确认与版本。
- `features/courses`：课程浏览与学习进度。
- `features/tutor`：答疑、引用与反馈。
- `features/assessments`：作答、结果与申诉。
- `features/admin`：课程、运行、成本和审计。
- `shared`：UI 基础组件、API Client、类型与工具。

### FastAPI 后端

- `api`：HTTP/SSE 接口、请求校验和错误映射。
- `application`：用例编排、事务和授权检查。
- `domain`：实体、值对象、领域规则和仓储接口。
- `agents`：LangGraph 图、节点、状态和 Prompt。
- `tools`：Agent 可调用的受控工具。
- `infrastructure`：数据库、模型、向量库、队列和追踪适配器。
- `observability`：日志、指标、trace 和成本统计。

建议目录：

```text
learnpilot/
  apps/
    web/
    api/
  packages/
    contracts/
    evals/
  infra/
  docs/
  .github/workflows/
  docker-compose.yml
```

后端内部建议：

```text
apps/api/src/learnpilot/
  api/
  application/
  domain/
  agents/
    graph.py
    state.py
    nodes/
    prompts/
  tools/
  infrastructure/
  observability/
```

## 4. 运行边界

### 同步请求

- 用户、目标、课程等普通 CRUD。
- 查询计划、进度、测验状态和运行详情。
- 可在可接受时间内完成的确定性操作。

### 流式请求

- 答疑对话使用 SSE，流式传输文本和引用状态。
- 客户端断开不应导致已提交的审计记录丢失。

### 异步任务

- 文档解析、切分、嵌入和索引。
- 长时间计划生成、批量评测和失败重放。
- MVP 可以先在进程内实现接口，验证后再引入队列。

## 5. LangGraph 状态

图状态只保存流程所需的结构化引用，不把完整数据库复制进状态：

```python
class LearningWorkflowState(TypedDict):
    run_id: str
    tenant_id: str
    user_id: str
    goal_id: str
    plan_id: str | None
    assessment_id: str | None
    requested_action: str
    current_node: str
    step_count: int
    evidence_refs: list[str]
    proposed_changes: list[dict]
    warnings: list[str]
    human_decision: dict | None
    status: str
```

敏感原文、课程全文、完整对话和大对象保存在数据库，通过 ID 获取。

## 6. 关键数据流

### 生成计划

1. API 校验身份、租户和目标所有权。
2. 应用服务创建 `agent_run` 和幂等键。
3. LangGraph 加载必要画像、目标和课程摘要。
4. 规划 Agent 输出结构化计划候选。
5. 领域服务校验先修关系、权限和数据完整性。
6. 保存草稿计划版本，等待用户确认。

### RAG 答疑

1. 服务端固定租户与课程过滤条件。
2. 检索工具执行关键词和向量检索，并做权限过滤。
3. 答疑 Agent 仅基于允许的证据生成回答。
4. 引用校验器确认引用存在且属于当前上下文。
5. 保存回答、引用、模型版本和反馈入口。

### 评估

1. 规则引擎评分客观题。
2. 评估 Agent 根据 rubric 处理允许自动辅助的题目。
3. 确定性校验检查分数范围、rubric 项和证据。
4. 高风险或低可信结果进入人工复核。
5. 确认结果更新掌握度并触发适应性流程。

## 7. 关键架构决策

- **模块化单体优先**：降低部署和跨服务调试成本，领域边界稳定后再评估拆分。
- **PostgreSQL + pgvector**：第一版减少基础设施数量；只有检索规模或能力证明不足时才迁移专用向量库。
- **协调 Agent + 确定性路由保护**：保留灵活性，同时避免无限循环和越权。
- **结构化输出**：所有影响数据库的模型结果必须通过 Pydantic Schema 与领域校验。
- **人工确认**：计划生效、争议评分等高影响动作不能由 Agent 静默完成。

## 8. 演进路线

只有出现可观测瓶颈时才演进：

- 数据库或索引瓶颈：分离读取、索引或专用向量服务。
- 长任务影响 API：引入 Redis 和任务队列。
- 某领域需要独立扩缩容或团队所有权：考虑拆服务。
- 模型成本或质量差异明显：引入模型路由。

