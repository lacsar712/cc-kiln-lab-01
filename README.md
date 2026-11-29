# 窑火台 · cc-kiln-lab

**领域**：其他垂类行业 · **其他**  
**题号前缀**：`kiln-*`  
**端口**：9000  
**登录**：admin / 123456

## 主链（与衡尺盘 / 桥索台正交）

坯批名册 → 温曲线工艺锁定 → 入窑装载 → 裂窑旁路匣 → 出窑硬度贯验 → 窑规

离线样本与夹具驱动，**不接真窑 PLC / 真传感器总线**。禁止做成量化回测或跨链锁定换皮。

## 技术栈

- 后端：Flask + Waitress + SQLite
- 前端：多 HTML 真翻页 + 顶栏胶囊（炭灰底朱砂强调）
- 测试：pytest

## 自检

```powershell
python scripts/_baseline_thickness.py cc-kiln-lab
python scripts/_smoke_lab_access.py --dir claude-workspace/cc-kiln-lab
```
