# 资产组工作台 · Asset Team

管理小型制作团队从接到资产需求，到审定版本、交给镜头或网页的全过程。工作可以由一人统筹，也可以由不同成员在同一个局域网工作区完成。界面为简体中文。

## Windows 快速开始

1. 解压 Windows x64 发行包，双击 `AssetTeam.exe`。启动器会打开默认浏览器。无需安装 Python、Blender、数据库服务或浏览器插件。
2. 打开「成员」添加制作者与审定人。在「任务」点「新建任务」，填写项目、任务名和交付位置。人选尚未确定时可以先登记，之后再派工。
3. 制作者在任务里提交文件，也可以选用库中已有的审定版本。审定人可通过或写明退修意见。制作者在同一任务上重新提交，之前的文件与意见仍可回看。
4. 审定通过后点「登记交付」。在「使用位置」可选接收方实际收到的文件，核对它与选定版本的 SHA-256。需要把制作文件交给同事时，可在提交版本页下载。

空工作区可点「体验示例项目」，里面有四项处于不同阶段的任务。桌面启动器的「新建工作区」可另开一个空库。关闭浏览器后，服务会继续运行。关闭启动器可结束服务。

## 同组协作

由一台电脑保管工作区。在启动器选择这台电脑的局域网地址并勾选「开启团队模式」。组长在「成员」为每人生成一条邀请链接，自行交给对方。组员可在各自浏览器中操作。邀请七天内可用一次，登录有效期为三十天。组长可撤回已登录设备与待用邀请。团队使用同一套工作区文件，备份保存在组长选定的位置。

所有已加入成员可查看组内任务、预览和资产。组长建项目、派工、管理成员和备份。每项任务的制作者负责提交和登记交付，审定人负责通过或退修。组长可代办，历史中会记下实际操作账号。单机模式由本机组长代办。团队入口使用 HTTP，适用于相互信任的内网。每台客户端需能连到所选地址和端口。软件默认只监听本机，开启团队模式也不会自动改动防火墙。

## 版本和数据

- 首页按截止日、优先级显示任务。可筛项目、成员、待审和退修。任务保存项目、用途、交付位置、分工、截止日期、制作要求与处理记录。
- 每次提交的文件按内容摘要保存。发布新版后，各镜头和网页继续使用原先登记的版本。同一位置要改用另一版时需确认，同一任务的并发冲突会提示刷新。
- 一版可带一个制作文件和一张预览图。资产文件上限 256 MiB，预览图支持 JPEG、PNG，上限 12 MiB。多文件的模型和材质可打为 ZIP。附带示例 GLB 和预览图均由本项目的 Blender 脚本生成。
- 「登记交付」记录团队的交接，「文件核对」记录由操作者选取的文件摘要。Blender 场景或网页内部真实加载的依赖，需要在对应宿主核实。登记的发布范围由项目成员依据实际授权填写。
- 默认 Windows 数据目录为 `%LOCALAPPDATA%\AssetTeam\Library`。当前目录显示在启动器。数据库及文件应保存在服务端本地磁盘，其他设备通过浏览器访问。

## 备份和恢复

组长点「备份工作区」下载 ZIP，内含项目、成员、任务、版本、使用记录和文件。点启动器的「恢复备份」，选择 ZIP 和存放位置。软件逐个校验摘要后，新建并打开恢复目录。恢复的成员需要重新取得邀请链接。备份含完整制作资料，按项目的访问范围保管。

## 从源码运行

需要 Python 3.10 或以上，Windows 图形启动器需要 Tk。进入源码目录后执行：

```sh
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\python -m pip install .
.\.venv\Scripts\asset-team serve
```

在 macOS 或 Linux 上使用 `.venv/bin/python` 安装，然后运行 `.venv/bin/asset-team serve`。也可安装同一版 wheel。发布包在 Windows x64 验证，其余平台可从源运行。

```sh
asset-team serve --data-dir ./studio --port 8786
asset-team serve --team --host 192.168.1.20 --data-dir ./studio
asset-team backup --data-dir ./studio ./studio-backup.zip
asset-team restore ./studio-backup.zip ./studio-restored
asset-team demo --data-dir ./empty-example
```

团队命令在控制台显示组长的一次性登录链接，仅供本机负责人打开。示例地址要替换成本机的实际地址。恢复目标应为尚不存在的目录。

## 开发与发布

```sh
python -m pip install -e .
python -m unittest discover -s tests -v
```

前端使用本地 HTML、CSS 和原生 JavaScript，存储使用 SQLite，Web 服务使用 Flask 和 Waitress。Windows 发行包可在独立 Python 3.13 环境中执行 `python -m pip install -r tools/build-windows.lock` 后，再执行 `python tools/release_windows.py` 生成。可用 Blender 后台运行 `tools/make_demo.py` 重制示例。浏览器回归脚本在 `tests/browser_flow.py`，需另装 Playwright 和 Chromium 或 Chrome。

## 许可证

本项目代码和自制示例采用 MIT 许可证，见 `LICENSE`。Windows 包在 `third-party-licenses/` 附带所用运行时与依赖的许可。项目成员导入的文件仍适用各自的权利与授权范围。[MIT 许可证](https://opensource.org/license/mit)
