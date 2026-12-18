"""
uniform_v3_train.py — Huan luyen mo hinh "trang phuc dan toc / ao thuong" v3 (PyTorch, CPU).

Du lieu: backend/data/uniform_dataset_v3 (tao bang uniform/uniform_v3_build.py)
Mo hinh: MobileNetV3-Small (ImageNet) tinh chinh, can bang lop bang WeightedRandomSampler.
Xuat:    edge/data/uniform_model_v3.onnx + edge/data/uniform_labels_v3.json (tram doc bang OpenCV DNN)

Chay:  python uniform/uniform_v3_train.py [--epochs 10]
"""
import argparse
import json
import os
import time

import torch
import torch.nn as nn
from torch.utils.data import DataLoader, WeightedRandomSampler
from torchvision import datasets, models, transforms

EDGE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DS = os.path.join(os.path.dirname(EDGE), "backend", "data", "uniform_dataset_v3")
DATA = os.path.join(EDGE, "data")
ONNX_PATH = os.path.join(DATA, "uniform_model_v3.onnx")
PT_PATH = os.path.join(DATA, "uniform_model_v3.pt")
LABELS_PATH = os.path.join(DATA, "uniform_labels_v3.json")
IMG = 160
MEAN, STD = [0.485, 0.456, 0.406], [0.229, 0.224, 0.225]


def evaluate(m, loader, n_cls):
    m.eval()
    cm = [[0] * n_cls for _ in range(n_cls)]
    with torch.no_grad():
        for x, y in loader:
            for t, p in zip(y.tolist(), m(x).argmax(1).tolist()):
                cm[t][p] += 1
    return cm


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=10)
    ap.add_argument("--threads", type=int, default=6)
    args = ap.parse_args()
    torch.set_num_threads(args.threads)
    torch.manual_seed(0)

    train_tf = transforms.Compose([
        transforms.RandomResizedCrop(IMG, scale=(0.35, 1.0), ratio=(0.6, 1.4)),   # ca vung nho (gan camera)
        transforms.RandomHorizontalFlip(),
        transforms.ColorJitter(0.45, 0.4, 0.3, 0.03),
        transforms.RandomGrayscale(0.05),
        transforms.RandomApply([transforms.GaussianBlur(7, (0.1, 2.5))], p=0.5),  # anh camera mo / nen H.264
        transforms.ToTensor(),
        transforms.Normalize(MEAN, STD),
        transforms.RandomErasing(p=0.25, scale=(0.02, 0.12)),                     # che logo / chu chim
    ])
    val_tf = transforms.Compose([transforms.Resize((IMG, IMG)), transforms.ToTensor(), transforms.Normalize(MEAN, STD)])
    tr = datasets.ImageFolder(os.path.join(DS, "train"), train_tf)
    va = datasets.ImageFolder(os.path.join(DS, "val"), val_tf)
    counts = [tr.targets.count(i) for i in range(len(tr.classes))]
    print(f"[TRAIN] nhan={tr.classes} | train={counts} val={[va.targets.count(i) for i in range(len(va.classes))]}")

    weights = [1.0 / counts[t] for t in tr.targets]
    sampler = WeightedRandomSampler(weights, num_samples=len(tr), replacement=True)
    tl = DataLoader(tr, batch_size=48, sampler=sampler, num_workers=0)
    vl = DataLoader(va, batch_size=96, shuffle=False, num_workers=0)

    m = models.mobilenet_v3_small(weights=models.MobileNet_V3_Small_Weights.IMAGENET1K_V1)
    m.classifier[3] = nn.Linear(m.classifier[3].in_features, len(tr.classes))
    opt = torch.optim.AdamW(m.parameters(), lr=1e-3, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=2e-3, total_steps=args.epochs * len(tl))
    loss_fn = nn.CrossEntropyLoss(label_smoothing=0.05)

    best, best_state = -1.0, None
    for ep in range(args.epochs):
        m.train()
        t0, tot = time.time(), 0.0
        for x, y in tl:
            opt.zero_grad()
            loss = loss_fn(m(x), y)
            loss.backward()
            opt.step()
            sched.step()
            tot += loss.item() * len(y)
        cm = evaluate(m, vl, len(tr.classes))
        recalls = [cm[i][i] / max(1, sum(cm[i])) for i in range(len(cm))]
        bal = sum(recalls) / len(recalls)          # do chinh xac can bang (khong bi lop dong ap dao)
        print(f"  epoch {ep + 1}/{args.epochs}: loss {tot / len(tr):.3f} | "
              + " | ".join(f"{c} {r * 100:.1f}%" for c, r in zip(tr.classes, recalls))
              + f" | can bang {bal * 100:.1f}% | {time.time() - t0:.0f}s")
        if bal > best:
            best, best_state = bal, {k: v.clone() for k, v in m.state_dict().items()}

    m.load_state_dict(best_state)
    m.eval()
    torch.save(m.state_dict(), PT_PATH)
    torch.onnx.export(m, torch.zeros(1, 3, IMG, IMG), ONNX_PATH, input_names=["input"], output_names=["logits"],
                      opset_version=13, dynamo=False)
    with open(LABELS_PATH, "w", encoding="utf-8") as f:
        json.dump({"labels": tr.classes, "img": IMG, "mean": MEAN, "std": STD, "balanced_val_acc": round(best, 4),
                   "confusion_val": evaluate(m, vl, len(tr.classes))}, f, ensure_ascii=False, indent=2)
    print(f"[OK] Da xuat {ONNX_PATH} | do chinh xac can bang tot nhat {best * 100:.1f}%")


if __name__ == "__main__":
    main()
