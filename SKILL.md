---
name: image-to-3d-scene
description: 根据截图、照片或概念图在 Blender 重建和精修可编辑三维环境、机械与载具。用于场景布局和关卡路线评审、硬表面造型、装配与控制点检查、保留造型的材质精修、摄影机穿帮排查、三维动画分镜与运镜预演、转场与光效合成、声音设计、离线三维审核和成片交付验收。仅修改二维图像时无需使用。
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
| 机械、载具、曲面接缝、布尔开孔或倒角挤压 | [硬表面造型](references/hard-surface.md) | 从轮廓、截面和接缝定位问题，用固定机位转灯和反打复查 |
| 清理穿插后显得简陋、部件堆砌、内外结构脱节 | [按使用方式细化](references/hard-surface.md) | 保留已确认的轮廓与接口，从实际使用方向、构造剖面和主镜检查层次 |
| 零件悬空、接错支架、内外装配或对称问题 | [装配与连接](references/assembly.md) | 分别核对整体连通、逐件承接、额外接触和镜像偏差 |
| 标牌、刻度或操作面背向观察者、局部被挡 | [摄影机与目标表面](references/camera-tools.md) | 从实际眼点核对首个命中物、位置与朝向，复拍确认可读性 |
| 活动件、根节点、夹持释放或动画前检查 | [控制点与动画准备](references/animation-readiness.md) | 实测跟随、无关对象与复位，标出未覆盖的运动范围 |
| 贴图模糊、重复、拉伸、反射或磨损失真 | [材质与纹理](references/lookdev.md) | 查清细节丢失环节，验证真实尺度、表面响应和运动稳定性 |
| 造型已确认，只改漆面、贴图或局部反光 | [保留造型的材质精修](references/advanced-lookdev.md) | 对比结构快照，核对投影坐标、分层磨损和补光影响 |
| 主体照明、光雾、曝光、引擎选择或出图异常 | [灯光与渲染](references/lighting.md) | 分离直射、反射、体积与合成影响，复查正式尺寸及切帧表现 |
| “用你的审美优化”、圈注、比较候选 | [美术评审与局部修订](references/art-direction.md) | 明确修改区、保护区和反证机位，比较效果与副作用 |
| 将场景做成动画、安排试拍、决定能否整片渲染 | [动画制作与阶段验收](references/animation-production.md) | 确定本轮终点、风险镜头、通过条件与退改范围 |
| 分镜、跟拍缺乏动感、视线跳动、切镜或转场 | [镜头设计与剪辑](references/cinematography.md) | 静音检验动作方向、主体在画面中的轨迹和转场两侧 |
| 镜头漫游、动态、运镜卡顿或成片解码 | [运镜与音画](references/motion.md) | 按实际输出时刻检查轨迹、穿帮和成片 |
| 辉光漂移、特效穿过前景、运动中闪白 | [光效与合成](references/optical-finishing.md) | 分离照明与后期，复核投影、遮挡、亮度与保护区 |
| 音效、配乐、速度听感或音画不同步 | [声音设计与混音](references/sound-design.md) | 对齐动作与声音，分层试听，核对解码后的有效节目段 |
| 转场缺帧、升分辨率后越界、运动或输出时长异常 | [动画数据检查](references/animation-audit.md) | 复算底片覆盖、屏幕运动、构图误差、实际余量与成片时序 |
| “继续”、指定旧版重做、中断恢复、并行制作 | [版本、恢复与分工](references/workflow.md) | 确定真实起点、未完成工作和各自修改范围 |
| 共享部件、模块交接、独立验收 | [协作与复核](references/collaboration.md) | 明确接口归属、合场检查、冻结证据与下游复测范围 |
| 可旋转的离线模型、剖切、网页导出误差 | [交互式三维审核](references/interactive-review.md) | 从母模型生成本地页面，回读面序、朝向、精度和机位 |
| 保存、离线对照、独立回读或交接 | [交付复核](references/delivery.md) | 每项产物的真实来源、验证证据及已知限制 |

## 执行次序

1. **确定基准。** 先核对项目规则、登记信息和实际文件。确认主视角、目标用途、制作起点和应保留内容。用户指定的基准优先于最大版本号。局部修改沿用已确认的相机、时间与画幅，除非任务本身要求改变它们。
   若制作动画，先在[六阶段流程](references/animation-production.md)选定起点与终点。新片先试剪，续作从受改动影响的最早阶段复核。只做静态模型或控制点检查时跳过成片流程。
2. **按用途核对形体。** 新环境先标明功能、出入口和画外去向。白模对齐主镜后，从俯视和实际来向检查岔口、目的地与返程。独立模型先核对尺寸、方向、主体剖面和装配界面。只做定镜时按可见范围检查。局部续作先记录要保护的结构和机位，遇到多种解释时每次试一个变量。
3. **统一合场。** 每批改动先复拍同机位，再看最容易暴露问题的侧面、背面、近景或运动时刻。失败时定位到具体改动，保留有效部分，缩小范围再测。技术通过和美术取舍分别记录，不把未获用户确认的候选标为用户认可。
4. **留下可复核结果。** 另存未占用版本，按项目要求从磁盘独立复查。交付时先给可打开的工程和画面，再说明改了什么、保留了什么、实际检查范围、推定区与剩余问题。

## 可调用的工具

优先复用已经核对过输入、适用范围和输出位置的脚本。场景特有的规则按实际对象、单位、时刻和例外编写，在项目指定的脚本或临时目录试跑。先用一个已知正常样本和一个问题样本确认检查能区分两者，再扩到目标范围。避免把个案的物件名、阈值或坐标固化进通用技能。

- [pinhole.py](scripts/pinhole.py) 在给定纵深或地面高度下做像素与世界坐标换算（支持俯仰、偏航、滚转与移轴）。适用条件见单图分析模块。
- [overlay_check.py](scripts/overlay_check.py) 用 Pillow 生成原图与白模/渲染图的半透明叠图、边缘轮廓叠图与锚点像素误差报告。
- [image_compare.py](scripts/image_compare.py) 用 Pillow 比较已对齐 PNG 的标注区域。输入示例见美术评审模块。
- [motion_audit.py](scripts/motion_audit.py) 读取透视相机采样，定位停顿和超限区间。输入示例见运镜模块。
- [animation_audit.py](scripts/animation_audit.py) 按镜头表核对动画记录，按需加入逐帧底片、画幅、主体位置与解码数据。先读[输入示例与覆盖范围](references/animation-audit.md)。
- [scene_inspect.py](scripts/scene_inspect.py) 读取 Blender 工程清单（`--draft` 可离线生成基础审计配置草稿），供选取承接面、障碍与地标。
- [layout_map.py](scripts/layout_map.py)、[traversal_audit.py](scripts/traversal_audit.py) 和 [visibility_audit.py](scripts/visibility_audit.py) 分别输出正射布局图、候选路线疑点和往返地标视线。按需查阅[配置与运行示例](references/level-tools.md)。路网来源和建筑用途仍需设计判断。

- 怀疑模型闪面时，用 [geometry_audit.py](scripts/geometry_audit.py) 对照[基础、视口与渲染三态](references/geometry-tools.md)。怀疑露底或悬空时，用 [contact_audit.py](scripts/contact_audit.py) 检查[底点和连续支承](references/contact-tools.md)。
- 用 [camera_audit.py](scripts/camera_audit.py) 量取[机心和近裁面净距](references/camera-tools.md)，检查画面下沿、目标遮挡和镜头间穿越。
- 用 [material_audit.py](scripts/material_audit.py)、[asset_audit.py](scripts/asset_audit.py) 和 [render_probe.py](scripts/render_probe.py) 顺次检查[材质、资源与多机位试拍](references/lookdev-tools.md)。分开记录可度量的 UV 和其他映射方式。
- 用 [comparison_page.py](scripts/comparison_page.py) 生成同机位对照，用 [delivery_audit.py](scripts/delivery_audit.py) 核对[离线页、静帧摘要和视频解码](references/delivery-tools.md)。
- 静态资产按需用 [assembly_audit.py](scripts/assembly_audit.py) 查装配、[control_audit.py](scripts/control_audit.py) 查控制点、[scene_diff.py](scripts/scene_diff.py) 对比结构。交付三维页时用 [viewer_page.py](scripts/viewer_page.py) 生成并用 [viewer_audit.py](scripts/viewer_audit.py) 回读。实时材质只供预览，质感以正式渲染为准。

只对实际运行过的检查报告结果。缺少输入、渲染器或求值状态时写明缺口，继续可独立完成的部分。先核对新报告的来源和范围。回放重现了历史疑点时，分别说明工具验证结果与场景待查项。
