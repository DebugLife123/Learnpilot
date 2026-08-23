# API 与事件契约

## 1. 基本约定

- 基础路径：`/api/v1`。
- JSON 字段使用 `snake_case`；时间使用 ISO 8601 UTC。
- 列表接口使用游标分页；筛选条件有明确白名单。
- 写操作支持 `Idempotency-Key`，长任务返回资源或运行 ID。
- 认证信息决定 `tenant_id` 和用户身份，请求体不允许覆盖。
- 错误返回稳定 `code`，客户端不依赖自然语言错误文本判断逻辑。

## 2. 通用响应

### 错误结构

```json
{
  "error": {
    "code": "PLAN_CONSTRAINT_CONFLICT",
    "message": "当前目标与可用时间存在冲突",
    "details": {"conflict_refs": ["constraint-1"]},
    "correlation_id": "7f6e..."
  }
}
```

### 异步任务结构

```json
{
  "run_id": "uuid",
  "status": "queued",
  "status_url": "/api/v1/agent-runs/uuid"
}
```

## 3. 身份与用户

- `GET /me`：当前用户、租户和角色。
- `GET /learners/{learner_id}/profile`：读取允许的画像。
- `PATCH /learners/{learner_id}/profile`：修改用户可编辑字段。
- `GET /tenants/{tenant_id}/members`：管理员查看成员。
- `PATCH /tenants/{tenant_id}/members/{user_id}/roles`：管理员修改角色并写审计。

## 4. 学习目标与计划

- `POST /learning-goals`：创建目标。
- `GET /learning-goals/{goal_id}`：读取目标。
- `PATCH /learning-goals/{goal_id}`：修改、暂停或完成目标。
- `POST /learning-goals/{goal_id}/plan-proposals`：启动计划生成，返回 `run_id`。
- `GET /learning-goals/{goal_id}/plans`：读取计划版本。
- `GET /learning-plans/{plan_id}`：读取计划详情。
- `POST /learning-plans/{plan_id}/decisions`：接受、编辑或拒绝计划候选。

计划确认请求示例：

```json
{
  "decision": "accept",
  "expected_version": 2,
  "reason": "计划符合当前时间安排"
}
```

使用 `expected_version` 防止并发覆盖。

## 5. 课程与知识库

- `GET /courses`：按权限读取已发布课程。
- `POST /courses`：教师创建课程草稿。
- `GET /courses/{course_id}`、`PATCH /courses/{course_id}`。
- `POST /courses/{course_id}/publish`：发布课程并做完整性校验。
- `GET /courses/{course_id}/units`、`POST /courses/{course_id}/units`。
- `POST /courses/{course_id}/documents`：上传文档并启动索引任务。
- `GET /knowledge-documents/{document_id}`：查看处理状态。
- `POST /knowledge-documents/{document_id}/retire`：下线文档及其检索资格。

## 6. 推荐

- `POST /learners/{learner_id}/recommendations`：启动推荐。
- `GET /recommendation-batches/{batch_id}`：读取候选与理由。
- `POST /recommendations/{recommendation_id}/feedback`：提交接受、拒绝或原因反馈。

请求只允许指定目标和计划上下文，候选课程过滤由服务端完成。

## 7. 答疑

- `POST /conversations`：创建与课程关联的对话。
- `GET /conversations/{conversation_id}/messages`：读取消息。
- `POST /conversations/{conversation_id}/messages`：提交问题。
- `GET /conversations/{conversation_id}/stream?request_id=...`：SSE 获取回答事件。
- `POST /messages/{message_id}/feedback`：提交回答反馈。
- `POST /conversations/{conversation_id}/escalations`：转教师处理。

SSE 事件类型：

```text
message.started
retrieval.completed
message.delta
citation.available
message.completed
message.failed
```

客户端必须能处理事件重连和重复事件；事件包含稳定 `event_id`。

## 8. 测验与评估

- `GET /assessments/{assessment_id}`：获取可展示的题目，不返回答案键。
- `POST /assessments/{assessment_id}/submissions`：创建提交草稿。
- `PUT /submissions/{submission_id}/answers/{question_id}`：幂等保存答案。
- `POST /submissions/{submission_id}/submit`：锁定答案并启动评估。
- `GET /submissions/{submission_id}`：查看评估与复核状态。
- `POST /submissions/{submission_id}/appeals`：发起申诉。
- `POST /human-tasks/{task_id}/decisions`：教师复核评分。

## 9. Agent 运行与管理

- `GET /agent-runs`：按状态、类型、发起人和时间筛选。
- `GET /agent-runs/{run_id}`：运行摘要。
- `GET /agent-runs/{run_id}/steps`：节点、重试和工具调用。
- `POST /agent-runs/{run_id}/cancel`：取消允许取消的任务。
- `POST /agent-runs/{run_id}/retry`：从允许的安全点重试。
- `GET /human-tasks`：待人工处理任务。
- `GET /audit-logs`：管理员审计查询。

不向普通用户暴露系统 Prompt、模型思维链、密钥或其他租户数据。运行详情展示结构化决策摘要和必要证据。

## 10. 状态机

### Agent Run

```text
queued -> running -> waiting_for_human -> running -> succeeded
                   \-> failed_retryable -> running
                   \-> failed_terminal
                   \-> cancelled
```

### Submission

```text
draft -> submitted -> evaluating -> pending_review -> completed
                             \-> failed
completed -> appealed -> pending_review -> completed
```

非法状态迁移返回 `409 CONFLICT`，不能静默修正。

## 11. 内部领域事件

初始版本可使用进程内事件与事务后处理，不必立刻引入消息中间件。事件名称保持稳定：

- `learning_goal.created`
- `learning_plan.proposed`
- `learning_plan.confirmed`
- `course_content.completed`
- `assessment.submitted`
- `assessment.reviewed`
- `mastery.updated`
- `agent_run.failed`
- `human_task.created`

每个事件包含：

```json
{
  "event_id": "uuid",
  "event_type": "mastery.updated",
  "occurred_at": "2026-08-23T00:00:00Z",
  "tenant_id": "uuid",
  "actor_id": "uuid",
  "correlation_id": "uuid",
  "resource_refs": {"learner_id": "uuid"},
  "schema_version": 1
}
```

## 12. API 验收要求

- OpenAPI 可生成且与实际路由一致。
- 前端类型从契约生成或通过共享 Schema 校验，避免手写漂移。
- 每类角色有正向和越权测试。
- 所有 Agent 写操作覆盖幂等、超时、重试和非法状态测试。
- 契约变更需说明兼容性，并更新相关用户故事和测试。

