"""FAISS 向量检索 — 加载索引 + k-NN 搜索"""

import json
import logging
import os

import numpy as np

logger = logging.getLogger(__name__)


class FaissSearcher:
    """
    FAISS 索引加载与最近邻搜索。

    支持 IndexFlatIP 和 IndexIVFPQ 两种索引类型。
    """

    def __init__(self, index_path: str, metadata_path: str):
        """
        Args:
            index_path: faiss_index.bin 路径
            metadata_path: id_to_label.json 路径
        """
        try:
            import faiss
        except ImportError:
            raise ImportError(
                "请安装 faiss: pip install faiss-cpu\n"
                "对于 GPU: pip install faiss-gpu"
            )

        self.index_path = index_path
        self.metadata_path = metadata_path

        # 加载索引
        if not os.path.exists(index_path):
            raise FileNotFoundError(f"FAISS 索引文件不存在: {index_path}")
        self.index = faiss.read_index(index_path)
        logger.info(f"FAISS 索引已加载: {index_path} ({self.index.ntotal} 个向量)")

        # 加载元数据
        if not os.path.exists(metadata_path):
            raise FileNotFoundError(f"索引元数据文件不存在: {metadata_path}")
        with open(metadata_path, "r", encoding="utf-8") as f:
            self.metadata = json.load(f)

        self.id_to_label = {}
        raw_mapping = self.metadata.get("id_to_label", {})
        for k, v in raw_mapping.items():
            self.id_to_label[int(k)] = v

        logger.info(f"索引元数据已加载: {len(self.id_to_label)} 个条目")

    def search(self, embedding: np.ndarray, k: int = 5) -> list[dict]:
        """
        k-NN 搜索，返回 top-k 匹配结果。

        Args:
            embedding: [embed_dim] float32 特征向量
            k: 返回的最近邻数量

        Returns:
            results: 按相似度降序排列的匹配列表
        """
        query = embedding.reshape(1, -1).astype(np.float32)
        distances, indices = self.index.search(query, k)

        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx == -1:
                continue  # FAISS 表示无结果

            label_data = self.id_to_label.get(int(idx), {})
            results.append({
                "organism_id": label_data.get("organism_id", "unknown"),
                "name_cn": label_data.get("name_cn", "未知"),
                "name_scientific": label_data.get("name_scientific", ""),
                "similarity": float(dist),
                "faiss_index": int(idx),
            })

        return results

    @property
    def ntotal(self) -> int:
        return self.index.ntotal if self.index else 0
