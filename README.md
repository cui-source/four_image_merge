四图合并节点 (Four Image Merge)

提供两个版本的图片合并节点，满足不同使用场景。

节点介绍

1. 四图合并 (批处理版) - FourImageMergeBatch
-适用场景: 集成到现有工作流，高显存配置
-输入方式: 单个批次输入，包含4张图片
-典型工作流:

原始图片 → Image Tiled (2x2) → Upscale Image → FourImageMergeBatch → 合并图片


-特点: 高效，适合批量处理，与分割放大工作流无缝集成

2. 四图合并 (单输入版) - FourImageMergeSingle
-适用场景: 独立工作流，低显存配置
-输入方式: 4个独立的图片输入
-典型工作流:

图片1 → Load Image 1 → 预处理1 →

图片2 → Load Image 2 → 预处理2 → FourImageMergeSingle → 合并图片

图片3 → Load Image 3 → 预处理3 →

图片4 → Load Image 4 → 预处理4 →


-特点: 灵活，低显存需求，可分别处理每张图片

共同参数

布局选项 (layout)
- `2x2_grid`: 2x2网格布局（默认）
- `1x4_row`: 1行4列布局
- `4x1_column`: 4行1列布局

尺寸匹配 (match_image_size)
- `True`: 将所有图片调整到最大尺寸（推荐）
- `False`: 保持原始尺寸

间距设置
- `spacing_width`: 图片间距，0-100像素
- `spacing_color`: 间距颜色，支持白、黑、灰、透明

版本特有参数

批处理版特有
- `order`: 图片顺序
- `row_major`: 行优先（左上→右上→左下→右下）
- `column_major`: 列优先（左上→左下→右上→右下）

单输入版特有
- `positions`: 位置模式
- `auto`: 自动分配位置
- `custom`: 自定义每个图片的位置
- 自定义位置选项：`image1_pos` - `image4_pos`

安装方法

1. 将 `four_image_merge` 文件夹到 ComfyUI 的 `custom_nodes` 目录
2. 重启 ComfyUI
3. 节点会在 "image/processing/merge" 类别中显示

使用示例

示例1: 批处理工作流（高效）

Load Image → Image Tiled (tiles=4) → Upscale Image (4x-UltraSharp) →

FourImageMergeBatch → Save Image


示例2: 单输入工作流（低显存）

Load Image 1 → Upscale Image → ↗

Load Image 2 → Upscale Image → → FourImageMergeSingle → Save Image

Load Image 3 → Upscale Image → ↘

Load Image 4 → Upscale Image → ↙


注意事项

1. 批处理版需要输入包含4张图片的批次
2. 单输入版可以灵活控制每张图片的预处理
3. 透明背景仅在输出为PNG格式时有效
4. 建议启用`match_image_size`以获得最佳对齐效果

故障排除

问题1: 图片顺序不对
- 批处理版: 尝试切换`order`参数
- 单输入版: 使用`custom`模式手动指定位置

问题2: 图片大小不一致
- 启用`match_image_size`参数

问题3: 输出图片有黑边
- 调整`spacing_width`和`spacing_color`参数