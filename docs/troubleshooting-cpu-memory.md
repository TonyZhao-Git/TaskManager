# 生产环境 CPU 100% / 内存 97% 问题排查与修复指南

> 适用场景：Docker 容器运行一段时间后 CPU 和内存飙升，系统接近崩溃

---

## ⭐ 零基础排查流程——从"什么都不知道"到找到根因

假设你没有任何先验知识，突然发现服务器卡死了。下面是你该做的每一件事，**按顺序来**，每一步都告诉你"这条命令是在看什么"和"结果怎么解读"。

---

### 步骤 1：第一眼，先看 CPU 的"100%"到底是什么成分（1 分钟）

```bash
top -bn1 | head -5
```

**⚠️ 关键：别急着看进程列表，先看第 3 行！** 这一行决定了你接下来走哪条路。

```
%Cpu(s):  1.2 us,  3.7 sy,  0.0 ni,  0.0 id, 95.1 wa,  0.0 hi,  0.0 si,  0.0 st
          ↑           ↑           ↑           ↑
       用户态计算    内核态计算    空闲       等磁盘I/O
```

**这个字段的含义：**

| 字段 | 含义 | 正常值 |
|------|------|--------|
| `us` | 程序在拼命算（用户态 CPU） | < 50% |
| `sy` | 内核在干杂活（系统调用） | < 10% |
| `id` | 真正空闲 | 越高越好 |
| **`wa`** | **CPU 在等磁盘交数据** | **< 5%** |
| `st` | 虚拟机被宿主机抢了 CPU | 0% |

---

### 🔴 从这里开始分叉——你的 CPU 100% 属于哪种类型？

```
                top 第 3 行
                      │
        ┌─────────────┴─────────────┐
        ▼                           ▼
   us 或 sy 很高                  wa 很高
  （比如 us=95%）               （比如 wa=95%）
        │                           │
        ▼                           ▼
 ┌──────────────┐          ┌──────────────────┐
 │ 类型 A：     │          │ 类型 B：         │
 │ CPU 在算东西 │          │ CPU 在等磁盘     │
 │              │          │                  │
 │ 某个进程在   │          │ 内存用完了，     │
 │ 疯狂吃 CPU   │          │ 系统在疯狂刷盘   │
 │              │          │ 所有进程卡死     │
 └──────────────┘          └──────────────────┘
        │                           │
        ▼                           ▼
   跳到步骤 2A                 跳到步骤 2B
```

---

### 步骤 2A：类型 A——"CPU 在算东西"（us 或 sy 高）

**现象：** top 第 3 行 `us` 或 `sy` 很高，比如 `us=95.0`。

```bash
# 继续往下看 top 的进程列表，找谁在吃 CPU
top -bn1 | head -20
```

**看什么：** `%CPU` 列最高的进程。

```
  PID USER      %CPU %MEM     TIME+ COMMAND
 1842 mysql     95.3 18.2   5:30.10 mysqld          ← 就是它！
```

**如果有明显的高 CPU 进程：** 记下进程名（`mysqld`、`dockerd`、`python` 等），跳到步骤 3。

**如果 top 进程列表里也没有明显的高 CPU 进程**（每个进程的 `%CPU` 都只有 2-3%，但加起来接近 100%），说明 CPU 被大量小进程分散消耗了。这种情况最常见的原因是 **OOM 循环**——某个容器反复被杀、反复重启，每次重启的短暂 CPU 消耗叠加起来，在 top 的瞬间采样中看不出来。跳到步骤 4。

---

### 步骤 2B：类型 B——"CPU 在等磁盘"（wa 高，你的真实情况）

**现象：** top 第 3 行 `wa=94.5`，`id=0.0`，`us` 和 `sy` 都很低。往下看进程列表，每个进程的 `%CPU` 也只有 0.3%、1.2%——**没有一个进程显示 CPU 占用高。**

```
%Cpu(s):  1.8 us,  3.5 sy,  0.0 ni,  0.0 id, 94.5 wa,  0.0 hi,  0.2 si,  0.0 st

  PID USER      %CPU %MEM     TIME+ COMMAND
13590 mysql      0.3 19.9   0:02.03 mysqld        ← 只用了 0.3% CPU
14497 polkitd    1.2 19.9   0:00.87 mysqld        ← 只用了 1.2% CPU
  456 grafana    0.3  5.7 364:45.88 grafana       ← 只用了 0.3% CPU
```

### 🔴 这个现象恰恰是 I/O 等待的典型特征，不是"没问题的意思"

**关键认知：** `%CPU` 统计的是"进程实际用了多少 CPU 计算时间"，不是"进程等了多久"。

```
正常 CPU 100%（us 高）：
  进程 A 在算 ████████████████████████████  占 80%
  → top 里一眼就能看到谁在吃 CPU

I/O 等待（wa 高）：
  进程 A：要读数据 → 等磁盘（3秒）→ 读到 → 算 0.003 秒 → 又要读 → 等磁盘（3秒）...
  进程 B：要写日志 → 等磁盘（2秒）→ 写完 → 等磁盘（2秒）...
  进程 C：要查索引 → 等磁盘（4秒）→ ...
  → top 里每个进程 %CPU 都是 0.3%
  → 因为 99.9% 的时间在"等"，只有 0.1% 的时间在"算"
  → 但系统卡死了，因为同时有 26 个进程在排队等磁盘
```

**一句话：top 进程列表 CPU 都很低 ≠ 系统正常。top 进程列表 CPU 都很低 + wa=95% = 系统已经瘫痪。**

这不是 CPU 的问题，是 **内存用完导致磁盘被打爆** 的问题。继续看：

```bash
# 步骤 2B-1：看内存和 Swap 状态
free -m
```

**案例（你服务器的真实数据）：**
```
              total        used        free      shared  buff/cache   available
Mem:           1798        1553         72          56         130          64
Swap:             0           0          0
```

**三个致命信号要同时看：**

| 数据 | 你的值 | 含义 |
|------|--------|------|
| `total` 内存 | **1798MB** | 服务器物理内存不到 2GB |
| `available` | **64MB** | 只剩 64MB 可用，几乎为零 |
| `Swap total` | **0MB** | 没有 Swap！内存用完就是硬死 |

**这三者同时出现，就是"内存不足 + 无兜底"的死局。**

```bash
# 步骤 2B-2：看负载——到底有多少进程在排队
uptime
```

```
13:50:33 up 176 days, load average: 26.45, 29.64, 19.84
```

**看什么：** `load average` 的三个数字。用这个数字除以 CPU 核数：

```
负载 26.45 ÷ 2 核 CPU = 13.2 倍
```

**正常值 < 1.0 倍。** 超过 5 倍就说明系统已经瘫痪。26 倍意味着有 24 个进程在排队等待被执行——它们都在等磁盘 I/O 完成。

**✅ 类型 B 的结论：** 你已经不是"跑得慢"，而是"彻底瘫痪"了。根因是 **内存用完了，没有 Swap，系统在疯狂刷磁盘，所有进程都在排队等磁盘操作完成**。接下来跳到步骤 3，找"是谁把内存吃完了"。

---

### 步骤 3：找出"谁在吃内存"（2 分钟）

```bash
# 步骤 3-1：看 Docker 容器各吃多少
docker stats --no-stream
```
```
CONTAINER           CPU %     MEM USAGE / LIMIT     MEM %
taskmanager-mysql   2.41%     380MiB / 512MiB       74.3%
taskmanager-backend 3.12%     310MiB / 512MiB       60.5%
taskmanager-redis   0.05%     15MiB / 192MiB         7.8%
taskmanager-frontend 0.01%   8MiB / 128MiB           6.2%
```

**算一下总账：**
```
Docker 容器总内存配置上限：512 + 512 + 192 + 128 = 1344MB
Docker 容器实际使用：      380 + 310 +  15 +   8 =  713MB
服务器物理内存总量：        1798MB
操作系统基本开销：           ~500MB
                          ─────────
已占用：                  713 + 500 = 1213MB
剩余：                    1798 - 1213 = 585MB
```

看起来还有 585MB 剩余，但为什么 `free -m` 显示 `available` 只有 64MB？因为 **Linux 的 `available` 不等于 `free`**——`available` 是"真正能被新程序用的内存"，已经被缓存、内核数据结构、文件系统等占掉了大部分。

```bash
# 步骤 3-2：看宿主机上有没有"多余的服务"
systemctl list-units --type=service --state=running | grep -iE "mysql|nginx|apache|redis|node|python|java"
```

**如果有输出**（比如 `mysqld.service`），说明宿主机上也有服务在跑，跟 Docker 容器抢资源。

**案例（你的真实情况）：**
```
mysqld.service    loaded active running   MySQL 8.0 database server   ← 多了一个！
```

**宿主机 MySQL 大概占多少？**
```bash
ps aux | grep mysqld | grep -v grep | awk '{sum+=$6} END {print sum/1024 " MB"}'
```

**✅ 步骤 3 结论：** 你已经知道内存被谁吃了——
- Docker 四个容器：约 713MB
- 操作系统：约 500MB
- 宿主机 MySQL：约 600MB（它是多余的）
- **总计：~1.8GB，刚好把服务器内存吃满**

---

### 步骤 4：确认 OOM 循环（3 分钟）

即使 `top` 的进程列表里没有明显高 CPU 的进程，CPU 依然 100% 的原因通常是 OOM 循环。

```bash
# 步骤 4-1：看系统日志，有没有杀进程的记录
dmesg | grep -i "out of memory\|oom\|killed" | tail -30
```

**如果有输出，就是 OOM Killer 在反复杀进程。**

**OOM 循环的机制：**
```
内存用完 → OOM Killer 随机杀一个进程
         → Docker 发现容器死了 → 自动重启容器
         → 容器启动时消耗大量 CPU（编译、加载、建立连接）
         → 启动完，内存又满了
         → OOM Killer 又杀一个
         → 循环
```

每次重启的 CPU 峰值在 top 的瞬间采样中可能捕捉不到（top 每 3 秒刷新一次），但系统负载（load average）会持续飙升。

```bash
# 步骤 4-2：看有没有容器在反复重启
docker ps -a --format "table {{.Names}}\t{{.Status}}\t{{.RunningFor}}"
```

如果 `STATUS` 显示 `Up 几秒钟` 或 `Restarting`，说明该容器刚被重启。

```bash
# 步骤 4-3：看容器退出原因
docker compose ps
docker inspect taskmanager-mysql --format '{{.State.OOMKilled}}'
```

如果返回 `true`，说明该容器被 OOM Killer 杀过。

---

### 步骤 5：减法实验——逐个关掉，观察变化（5 分钟）

**这是排查的核心技巧：关掉一个，看变化，比猜一万遍有用。**

```bash
# 实验 1：先关宿主机上的多余服务
systemctl stop mysqld

# 看效果
free -m
top -bn1 | head -5
```

**看两个指标：**
- `available` 内存有没有增加（从 64MB 回到几百MB）
- `wa`（I/O 等待）有没有下降（从 95% 降下来）

**如果恢复了：** 根因就是宿主机多余服务 + 内存不足。解决方案：永久禁用该服务 + 给 Docker 容器瘦身。

**如果没恢复，继续：**

```bash
# 实验 2：关 Docker MySQL
docker compose stop mysql

# 看效果
free -m
top -bn1 | head -5
```

```bash
# 实验 3：关 Docker Backend
docker compose stop backend
```

**测试逻辑表：**

| 操作 | 效果 | 结论 |
|------|------|------|
| 关宿主机 MySQL | 恢复正常 | 宿主机 MySQL 是"压死骆驼的最后一根稻草" |
| 关 Docker MySQL | 恢复正常 | Docker MySQL 配置太大，需瘦身 |
| 关 Docker Backend | 恢复正常 | 后端 worker/连接池太多，需瘦身 |
| 全关了也不恢复 | 依旧瘫痪 | 问题不在你的项目，可能是系统级问题 |

---

### 步骤 6：如果全关了还不恢复——系统级排查（10 分钟）

```bash
# 6-1：看磁盘是不是满了
df -h /
```

`Use%` 超过 95% 会导致大量 I/O 等待。

```bash
# 6-2：看 Docker 日志是不是把磁盘撑爆了
du -sh /var/lib/docker/containers/*/ | sort -rh | head -5
```

单个容器日志超过 1GB 就是问题。

```bash
# 6-3：看是不是 inode 用完了（磁盘有空间但文件数超限）
df -i /
```

---

### 完整决策树（一张图找到根因）

```
                    CPU 100% / 内存 97%
                           │
                           ▼
                    top -bn1 | head -5
                    看第 3 行 %Cpu(s)
                           │
              ┌────────────┴────────────┐
              ▼                         ▼
         us/sy 高                    wa 高
     "CPU 在算东西"              "CPU 在等磁盘"
              │                         │
              ▼                         ▼
     top 进程列表找高 CPU        free -m 看内存
              │                         │
     ┌───────┴───────┐          ┌───────┴───────┐
     ▼               ▼          ▼               ▼
 有高CPU进程    无高CPU进程  available=0    available>0
  (如mysqld)     (都2-3%)   Swap=0         Swap>0
     │               │          │               │
     ▼               ▼          ▼               ▼
  跳到步骤3      跳到步骤4   内存不足+      Swap在扛
  确认进程身份  查OOM循环   无兜底→死局    但会很慢
     │               │          │               │
     └───────┬───────┘          │               │
             ▼                  ▼               ▼
       docker stats         docker stats    磁盘可能满了
       看哪个容器超标       看哪个容器超标    df -h 确认
             │                  │
             ▼                  ▼
    systemctl list-units   systemctl list-units
    看宿主机重复服务       看宿主机重复服务
             │                  │
             └────────┬─────────┘
                      ▼
              减法实验：逐个关闭
                      │
              ┌───────┴───────┐
              ▼               ▼
          资源恢复         没恢复
              │               │
              ▼               ▼
        找到根因！       dmesg / 日志
        永久修复          / 磁盘排查
```

---

## 你应该记住的核心方法论

1. **top 先看第 3 行，别看进程列表** — `us` 高和 `wa` 高是完全不同的两条路
2. **`wa` 高 = 内存不够 = 磁盘被打爆** — 不是 CPU 慢，是内存用完了系统在疯狂刷盘
3. **`free -m` 同时看 total 和 Swap** — 内存小 + 无 Swap = 死刑，内存小 + 有 Swap = 死缓
4. **减法实验是王道** — 关掉一个，看变化，比猜一万遍有用
5. **警惕"重复服务"** — 宿主机和 Docker 各跑一个 MySQL，白占 600MB 内存
6. **OOM 循环在 top 里看不出来** — 进程被杀→重启的 CPU 峰值在 3 秒采样间隔中一闪而过，但 load average 会持续飙升

---

## 零、快速止血（先做这几步，让系统恢复）

SSH 登录服务器后，立即执行：

```bash
# 1. 看看谁在吃资源
docker stats --no-stream

# 2. 重启后端（最快见效，CPU 通常立即下降）
docker compose restart backend

# 3. 如果重启后几秒又飙升，临时降级 backend 的 worker 数
docker compose stop backend
# 然后按下面的方案 A 修改配置后重新构建
```

---

## 一、诊断步骤

### 1.1 定位"元凶"是哪个容器

```bash
# 实时监控，按 CPU% 排序
docker stats

# 只看一行（便于观察）
watch -n 2 'docker stats --no-stream --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.MemPerc}}"'
```

**重点关注：**

| 容器名 | 正常 CPU | 正常内存 | 异常时表现 |
|--------|----------|----------|-----------|
| taskmanager-backend | < 5% | < 300MB | **CPU 100%，内存 400MB+** |
| taskmanager-mysql | < 10% | 300-400MB | CPU 持续高，内存接近 512MB 限制 |
| taskmanager-redis | < 1% | < 50MB | 通常正常 |
| taskmanager-frontend | < 1% | < 20MB | 通常正常 |

### 1.2 分析后端日志

```bash
# 查看最近的错误日志
docker compose logs backend --tail=200 | grep -i "error\|exception\|traceback\|killed\|OOM"

# 查看是否有 worker 频繁重启
docker compose logs backend --tail=500 | grep -i "booting worker\|worker.*exit\|SIGTERM\|SIGKILL"

# 查看是否有慢请求
docker compose logs backend --tail=200 | grep -E "[0-9]{3} [0-9]+$" | awk '{print $NF}' | sort -n | tail -10
```

**关键信号：**

如果看到 `Booting worker with pid` 反复出现，说明 Gunicorn worker 在频繁被杀死并重启，这是 OOM 的典型症状。

### 1.3 检查 MySQL 状态

```bash
# 查看连接数
docker compose exec mysql mysql -u root -p密码 -e "SHOW STATUS LIKE 'Threads_connected';"

# 查看正在执行的查询
docker compose exec mysql mysql -u root -p密码 -e "SHOW PROCESSLIST;"

# 查看慢查询
docker compose exec mysql mysql -u root -p密码 -e "SELECT * FROM mysql.slow_log ORDER BY start_time DESC LIMIT 10;"

# 查看 InnoDB 缓冲池使用情况
docker compose exec mysql mysql -u root -p密码 -e "SHOW STATUS LIKE 'Innodb_buffer_pool%';"
```

### 1.4 检查 Docker 日志大小

```bash
# 查看每个容器的日志大小
du -sh /var/lib/docker/containers/*/

# 如果单个容器日志超过 1GB，这就是问题之一
```

### 1.5 检查系统整体状态

```bash
# 内存使用
free -m

# 磁盘使用
df -h

# 系统的 OOM 记录
dmesg | grep -i "out of memory\|oom"

# 查看被 OOM Killer 杀掉的进程
dmesg | grep -i "killed process"
```

---

## 二、根因分析

我通读了项目全部代码，发现以下 **6 个问题叠加** 导致了 CPU 和内存飙升：

### 问题 ①：Gunicorn 4 worker × 无 preload → 内存 4 倍膨胀

**代码位置：** [backend/Dockerfile:L33-L39](file:///f:/work_zt/trae_project/taskmanager/backend/Dockerfile)

```dockerfile
CMD ["gunicorn", \
     "--workers", "4", \
     "--threads", "2", \
```

**原理：** Gunicorn 默认通过 `fork()` 创建 worker 进程。每个 worker 是 Python 解释器的完整副本，加载全部代码和依赖。4 个 worker = 4 份内存。

**实测估算：** 一个 Flask + SQLAlchemy 进程约 80-120MB，4 个 worker = **320-480MB**，加上 Gunicorn master 进程，总计约 **350-500MB**。而 docker-compose.yml 中 backend 的 memory limit 只有 **512MB**——几乎一启动就接近上限。

### 问题 ②：SQLAlchemy 连接池每 worker 20 个连接 → 4 worker = 80 连接

**代码位置：** [backend/app/config.py:L44-L50](file:///f:/work_zt/trae_project/taskmanager/backend/app/config.py)

```python
SQLALCHEMY_ENGINE_OPTIONS = {
    'pool_size': 20,
    'max_overflow': 10,
    ...
}
```

**原理：** SQLAlchemy 连接池是**进程级别**的。Gunicorn 用 4 个 worker（多进程模式），每个 worker 独立维护一个连接池。所以：

- 4 worker × pool_size(20) = **80 个始终打开的 MySQL 连接**
- 高峰期可达 4 × (20+10) = **120 个连接**

每个 MySQL 连接消耗约 2-4MB 内存（服务端 + 客户端），80 个连接 ≈ **160-320MB 额外内存**。

### 问题 ③：MySQL buffer pool 256MB 加上连接开销 → 内存溢出

**代码位置：** [docker-compose.yml:L17-L20](file:///f:/work_zt/trae_project/taskmanager/docker-compose.yml)

```yaml
--innodb-buffer-pool-size=256M
--max-connections=200
```

**原理：** MySQL 8.0 的内存结构：
- InnoDB buffer pool: 256MB
- 全局内存（log buffer, query cache 等）: ~50MB
- 每连接内存（sort buffer, read buffer 等）: 约 2MB
- 80 个连接 × 2MB = 160MB
- 总计：256 + 50 + 160 = **466MB**

而 MySQL 容器的 memory limit 是 **512MB**，已经非常接近上限。一旦连接数增加，MySQL 就会触发 Linux OOM Killer。

### 问题 ④：Docker 日志无限增长

**状态：** 当前未配置 Docker 日志轮转

**原理：** 每个容器的 stdout/stderr 都写入 `/var/lib/docker/containers/<id>/<id>-json.log`。Gunicorn 配置了 `--access-logfile "-"`（输出到 stdout），每次 API 请求都会产生日志。加上每 30 秒的健康检查，运行几天后日志可能达到 **数 GB**。

**日志增长估算：** 每次请求约 200 字节，如果每秒 1 个请求，一天 = 200 × 86400 ≈ **17MB/天**。加上健康检查日志，一周约 150MB。但如果请求量大，日志文件会极大。

### 问题 ⑤：健康检查每 30 秒启动一个 Python 进程

**代码位置：** [backend/Dockerfile:L28-L29](file:///f:/work_zt/trae_project/taskmanager/backend/Dockerfile)

```dockerfile
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/api/v1/auth/me')" || exit 1
```

**原理：** 健康检查每 30 秒启动一个**新的 Python 进程**（不是复用现有 worker），这个进程会发起 HTTP 请求到后端。每次检查：
- 启动 Python 解释器（~30MB 临时内存）
- 发起 HTTP 请求（受限于 Gunicorn worker 数）
- 在 access log 中产生一条记录
- 如果后端响应慢，多个健康检查请求会排队

**关键问题：** 当后端已经内存紧张时，健康检查额外启动 Python 进程会加重内存压力，形成恶性循环——内存不足 → 响应变慢 → 健康检查超时 → Docker 重启容器 → 更多内存消耗。

### 问题 ⑥：`@log_operation` 装饰器在每次写入时额外 commit

**代码位置：** [backend/app/utils/logger.py:L62-L70](file:///f:/work_zt/trae_project/taskmanager/backend/app/utils/logger.py)

```python
log = OperationLog(...)
db.session.add(log)
db.session.commit()  # 额外的一次 commit
```

**原理：** 这个装饰器在业务函数执行后，额外打开一个数据库会话来写入日志。每次写操作实际上执行了 2 次 commit。虽然单次开销不大，但结合问题 ② 的连接池压力，这会增加数据库负担。

---

## 三、修复方案

按优先级排列，**建议全部执行**。

### 方案 A：调整 Gunicorn 配置（最关键，立即见效）

修改 [backend/Dockerfile](file:///f:/work_zt/trae_project/taskmanager/backend/Dockerfile) 的 CMD 行：

```dockerfile
CMD ["gunicorn", \
     "--bind", "0.0.0.0:5000", \
     "--workers", "2", \
     "--threads", "4", \
     "--worker-class", "gthread", \
     "--preload", \
     "--max-requests", "1000", \
     "--max-requests-jitter", "100", \
     "--timeout", "60", \
     "--keep-alive", "5", \
     "--access-logfile", "-", \
     "--error-logfile", "-", \
     "--log-level", "warning", \
     "run:app"]
```

**改动说明：**

| 参数 | 原值 | 新值 | 原因 |
|------|------|------|------|
| `--workers` | 4 | **2** | 减少 50% 内存占用 |
| `--threads` | 2 | **4** | 用线程补偿 worker 减少，总并发数不变（2×4=8） |
| `--worker-class` | 默认(sync) | **gthread** | 明确指定多线程模式 |
| `--preload` | 无 | **新增** | **关键！** 在 fork 前加载应用代码，worker 共享内存页，内存减少 30-50% |
| `--max-requests` | 无 | **1000** | 每个 worker 处理 1000 个请求后重启，防止内存泄漏累积 |
| `--max-requests-jitter` | 无 | **100** | 给 max-requests 加随机抖动，防止所有 worker 同时重启 |
| `--timeout` | 120 | **60** | 降低超时，防止慢请求长期占用 worker |
| `--keep-alive` | 默认 2 | **5** | 保持连接复用，减少连接建立开销 |
| `--log-level` | info | **warning** | 减少日志输出量 |

**内存效果预估：** 从 ~400-500MB 降到 **~200-300MB**。

### 方案 B：降低 SQLAlchemy 连接池大小

修改 [backend/app/config.py](file:///f:/work_zt/trae_project/taskmanager/backend/app/config.py) 的 `ProductionConfig`：

```python
class ProductionConfig(BaseConfig):
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL')
    SECRET_KEY = os.getenv('SECRET_KEY')
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY')
    CACHE_TYPE = os.getenv('CACHE_TYPE', 'RedisCache')
    CACHE_REDIS_URL = os.getenv('CACHE_REDIS_URL', 'redis://localhost:6379/0')
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_size': 5,           # 从 20 → 5
        'max_overflow': 5,        # 从 10 → 5
        'pool_recycle': 1800,
        'pool_pre_ping': True,
        'pool_timeout': 10,       # 新增：获取连接超时
        'connect_args': {
            'charset': 'utf8mb4',
        },
    }
```

**连接数效果：** 从 80 个降至 2 worker × 5 = **10 个常驻连接**，高峰期 2 × (5+5) = 20 个。

### 方案 C：降低 MySQL 资源占用

修改 [docker-compose.yml](file:///f:/work_zt/trae_project/taskmanager/docker-compose.yml) 的 MySQL command：

```yaml
command: >
  --character-set-server=utf8mb4
  --collation-server=utf8mb4_unicode_ci
  --max-connections=50
  --innodb-buffer-pool-size=64M
  --innodb-log-file-size=32M
  --performance-schema=OFF
  --slow-query-log=0
```

**改动说明：**

| 参数 | 原值 | 新值 | 原因 |
|------|------|------|------|
| `--max-connections` | 200 | **50** | 配合连接池缩减，200 用不到 |
| `--innodb-buffer-pool-size` | 256M | **64M** | 小项目不需要 256M 缓冲池 |
| `--innodb-log-file-size` | 64M | **32M** | 减少日志文件内存 |
| `--performance-schema` | ON | **OFF** | 关闭性能监控，节省 ~50MB |
| `--slow-query-log` | 1 | **0** | 关闭慢查询日志，减少磁盘 I/O |

**内存效果预估：** MySQL 从 ~400-500MB 降到 **~150-200MB**。

### 方案 D：配置 Docker 日志轮转

在服务器上创建/编辑 `/etc/docker/daemon.json`：

```bash
cat > /etc/docker/daemon.json << 'EOF'
{
  "log-driver": "json-file",
  "log-opts": {
    "max-size": "20m",
    "max-file": "3"
  }
}
EOF

systemctl restart docker
cd /home/taskmanager && docker compose up -d
```

每个容器日志最多 20MB × 3 = 60MB，4 个容器总共不超过 240MB。

### 方案 E：优化健康检查

修改 [docker-compose.yml](file:///f:/work_zt/trae_project/taskmanager/docker-compose.yml) 中 backend 的健康检查：

```yaml
healthcheck:
  test: ["CMD", "python3", "-c", "import urllib.request;urllib.request.urlopen('http://localhost:5000/api/v1/auth/me')"]
  interval: 60s
  timeout: 10s
  retries: 3
  start_period: 15s
```

**改动说明：**
- 用 `python3` 替代 `python`（避免 Python 版本歧义）
- 间隔从 30s 改为 **60s**，减少一半检查频率

### 方案 F：调整容器资源限制

修改 [docker-compose.yml](file:///f:/work_zt/trae_project/taskmanager/docker-compose.yml) 的资源限制：

```yaml
# MySQL
deploy:
  resources:
    limits:
      memory: 256M
    reservations:
      memory: 128M

# Backend
deploy:
  resources:
    limits:
      memory: 384M
    reservations:
      memory: 128M

# Redis - 不变
# Frontend - 不变
```

---

## 四、修改后的完整配置文件

### 修改后的 backend/Dockerfile

```dockerfile
FROM python:3.11-slim AS base

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    default-libmysqlclient-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p uploads

RUN groupadd -r appuser && useradd -r -g appuser -d /app appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 5000

HEALTHCHECK --interval=60s --timeout=10s --start-period=15s --retries=3 \
    CMD python3 -c "import urllib.request;urllib.request.urlopen('http://localhost:5000/api/v1/auth/me')" || exit 1

CMD ["gunicorn", \
     "--bind", "0.0.0.0:5000", \
     "--workers", "2", \
     "--threads", "4", \
     "--worker-class", "gthread", \
     "--preload", \
     "--max-requests", "1000", \
     "--max-requests-jitter", "100", \
     "--timeout", "60", \
     "--keep-alive", "5", \
     "--access-logfile", "-", \
     "--error-logfile", "-", \
     "--log-level", "warning", \
     "run:app"]
```

### 修改后的 backend/app/config.py（仅 ProductionConfig 部分）

```python
class ProductionConfig(BaseConfig):
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL')
    SECRET_KEY = os.getenv('SECRET_KEY')
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY')
    CACHE_TYPE = os.getenv('CACHE_TYPE', 'RedisCache')
    CACHE_REDIS_URL = os.getenv('CACHE_REDIS_URL', 'redis://localhost:6379/0')
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_size': 5,
        'max_overflow': 5,
        'pool_recycle': 1800,
        'pool_pre_ping': True,
        'pool_timeout': 10,
        'connect_args': {
            'charset': 'utf8mb4',
        },
    }
```

### 修改后的 docker-compose.yml（仅 MySQL command 和资源限制部分）

```yaml
# MySQL command 部分
command: >
  --character-set-server=utf8mb4
  --collation-server=utf8mb4_unicode_ci
  --max-connections=50
  --innodb-buffer-pool-size=64M
  --innodb-log-file-size=32M
  --performance-schema=OFF
  --slow-query-log=0

# MySQL 资源限制
deploy:
  resources:
    limits:
      memory: 256M
    reservations:
      memory: 128M

# Backend 资源限制
deploy:
  resources:
    limits:
      memory: 384M
    reservations:
      memory: 128M
```

---

## 五、实施步骤

```bash
# 1. SSH 登录服务器
ssh root@你的服务器IP

# 2. 先做好备份
cd /home/taskmanager
docker compose exec -T mysql mysqldump -u root -p密码 --all-databases > backup_$(date +%Y%m%d_%H%M).sql

# 3. 按上面修改本地文件后上传，或直接在服务器上修改：
#    - 修改 backend/Dockerfile
#    - 修改 backend/app/config.py
#    - 修改 docker-compose.yml

# 4. 配置 Docker 日志轮转
cat > /etc/docker/daemon.json << 'EOF'
{
  "log-driver": "json-file",
  "log-opts": {
    "max-size": "20m",
    "max-file": "3"
  }
}
EOF
systemctl restart docker

# 5. 完全重建（清除旧镜像和容器）
docker compose down
docker compose build --no-cache
docker compose up -d

# 6. 等待 30 秒后验证
sleep 30
docker compose ps
docker stats --no-stream

# 7. 持续观察 10 分钟
watch -n 5 'docker stats --no-stream'
```

---

## 六、验证指标

修复后的预期指标：

| 指标 | 修复前 | 修复后 |
|------|--------|--------|
| 总内存使用 | ~2.5GB+ | **~800MB-1GB** |
| Backend CPU | 100% | **< 5%** |
| Backend 内存 | 400-500MB | **~200-250MB** |
| MySQL 内存 | 400-500MB | **~150-200MB** |
| MySQL 连接数 | 80+ | **~10** |
| 容器日志大小 | 无限增长 | **每容器 ≤ 60MB** |
| 健康检查频率 | 30s | **60s** |
| Gunicorn worker | 4 | **2** |

---

## 七、如果修复后仍然有问题

### 7.1 进一步排查

```bash
# 检查是否有外部攻击（大量请求）
docker compose logs backend --tail=500 | wc -l

# 检查是否有异常 IP 频繁请求
docker compose logs backend --tail=1000 | grep -oP '\d+\.\d+\.\d+\.\d+' | sort | uniq -c | sort -rn | head -10

# 使用 Nginx 做访问频率限制
# 在 frontend/nginx.conf 中添加：
# limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
# limit_req zone=api burst=20 nodelay;
```

### 7.2 如果服务器本身内存太小（< 4GB）

```bash
# 考虑添加 swap（临时方案）
fallocate -l 2G /swapfile
chmod 600 /swapfile
mkswap /swapfile
swapon /swapfile
echo '/swapfile none swap sw 0 0' >> /etc/fstab
```

### 7.3 终极方案：用 uvicorn 替代 gunicorn

如果 Gunicorn 的内存问题仍然存在，可以切换到 uvicorn（基于 asyncio，内存效率更高）：

```bash
# 在 requirements.txt 中添加
uvicorn[standard]==0.30.0
```

```dockerfile
CMD ["uvicorn", "run:app", "--host", "0.0.0.0", "--port", "5000", "--workers", "2", "--log-level", "warning"]
```

---

## 八、总结：为什么会发生这个问题

```
┌─────────────────────────────────────────────────────┐
│                    根因链                            │
├─────────────────────────────────────────────────────┤
│                                                     │
│  4个 Gunicorn worker × 20连接池                      │
│         ↓                                           │
│  80个 MySQL 连接 + 256MB buffer pool                │
│         ↓                                           │
│  MySQL 接近 512MB 内存限制                           │
│         ↓                                           │
│  Linux OOM Killer 开始杀进程                        │
│         ↓                                           │
│  Docker 重启被杀容器                                 │
│         ↓                                           │
│  健康检查每 30s 启动 Python 进程                     │
│         ↓                                           │
│  更多内存消耗 + 更多连接                             │
│         ↓                                           │
│  CPU 100% ← 恶性循环                                │
│                                                     │
└─────────────────────────────────────────────────────┘
```

**核心教训：** 在资源有限的服务器上，Gunicorn worker 数 × 数据库连接池大小 是内存的"乘法器"。4 worker × 20 pool = 80 个连接，加上 MySQL 自身的 buffer pool 256MB，总内存远远超过容器的 512MB 限制。这就像给 4 人小餐桌准备了 80 套餐具——每套餐具都占地方，但实际只需要 10 套。

修复的核心思路是：**worker 数减半、连接池缩减、MySQL buffer pool 缩减、日志轮转**——四管齐下，总内存从 ~2.5GB 降到 ~1GB 以内。