import torch
import numpy as np
from PIL import Image
import comfy.utils
import comfy.model_management

class FourImageMergeBatch:
    """
    版本A：批处理合并节点
    接受一个批次（4张图片）的输入，然后合并
    适合与Image Tiled和Upscale Image节点一起使用
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "images": ("IMAGE",),  # 批处理输入，包含4张图片
            },
            "optional": {
                "layout": (["2x2_grid", "1x4_row", "4x1_column"], {"default": "2x2_grid"}),
                "order": (["row_major", "column_major"], {"default": "row_major"}),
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
    
    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("merged_image",)
    FUNCTION = "merge_batch"
    CATEGORY = "image/processing/merge"
    OUTPUT_NODE = False
    
    def merge_batch(self, images, layout="2x2_grid", order="row_major", 
                   match_image_size=True, spacing_width=0, spacing_color="black"):
        """
        合并批处理输入的图片
        """
        # 验证输入
        if images is None or len(images) == 0:
            raise ValueError("输入图片不能为空")
        
        # 确保至少4张图片
        if len(images) < 4:
            # 重复最后一张图片以补足4张
            last_img = images[-1].unsqueeze(0)
            repeat_count = 4 - len(images)
            repeated = last_img.repeat(repeat_count, 1, 1, 1)
            images = torch.cat([images, repeated], dim=0)
        elif len(images) > 4:
            # 只取前4张
            images = images[:4]
        
        # 获取图片尺寸
        batch_size = len(images)
        img_sizes = []
        for img in images:
            if len(img.shape) == 3:
                h, w = img.shape[0], img.shape[1]
            else:
                h, w = img.shape[1], img.shape[2]
            img_sizes.append((w, h))
        
        # 如果需要统一尺寸
        if match_image_size:
            max_w = max(size[0] for size in img_sizes)
            max_h = max(size[1] for size in img_sizes)
            
            resized_images = []
            for img in images:
                # 转换为PIL
                img_np = img.cpu().numpy()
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
                if len(img_tensor.shape) == 3:
                    img_tensor = img_tensor.unsqueeze(0)
                
                resized_images.append(img_tensor)
            
            images = torch.cat(resized_images, dim=0)
            img_sizes = [(max_w, max_h)] * batch_size
        
        # 根据布局确定位置
        positions = []
        if layout == "2x2_grid":
            rows, cols = 2, 2
            if order == "row_major":
                # 行优先: 左上→右上→左下→右下
                positions = [
                    (0, 0),  # 左上
                    (1, 0),  # 右上
                    (0, 1),  # 左下
                    (1, 1)   # 右下
                ]
            else:  # column_major
                # 列优先: 左上→左下→右上→右下
                positions = [
                    (0, 0),  # 左上
                    (0, 1),  # 左下
                    (1, 0),  # 右上
                    (1, 1)   # 右下
                ]
        elif layout == "1x4_row":
            rows, cols = 1, 4
            positions = [(i, 0) for i in range(4)]
        else:  # 4x1_column
            rows, cols = 4, 1
            positions = [(0, i) for i in range(4)]
        
        # 获取单图尺寸
        img_w, img_h = img_sizes[0]
        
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
        for i, (col, row) in enumerate(positions):
            if i >= len(images):
                break
                
            img = images[i]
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
        
        # 转换回tensor
        canvas_np = np.array(canvas).astype(np.float32) / 255.0
        if canvas_np.shape[-1] == 4 and spacing_color != "transparent":
            canvas_np = canvas_np[:, :, :3]  # 移除alpha通道
        
        canvas_tensor = torch.from_numpy(canvas_np).unsqueeze(0)
        return (canvas_tensor,)
    
    @classmethod
    def IS_CHANGED(cls, **kwargs):
        return float("nan")