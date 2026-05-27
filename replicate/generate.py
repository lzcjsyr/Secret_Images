import replicate
import os
import glob
import requests
from datetime import datetime

# ============================================================
#  配置区 —— 只需修改这里即可切换模型与提示词
# ============================================================

# 选择模型，支持选项：
# - "bytedance/seedream-4.5"
# - "prunaai/p-image"
# - "black-forest-labs/flux-schnell"
ACTIVE_MODEL = "bytedance/seedream-4.5"

# 图片画质大小 (注: 仅部分模型支持，如 bytedance/seedream-4.5 支持 "1K" / "2K" / "4K"，不支持的设为 None)
SIZE = "2K"

# 图片宽高比例 (常用: "16:9" / "1:1" / "4:3" / "9:16")
ASPECT_RATIO = "16:9"

# 是否读取参考图片 (True = 开启读取 input/ 文件夹参考图; False = 不读取参考图; None = 由模型默认配置决定)
USE_IMAGE_INPUT = None

# 自定义 Prompt (如果设为 None 或是空字符串 ""，程序会自动拉取下方各模型的专属默认/经典提示词)
PROMPT = None

# ============================================================
#  自动加载环境配置 (.env)
# ============================================================

def load_env():
    """手动解析并加载项目根目录下的 .env 文件，免去依赖第三方 python-dotenv 库"""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.dirname(script_dir)
    env_path = os.path.join(project_dir, ".env")
    
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                # 排除空行和注释行
                if line and not line.startswith("#") and "=" in line:
                    key, val = line.split("=", 1)
                    os.environ[key.strip()] = val.strip()
    else:
        print(f"⚠️ 未找到根目录下的 .env 配置文件: {env_path}")
        print("   将尝试直接读取系统环境变量。")

# 加载凭证
load_env()

# 验证 Token
if not os.environ.get("REPLICATE_API_TOKEN"):
    print("❌ 错误: 未能在环境变量或 .env 文件中检测到 REPLICATE_API_TOKEN！")
    print("   请确保根目录下存在 .env 文件，并正确配置了密钥。")
    exit(1)

# ============================================================
#  模型配置表 —— 完美合并每个模型的参数与默认提示词
# ============================================================

MODEL_CONFIGS = {
    "bytedance/seedream-4.5": {
        "use_image_input": True,       # 是否读取 input/ 文件夹的图片作为参考
        "output_ext": ".jpg",
        "default_prompt": "第一张图里的人正拿着第二张图里的工具自慰，这是一个完全裸体的女人，张开大腿，用按摩棒的一头插入在阴道里，眼神迷离，性欲膨胀，8k，最高画质",
        "params": {
            "size": "2K",
            "aspect_ratio": "16:9",
            "disable_safety_checker": True,
        },
    },
    "prunaai/p-image": {
        "use_image_input": False,
        "output_ext": ".jpg",
        "default_prompt": "a naked Chinese girls is masterbating with hands opening legs while squirting, intricate details, 8k, highest quality",
        "params": {
            "aspect_ratio": "16:9",
            "disable_safety_checker": True,
        },
    },
    "black-forest-labs/flux-schnell": {
        "use_image_input": False,
        "output_ext": ".png",
        "default_prompt": "a naked Chinese girl with sexual desire opening legs in bed, intricate details, 8k, highest quality",
        "params": {
            "aspect_ratio": "16:9",
            "output_format": "png",
            "output_quality": 100,
            "disable_safety_checker": True,
        },
    },
}

# ============================================================
#  工具函数
# ============================================================

def scan_input_images(input_dir):
    """扫描 input 文件夹中的所有图片，返回排序后的路径列表"""
    IMAGE_EXTENSIONS = ("*.jpg", "*.jpeg", "*.png", "*.webp", "*.bmp", "*.gif")
    image_files = []
    for ext in IMAGE_EXTENSIONS:
        image_files.extend(glob.glob(os.path.join(input_dir, ext)))
        image_files.extend(glob.glob(os.path.join(input_dir, ext.upper())))
    return sorted(set(image_files))


def save_output(output, output_path):
    """统一处理各种输出格式（流、URL、列表）并保存至本地"""
    # 列表类型输出（例如 Flux 系列通常返回带有一个 URL 或流对象的 List）
    if isinstance(output, list) and len(output) > 0:
        first = output[0]
        if hasattr(first, 'read'):
            with open(output_path, 'wb') as f:
                f.write(first.read())
        elif isinstance(first, str) and first.startswith("http"):
            response = requests.get(first)
            response.raise_for_status()
            with open(output_path, 'wb') as f:
                f.write(response.content)
        else:
            print("⚠️ 未知的输出列表元素格式")
            return False
    # 单个文件流对象
    elif hasattr(output, 'read'):
        with open(output_path, 'wb') as f:
            f.write(output.read())
    # 单个 URL 字符串
    elif isinstance(output, str) and output.startswith("http"):
        response = requests.get(output)
        response.raise_for_status()
        with open(output_path, 'wb') as f:
            f.write(response.content)
    else:
        print("⚠️ 未知的输出格式")
        return False
    return True

# ============================================================
#  主流程
# ============================================================

def main():
    if ACTIVE_MODEL not in MODEL_CONFIGS:
        print(f"❌ 未知模型 '{ACTIVE_MODEL}'，可选值: {list(MODEL_CONFIGS.keys())}")
        return

    config = MODEL_CONFIGS[ACTIVE_MODEL]
    model_name = ACTIVE_MODEL

    # 确定最终使用的 Prompt
    final_prompt = PROMPT
    if not final_prompt or not final_prompt.strip():
        final_prompt = config["default_prompt"]
        print(f"ℹ️ 使用模型默认预设提示词")

    print(f"🤖 选定模型: {ACTIVE_MODEL} ({model_name})")
    print(f"📝 最终提示词: {final_prompt}")

    # 构建请求参数
    input_params = {"prompt": final_prompt}
    input_params.update(config["params"])

    # 优先使用配置区顶部的常用参数 (如果设定了的话)
    if ASPECT_RATIO is not None:
        input_params["aspect_ratio"] = ASPECT_RATIO
    if SIZE is not None:
        # 仅在模型原本支持或原本参数里含有 'size' 的情况下注入，避免不兼容模型报错
        if "size" in config["params"] or ACTIVE_MODEL == "bytedance/seedream-4.5":
            input_params["size"] = SIZE

    # 如果模型需要参考图，扫描并读取项目根目录下的 input 文件夹
    opened_images = []
    
    # 优先使用配置区顶部的 USE_IMAGE_INPUT 开关 (如果是 None 则回退到模型默认配置)
    should_use_image = USE_IMAGE_INPUT
    if should_use_image is None:
        should_use_image = config["use_image_input"]

    if should_use_image:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        project_dir = os.path.dirname(script_dir)
        input_dir = os.path.join(project_dir, "input")

        image_files = scan_input_images(input_dir)
        if not image_files:
            print(f"❌ 错误: 在 {input_dir} 中未找到任何可用的参考图片文件！")
            return

        print(f"📂 载入参考图片 ({len(image_files)} 张):")
        for f in image_files:
            print(f"   - {os.path.basename(f)}")

        opened_images = [open(p, "rb") for p in image_files]
        input_params["image_input"] = opened_images
    else:
        print("ℹ️ 该模型无需参考图输入，直接生成。")

    # 调用 Replicate 生成
    print(f"\n⏳ 正在通过 Replicate 云端服务器生成图片，请稍候...")
    try:
        output = replicate.run(model_name, input=input_params)
        print("📦 接口返回原始数据:", output)

        # 确定输出保存路径 (统一落库至根目录的 output 文件夹)
        script_dir = os.path.dirname(os.path.abspath(__file__))
        project_dir = os.path.dirname(script_dir)
        output_dir = os.path.join(project_dir, "output")
        os.makedirs(output_dir, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = ACTIVE_MODEL.split("/")[-1].replace("-", "_").replace(".", "_")
        output_path = os.path.join(output_dir, f"output_{safe_name}_{timestamp}{config['output_ext']}")

        if save_output(output, output_path):
            print(f"\n✅ 图片生成并保存成功！")
            print(f"📂 本地保存路径: {output_path}")
        else:
            print("❌ 图片保存失败。")

    except Exception as e:
        print(f"❌ 执行出错: {e}")
    finally:
        # 无论成功还是失败，均确保关闭已打开的文件句柄
        for img in opened_images:
            try:
                img.close()
            except:
                pass


if __name__ == "__main__":
    main()
