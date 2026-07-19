"""
Build FAISS index for DINOv2 and BioCLIP L2 classifiers.

Usage:
    python build_index.py --data ../datasets/l2_shuangchi/train --output ./outputs/l2_shuangchi
"""
import os, sys, json, glob, argparse
import numpy as np
import faiss
import torch
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app', 'backend'))


def build_dinov2_index(data_dir, output_dir):
    print("\n" + "=" * 60)
    print("[DINOv2] Building FAISS index")
    print("=" * 60)

    from l2_classifier.feature_extractor import DinoV2FeatureExtractor
    extractor = DinoV2FeatureExtractor(variant="dinov2_vits14", device="cpu")
    embed_dim = extractor.embed_dim
    print(f"Embed dim: {embed_dim}")

    images, labels, id_to_label = _scan_data(data_dir)
    print(f"Images: {len(images)}, Classes: {len(id_to_label)}")
    if not images:
        print("ERROR: No images found")
        return

    print("Extracting features...")
    embeddings = np.zeros((len(images), embed_dim), dtype=np.float32)
    for i, img_path in enumerate(images):
        img = Image.open(img_path).convert("RGB")
        embeddings[i] = extractor.extract(img)
        if (i + 1) % 20 == 0:
            print(f"  {i + 1}/{len(images)}")

    return _save_index(embeddings, labels, id_to_label, embed_dim, output_dir, "dinov2")


def build_bioclip_index(data_dir, output_dir):
    print("\n" + "=" * 60)
    print("[BioCLIP] Building FAISS index")
    print("=" * 60)

    try:
        import open_clip
        model, _, preprocess = open_clip.create_model_and_transforms(
            'hf-hub:imageomics/bioclip'
        )
        model.eval()
        embed_dim = model.visual.output_dim
        print(f"[BioCLIP] Model loaded, embed_dim={embed_dim}")

        def extract_fn(img):
            tensor = preprocess(img).unsqueeze(0)
            with torch.no_grad():
                f = model.encode_image(tensor)
                f = torch.nn.functional.normalize(f, p=2, dim=1)
            return f.cpu().numpy().astype(np.float32)[0]

    except Exception as e:
        print(f"[BioCLIP] Failed: {e}")
        print("Fallback to OpenCLIP ViT-B-16...")
        try:
            import open_clip
            model, _, preprocess = open_clip.create_model_and_transforms(
                'ViT-B-16', pretrained='laion2b_s34b_b88k'
            )
            model.eval()
            embed_dim = 512
            print(f"[OpenCLIP] Fallback loaded, embed_dim={embed_dim}")

            def extract_fn(img):
                tensor = preprocess(img).unsqueeze(0)
                with torch.no_grad():
                    f = model.encode_image(tensor)
                    f = torch.nn.functional.normalize(f, p=2, dim=1)
                return f.cpu().numpy().astype(np.float32)[0]
        except Exception as e2:
            print(f"ERROR: All loaders failed: {e2}")
            return

    images, labels, id_to_label = _scan_data(data_dir)
    print(f"Images: {len(images)}, Classes: {len(id_to_label)}")
    if not images:
        print("ERROR: No images found")
        return

    print("Extracting features...")
    embeddings = np.zeros((len(images), embed_dim), dtype=np.float32)
    for i, img_path in enumerate(images):
        img = Image.open(img_path).convert("RGB")
        embeddings[i] = extract_fn(img)
        if (i + 1) % 20 == 0:
            print(f"  {i + 1}/{len(images)}")

    return _save_index(embeddings, labels, id_to_label, embed_dim, output_dir, "bioclip")


def _scan_data(data_dir):
    images, labels = [], []
    class_folders = sorted([
        d for d in os.listdir(data_dir)
        if os.path.isdir(os.path.join(data_dir, d)) and not d.startswith('_')
    ])

    id_to_label = {}
    for idx, cls_name in enumerate(class_folders):
        id_to_label[idx] = {
            "organism_id": cls_name,
            "name_cn": cls_name,
            "name_scientific": "",
        }
        cls_dir = os.path.join(data_dir, cls_name)
        for ext in ['*.jpg', '*.jpeg', '*.png', '*.JPG', '*.JPEG', '*.PNG']:
            for img_path in glob.glob(os.path.join(cls_dir, ext)):
                images.append(img_path)
                labels.append(idx)

    return images, labels, id_to_label


def _save_index(embeddings, labels, id_to_label, embed_dim, output_dir, name):
    os.makedirs(output_dir, exist_ok=True)

    # L2 normalize
    norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
    embeddings = embeddings / (norms + 1e-8)

    # IndexFlatIP: inner product = cosine similarity (normalized)
    index = faiss.IndexFlatIP(embed_dim)
    index.add(embeddings)

    index_path = os.path.join(output_dir, "faiss_index.bin")
    faiss.write_index(index, index_path)
    print(f"Index saved: {index_path} ({index.ntotal} vectors)")

    metadata = {
        "model": name,
        "embed_dim": embed_dim,
        "ntotal": int(index.ntotal),
        "id_to_label": {str(k): v for k, v in id_to_label.items()},
    }
    meta_path = os.path.join(output_dir, "id_to_label.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)
    print(f"Metadata saved: {meta_path}")

    print(f"\n{'=' * 60}")
    print(f"[{name.upper()}] Index complete")
    print(f"   Vectors: {index.ntotal}")
    print(f"   Classes: {len(id_to_label)}")
    print(f"   Dim: {embed_dim}")
    print(f"{'=' * 60}")
    return index_path, meta_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build L2 FAISS index")
    parser.add_argument("--data", default="../datasets/l2_shuangchi/train")
    parser.add_argument("--output", default="./outputs/l2_shuangchi")
    parser.add_argument("--model", default="both", choices=["dinov2", "bioclip", "both"])
    args = parser.parse_args()

    if args.model in ("dinov2", "both"):
        build_dinov2_index(args.data, args.output)
    if args.model in ("bioclip", "both"):
        build_bioclip_index(args.data, args.output)
