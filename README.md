# VPS Optimizer

一条命令完成 VPS 的基线采集、配置备份、内核 BBR 能力检查、资源自适应参数优化、优化后复测和报告输出。

## 一键运行

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/xiaobaifafa/vps-optimizer/main/vps-optimizer.sh)
```

默认执行 `run` 流程，需要 root 权限。也可以先下载再运行：

```bash
curl -fsSL https://raw.githubusercontent.com/xiaobaifafa/vps-optimizer/main/vps-optimizer.sh -o vps-optimizer.sh
chmod +x vps-optimizer.sh
sudo bash vps-optimizer.sh run
```

## 自动流程

1. 检测发行版、内核、CPU、内存、磁盘、虚拟化、网卡、路由、TCP 参数、socket、进程、服务、softnet、网络计数器等。
2. 把完整优化前基线保存到 `/var/lib/vps-optimizer/runs/<时间戳>/before.txt`。
3. 在 `/var/lib/vps-optimizer/backup/` 保存首次修改前 sysctl 参数和原配置文件。
4. 尝试加载当前内核的 `tcp_bbr` 模块。
5. 如果 Debian 当前内核没有 BBR 模块，使用 Debian 官方 APT 源安装 `linux-image-amd64` 元包。**不会自动重启**；新内核需要维护窗口手动重启后才会生效。
6. 按 RAM 档位生成保守参数，应用后再次采集完整状态。
7. 生成 `summary.txt`、`before.txt`、`after.txt` 和 `run.log`。

## 报告位置

`/var/lib/vps-optimizer/runs/<时间戳>/`

把该目录中的 `summary.txt` 和 `before.txt`、`after.txt` 发给维护人员即可进一步分析。

## 回滚

```bash
sudo bash vps-optimizer.sh rollback
```

回滚恢复本工具首次运行前保存的 sysctl 值和 `/etc/sysctl.d/90-vps-optimizer.conf`。如果其他 sysctl 配置文件定义了相同参数，后续 `sysctl --system` 仍可能覆盖；内核包安装不会由此命令卸载。

## 安全边界

- 不会自动重启 VPS。
- 不会修改 SSH、防火墙、路由、MTU、DNS、IPv6 开关或代理服务配置。
- Debian BBR 缺失时，通过发行版官方 APT 元包安装标准内核，不下载第三方内核模块。
- 当前版本对 Ubuntu 和非 Debian 系统不会自动替换内核；会继续检测并应用已确认安全的系统参数。
- 不会声称仅凭本机计数器就能判断公网线路质量。真实 RTT、路由丢包和晚高峰质量需要指定测试目标并进行多时段测试。

## 当前版本边界

这是自动化基线采集与保守参数优化的第一阶段。完整报告会采集路由和网络计数器，但还未自动执行多目标 MTR、TCP 握手延迟、吞吐和持续丢包测试；这些应在后续版本加入，且应允许用户指定测试目标，避免依赖单一公共测速地址。
