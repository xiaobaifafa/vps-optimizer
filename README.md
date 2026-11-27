# VPS Optimizer

一条命令完成 VPS 基线采集、配置备份、内核能力检查、证据驱动的保守优化、复测和报告。

## 一键运行

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/xiaobaifafa/vps-optimizer/main/vps-optimizer.sh)
```

默认执行完整流程，需要 root 权限。建议先查看脚本再以 root 运行。

## 自动流程

1. 采集发行版、内核、CPU、内存、磁盘、虚拟化、网卡、路由、TCP 参数、网络计数器、socket、进程和服务等基线。
2. 保存优化前报告到 `/var/lib/vps-optimizer/runs/<时间戳>/before.txt`。
3. 首次运行时保存 sysctl 原值及本工具配置文件状态，供回滚使用。
4. 检查并尝试加载当前内核的 BBR 模块；仅在运行内核明确支持时才启用 BBR。
5. 保留 TCP autotuning 的 `tcp_rmem` / `tcp_wmem` 三元组；仅当全局 `rmem_max` / `wmem_max` 低于现有 autotuning 上限时向上对齐，绝不降低。
6. 不按内存档位盲目改动 `somaxconn`、SYN 队列、网卡 backlog、MTU、IPv6、路由、防火墙或代理服务。
7. 应用后采集 `after.txt`，并生成 `summary.txt` 和 `run.log`。

## 报告目录

`/var/lib/vps-optimizer/runs/<时间戳>/`

## 回滚

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/xiaobaifafa/vps-optimizer/main/vps-optimizer.sh) rollback
```

恢复首次运行前保存的 sysctl 参数和本工具配置文件。BBR 模块可能仍保持加载，但只要拥塞控制算法恢复原值，就不需要卸载模块。通过 APT 安装的内核包不会自动卸载。

## 安全边界与当前限制

- 不自动重启。
- 不修改 SSH、防火墙、路由、MTU、DNS、IPv6 开关或代理服务。
- 不下载第三方内核模块；BBR 必须由当前运行内核提供。
- 本机网卡/softnet 计数器不能证明公网路径无丢包。
- 当前版本采集网络计数器和路由，但尚未完成多目标 MTR、持续 RTT/抖动、TCP 握手时延和吞吐测试；不会伪称这些测试已完成。
- 优化是保守的，不承诺提高物理线路质量或降低传播时延。
