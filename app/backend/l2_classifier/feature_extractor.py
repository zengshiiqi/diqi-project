"""DINOv2 特征提取器 — 加载冻结 backbone，从图像 patch 提取特征"""

import logging

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from torchvision import transforms

logger = logging.getLogger(__name__)

VARIANT_EMBED_DIM = {
    "dinov2_vits14": 384,
    "dinov2_vitb14": 768,
    "dinov2_vitl14": 1024,
}


class DinoV2FeatureExtractor:
    """加载冻结的 DINOv2 backbone，从图像提取 L2 归一化特征向量。"""

    def __init__(self, variant: str = "dinov2_vits14", device: str = "cpu"):
        self.variant = variant
        self.device = torch.device(device)
        self.embed_dim = VARIANT_EMBED_DIM.get(variant, 384)

        self.model = self._load_model()
        self.model.to(self.device)
        self.model.eval()

        # 冻结
        for param in self.model.parameters():
            param.requires_grad = False

        # 图像预处理（必须与训练时一致）
        self.transform = transforms.Compose([
            transforms.Resize(256),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406],
                                 std=[0.229, 0.224, 0.225]),
        ])

        logger.info(f"DINOv2 特征提取器已初始化: {variant}, device={device}, embed_dim={self.embed_dim}")

    def _load_model(self):
        """加载 DINOv2 模型"""
        # 优先用 torch.hub
        try:
            model = torch.hub.load("facebookresearch/dinov2", self.variant)
            logger.info(f"通过 torch.hub 加载 {self.variant}")
            return model
        except Exception:
            logger.warning("torch.hub 加载失败，尝试 HuggingFace transformers...")

        # 备选: transformers
        from transformers import Dinov2Model
        hf_map = {
            "dinov2_vits14": "facebook/dinov2-small",
            "dinov2_vitb14": "facebook/dinov2-base",
            "dinov2_vitl14": "facebook/dinov2-large",
        }
        model_name = hf_map.get(self.variant, f"facebook/dinov2-small")
        hf_model = Dinov2Model.from_pretrained(model_name)
        logger.info(f"通过 HuggingFace transformers 加载 {model_name}")
        return _HFDinoV2Wrapper(hf_model)

    def extract(self, image: Image.Image) -> np.ndarray:
        """
        从单张图像提取 L2 归一化特征向量。

        Args:
            image: PIL Image（任意尺寸，自动预处理）

        Returns:
            embedding: [embed_dim] float32 numpy array
        """
        tensor = self.transform(image).unsqueeze(0).to(self.device)

        with torch.no_grad():
            output = self.model(tensor)

            # 处理不同模型的输出格式
            if isinstance(output, torch.Tensor) and output.dim() == 2:
                features = output
            elif hasattr(output, "pooler_output") and output.pooler_output is not None:
                features = output.pooler_output
            elif hasattr(output, "last_hidden_state"):
                features = output.last_hidden_state[:, 0, :]
            else:
                raise ValueError(f"无法解析模型输出: {type(output)}")

            # L2 归一化
            features = F.normalize(features, p=2, dim=1)

        return features.cpu().numpy().astype(np.float32)[0]

    def extract_batch(self, images: list[Image.Image]) -> np.ndarray:
        """
        批量提取特征。

        Args:
            images: PIL Image 列表

        Returns:
            embeddings: [B, embed_dim] float32
        """
        tensors = torch.stack([self.transform(img) for img in images]).to(self.device)

        with torch.no_grad():
            output = self.model(tensors)
            if isinstance(output, torch.Tensor) and output.dim() == 2:
                features = output
            elif hasattr(output, "pooler_output") and output.pooler_output is not None:
                features = output.pooler_output
            elif hasattr(output, "last_hidden_state"):
                features = output.last_hidden_state[:, 0, :]
            else:
                raise ValueError(f"无法解析模型输出: {type(output)}")

            features = F.normalize(features, p=2, dim=1)

        return features.cpu().numpy().astype(np.float32)


class _HFDinoV2Wrapper(torch.nn.Module):
    """HuggingFace Dinov2Model 的包装器"""

    def __init__(self, hf_model):
        super().__init__()
        self.hf_model = hf_model

    def forward(self, x):
        output = self.hf_model(x)
        return output.last_hidden_state[:, 0, :]
