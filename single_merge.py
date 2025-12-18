import torch
import numpy as np
from PIL import Image
import comfy.utils
import comfy.model_management

class FourImageMergeSingle:
    """
    版本B：单独输入合并节点
    接受4个单独的图片输入，然后合并
    适合低显存用户，可以分别处理每张图片
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image1": ("IMAGE", {"tooltip": "左上角图片"}),
                "image2": ("IMAGE", {"tooltip": "右上角图片"}),
                "image3": ("IMAGE", {"tooltip": "左下角图片"}),
                "image4": ("IMAGE", {"tooltip": "右下角图片"}),
            },
            "optional": {
                "layout": (["2x2_grid", "1x4_row", "4x1_column"], {"default": "2x2_grid"}),
                "positions": (["auto", "custom"], {"default": "auto"}),
                # 当positions为custom时，可以自定义每个图片的位置
                "image1_pos": (["top_left", "top_right", "bottom_left", "bottom_right"], 
                              {"default": "top_left", "tooltip": "图片1位置"}),
                "image2_pos": (["top_left", "top_right", "bottom_left", "bottom_right"], 
                              {"default": "top_right", "tooltip": "图片2位置"}),
                "image3_pos": (["top_left", "top_right", "bottom_left", "bottom_right"], 
                              {"default": "bottom_left", "tooltip": "图片3位置"}),
                "image4_pos": (["top_left", "top_right", "bottom_left", "bottom_right"], 
                              {"default": "bottom_right", "tooltip": "图片4位置"}),
                "match_image_size": ("BOOLEAN", {"default": True}),
                "spacing_width": ("INT", {
                    "default": 0,
                    "min": 0,
                    "max": 100,
                    "step": 1
                }),
                "spacing_color": (["white", "black", "gray", "transparent"], {"default": "black"}),
            }
        }
    
    RETURN_TYPES = ("IMAGE", "STRING")
    RETURN_NAMES = ("merged_image", "layout_info")
    FUNCTION = "merge_single"
    CATEGORY = "image/processing/merge"
    OUTPUT_NODE = False
    DESCRIPTION = "合并4张单独的图片，适合低显存工作流"
    
    def merge_single(self, image1, image2, image3, image4, 
                    layout="2x2_grid", positions="auto",
                    image1_pos="top_left", image2_pos="top_right",
                    image3_pos="bottom_left", image4_pos="bottom_right",
                    match_image_size=True, spacing_width=0, spacing_color="black"):
        """
        合并4张单独的图片
        """
        # 收集所有图片
        images = [image1, image2, image3, image4]
        image_names = ["image1", "image2", "image3", "image4"]
        
        # 验证输入
        for i, img in enumerate(images):
            if img is None:
                raise ValueError(f"{image_names[i]} 不能为空")
        
        # 获取图片尺寸
        img_sizes = []
        for img in images:
            if len(img.shape) == 4:  # [B, H, W, C]
                h, w = img.shape[1], img.shape[2]
            else:  # [H, W, C]
                h, w = img.shape[0], img.shape[1]
            img_sizes.append((w, h))
        
        # 如果需要统一尺寸
        if match_image_size:
            max_w = max(size[0] for size in img_sizes)
            max_h = max(size[1] for size in img_sizes)
            
            resized_images = []
            for img in images:
                # 确保是3D或4D tensor
                if len(img.shape) == 4:
                    img_data = img[0]  # 取批次中的第一张
                else:
                    img_data = img
                
                # 转换为PIL
                img_np = img_data.cpu().numpy()
                if img_np.max() <= 1.0:
                    img_np = (img_np * 255).astype(np.uint8)
                else:
                    img_np = img_np.astype(np.uint8)
                
                if img_np.shape[-1] == 4:
                    img_pil = Image.fromarray(img_np, 'RGBA')
                elif img_np.shape[-1] == 3:
                    img_pil = Image.fromarray(img_np, 'RGB')
                else:
                    img_pil = Image.fromarray(img_np[:, :, 0], 'L').convert('RGB')
                
                # 调整尺寸
                img_pil = img_pil.resize((max_w, max_h), Image.Resampling.LANCZOS)
                
                # 转回tensor
                img_array = np.array(img_pil).astype(np.float32) / 255.0
                img_tensor = torch.from_numpy(img_array)
                
                resized_images.append(img_tensor)
            
            images = resized_images
            img_sizes = [(max_w, max_h)] * 4
        else:
            # 确保是3D tensor
            processed_images = []
            for img in images:
                if len(img.shape) == 4:
                    processed_images.append(img[0])
                else:
                    processed_images.append(img)
            images = processed_images
        
        # 确定图片位置
        if positions == "auto":
            # 自动分配位置
            if layout == "2x2_grid":
                pos_mapping = {
                    "image1": "top_left",
                    "image2": "top_right", 
                    "image3": "bottom_left",
                    "image4": "bottom_right"
                }
            elif layout == "1x4_row":
                pos_mapping = {
                    "image1": "pos_0",
                    "image2": "pos_1", 
                    "image3": "pos_2",
                    "image4": "pos_3"
                }
            else:  # 4x1_column
                pos_mapping = {
                    "image1": "pos_0",
                    "image2": "pos_1", 
                    "image3": "pos_2",
                    "image4": "pos_3"
                }
        else:
            # 自定义位置
            pos_mapping = {
                "image1": image1_pos,
                "image2": image2_pos,
                "image3": image3_pos,
                "image4": image4_pos
            }
        
        # 验证位置是否唯一
        if positions == "custom":
            pos_set = set(pos_mapping.values())
            if len(pos_set) != 4:
                raise ValueError("自定义模式下，每个图片必须分配到唯一的位置")
        
        # 根据布局和位置计算坐标
        img_w, img_h = img_sizes[0]
        
        if layout == "2x2_grid":
            rows, cols = 2, 2
            # 位置到坐标的映射
            coord_map = {
                "top_left": (0, 0),
                "top_right": (1, 0),
                "bottom_left": (0, 1),
                "bottom_right": (1, 1)
            }
            
            # 计算每个图片的坐标
            img_coords = []
            for img_name in image_names:
                pos_key = pos_mapping[img_name]
                if pos_key in coord_map:
                    img_coords.append(coord_map[pos_key])
                else:
                    # 默认位置
                    img_coords.append((0, 0))
        
        elif layout == "1x4_row":
            rows, cols = 1, 4
            # 位置到坐标的映射
            coord_map = {
                "pos_0": (0, 0),
                "pos_1": (1, 0),
                "pos_2": (2, 0),
                "pos_3": (3, 0)
            }
            
            img_coords = []
            for img_name in image_names:
                pos_key = pos_mapping[img_name]
                if pos_key in coord_map:
                    img_coords.append(coord_map[pos_key])
                else:
                    # 按顺序分配
                    idx = int(pos_key.split("_")[1]) if "_" in pos_key else 0
                    img_coords.append((min(idx, 3), 0))
        
        else:  # 4x1_column
            rows, cols = 4, 1
            # 位置到坐标的映射
            coord_map = {
                "pos_0": (0, 0),
                "pos_1": (0, 1),
                "pos_2": (0, 2),
                "pos_3": (0, 3)
            }
            
            img_coords = []
            for img_name in image_names:
                pos_key = pos_mapping[img_name]
                if pos_key in coord_map:
                    img_coords.append(coord_map[pos_key])
                else:
                    # 按顺序分配
                    idx = int(pos_key.split("_")[1]) if "_" in pos_key else 0
                    img_coords.append((0, min(idx, 3)))
        
        # 计算画布尺寸
        canvas_w = cols * img_w + (cols - 1) * spacing_width
        canvas_h = rows * img_h + (rows - 1) * spacing_width
        
        # 创建画布
        if spacing_color == "transparent":
            canvas = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
        else:
            color_map = {
                "white": (255, 255, 255),
                "black": (0, 0, 0),
                "gray": (128, 128, 128)
            }
            bg_color = color_map.get(spacing_color, (0, 0, 0))
            canvas = Image.new("RGB", (canvas_w, canvas_h), bg_color)
        
        # 粘贴图片
        layout_info = f"布局: {layout}, 位置模式: {positions}\n"
        layout_info += "图片位置分配:\n"
        
        for i, (img, (col, row)) in enumerate(zip(images, img_coords)):
            x = col * (img_w + spacing_width)
            y = row * (img_h + spacing_width)
            
            # 转换为PIL
            img_np = img.cpu().numpy()
            if img_np.max() <= 1.0:
                img_np = (img_np * 255).astype(np.uint8)
            else:
                img_np = img_np.astype(np.uint8)
            
            if img_np.shape[-1] == 4:
                img_pil = Image.fromarray(img_np, 'RGBA')
                if spacing_color == "transparent":
                    canvas.paste(img_pil, (x, y), img_pil)
                else:
                    canvas.paste(img_pil, (x, y))
            elif img_np.shape[-1] == 3:
                img_pil = Image.fromarray(img_np, 'RGB')
                canvas.paste(img_pil, (x, y))
            else:
                img_pil = Image.fromarray(img_np[:, :, 0], 'L').convert('RGB')
                canvas.paste(img_pil, (x, y))
            
            # 记录布局信息
            pos_name = pos_mapping[image_names[i]]
            layout_info += f"  {image_names[i]}: {pos_name} -> 坐标({x}, {y})\n"
        
        # 转换回tensor
        canvas_np = np.array(canvas).astype(np.float32) / 255.0
        if canvas_np.shape[-1] == 4 and spacing_color != "transparent":
            canvas_np = canvas_np[:, :, :3]  # 移除alpha通道
        
        canvas_tensor = torch.from_numpy(canvas_np).unsqueeze(0)
        
        layout_info += f"\n画布尺寸: {canvas_w}x{canvas_h}"
        layout_info += f"\n单图尺寸: {img_w}x{img_h}"
        layout_info += f"\n间距: {spacing_width}像素"
        
        return (canvas_tensor, layout_info)
    
    @classmethod
    def IS_CHANGED(cls, **kwargs):
        return float("nan")