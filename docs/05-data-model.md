# 数据模型

## 1. 设计原则

- 主键统一使用 UUID，时间统一保存 UTC。
- 所有租户业务表必须包含 `tenant_id`，查询默认带租户过滤。
- AI 推断值和用户/教师确认值分开保存，不能互相覆盖来源。
- 计划、Prompt、评分和关键配置保留版本，保证运行可复现。
- Agent 图状态只存引用；业务事实以数据库为准。
- 删除课程、文档等重要数据优先使用状态或软删除，并保留审计。

## 2. 核心实体关系

```mermaid
erDiagram
    TENANT ||--o{ USER : contains
    USER ||--o| LEARNER_PROFILE : owns
    USER ||--o{ LEARNING_GOAL : creates
    TENANT ||--o{ COURSE : owns
    COURSE ||--o{ COURSE_UNIT : contains
    COURSE_UNIT }o--o{ KNOWLEDGE_POINT : covers
    COURSE ||--o{ KNOWLEDGE_DOCUMENT : indexes
    KNOWLEDGE_DOCUMENT ||--o{ KNOWLEDGE_CHUNK : splits
    LEARNING_GOAL ||--o{ LEARNING_PLAN : versions
    LEARNING_PLAN ||--o{ PLAN_ITEM : contains
    PLAN_ITEM }o--|| COURSE_UNIT : targets
    COURSE ||--o{ ASSESSMENT : contains
    ASSESSMENT ||--o{ QUESTION : contains
    USER ||--o{ SUBMISSION : submits
    SUBMISSION ||--o{ ANSWER : contains
    USER ||--o{ MASTERY_EVIDENCE : receives
    KNOWLEDGE_POINT ||--o{ MASTERY_EVIDENCE : measured_by
    USER ||--o{ CONVERSATION : starts
    CONVERSATION ||--o{ MESSAGE : contains
    USER ||--o{ AGENT_RUN : starts
    AGENT_RUN ||--o{ AGENT_STEP : contains
    AGENT_STEP ||--o{ TOOL_CALL : contains
```

## 3. 身份与租户

### `tenants`

- `id`, `name`, `slug`, `status`。
- `settings_json`：允许的模型、预算策略、人工复核策略等非敏感配置。
- `created_at`, `updated_at`。

### `users`

- `id`, `tenant_id`, `email`, `display_name`, `status`。
- `auth_subject`：外部身份系统中的稳定标识。
- `created_at`, `updated_at`, `last_login_at`。

### `roles`、`user_roles`

- 初始角色：`learner`、`instructor`、`tenant_admin`、`platform_operator`。
- 授权以服务端会话中的租户和角色为准，不接受请求体自行声明。

### `learner_profiles`

- `user_id`, `tenant_id`。
- `preferences_json`, `availability_json`, `constraints_json`。
- 每个可推断字段建议记录 `source`、`confidence`、`confirmed_at`。
- 不保存与学习目的无关的敏感画像。

## 4. 课程与知识库

### `courses`

- `id`, `tenant_id`, `title`, `description`, `status`。
- `difficulty`, `estimated_workload`, `version`。
- `created_by`, `published_at`, `created_at`, `updated_at`。

### `course_units`

- `id`, `tenant_id`, `course_id`, `title`, `content_ref`, `position`。
- `status`, `estimated_workload`, `version`。

### `knowledge_points`

- `id`, `tenant_id`, `code`, `name`, `description`。
- `course_unit_knowledge_points` 维护内容单元与知识点关系。
- `knowledge_point_prerequisites` 维护有向先修关系，并阻止明显环路。

### `knowledge_documents`

- `id`, `tenant_id`, `course_id`, `title`, `source_type`, `source_uri`。
- `checksum`, `status`, `version`, `uploaded_by`。
- 状态示例：`uploaded`、`processing`、`ready`、`failed`、`retired`。

### `knowledge_chunks`

- `id`, `tenant_id`, `document_id`, `course_id`。
- `content`, `section_path`, `token_count`, `embedding`。
- `document_version`, `metadata_json`, `created_at`。
- 向量检索前仍需执行租户、课程、状态与权限过滤。

## 5. 目标、计划与推荐

### `learning_goals`

- `id`, `tenant_id`, `learner_id`, `title`, `description`。
- `target_knowledge_point_ids` 或关系表。
- `constraints_json`, `success_criteria_json`, `priority`, `status`。
- `created_at`, `updated_at`, `completed_at`。

### `learning_plans`

- `id`, `tenant_id`, `goal_id`, `learner_id`。
- `version`, `status`, `summary`, `created_by_type`。
- `source_run_id`, `change_reason`, `confirmed_by`, `confirmed_at`。
- 状态示例：`draft`、`pending_confirmation`、`active`、`superseded`、`rejected`。

### `plan_items`

- `id`, `tenant_id`, `plan_id`, `course_unit_id`, `position`。
- `rationale`, `completion_criteria_json`, `status`。
- `started_at`, `completed_at`。

### `recommendations`

- `id`, `tenant_id`, `learner_id`, `goal_id`, `plan_id`。
- `course_unit_id`, `rank`, `reason_json`, `feature_snapshot_json`。
- `source_run_id`, `model_version`, `created_at`。
- 用户反馈放入独立 `recommendation_feedback`，避免覆盖原始结果。

## 6. 测验与掌握度

### `assessments`

- `id`, `tenant_id`, `course_id`, `course_unit_id`, `title`, `status`, `version`。

### `questions`

- `id`, `tenant_id`, `assessment_id`, `type`, `prompt`。
- `max_score`, `answer_key_json`, `rubric_json`, `knowledge_point_ids`。
- 对学习者接口不返回答案和内部评分规则。

### `submissions`

- `id`, `tenant_id`, `assessment_id`, `learner_id`, `status`。
- `submitted_at`, `final_score`, `review_status`, `source_run_id`。

### `answers`

- `id`, `tenant_id`, `submission_id`, `question_id`, `response_json`。
- `rule_score`, `agent_score`, `final_score`。
- `rubric_result_json`, `evidence_json`, `confidence_state`。
- `reviewed_by`, `reviewed_at`, `review_note`。

### `mastery_evidence`

- `id`, `tenant_id`, `learner_id`, `knowledge_point_id`。
- `source_type`, `source_id`, `value`, `weight`, `recorded_at`。
- 保存每次证据，不只保存一个最终分数，便于解释与重算。

### `mastery_snapshots`

- `learner_id`, `knowledge_point_id`, `computed_value`, `algorithm_version`。
- `evidence_cutoff_at`, `computed_at`。
- 掌握度算法首先使用透明规则，后续再评估模型化方法。

## 7. 对话与反馈

### `conversations`

- `id`, `tenant_id`, `learner_id`, `course_id`, `status`。

### `messages`

- `id`, `tenant_id`, `conversation_id`, `role`, `content`。
- `citation_refs_json`, `model_version`, `source_run_id`, `created_at`。
- `content` 按数据政策决定保留期，并支持删除请求。

### `user_feedback`

- `id`, `tenant_id`, `user_id`, `target_type`, `target_id`。
- `rating`, `reason_code`, `comment`, `created_at`。

## 8. Agent 与审计

### `agent_runs`

- `id`, `tenant_id`, `initiated_by`, `workflow_type`, `status`。
- `correlation_id`, `idempotency_key`, `input_refs_json`。
- `prompt_bundle_version`, `started_at`, `finished_at`。
- `token_usage_json`, `cost_summary_json`, `error_code`。

### `agent_steps`

- `id`, `tenant_id`, `run_id`, `agent_name`, `node_name`, `attempt`。
- `status`, `input_summary_json`, `output_summary_json`。
- `model_name`, `model_version`, `prompt_version`。
- `started_at`, `finished_at`, `error_code`。

### `tool_calls`

- `id`, `tenant_id`, `step_id`, `tool_name`, `status`。
- `arguments_summary_json`, `result_refs_json`, `duration_ms`, `error_code`。
- 只保存经过脱敏且审计需要的信息。

### `human_tasks`

- `id`, `tenant_id`, `run_id`, `type`, `assignee_id`, `status`。
- `context_refs_json`, `decision_json`, `created_at`, `resolved_at`。

### `audit_logs`

- `id`, `tenant_id`, `actor_id`, `action`, `resource_type`, `resource_id`。
- `before_json`, `after_json`, `reason`, `correlation_id`, `created_at`。
- 对敏感字段做脱敏或只记录哈希与摘要。

## 9. 索引与约束

- 高频表使用 `(tenant_id, id)` 或租户加业务条件的组合索引。
- `agent_runs(tenant_id, idempotency_key)` 建唯一约束。
- `learning_plans(goal_id, version)` 建唯一约束。
- 同一目标最多一个 `active` 计划，用部分唯一索引或事务保证。
- 外键默认阻止误删；内容下线使用状态迁移。
- 需要跨租户保护时启用 PostgreSQL Row Level Security 作为纵深防御，但应用层仍要授权。

## 10. 数据保留与迁移

- 为对话、模型输入输出、审计和学习记录分别定义保留期。
- 用户删除请求不能直接破坏组织依法保留的审计记录；需设计匿名化策略。
- Alembic 迁移必须包含升级、必要的数据回填方案和兼容说明。
- 大表变更先评估锁表影响，部署采用向后兼容的扩展/迁移/收缩过程。

