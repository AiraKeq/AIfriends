# 0003：单进程内存级并发协调与 SQLite WAL 运行边界

当前运行环境为 4 核 4G 单机部署，本地运行 BGE(ONNX) 向量模型时若同时启动多个 Gunicorn Worker 会显著增加内存压力。我们决定现阶段采用单 Gunicorn Worker + 多线程架构，将 LangGraph 会话锁、流式请求取消注册表、知识库写串行锁以及限流/验证码缓存全部保留在进程内，并配合 SQLite WAL（预写日志）模式支撑读写并发。

## Considered Options

- **多 Gunicorn Worker + Redis 分布式锁 + PostgreSQL**：原生支持横向扩容，但在当前单机资源与用户体量下会引入额外运维复杂度并多占一倍以上模型内存。

## Consequences

- 当前阶段实现轻便且无外部中间件依赖；一旦需要扩展到多 Worker 或多实例部署，必须先将上述锁、取消表、检查点与缓存迁出进程内存，并从 SQLite 迁移至独立数据库服务。
