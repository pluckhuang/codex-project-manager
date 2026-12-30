# 贡献与验证

提交问题请说明操作系统、Python 和 Node 版本、使用的入口、预期、实测与可复现步骤。仅使用虚构项目和脱敏日志。不提交真实会话 ID、路径、回执、授权记录、源码、个人录音、客户数据或令牌。

在仓库根目录准备 Python 3.12、PyYAML 6.0.3、Node.js 22+、Git，运行 `sh tests/run.sh`。本地临时目录需支持文件锁和独立 Git 仓库。Node 测试使用模拟客户端，Python 检查使用临时项目。请勿用真实业务会话演示并发创建或失败重试。

改动角色创建时覆盖并发、进程中断、缓存过期、改名、错误项目和权限不足。改动复验时同时覆盖通过、失败、拒绝、暂缓、跨版本和回传丢失。改动用户入口时保留裸调用与只读模式。

## Contributing

Use synthetic fixtures, strip personal information and keep existing projects untouched. Run `sh tests/run.sh` from the repository root before submitting a change. Include a small reproducer, a regression check, and an explanation of any changed behavior or compatibility limits. Never include live credentials, customer data or project-specific permissions.
