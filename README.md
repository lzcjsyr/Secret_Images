# Secret Images (出图工具)

这是一个基于 **Replicate API** 构建的图像生成集成工具，支持多种先进的云端 AI 模型（如字节跳动 Seedream-4.5、Prunaai P-Image、Flux-Schnell 等）。

---

## 🚀 快速上手

### 1. 环境准备

首先在项目根目录下创建一个 `.env` 配置文件，并填入您的 Replicate API Token：

```env
REPLICATE_API_TOKEN=你的_REPLICATE_API_TOKEN
```

确保安装了运行所需的依赖包：

```bash
pip install replicate requests
```

### 2. 参数配置

打开 [`replicate/generate.py`](replicate/generate.py)，可在文件最上方的 **配置区** 自由调整所有出图参数：

```python
# 选择模型 ("bytedance/seedream-4.5" / "prunaai/p-image" / "black-forest-labs/flux-schnell")
ACTIVE_MODEL = "bytedance/seedream-4.5"

# 图片画质大小 (如 "2K" / "4K"，不支持的模型会自动忽略)
SIZE = "2K"

# 图片宽高比例 ("16:9" / "1:1" / "9:16" 等)
ASPECT_RATIO = "16:9"

# 是否读取参考图片 (True = 开启; False = 关闭; None = 由模型默认配置决定)
USE_IMAGE_INPUT = None

# 自定义提示词 (设为 None 或 "" 时会自动拉取各模型的预设经典 Prompt)
PROMPT = None
```

### 3. 开始生成

* **若使用以图生图模型 (如 Seedream-4.5)**：请将参考图片放入根目录的 `input/` 文件夹中。
* **执行脚本**：

```bash
python replicate/generate.py
```

生成的所有图像结果将自动落库至项目根目录下的 **`output/`** 文件夹中。
