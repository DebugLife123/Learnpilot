# 阶段 0：问题与技术验证

## 目标

在初始化完整前后端工程前，确认产品范围、演示数据、结构化模型输出和最小检索能力。阶段 0 不追求页面、不接入完整 LangGraph，也不把一次成功的模型回答当成系统能力。

## 已确认范围

- 主演示主题：Python Web 开发与 FastAPI 基础。
- 主闭环：学习目标 -> 学习计划 -> 课程推荐/学习 -> 答疑 -> 测验 -> 掌握度 -> 计划调整。
- 默认技术栈：React + FastAPI + LangGraph + PostgreSQL/pgvector。
- 计划生成先用确定性基线和单 Agent 探针，五 Agent 协作留到阶段 6 对照验证。
- 认证先使用 Mock/JWT 抽象，正式托管身份留到企业化阶段。
- 开发只使用自编、公开授权或合成数据，不发送真实学生隐私。

## 工作项

- [x] LP-001：冻结项目章程、MVP、演示闭环和不做范围。
- [x] LP-002：建立并校验演示领域数据集。
- [x] LP-003A：验证本地结构化学习计划基线和模型适配器失败路径。
- [ ] LP-003B：使用真实云模型运行固定样本并记录质量、延迟和成本。
- [x] LP-004A：验证可追溯 TF-IDF 检索基线与无答案拒绝。
- [ ] LP-004B：使用 BGE-M3 运行相同评测集并与基线比较。

## 阶段门

- 数据集的实体引用、先修关系和题目 rubric 校验通过。
- 本地基线可以从学习目标生成合法计划 JSON。
- 结构化输出不合格时明确失败，不写入业务数据。
- 检索结果可以定位到文档和章节；无答案问题可以拒答。
- 真实云模型和本地 Embedding 的质量、延迟、成本结论必须有实际运行记录，不能用预估值代替。

## 运行方式

先创建隔离环境并安装阶段 0 依赖：

```powershell
py -3.10 -m venv .venv
\.venv\Scripts\python -m pip install -e .
```

执行数据校验：

```powershell
\.venv\Scripts\python scripts\validate_demo_dataset.py
```

执行确定性计划基线：

```powershell
\.venv\Scripts\python -m spikes.structured_output.probe --mode baseline
```

执行检索基线和固定评测：

```powershell
\.venv\Scripts\python -m spikes.retrieval.evaluate
```

执行测试：

```powershell
\.venv\Scripts\python -m unittest discover -s tests -v
```

## 结果记录

每次探针运行把命令、环境、模型/数据版本、成功与失败样本、耗时和成本记录在 `docs/stage-0/results.md`。没有真实模型凭据时，只记录本地基线结果，并明确云端验证仍待执行。

当前机器的 Python 包下载存在 TLS 失败。仓库代码不绕过证书校验；本轮使用工作区自带的 Python 3.12/Pydantic 2.13 完成验证。正式开发前需要修复本机 Python 证书链或包源配置。
