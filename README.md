# LearnPilot 项目文档

LearnPilot 是一个面向学校、培训机构和企业学习场景的多 Agent 个性化学习平台。系统根据学习者目标与能力生成计划，推荐课程，提供基于知识库的答疑，完成评估，并依据学习结果持续调整后续路径。

这套文档同时服务于三个目标：

1. 指导项目从零开发到可部署版本。
2. 约束 Vibe Coding，确保开发者理解每个模块，而不是只获得一堆 AI 生成代码。
3. 沉淀可用于简历和面试讲解的需求、架构、测试与权衡材料。

## 默认技术栈

- 前端：React、TypeScript、Vite、React Router、TanStack Query。
- 后端：FastAPI、Pydantic、SQLAlchemy、Alembic。
- Agent 编排：LangGraph；模型通过统一 Provider 接口接入。
- 数据：PostgreSQL、pgvector；Redis 和异步任务队列按阶段引入。
- 可观测性：结构化日志、OpenTelemetry；Agent 追踪平台作为可替换适配器。
- 工程化：Docker Compose、GitHub Actions、pytest、Vitest、Playwright。

如果主要投递 Java 岗，可将 FastAPI 层替换为 Spring Boot，但不要同时维护两套后端。

## 阅读顺序

1. [项目章程与范围](docs/00-project-charter.md)
2. [产品需求文档](docs/01-product-requirements.md)
3. [用户故事与业务流程](docs/02-user-stories-and-flows.md)
4. [系统架构](docs/03-architecture.md)
5. [Agent 设计](docs/04-agent-design.md)
6. [数据模型](docs/05-data-model.md)
7. [API 与事件契约](docs/06-api-contracts.md)
8. [分阶段开发计划](docs/07-development-plan.md)
9. [测试与 Agent 评测](docs/08-testing-and-evaluation.md)
10. [安全、权限与运维](docs/09-security-and-operations.md)
11. [Vibe Coding 协作手册](docs/10-vibe-coding-playbook.md)
12. [Backlog 与 Issue 模板](docs/11-backlog.md)
13. [简历与面试讲解](docs/12-resume-and-interview.md)
14. [术语表与决策记录](docs/13-glossary-and-decisions.md)
15. [UI 与交互规范](docs/14-ui-and-interaction.md)
16. [环境、部署与发布](docs/15-environments-and-release.md)

## 项目成功标准

核心演示必须完整覆盖以下闭环：

```text
学习者设置目标
  -> 系统建立画像并生成学习计划
  -> 推荐与目标匹配的课程内容
  -> 学习者基于知识库进行问答
  -> 完成测验并得到可解释的评估
  -> 系统更新掌握度并调整后续计划
  -> 管理员可查看全过程、成本、异常和审计记录
```

项目不以“恰好有五个 Agent”作为成功标准。真正标准是职责边界清楚、协作过程可追踪、结果可评测、失败可恢复、关键动作可由人介入。

## 当前状态

本仓库目前是开发前的文档基线。开始编码前，应先确认 [项目章程](docs/00-project-charter.md) 中的假设，并从 [开发计划](docs/07-development-plan.md) 的阶段 0 开始。

阶段 0 的执行记录、数据集、基线探针和待验证项见 [阶段 0 记录](docs/stage-0/README.md) 与 [验证结果](docs/stage-0/results.md)。
