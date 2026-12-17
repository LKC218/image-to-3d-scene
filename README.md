# image-to-3d-scene

基于 **Blender 5.3** 的单图三维场景重建与精修 Agent 技能（**V1.1.0**）。

指导 AI Agent 从单张游戏截图、照片或概念图出发，在 Blender 中完成摄影机反求、主镜叠图对齐、空间布局与关卡动线核查、可编辑三维建模、PBR 材质与光雾布景、运镜预演及离线交付验收。

## 技能效果展示

以下三组案例均基于本技能流程在 Blender 5.3 中从单张输入图重建完成：

### 1. 东方古建外景

| 输入原画 | Blender 5.3 重建效果 |
| :---: | :---: |
| ![东方古建原画](showcase/temple_ref.jpg) | ![东方古建重建](showcase/temple_rebuild.jpg) |

### 2. 海岸聚落外景

| 输入原画 | Blender 5.3 重建效果 |
| :---: | :---: |
| ![海岸聚落原画](showcase/coast_ref.jpg) | ![海岸聚落重建](showcase/coast_rebuild.jpg) |

### 3. 现代美术馆室内

| 输入原画 | Blender 5.3 重建效果 |
| :---: | :---: |
| ![美术馆原画](showcase/gallery_ref.jpg) | ![美术馆重建](showcase/gallery_rebuild.jpg) |

## 核心能力模块

技能总入口为 [SKILL.md](SKILL.md)，按任务阶段按需读取对应规范与工具脚本：

| 阶段 | 核心能力 | 规范与工具 |
| --- | --- | --- |
| **空间反求与关卡布局** | 全外参针孔相机反求（含偏航/滚转/移轴）、主镜叠图对齐、可探索动线与往返地标视线检查 | [单图分析](references/reconstruction.md) · [关卡设计](references/level-design.md) · [关卡工具](references/level-tools.md) |
| **几何建模与结构校验** | 可编辑建筑/地形建模、三态网格共面检测、倒角与接地支承复核 | [几何复查](references/geometry.md) · [几何工具](references/geometry-tools.md) · [支承工具](references/contact-tools.md) |
| **材质、光影与美术评审** | PBR 贴图与纹素密度、氛围光雾、单变量多机位试拍与区域明暗对比 | [材质纹理](references/lookdev.md) · [灯光渲染](references/lighting.md) · [美术评审](references/art-direction.md) · [试拍工具](references/lookdev-tools.md) |
| **运镜预演与离线交付** | 摄影机机心与近裁面净距检查、音画核验、零依赖离线对比页生成 | [运镜音画](references/motion.md) · [摄影机工具](references/camera-tools.md) · [交付规范](references/delivery.md) · [交付工具](references/delivery-tools.md) |

## 安装与使用

### 1. 环境要求

- **Blender 5.3+**（运行三维场景构建与 `bpy` 审计脚本）
- **Python 3.10+**（执行 `pip install -r requirements.txt` 安装 `Pillow` 与 `numpy`）

### 2. 安装技能

将本仓库克隆到你的 Agent 技能目录（如 `.agents/skills/image-to-3d-scene`、`~/.codex/skills/image-to-3d-scene`、`~/.claude/skills/image-to-3d-scene` 或 `~/.cursor/skills/image-to-3d-scene`）：

```bash
git clone https://github.com/LKC218/image-to-3d-scene.git ~/.agents/skills/image-to-3d-scene
pip install -r ~/.agents/skills/image-to-3d-scene/requirements.txt
```

也可以直接从 [Releases](https://github.com/LKC218/image-to-3d-scene/releases) 下载独立压缩包解压使用。

安装后，在对话中附上一张参考图即可调用 `$image-to-3d-scene`（或要求 Agent 按 `SKILL.md` 执行单图三维场景重建与复核）。

## 许可协议

本仓库中的技能文档、规范与工具脚本基于 [MIT License](LICENSE) 开源；`showcase/` 目录中的示例图仅用于展示技能重建效果。
