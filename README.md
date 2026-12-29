# image-to-3d-scene

用一张照片、截图或概念图，在 Blender 中重建可编辑的三维场景。这个 Agent 技能也能从已有工程开始，检查零件装配、精修材质，或在整片渲染前核对镜头表。

**V1.2.0** · [下载技能 ZIP](https://github.com/LKC218/image-to-3d-scene/releases/download/v1.2.0/image-to-3d-scene-v1.2.0.zip) · [版本说明与校验清单](https://github.com/LKC218/image-to-3d-scene/releases/tag/v1.2.0) · [技能入口](SKILL.md)

## 从参考图开始

安装后，打开新的 Agent 会话，附上参考图，试试这条指令。

> 使用 $image-to-3d-scene 反推主相机和尺度，标明哪些细节来自推测。先搭一版可编辑白模，输出主镜叠图和像素偏差。再从侧面和返程方向各拍一张，检查遮挡和路线。

| 输入原画 | Blender 5.3 重建效果 |
| :---: | :---: |
| ![东方古建原画](showcase/temple_ref.jpg) | ![东方古建重建](showcase/temple_rebuild.jpg) |
| ![海岸聚落原画](showcase/coast_ref.jpg) | ![海岸聚落重建](showcase/coast_rebuild.jpg) |
| ![美术馆原画](showcase/gallery_ref.jpg) | ![美术馆重建](showcase/gallery_rebuild.jpg) |

单张图只能约束一部分空间。用[主镜叠图](references/reconstruction.md)核对构图，再按[路线与视线](references/level-design.md)、[几何与接地](references/geometry.md)、[材质](references/lookdev.md)和[灯光](references/lighting.md)逐项复查。

## 用 V1.2.0 复核已有工程

| 载具装配 · 液压夹具 | 太空环境 · 行星与岩环 | 动画定帧 · 座舱视角 |
| :---: | :---: | :---: |
| ![夹具的转轴、安装环与管线](showcase/assembly.png) | ![行星大气边缘和分层岩环](showcase/orbit.png) | ![六镜短片第 265 帧的仪表和舱外星线](showcase/cockpit.webp) |

这三张图分别来自项目的机库、程序化太空环境和一部 24 fps、420 帧的六镜短片。下面是可在你自己的工程里尝试的检查。

- **接头跟得上吗？** 用[装配检查](references/assembly.md)识别孤立零件，再[试动控制点](references/animation-readiness.md)，核对应该跟随的夹头和应留在原位的支架。试动后检查能否复位。
- **只改材质时，构图变了吗？** 在调漆面、云层或大气边缘前后，按[材质精修](references/advanced-lookdev.md)保存并比对结构快照，固定机位复拍，区分几何和光照变化。
- **转场会缺帧吗？** 对照[分镜](references/cinematography.md)和[镜头表](references/animation-audit.md)，检查转场所需的两路底片。提供画面轨迹、帧数和音频采样数据后，还可以核对构图和时长。实际媒体解码另用[交付检查](references/delivery-tools.md)。
- **怎样让同事离线检查模型？** 选择一帧网格，生成[离线三维审核页](references/interactive-review.md)，再从页面回读三角面。用支持 WebGL 2 的浏览器查看形体和装配，材质与光照以同机位 Blender 定帧为准。

技能包含 27 篇专项指南和 24 个 Python 文件。按任务从 [SKILL.md](SKILL.md) 选择所需模块即可。排镜、光效和混音可以从[动画制作流程](references/animation-production.md)开始。

## 安装与升级

**直接安装**。下载上方的技能 ZIP，对照同一版本的 [JSON 清单](https://github.com/LKC218/image-to-3d-scene/releases/download/v1.2.0/image-to-3d-scene-v1.2.0.json) 中的 `sha256` 核对压缩包。解压后，将完整的 `image-to-3d-scene` 文件夹放入 Agent 的技能目录。以用户级目录为例，入口应为 `~/.agents/skills/image-to-3d-scene/SKILL.md`。升级时先把旧文件夹备份到技能目录之外，保留自己的修改，再换入新版本。

**通过 Git 安装**。首次安装也可在空目标位置检出固定版本。

```bash
git clone --branch v1.2.0 --depth 1 https://github.com/LKC218/image-to-3d-scene.git ~/.agents/skills/image-to-3d-scene
```

若已克隆本仓库，先在技能目录运行 `git status`。确认本地修改已保存、工作树干净后，用 `git fetch origin tag v1.2.0` 和 `git switch --detach v1.2.0` 切到该版本。重开 Agent 会话后调用 `$image-to-3d-scene`。

**运行环境**。构建三维工程和运行 `bpy` 脚本需要 Blender 5.3+。常规 Python 工具使用 Python 3.10+，可在虚拟环境中安装下列依赖。

```bash
python -m pip install "Pillow>=10.0.0" "numpy>=1.26.0"
```

Git 副本也可在仓库根目录运行 `python -m pip install -r requirements.txt`。独立技能 ZIP 只包含技能本体，依赖需另装。检查视频解码时另备 FFmpeg。没有 Blender 时，可先尝试[纯 Python 镜头表检查](references/animation-audit.md)或[三角网格示例](references/interactive-review.md)。

## 许可

技能文档和工具脚本使用 [MIT 许可](LICENSE)。`showcase/` 中的图片仅用于展示案例，不随技能 ZIP 分发。
