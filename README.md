<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./docs/images/lancove-dark.png">
    <img src="./docs/images/lancove-light.png" width="350" alt="LAN-COVE 览库">
  </picture>
</p>

<p align="center">在自己的文件目录中管理模型、图纸、视频和网页组件，在浏览器里预览、查版本，或共享给局域网里的同事。</p>

<p align="center"><strong>正式版 1.8.7</strong> · 客户端「检查更新」使用此版本</p>

<p align="center">
  <a href="https://github.com/rutther/lan-cove/releases/download/v1.8.7/LanCove-1.8.7-Windows-x64-Setup.exe"><img src="./docs/images/download-windows.svg" alt="下载 Windows x64 安装包（.exe）" width="204"></a>
  &nbsp;
  <a href="https://github.com/rutther/lan-cove/releases/download/v1.8.7/lancove-1.8.7-linux.tar.gz"><img src="./docs/images/download-linux.svg" alt="下载 Linux 服务端（.tar.gz）" width="164"></a>
</p>

<p align="center"><a href="https://github.com/rutther/lan-cove/releases/tag/v1.8.7">1.8.7 发行说明</a> · <a href="https://github.com/rutther/lan-cove/releases/download/v1.8.7/SHA256SUMS.txt">SHA-256 校验文件</a></p>

### 1.8.7 R2 · Windows x64 候选版

`main` 已包含 R2 修订，改进了跨目录筛选与多选、树状全览、标签管理和作品页。

**[下载 R2 安装包](https://github.com/rutther/lan-cove/releases/download/v1.8.7-r2/LanCove-1.8.7-R2-Windows-x64-Setup.exe)** · [R2 安装与恢复说明](https://github.com/rutther/lan-cove/releases/tag/v1.8.7-r2) · [R2 校验文件](https://github.com/rutther/lan-cove/releases/download/v1.8.7-r2/SHA256SUMS.txt)

1.8.6 的「检查更新」会提供正式版 1.8.7。已安装首发 1.8.7 的用户会看到「已是最新版本」。两者都需要手动下载 R2 才能试用本次修订。安装包未签名，同版本覆盖和回退尚未实机验证。请先备份各目录及外部原件，安装后核对界面上的 **v1.8.7 R2**。

## 看一版作品用了哪些文件

在「树状全览」里按资产「部件引线与图形」筛选。作品《活动尺钩》的 **V003** 引用该资产的 **V1**，**V004** 引用 **V2**。展开 V2，就能看到这一版实际用到的 `graphics.css`、`graphics.js` 等文件。

![作品依赖树：《活动尺钩》V003 引用「部件引线与图形」V1，V004 引用 V2，右侧已展开 V2 的五个引用文件](./docs/images/work-dependencies.png)

## 按资产组浏览文件

![览库 1.8.6 的全部资产：左侧按文件目录和资产组浏览，右侧按文件大小排列输送机、执行器和传感器](./docs/images/library-grid.png)

## 开始使用

- **Windows**　双击安装包，完成后从开始菜单启动览库。点「打开览库」即可查看这个 Windows 账号已登记目录中的资产和场景。点「管理目录」可以添加目录或查看离线位置。在「查看更新」里检查版本。
- **Linux**　解压后进入目录，运行 `./asset-team`，在浏览器打开终端显示的地址。需要 Python 3.10 或以上版本及 sqlite3 模块。[Linux 部署说明](docs/release/linux.md)

新建一个资产组，点「新建资产」添加文件。之后用「上传新版本」更新同一项资产，就能在详情页查看新旧版本。

## 在一个库里协作

| 想做什么 | 在览库里怎么做 |
| --- | --- |
| 查找素材 | 按资产组、类型和标签筛选，在网格里看缩略图，在树状全览里展开版本和文件。 |
| 组装三维场景 | 用「新建场景」摆放、旋转和缩放 GLB 部件，保存后的场景会记住每个模型的版本。 |
| 核对作品用料 | 展开作品依赖树，查看某个作品版本用了哪些素材，再按分支选中并下载。 |
| 共享给同事 | 开启局域网共享，让同事用浏览器访问。需要限制范围时，可发放有期限的密钥，分别授权目录、下载或上传。 |

[完整使用指南](docs/release/usage.md) · [备份、迁库与恢复](docs/release/1.1/迁移与回退.md) · [MIT 许可证](LICENSE)
