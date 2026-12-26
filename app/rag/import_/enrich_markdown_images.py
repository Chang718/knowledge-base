from app.process.import_.agent.state import ImportGraphState
from pathlib import Path

from app.rag.import_.config import IMAGE_CONTEXT_CHAR_LENGTH, SUPPORTED_IMAGE_EXTENSIONS
from app.shared.runtime.logger import logger
import re


def validates_and_get_data(state: ImportGraphState) -> tuple[str, Path, Path]:
    # 1.1 获取 md_path 参数从 state
    md_path: str = state.get("md_path")

    # 1.2 md_path 的非空校验
    if not md_path:
        logger.error(f"md_path 内容为空, 业务无法继续, 提前终止!")
        raise ValueError(f"md_path 内容为空, 业务无法继续, 提前终止!")

    # 1.3 转成 md_path_obj Path 对象, 做存在性校验! is_file()
    md_path_obj = Path(md_path)
    if not md_path_obj.is_file():
        logger.error(f"md_path 地址有值: {md_path}, 但是没有对应的文件, 业务无法继续, 提前终止!")
        raise FileNotFoundError(f"md_path 地址有值: {md_path}, 但是没有对应的文件, 业务无法继续, 提前终止!")

    # 1.4 使用 md_path 对象读取 md_content, 更新 state
    md_content: str = md_path_obj.read_text(encoding="utf-8")
    state["md_content"] = md_content

    # 1.5 md_path_obj 可以获取 images path 地址
    images_path_obj: Path = md_path_obj.parent / "images"

    # 1.6 顺序返回 return md_content, ..
    return md_content, md_path_obj, images_path_obj


def scan_images_info(images_path_obj, md_content):
    # 2.1 获取 images 下的所有图片 Path 对象 [列表/生成器]
    # images_path_obj   iterdir() | glob("*.jpg")/rglob("规则")
    generator = images_path_obj.iterdir()
    images_info_list: list[tuple[str, Path, tuple[str, str]]] = []

    # 2.2 循环每一张图片对象
    for image_file_obj in generator:
        # 是不是图片检查
        if image_file_obj.suffix not in SUPPORTED_IMAGE_EXTENSIONS:
            logger.debug(f"{image_file_obj.name} 不是图片, 跳过, 进行下一张处理!")
            continue

        # 2.2.1 定义这个图片的正则规则
        image_name: str = image_file_obj.name
        # 参数 1: 定义的正则, 每次都不同, 没有必要提前编译
        # 参数 2: 正则生效的字符串
        match = re.search(r"\!\[.*?\]\(.*?" + re.escape(image_name) + ".*?\)", md_content)

        # 2.2.3 检查是否匹配 Match 是否为空
        if not match:
            logger.debug(f"{image_name} 没有在 md_content 被使用, 跳过, 进行下一张处理!")
            continue

        # 2.2.4 获取对应上下信息
        start = match.start()
        end = match.end()
        # xxx ! []( ) xxxx
        # IMAGE_CONTEXT_CHAR_LENGTH
        # [)
        # str[,start ! 不要] -> 字符串截取
        # [1 负值 0 最小值, 2 没问题]
        pre_context: str = md_content[max(start - IMAGE_CONTEXT_CHAR_LENGTH, 0): start]
        post_context: str = md_content[end + 1: min(end + IMAGE_CONTEXT_CHAR_LENGTH, len(md_content))]
        images_info_list.append(
            (
                image_name,
                image_file_obj,
                (
                    pre_context,
                    post_context
                )
            )
        )
    logger.info(f"已经完成了 {len(images_info_list)} 张图片内容的匹配!")
    return images_info_list


def enrich_markdown_images(state: ImportGraphState) -> ImportGraphState:
    """
    Markdown 图片增强服务：
    1. 扫描 Markdown 中的图片
    2. 调用多模态模型生成图片说明
    3. 上传图片到 MinIO
    4. 替换 Markdown 图片地址并回写 md_content
    """
    # 1. 获取参数并且校验
    md_content, md_path_obj, images_path_obj = validates_and_get_data(state)

    # 2. 调用方法进行图片信息识别
    images_info_list: list[tuple[str, Path, tuple[str, str]]] = scan_images_info(images_path_obj, md_content)

    return state
