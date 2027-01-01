# OrionTV 纯后台版 v8.9 · 一键安装 / 升级

纯后台版（仅保留 `/admin` 与 `/login`）的单文件一键安装脚本，内嵌完整运行包（`.next` / `node_modules` / `public` / `seed`），**新服务器无需拉代码、无需 npm install**，一条命令完成部署。

- 单文件脚本：`install.sh`（9.2 MB，MD5 `3435cad4ded79760d59546dc1805890c`）
- 新装 / 升级通用：目录不存在 = 全新安装，已有程序 = 升级（保留 `data/`）
- 自动装 Node.js（已有 Node ≥ 18 直接复用，否则自动安装 v20.20.2）
- 自动写 systemd 服务（开机自启 + 内存硬限制，1 GB 低内存可跑）
- 安装后自检并自动清理临时文件与备份

---

## 下载 APP（APK）

- 最新完美版：**OrionTV v9.1（播放自动选最快）**
- 下载地址：<https://github.com/a131878/oriontv-backend/releases/download/v9.1-apk/OrionTV-v9.1.apk>
- 大小 67 MB，SHA-256 `292a4f26fc43f1fd0105e5c2fada79a66a2b9132e33e9505fef3e509428bec3e`
- 签名不变，可直接覆盖安装旧版本

---

## 在线播放（网页版）

- 地址：https://a131878.github.io/oriontv-backend/
- 浏览器（手机/电脑）直接打开，搜索、选集、播放，支持 1080P HLS 与续播记忆
- 数据由 GitHub Actions 每 2 小时自动刷新（来自「360资源」）；视频流直连源站，不经过 GitHub
- 纯静态页面托管在 GitHub Pages，无需自备服务器

---

## 源管理后台

- 地址：https://a131878.github.io/oriontv-backend/admin.html
- 可添加/删除多个采集接口地址、设置每个源的抓取页数、启用/禁用
- 保存后自动触发 GitHub Actions 重新抓取，播放页按源筛选，播放时直连源地址并显示当前播放地址
- 登录方式：粘贴 GitHub Fine-grained Token（仅本仓库 Contents: Read and write 权限），令牌只保存在本机浏览器

---

## 一键安装（root 执行）

**推荐（下载后执行，最稳）：**

```bash
curl -fsSL https://raw.githubusercontent.com/a131878/oriontv-backend/main/install.sh -o /tmp/oriontv-install.sh && bash /tmp/oriontv-install.sh
```

**或管道一行：**

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/a131878/oriontv-backend/main/install.sh)
```

> 脚本自带自删清理：执行完成后会自动删除 `/tmp` 或 `/root` 下的脚本副本，无需手动清理。

---

## 安装前准备

| 项目 | 要求 |
|---|---|
| 系统 | Linux（Ubuntu 20.04+ / Debian 10+ / CentOS 7+ 等），x86_64 或 arm64 |
| 权限 | root |
| Node.js | 已装 Node ≥ 18 直接用；未装自动下载 Node v20.20.2（需联网） |
| 内存 | 最低 1 GB 可跑（自动按总内存分配 V8 堆 96/128/192 MB + cgroup 硬限制） |
| 磁盘 | 建议预留 1 GB 以上 |
| 端口 | 默认 **3000**，需在云安全组 / 防火墙放行 |

---

## 安装过程（6 步）

| 步骤 | 作用 |
|---|---|
| `1/6 解包内嵌完整运行包` | 流式解码 + MD5 校验 + 解压，低内存不 OOM |
| `2/6 检查 Node 运行环境` | 复用已有 Node≥18，或自动安装 Node 20.20.2 |
| `3/6 部署完整运行包与初始数据` | 拷贝 `.next` / `node_modules` / `public` / `seed` 到 `/opt/oriontv`，初始化 `data/`，写 systemd 服务 |
| `4/6 启动/重启服务` | 注册并启动 `oriontv` 服务，清理占用端口的旧 node 进程 |
| `5/6 验证` | 自检 `/`、`/login`、`/admin` 返回码与已下线接口（应为 404） |
| `6/6 清理临时文件与旧版本残留` | 健康检查 `/login` 返回 200 后清理临时目录与备份 |

看到下面这行即成功：

```
[OrionTV] 完成：首次安装就绪。后台账号 admin / admin123（可在后台右上角账号设置修改）
```

---

## 登录后台

1. 浏览器打开 `http://你的服务器IP:3000/admin`
2. 默认账号：`admin` / `admin123`，**登录后第一时间到右上角「账号设置」修改**
3. 打不开先检查：安全组/防火墙放行 3000；本机 `curl -I http://127.0.0.1:3000/login` 应返回 `200`

---

## 自定义参数（可选）

```bash
PORT=8080 ADMIN_USER=myadmin ADMIN_PASS='强密码123' APP_DIR=/opt/oriontv bash /tmp/oriontv-install.sh
```

| 变量 | 默认值 | 说明 |
|---|---|---|
| `APP_DIR` | `/opt/oriontv` | 程序安装目录 |
| `PORT` | `3000` | 后台监听端口 |
| `ADMIN_USER` | `admin` | 首次安装的后台账号 |
| `ADMIN_PASS` | `admin123` | 首次安装的后台密码（建议直接指定强密码） |
| `DATA_DIR` | `$APP_DIR/data` | 数据目录 |

参数会写入 systemd 服务 `/etc/systemd/system/oriontv.service`，之后升级沿用，不用重复传参。

---

## 日常运维

```bash
systemctl status oriontv        # 查看运行状态
systemctl restart oriontv       # 重启
systemctl stop oriontv          # 停止
journalctl -u oriontv -n 100 -f # 实时日志
ss -ltnp | grep 3000            # 查看监听端口
```

---

## 数据与备份

- 数据目录：`/opt/oriontv/data/`（`admin_config.json` 站点配置与视频源、`users` / `owner.json` 账号、播放记录、收藏等）
- 备份：`tar -czf /root/oriontv-data-$(date +%F).tar.gz -C /opt/oriontv data`
- 升级绝不覆盖 `data/`

---

## APP 端连接

1. 打开 APP → 右上角「设置」→ 服务器地址填 `http://你的服务器IP:3000`
2. 用后台账号密码登录（同一套账号）
3. 搜索、播放、收藏、最近播放、直播全部走该后台与视频源；点视频直达原生播放页（测速 / 选集 / 续播 / 自动选最快均在播放页完成）
4. APP 安装包：最新版 `OrionTV-播放自动选最快-v9.1.apk`

---

## 常见问题

**Q：提示 `请用 root 执行`** → 用 root 或 `sudo bash ...`

**Q：`Node.js 下载失败`** → 服务器访问不了 npmmirror / nodejs.org，先手动安装 Node ≥ 18 再执行（脚本会复用）

**Q：`运行包校验失败`** → 脚本下载不完整，重新下载并核对 MD5 `3435cad4ded79760d59546dc1805890c`

**Q：打不开后台** → `systemctl status oriontv` → `ss -ltnp | grep 3000` → 放行安全组/防火墙 3000

**Q：3000 被占用** → `PORT=8080 bash /tmp/oriontv-install.sh`

**Q：低内存能装吗** → 1 GB 可跑；脚本自动收紧堆与 cgroup 上限，流式解包峰值约 20 MB

**Q：旧版再执行会覆盖数据吗** → 不会。检测到 `/opt/oriontv/server.js` 走升级模式：备份 `data/`，只覆盖程序产物，成功后自动清理备份

---

## 安装后自检清单

- [ ] `systemctl status oriontv` 为 `active (running)`
- [ ] `curl -I http://127.0.0.1:3000/login` 返回 `200`
- [ ] 可打开 `http://服务器IP:3000/admin` 并登录
- [ ] 已修改默认密码 `admin123`
- [ ] 后台「视频源」已配置可用源
- [ ] APP 填入服务器地址后可登录、搜索并正常播放
- [ ] 云安全组已放行端口
