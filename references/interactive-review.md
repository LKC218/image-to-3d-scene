# 离线三维审核与导出精度

当任务要求自由检查装配、内外关系和局部形体时使用。网页读取一帧视口求值网格，只显示部件色、白模或三角线框。反射、透明、磨损和最终明暗看 Blender 同机位定帧。只需静帧对照时直接用[离线对照工具](delivery-tools.md)。

## 生成和独立回读

先用[场景清单](../scripts/scene_inspect.py)确认机位与对象全名。在项目允许的临时目录配置缓存，以下 PowerShell 从技能目录执行，`$blend` 是已保存工程，`$out` 是空的工作目录。将配置存为 `$out/view.json`。示例使用 Blender 默认场景。

```json
{"frame":1,"objects":["Cube"],"cameras":["Camera"]}
```

`objects` 省略时选当前视图层可见的直接网格，显式列出时按名单取，可能包含隐藏件。先检查所选集合，避免把不应交付的内部结构放入 HTML。可指定 `blend_sha256`，省略 `frame` 用当前整数帧。空网格、无对应名称、重复名称和全景相机需另处理。实例、体积、曲线、渲染置换与动态不在范围内。

```powershell
$prefix = @('--background','--factory-startup','--disable-autoexec','--python-exit-code','1',$blend,'--python')
blender @prefix scripts/viewer_page.py -- "$out/view.json" "$out/mesh.html"
blender @prefix scripts/viewer_audit.py -- "$out/view.json" "$out/mesh.html" "$out/review.json"
```

[生成器](../scripts/viewer_page.py)将局部顶点、三角索引、世界矩阵和固定相机内嵌在[模板](../assets/viewer.html)中。它先模拟解码，若发现精度问题则拒绝生成。[复核器](../scripts/viewer_audit.py)在新进程从工程再次取样，按页面内的实际索引恢复三角面。报告含页面与工程摘要。输入不合法或输出已存在时终止，输出有待查项时退出 1。工程变动后使用新文件名重新导出。

无需 Blender 的小样可以直接把以下 JSON 保存为 `$out/part.json`。此模式以右手 XYZ、Z 向上记录局部坐标，`triangles` 从零索引，`color` 是可选的 0–1 线性 RGB。可添加行优先 4×4 仿射 `matrix`，缺省为单位阵。

```json
{"meshes":[{"name":"panel","vertices":[[0,0,0],[2,0,0],[0,0,1]],"triangles":[[0,1,2]]}]}
```

```powershell
python -B scripts/viewer_page.py "$out/part.json" "$out/part.html"
python -B scripts/viewer_audit.py "$out/part.json" "$out/part.html" "$out/part-check.json"
```

## 解读误差

- 单个网格内要求面序和角点一一对应。重拓扑、排序或换轴时，先恢复对应表、绕序和统一单位。Blender 到某些 Y 向上页面可用 `(X,Z,−Y)`，本模板直接保留 Blender 轴。面数不一致时停止该组配对，查索引或遗漏，禁止通过删面消除报警。
- 两个脚本接受同样的 `--tolerance` 和 `--min-area`。默认逐轴最大误差容限为 0.000001 世界单位，三角形面积下限为 0 平方世界单位。按真实单位、设计缝隙和近景像素尺度选取。源和解码三角形面积小于等于下限时分别记为 `source_degenerate` 和 `degenerate`。其余面若有向面积向量点积小于等于零，记为 `flipped`，包括转过直角。超出位置容限的面另记 `position`。每类列前 8 个从零开始的面序号。
- 世界坐标先转 float32 可能压扁远离原点的薄边。本模板保留原生 float32 局部坐标，复核时用双精度计算世界位置。其他打包方案应先模拟实际解码，逐批回退有损量化。可直接调用 `audit_triangles(source, decoded, tolerance=..., min_area=...)`，两份数组均为 `(面数,3,3)`，来自源和网页的对应世界坐标。几何复核不验证着色器、分离法线、材质、交互或 GPU 精度。给薄边布置侧光和反向近镜，固定机位转灯，复看接缝、厚度及高光连续性。

## 挂接同机位定帧

按[多机位试拍](lookdev-tools.md)，用页面已有的相机和帧号生成 `shots.json`。在装有 Pillow 与 NumPy 的常规 Python 中执行。

```powershell
python -B scripts/viewer_page.py "$out/mesh.html" "$out/paired.html" --shots "$out/base/shots.json" --candidate "$out/next/shots.json"
```

两版按相机名、帧号、变换、投影和分辨率配对，并检查 PNG 摘要与尺寸。至少一版的工程摘要、场景名和视图层都要匹配页面来源。视图层中若存在与所选物件或相机同名的链接对象，即使其中一个被隐藏也会拒绝导出，先在独立副本中消除歧义。只提供 `--shots` 时显示两档曝光。变焦、裁切、非方形像素、合成与显示变换仍需人工核实。最终页面再次运行几何复核，另查定帧内容与来源。

## 实际操作验收

断网后只复制最终单页，以支持 WebGL 2 的小端设备浏览器打开。拖动旋转，右键拖动或双指平移，滚轮或捏合缩放，双击将点击区域移到中心并放大。用正面、右侧、顶部复看轮廓，在部件列表隐藏外壳，按轴剖切并检查切面附近的装配。剖切只裁去显示部分，切缘不封口。切到固定机位，再切换所挂定帧。复位后核对遮挡、灯位和取景。记录浏览器、分辨率、机位、缺帧和未实测设备，静态链接扫描不能替代操作。大模型先试一个代表性分组，评估 HTML 体积、显存、交互延迟及目标端可用性。
