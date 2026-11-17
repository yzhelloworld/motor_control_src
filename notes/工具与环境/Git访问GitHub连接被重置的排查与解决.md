# Git 访问 GitHub 报 "Connection was reset" 的排查与解决

> 记录时间：2026-11-17
> 环境：Windows + Git for Windows（MINGW64）+ 星辰VPN

## 现象

在 Git Bash 中克隆私有仓库时失败：

```text
Yu@DESKTOP-J2K99IM MINGW64 /d/yzhelloworld_github
$ git clone https://github.com/yzhelloworld/motor_control_src.git
Cloning into 'motor_control_src'...
fatal: unable to access 'https://github.com/yzhelloworld/motor_control_src.git/':
Recv failure: Connection was reset
```

同一个仓库在浏览器中能正常打开，说明**不是账号或权限问题**，而是 Git 的网络连接被重置。

## 结论（TL;DR）

两个原因叠加：

1. 本机网络无法直连 `github.com` 的 443 端口（TCP 握手被重置），但通过本地代理可以正常访问。
2. **Git 不读取 Windows 系统代理设置**，只认自己的 `http.proxy` / `https.proxy` 配置或 `HTTP_PROXY` / `HTTPS_PROXY` 环境变量，所以浏览器能上 GitHub，`git clone` 却直连失败。

解决办法是给 Git 单独配置本地代理：

```bash
git config --global http.proxy  http://127.0.0.1:7888
git config --global https.proxy http://127.0.0.1:7888
```

配置后 `git clone` 成功。

## 排查过程

### 1. 域名解析正常

`github.com` 能正常解析，排除 DNS 问题：

```text
github.com -> 20.205.243.166
```

### 2. 直连 443 端口失败

```powershell
Test-NetConnection github.com -Port 443
```

结果：

```text
RemoteAddress    : 20.205.243.166
TcpTestSucceeded : False
```

而同一时间其他 GitHub 相关域名是通的：

| 域名 | 443 端口 | 说明 |
|---|---|---|
| `github.com` | ❌ 不通 | Git 主站，直连被重置 |
| `codeload.github.com` | ✅ 通 | 下载源码包用 |
| `raw.githubusercontent.com` | ✅ 通 | 原始文件 |
| `api.github.com` | ✅ 通 | REST API |
| `ssh.github.com` | ✅ 通 | SSH over 443，可作备选 |
| `gitee.com` | ✅ 通 | 国内正常 |

说明是**针对 `github.com` 这个地址的阻断/重置**，不是整体断网。

### 3. 发现系统代理可用

Windows 的 Internet 设置中代理是开启的（由星辰VPN 设置）：

```text
ProxyEnable : 1
ProxyServer : 127.0.0.1:7888
```

本地 7888 端口处于监听状态，用 curl 走代理访问 GitHub 返回 200：

```powershell
curl.exe -x http://127.0.0.1:7888 -o NUL -w "%{http_code}`n" https://github.com
# 200
```

### 4. 用代理测试 Git 连通性

```bash
git -c http.proxy=http://127.0.0.1:7888 ls-remote https://github.com/yzhelloworld/motor_control_src.git
```

能正常列出 `refs/heads/main`，确认问题只在 Git 没有走代理。

## 根本原因

- **网络层**：运营商/防火墙对 `github.com`（`20.205.243.166`）的 443 连接进行重置，直连必然报 `Connection was reset` 或连接超时。
- **工具层**：Git for Windows 基于 libcurl，**不会读取 Windows 的 WinINET / 系统代理设置**。VPN 客户端只改了系统代理，浏览器自动生效，但 Git 仍按直连处理。

## 解决方法

### 方案 A：为 Git 配置代理（当前采用）

```bash
git config --global http.proxy  http://127.0.0.1:7888
git config --global https.proxy http://127.0.0.1:7888
```

验证配置：

```bash
git config --global --get http.proxy
git config --global --get https.proxy
```

验证连通并克隆：

```bash
git ls-remote https://github.com/yzhelloworld/motor_control_src.git
git clone https://github.com/yzhelloworld/motor_control_src.git
```

如果只想让 GitHub 走代理、Gitee 等保持直连，可以改为按域名配置：

```bash
git config --global http.https://github.com.proxy http://127.0.0.1:7888
```

也可以只用环境变量（只影响当前终端会话）：

```powershell
$env:HTTP_PROXY  = "http://127.0.0.1:7888"
$env:HTTPS_PROXY = "http://127.0.0.1:7888"
```

### 方案 B：SSH over 443（不依赖代理）

`ssh.github.com:443` 在当前网络是通的。生成密钥并把公钥添加到 GitHub 后，让 SSH 走 443 端口：

```bash
ssh-keygen -t ed25519
```

`~/.ssh/config`：

```text
Host github.com
  HostName ssh.github.com
  Port 443
  User git
```

测试并克隆：

```bash
ssh -T git@github.com
git clone git@github.com:yzhelloworld/motor_control_src.git
```

注意：添加 SSH 公钥需要能访问 GitHub 网页设置，可以临时用代理或手机热点完成。

### 方案 C：镜像加速（仅适用于公开仓库）

```bash
git clone https://gh-proxy.com/https://github.com/用户/仓库.git
```

私有仓库需要认证，镜像一般不可用；本次仓库为私有，因此没有采用。

## 注意事项

- **代理端口不是固定的**：`7888` 是星辰VPN 当前的本地端口，更换 VPN 软件或改设置后需要同步修改 Git 配置。可用下面的命令查看实际监听端口：
  ```powershell
  Get-NetTCPConnection -State Listen | Where-Object LocalPort -in 7890,7891,7897,7888,1080,10808,10809 |
    Select-Object LocalAddress,LocalPort,OwningProcess
  ```
- **VPN 没开时 Git 会报错**：可能提示 `Failed to connect to 127.0.0.1 port 7888`。此时要么启动 VPN，要么临时取消代理：
  ```bash
  git config --global --unset http.proxy
  git config --global --unset https.proxy
  ```
- **凭据已保存在 Windows 凭据管理器**：私有仓库首次克隆会弹出登录窗口；本次环境中已有 GitHub 凭据，无需重复输入。
- **不要把 token 拼进仓库 URL** 后提交或分享，容易泄露。需要自动化认证时优先用 Git Credential Manager。
- **PowerShell 里 `git clone` 显示 exit code 1 但实际成功**：Git 的进度信息走 stderr，PowerShell 会将其当作错误显示；以目标目录和 `git status` 为准。
- 如果只想临时给某一条命令加代理，可用：
  ```bash
  git -c http.proxy=http://127.0.0.1:7888 clone https://github.com/用户/仓库.git
  ```

## 验证清单

```bash
# 1. 代理端口是否在监听
Test-NetConnection 127.0.0.1 -Port 7888

# 2. 代理能否访问 GitHub
curl.exe -x http://127.0.0.1:7888 -o NUL -w "%{http_code}`n" https://github.com

# 3. Git 是否走代理
git config --global --get http.proxy

# 4. 仓库是否可访问
git ls-remote https://github.com/yzhelloworld/motor_control_src.git

# 5. 克隆后检查
git status -sb
git log --oneline -3
```
