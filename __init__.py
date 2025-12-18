from .batch_merge import FourImageMergeBatch
from .single_merge import FourImageMergeSingle

NODE_CLASS_MAPPINGS = {
    "FourImageMergeBatch": FourImageMergeBatch,
    "FourImageMergeSingle": FourImageMergeSingle
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "FourImageMergeBatch": "四图合并 (批处理版)",
    "FourImageMergeSingle": "四图合并 (单输入版)"
}

__all__ = ['NODE_CLASS_MAPPINGS', 'NODE_DISPLAY_NAME_MAPPINGS']