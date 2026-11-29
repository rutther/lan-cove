# 览库 LAN-COVE · Linux 服务端

解压发布包后，进入解压出的目录，从终端执行：

```sh
./asset-team
```

浏览器打开 http://127.0.0.1:8786/ 即可进入素材库。终端按 Ctrl+C 停止服务。主机需安装 Python 3.10 或以上并提供 sqlite3。程序和网页依赖都在包内，可离线运行。

## 数据与升级

默认资料库位于 `$XDG_DATA_HOME/asset-team/Library`。没有设置 XDG_DATA_HOME 时使用 `~/.local/share/asset-team/Library`。可通过 `serve --data-dir /绝对路径` 指定已有库。升级时先备份资料库，停止旧服务，将新版解压至独立程序目录，用原账号和原数据目录重新启动。

## 局域网与后台运行

把示例中的地址换成服务端实际的内网 IPv4。其他设备在浏览器里输入同一个地址和端口。

```sh
./asset-team serve --no-browser --lan-browse --host 192.168.1.20 --port 8786
```

同网段的访客可只读浏览。负责人用终端显示的 127.0.0.1 管理地址免密进入，在「资料库设置 → 访问密钥」中发放密钥，或设置可选的远程主账号。要求访客输入密钥时，在「资料库设置 → 共享访问」中勾选「要求局域网访客输入密钥」，也可将启动参数 `--lan-browse` 换成 `--team`。

需要持续运行时，可把下面内容保存到 `~/.config/systemd/user/asset-team.service`。将 ExecStart 中的程序路径改为实际的绝对路径。服务默认使用同一用户的资料库。

```ini
[Unit]
Description=LAN-COVE library

[Service]
ExecStart=%h/asset-team/asset-team serve --no-browser --host 127.0.0.1 --port 8786
Restart=on-failure

[Install]
WantedBy=default.target
```

执行 `systemctl --user daemon-reload` 和 `systemctl --user enable --now asset-team`。如果此前从终端启动了同一端口，请先停止。查看状态用 `systemctl --user status asset-team`，停止并取消自启用 `systemctl --user disable --now asset-team`。
