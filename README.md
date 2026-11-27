# VPS Optimizer 3.0（开发中）

**智能 VPS 诊断与优化系统**。v3.0 当前正在重构为证据驱动、模块化、可回滚的诊断与优化工具。

## 使用方式

## 获取开发版

```bash
git clone -b v3.0-development https://github.com/xiaobaifafa/vps-optimizer.git
cd vps-optimizer
sudo bash optimizer.sh
```

首次建议先执行只读采集：

```bash
sudo bash optimizer.sh detect
```

```bash
sudo bash optimizer.sh help
sudo bash optimizer.sh detect
sudo bash optimizer.sh
sudo bash optimizer.sh rollback
sudo bash optimizer.sh parse /path/to/report.zip
```

## 当前实现

- 本机信息采集：系统、内核、虚拟化、CPU、内存、公网 IP、网卡、拥塞控制能力。
- 资源采集：load average、uptime、Swap、文件系统空间、进程数量、文件描述符限制、网卡累计错误/丢弃计数、TCP/Conntrack 统计、PSI、CPU steal/iowait、磁盘 1 秒延迟采样、失败 systemd 单元和 OOM 关键词计数（可用时）。
- NodeQuality 输入：通过签名记录 API 解析分享链接、固定 commit 自动运行、导入本地 JSON/ZIP/目录文件；API 不可用时保存 HTML 作为未验证来源，支持导入浏览器导出的 record JSON。自动模式会在清理 BenchOS 前保留原始 JSON、日志和 ZIP，供优化猫直接分析。
- 报告安全：不执行分享页 HTML；没有可信结构化数据时明确标记无法解析。
- 身份核验：要求公网 IPv4 加 CPU 型号或核心数至少两个独立信号匹配；报告提供内存总量时额外核对（允许 20% 差异），虚拟化类型差异作为提示；同时检查测试时间。超过 30 天、时间未知或核心身份不匹配时不信任报告。
- 网络测试：用户主动输入 YES 后，对固定目标执行有限次数 ICMP、TCP 443 连接、HTTPS DNS/TCP/TLS/TTFB 耗时和可用时的 tracepath/traceroute；可选进行优化后同目标复测。
- 初始诊断：BBR 可用性、CPU load/steal/iowait、1 秒磁盘延迟采样、磁盘空间、Swap、网卡累计错误、TCP 累计重传/监听队列、Conntrack、PSI、失败服务、OOM 日志线索、SSH 有效配置、防火墙服务状态和监听端口。SSH/防火墙建议仅提示，不自动修改。
- 优化执行：每项修改分别确认 YES/NO；持久化另行确认；仅允许白名单 sysctl 动作；保存原值、配置备份和事务日志，失败时回滚并读回验证。
- 报告：输出本机信息、身份核验、诊断建议、可选优化前后快照及网络探测对照。

## 重要限制

- **本分支不应直接用于生产 VPS，尚未完成真实 VPS 实测。**
- NodeQuality 官方脚本将测试结果 ZIP 上传到其服务端，并清理临时目录；自动模式会验证固定 commit 的启动脚本，固定仓库内组件版本，并在清理临时 BenchOS 前保留 JSON、日志和 ZIP，供优化猫直接分析。上传失败时不能凭空恢复服务端报告页面。
- NodeQuality 分享链接解析已实现签名记录 API 请求和 ZIP 解码，但尚未在真实 VPS 上验证 API 当前可用性；遇到 403、过期 token 或接口变更时会回退保存 HTML，并明确标记为未解析。自动模式优先解析本地保留的原始测试文件。
- 网卡错误和 TCP 重传值目前是系统启动以来的累计计数，不等于当前瞬时丢包/重传率。
- ICMP 可能被目标或线路过滤；ICMP 丢包不等于 TCP/HTTPS 业务丢包。
- 当前仅支持少量经过验证的 sysctl 动作；是否持久化必须在每项批准后再次明确确认。
- 不自动更换内核、不自动重启、不修改 SSH、防火墙、路由、MTU 或 IPv6 开关。
- 配置修改成功并通过即时读回验证，不代表性能改善。

## NodeQuality 上游

https://github.com/LloydAsp/NodeQuality

上游许可证为 AGPL-3.0。本项目以固定 commit 的独立外部工具方式调用，并在本地生成保留测试数据的修改副本。修改方式和第三方许可说明见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。

## 验证

GitHub Actions 执行 Bash 语法检查、ShellCheck、Python 编译和单元测试。CI 通过不等于实机验证通过。详见 `docs/ROADMAP.md`、`docs/ARCHITECTURE.md` 和 `docs/SECURITY.md`。
