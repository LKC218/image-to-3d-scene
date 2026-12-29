# 动画时序、构图与交付检查

从技能目录运行 [animation_audit.py](../scripts/animation_audit.py)，只需 Python 标准库。用 `$out` 指向项目允许的临时目录。输入为 UTF-8 JSON，输出必须是新文件。退出码 0 表示本次已检查项通过，1 表示报告有疑点，2 表示输入或写入错误。

```powershell
python -B scripts/animation_audit.py "$out/edit.json" "$out/edit-check.json"
```

## 先对齐计划与实拍

下例取街景短片的四帧，电车经过时切向骑车人，F53 同时用两张底片。数字只用于演示。分镜阶段先填 `fps`、`range` 和 `shots`，另四项取得实测数据后再填。工具不读取场景、不解码媒体，未提供的实测项没有结论。

```json
{
  "fps": 25,
  "range": [51, 54],
  "shots": {"tram": [51, 53], "bike": [53, 54]},
  "frames": [
    {"frame": 51, "plates": ["tram"]},
    {"frame": 52, "plates": ["tram"]},
    {"frame": 53, "plates": ["tram", "bike"]},
    {"frame": 54, "plates": ["bike"]}
  ],
  "framing": {
    "size": [1600, 900], "reference_size": [800, 450],
    "max_error_reference_px": 3, "min_margin_px": 10,
    "samples": [
      {"frame": 52, "box": [110, 90, 450, 260], "bounds": [114, 88, 452, 261],
       "crop": [90, 70, 470, 280]}
    ]
  },
  "motion": [
    {"shot": "tram", "min_span_px": 5, "max_step_px": 8,
     "samples": [{"frame": 51, "xy": [276, 172]}, {"frame": 52, "xy": [280, 175]}]}
  ],
  "output": {
    "frames": 4, "fps": 25, "duration_s": 0.16,
    "rate": 48000, "samples_per_channel": 7680,
    "offset_samples_per_second": [0], "max_offset_samples": 1
  }
}
```

帧区间含首尾，首帧时刻为零。每个镜头 ID 占一个连续区间，重复使用的镜头分段命名。区间交集就是计划叠化、划像或其他并行层，硬切应相邻且无交集。检查 `overlaps` 是否符合分镜，计划错写的转场长度需要独立对照。空档报 `gap`。多层重合时，`overlap_frames` 按重合的时间帧计，每帧只计一次。

按真实成片顺序从底片记录生成 `frames`，先核实底片帧号、摘要和来源，避免用计划反填实测。此例应有 4 帧、5 张底片、1 帧重合。将 F53 改成两次 `bike`，总数仍相同，`plate_coverage` 会给出该帧应有和实有的镜头 ID。按 `missing_frames`、`extra_frame` 或 `frame_order` 回查漏帧、额外帧和重复倒序。再回放转场，核实两侧都在按设计运动。

## 两种像素与屏幕运动

- `framing` 只覆盖列出的帧。框坐标均用正式画幅、左上原点、右下边界不含。填写投影预测框 `box`、实际轮廓框 `bounds`、有效渲染区 `crop`，省略裁切区时使用全幅。比较各边误差时，横纵分别乘以参考宽高与正式宽高之比，再取最大值。只有两套坐标逐轴对应时才可换算，改焦距、移轴、加黑边或重构图后先重投影。
- 实际余量取轮廓到裁切区四条边的最小有符号距离，保留正式画幅单位。此例最大偏差为正式 4 像素、参考 2 像素，余量 18 像素。把裁切右边改成 460 会单独触发 `crop_margin`。按 `error_frame` 和 `margin_frame` 检查轮廓、遮挡和运动模糊，分别修正预测或扩大裁切。所有最大、最小阈值均允许等于边界。
- `motion` 每段跟踪同一镜头内同一特征点的逐帧屏幕坐标，至少两帧。平面包围框对角线 `span_px` 表示活动范围，相邻位置的欧氏距离表示单帧位移。省略 `min_span_px`、`max_step_px` 时只记录数值。出现 `motion_span` 或 `motion_step` 时对照意图回看，确认是跟拍锁定、运动跳变还是跟踪点丢失。硬切、刻意停留或遮挡前后分段测。机位与姿态另见[运镜与音画](motion.md)。

## 输出时序与离线回退

`output` 采用解码后的节目段帧数、恒定帧率和时长。分数帧率可写 `"30000/1001"`。时长误差默认允许 1e-9 秒，可按测量精度声明 `max_duration_error_s`。有声音时同时填采样率和每声道有效采样数，期望值按总帧数除以帧率再乘采样率，整段四舍五入。先剔除已核实的编码填充。有对齐测量时再成对提供每秒带符号偏移和允许的绝对值，最后不足一秒也记一项。`audio_offset` 的 `second` 从零开始。总数相符仍须核对逐帧时间戳、声画事件与听感。

双版本审片页可在[交付清单](delivery-tools.md)的页面条目声明 `optional_media`。键和值逐字对应同一 `video` 或 `audio` 下依次出现的两个 `source` 的 `src`，相对页面定位。下例假设页面在交付根目录内。

```json
{
  "files": [
    {"file": "review.html", "optional_media": {"extras/music.mp4": "renders/main.mp4"}},
    {"file": "renders/main.mp4", "frames": 4, "audio_streams": 1}
  ]
}
```

仅允许明确声明的首选文件缺失。未声明的引用、其他用途的同名链接、空文件、越界路径、缺少后续回退文件仍报错。报告用 `present` 标记是否找到首选文件。静态引用检查只核实路径和文件，需解码的媒体在 `files` 中另列。用 [delivery_audit.py](../scripts/delivery_audit.py) 分别检查含选配和移除选配的隔离副本，再在浏览器离线实测播放、版本标识、分镜跳转和声音。
