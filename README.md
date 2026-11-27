# VPS Optimizer

**面向 Linux VPS 的检测驱动型网络参数优化工具**。它不是简单地无条件开启 BBR，而是先识别系统版本、虚拟化类型、CPU、内存、Swap、默认网卡、MTU、队列算法和当前 TCP 参数，再根据可用内核能力与内存档位生成方案。

> 当前版本 1.0.0。自动修改支持 Debian 11/12/13、Ubuntu 20.04/22.04/24.04。其他发行版可运行检测，但不会自动写入系统配置。

## 功能

- **主机画像**：识别发行版/版本、虚拟化类型、CPU 核数、RAM、Swap、默认网卡、MTU 和可读取的网卡速率。
- **内核能力探测**：只在当前内核明确提供 BBR 时启用 BBR；队列算法优先选择可用的 `fq`，否则选择 `fq_codel`，都不可用则不强制修改。
- **资源自适应**：按 RAM 自动选择 small（≤1 GiB）、medium（1–4 GiB）、large（>4 GiB）档位，设置不同的 TCP 缓冲区上限和连接队列值。
- **链路诊断线索**：读取内核版本、系统负载、CPU steal、softnet 丢包/挤压计数，以及网卡收发错误和丢包计数。
- **避免盲调 MTU**：不自动修改 MTU 或 TCP MTU probing；这类参数应在确认路径 MTU 问题后单独处理。
- **安全快照与回滚**：首次应用前保存将要修改的 sysctl 运行值及原配置文件；重复运行不会覆盖首次回滚点。
- **只读检测/方案预览**：`detect` 和 `plan` 不修改系统。

## 快速开始

```bash
curl -fsSL https://raw.githubusercontent.com/xiaobaifafa/vps-optimizer/main/vps-optimizer.sh -o vps-optimizer.sh
chmod +x vps-optimizer.sh

# 先检测，不做任何修改
sudo bash vps-optimizer.sh detect

# 预览将要应用的方案
sudo bash vps-optimizer.sh plan

# 应用（必须输入 YES 确认）
sudo bash vps-optimizer.sh apply

# 查看状态 / 回滚
sudo bash vps-optimizer.sh status
sudo bash vps-optimizer.sh rollback
```

## 设计原则

1. **先检测，再决策**：不假设所有 VPS 都有相同内核、网卡、内存和队列模块。
2. **能力优先于激进参数**：内核未报告 BBR 就保留现有拥塞控制算法；没有可用 qdisc 就不强行切换。
3. **保守修改**：不修改防火墙、SSH、路由、MTU、DNS、代理/XBoard 服务，不安装/替换内核，不自动重启。
4. **IPv6 默认保持原样**：双栈环境是否关闭 IPv6 应由管理员按实际业务决定，不作为所谓“提速开关”。
5. **诚实说明边界**：sysctl 优化不能修复上游链路丢包、运营商拥塞、跨境路由绕行或机房出口限速，也不能凭空降低物理 RTT。

## 目录

```text
.
├── vps-optimizer.sh
├── README.md
├── LICENSE
├── tests/smoke.sh
├── .gitignore
└── .github/workflows/shellcheck.yml
```

## 本地检查

```bash
bash -n vps-optimizer.sh
bash tests/smoke.sh
shellcheck -x vps-optimizer.sh
```

## 重要说明

- 建议先在测试 VPS 运行 `detect`、`plan`，确认方案后再 `apply`。
- 应用需要 root 权限。运行时配置写入 `/etc/sysctl.d/90-vps-optimizer.conf`，回滚数据保存在 `/var/lib/vps-optimizer/`。
- 回滚恢复本工具保存的值；如果其他 sysctl 文件也定义同一参数，之后执行 `sysctl --system` 或重启时，仍可能被其他文件覆盖。
- RAM 档位是保守启发式，不代表对某个服务负载的完整容量规划。当前版本会展示 CPU steal、softnet 和网卡计数，但尚未用这些计数自动判定瓶颈或修改 IRQ/RPS/XPS。
- 目前不自动跑公网测速、不更改网卡 offload/IRQ/RPS/XPS、拥塞控制模块或防火墙规则，避免在远程生产节点上造成断连或不可逆副作用。

## 许可证

MIT，详见 [LICENSE](LICENSE)。
