# VPS Optimizer 3.0（开发中）

**智能 VPS 诊断与优化系统**。此分支实现模块化重构和 NodeQuality 双模式接入框架。

## 使用方式

```bash
sudo bash optimizer.sh help
sudo bash optimizer.sh detect
sudo bash optimizer.sh
sudo bash optimizer.sh rollback
sudo bash optimizer.sh parse /path/to/report.json
```

默认交互流程支持：
1. 提交 NodeQuality 分享链接；
2. 自动运行固定 commit 的 NodeQuality；
3. 导入本地报告文件。

三种来源进入统一解析和诊断流程。身份核验失败或无法验证时，不会将 NodeQuality 报告用于报告派生诊断。当前初始优化规则只在本机内核明确提供 BBR 时提出切换建议，并逐项询问 YES/NO。

## 安全边界

- 本分支不应直接用于生产 VPS；尚未完成实机测试。
- 自动模式下载固定上游 commit，不执行 curl pipe；执行第三方脚本前要求用户输入 RUN。
- 不自动更换内核、不自动重启、不修改 SSH、防火墙、路由、MTU 或 IPv6 开关。
- 执行器只允许白名单 sysctl 键，先备份原值，再写入并读回验证；失败时尝试恢复。
- 配置修改成功不等于网络性能改善。
- 分享页 HTML 目前只保存和标记，未验证公开 JSON API 前不虚构测试指标。

## 上游依赖

NodeQuality: https://github.com/LloydAsp/NodeQuality  
本项目以独立外部工具方式调用，不复制其源码。上游许可证为 AGPL-3.0；本项目保留独立调用边界。

## 验证

GitHub Actions 会执行 Bash 语法检查、Python 编译和单元测试。CI 通过仍不等于真实 VPS 实测通过。见 `docs/ROADMAP.md` 和 `docs/ARCHITECTURE.md`。
