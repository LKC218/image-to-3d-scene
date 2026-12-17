---
name: image-to-3d-scene
description: 从单张游戏截图、照片或概念图在 Blender 重建可编辑三维环境。也用于已有场景的关卡设计与空间逻辑评审、探索路线与地标复核、圈注精修、回退选版、几何与支承检查、摄影机穿帮排查、材质和纹素密度检测、多机位试拍、运镜预演与离线交付验收。单张修图、孤立物件建模通常无需使用。
---

# 单图三维场景重建与精修

先识别用户要讨论、评审、制作还是继续已有工作。只要建议时，基于可见证据给出优先级、推定和低成本试验，不改文件。要求制作时，按当前项目的路径、版本、缓存和验收约定执行。保留原图、历史工程与已有修改。

## 按当前问题选读

从最相关的一行开始。只在进入对应工序时读取其他模块。

| 用户目标 | 先读 | 本步要得到的结果 |
| --- | --- | --- |
| 从图开始、匹配机位、补画外空间 | [单图分析与白模](references/reconstruction.md) | 主镜叠图、尺度假设、遮挡与路线，区分可见事实和推定 |
| 整体布局是否合理、从人眼高度探索、岔路、建筑用途与玩家引导 | [关卡设计与空间逻辑](references/level-design.md) | 谁从哪里来、为何在此转向、能否抵达和返回，提出能推翻判断的检查 |
| 陌生题材、寻找参考、资料冲突、反复试错 | [参考研究与验证](references/research.md) | 明确证据能支持的决定，做能排除错误方案的小样 |
| 建筑、自然环境、倒角、接地或重叠面 | [建模与几何复查](references/geometry.md) | 可编辑构件、支承关系、主镜和问题视角复核 |
| 贴图模糊、重复、拉伸、反射或磨损失真 | [材质与纹理](references/lookdev.md) | 查清细节丢失环节，验证真实尺度、表面响应和运动稳定性 |
| 主体照明、光雾、曝光、引擎选择或出图异常 | [灯光与渲染](references/lighting.md) | 分离直射、反射、体积与合成影响，复查正式尺寸及切帧表现 |
| “用你的审美优化”、圈注、比较候选 | [美术评审与局部修订](references/art-direction.md) | 明确修改区、保护区和反证机位，比较效果与副作用 |
| 镜头漫游、动态、声音、运镜卡顿或成片 | [运镜与音画](references/motion.md) | 按实际输出时刻检查轨迹、穿帮和成片 |
| “继续”、指定旧版重做、中断恢复、并行制作 | [版本、恢复与分工](references/workflow.md) | 确定真实起点、未完成工作和各自修改范围 |
| 保存、离线对照、独立回读或交接 | [交付复核](references/delivery.md) | 每项产物的真实来源、验证证据及已知限制 |

## 执行次序

1. **确定基准。** 先核对项目规则、登记信息和实际文件。确认主视角、目标用途、制作起点和应保留内容。用户指定的基准优先于最大版本号。局部修改沿用已确认的相机、时间与画幅，除非任务本身要求改变它们。
2. **先核对布局，再精修。** 新场景先标出主要使用者、功能区、出入口和画外去向。白模对齐主镜后，从俯视和实际来向检查岔口、目的地与返程。必要路线冲突先改体块，再做材质和光影。只做定镜时按可见范围检查，局部续作只复查受影响的联系。遇到多种解释，先说清什么证据会改变判断，再试一个变量。
3. **统一合场。** 每批改动先复拍同机位，再看最容易暴露问题的侧面、背面、近景或运动时刻。失败时定位到具体改动，保留有效部分，缩小范围再测。技术通过和美术取舍分别记录，不把未获用户确认的候选标为用户认可。
4. **留下可复核结果。** 另存未占用版本，按项目要求从磁盘独立复查。交付时先给可打开的工程和画面，再说明改了什么、保留了什么、实际检查范围、推定区与剩余问题。

## 可调用的工具

优先复用已经核对过输入、适用范围和输出位置的脚本。场景特有的规则按实际对象、单位、时刻和例外编写，在项目指定的脚本或临时目录试跑。先用一个已知正常样本和一个问题样本确认检查能区分两者，再扩到目标范围。避免把个案的物件名、阈值或坐标固化进通用技能。

- [pinhole.py](scripts/pinhole.py) 在给定纵深或地面高度下做像素与世界坐标换算（支持俯仰、偏航、滚转与移轴）。适用条件见单图分析模块。
- [overlay_check.py](scripts/overlay_check.py) 用 Pillow 生成原图与白模/渲染图的半透明叠图、边缘轮廓叠图与锚点像素误差报告。
- [image_compare.py](scripts/image_compare.py) 用 Pillow 比较已对齐 PNG 的标注区域。输入示例见美术评审模块。
- [motion_audit.py](scripts/motion_audit.py) 读取透视相机采样，定位停顿和超限区间。输入示例见运镜模块。
- [scene_inspect.py](scripts/scene_inspect.py) 读取 Blender 工程清单（`--draft` 可离线生成基础审计配置草稿），供选取承接面、障碍与地标。
- [layout_map.py](scripts/layout_map.py)、[traversal_audit.py](scripts/traversal_audit.py) 和 [visibility_audit.py](scripts/visibility_audit.py) 分别输出正射布局图、候选路线疑点和往返地标视线。按需查阅[配置与运行示例](references/level-tools.md)。路网来源和建筑用途仍需设计判断。

- 怀疑模型闪面时，用 [geometry_audit.py](scripts/geometry_audit.py) 对照[基础、视口与渲染三态](references/geometry-tools.md)。怀疑露底或悬空时，用 [contact_audit.py](scripts/contact_audit.py) 检查[底点和连续支承](references/contact-tools.md)。
- 用 [camera_audit.py](scripts/camera_audit.py) 量取[机心和近裁面净距](references/camera-tools.md)，检查画面下沿、目标遮挡和镜头间穿越。
- 用 [material_audit.py](scripts/material_audit.py)、[asset_audit.py](scripts/asset_audit.py) 和 [render_probe.py](scripts/render_probe.py) 顺次检查[材质、资源与多机位试拍](references/lookdev-tools.md)。分开记录可度量的 UV 和其他映射方式。
- 用 [comparison_page.py](scripts/comparison_page.py) 生成同机位对照，用 [delivery_audit.py](scripts/delivery_audit.py) 核对[离线页、静帧摘要和视频解码](references/delivery-tools.md)。

只对实际运行过的检查报告结果。缺少输入、渲染器或求值状态时写明缺口，继续可独立完成的部分。先核对新报告的来源和范围。回放重现了历史疑点时，分别说明工具验证结果与场景待查项。
