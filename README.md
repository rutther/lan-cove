<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./docs/images/lancove-dark.png">
    <img src="./docs/images/lancove-light.png" width="350" alt="LAN-COVE 览库">
  </picture>
</p>

<p align="center">把模型、图纸、视频和网页组件收进自己的素材库，在浏览器里预览、查版本，或共享给局域网里的同事。</p>

<p align="center">
  <a href="https://github.com/rutther/lan-cove/releases/download/v1.8.5/LanCove-1.8.5-Windows-x64-Setup.exe"><img src="./docs/images/download-windows.svg" alt="下载 Windows x64 安装包（.exe）" width="204"></a>
  &nbsp;
  <a href="https://github.com/rutther/lan-cove/releases/download/v1.8.5/lancove-1.8.5-linux.tar.gz"><img src="./docs/images/download-linux.svg" alt="下载 Linux 服务端（.tar.gz）" width="164"></a>
</p>

<p align="center"><a href="https://github.com/rutther/lan-cove/releases/tag/v1.8.5">1.8.5 发行说明</a> · <a href="https://github.com/rutther/lan-cove/releases/download/v1.8.5/SHA256SUMS.txt">SHA-256 校验文件</a></p>

## 看一版作品用了哪些文件

在「树状全览」里按素材「部件引线与图形」筛选。作品《活动尺钩》的 **V003** 引用素材 **V1**，**V004** 引用素材 **V2**。展开 V2，就能看到这一版实际用到的 `graphics.css`、`graphics.js` 等文件。

![作品依赖树：《活动尺钩》V003 引用「部件引线与图形」V1，V004 引用 V2，右侧已展开 V2 的五个引用文件](./docs/images/work-dependencies.png)

## 按资产组浏览素材

![览库实际界面：左侧按资产组导航，右侧预览输送机模型、俯视图和动作视频](./docs/images/library-grid.png)

## 开始使用

- **Windows**　双击安装包，完成后从开始菜单打开「览库」。在「当前资料库」确认库名后点「打开资料库」。从设置或托盘选「软件更新」可打开独立更新窗口。
- **Linux**　解压后进入目录，运行 `./asset-team`，在浏览器打开终端显示的地址。需要 Python 3.10 或以上版本及 sqlite3 模块。[Linux 部署说明](docs/release/linux.md)

新建一个资产组，点「新建素材」添加文件。之后用「上传新版本」更新同一件素材，就能在详情页查看新旧版本。

## 在一个库里协作

| 想做什么 | 在览库里怎么做 |
| --- | --- |
| 查找素材 | 按资产组、类型和标签筛选，在网格里看缩略图，在树状全览里展开版本和文件。 |
| 组装三维场景 | 用「新建场景」摆放、旋转和缩放 GLB 部件，保存后的场景会记住每个模型的版本。 |
| 核对作品用料 | 展开作品依赖树，查看某个作品版本用了哪些素材，再按分支选中并下载。 |
| 共享给同事 | 开启局域网共享，让同事用浏览器访问。需要限制范围时，可发放有期限的密钥，分别授权目录、下载或上传。 |

[完整使用指南](docs/release/usage.md) · [备份、迁库与恢复](docs/release/1.1/迁移与回退.md) · [MIT 许可证](LICENSE)
