"""
工具模块，负责提供 lm 相关的辅助能力。
"""
from langchain_core.exceptions import LangChainException
from langchain_openai import ChatOpenAI
from langchain.chat_models import init_chat_model

# init_chat_model -> provider = openai -> ChatOpenAI -> http...
# 多 agent -> 每个 agent 有不同的模型 -> init_chat_model

from app.shared.config.lm_config import lm_config
from app.shared.runtime.logger import logger

_DEFAULT_LLM_MODEL = "qwen3-32b"
_DEFAULT_TEMPERATURE = 0.1

# 缓存模型的容器   dict[tuple[str, bool -> 是否开启格式化], ChatOpenAI]   获取  视觉模型 / 大语言模型 -> 1. 非格式化数据 普通的文本 2. 格式化数据 json -> qwen -> openai
# 视觉模型没有格式化 大语言模型格式化 或者 不格式化
# {("视觉模型的名字", False): 视觉模型对象, ("大语言模型的名字", False): 大语言模型对象, ("大语言模型的名字", True): 大语言模型对象}

# 缓存 -> 实例化一次 -> 存储: 单个变量 -> key
_llm_client_cache: dict[tuple[str, bool], ChatOpenAI] = {}


def get_llm_client(model: str | None = None, json_mode: bool = False) -> ChatOpenAI:
    """
    获取带全局缓存的 LangChain ChatOpenAI 客户端实例
    适配 OpenAI/千问/即梦 AI 等 OpenAI 兼容 API，支持自定义模型和 JSON 标准化输出
    核心特性：缓存机制+配置统一加载+异常精准捕获+国产模型参数适配

    :param model: 模型名称，优先级：传入参数 > 配置文件 lm_config.llm_model > 内置默认模型
    :param json_mode: 是否开启 JSON 输出模式，开启后返回标准 json_object 格式（适配结构化数据解析）
    :return: 初始化完成的 ChatOpenAI 实例（优先从全局缓存获取，未命中则新建并缓存）
    :raise ValueError: 缺失 API 密钥/基础地址等核心配置
    :raise Exception: 模型初始化失败（LangChain 封装层异常）
    """
    # 1. 确定目标模型（优先级递减，保证模型名非空）
    # 调用大语言模型可以不传入 model    1. .env 配置文件 2. 全局变量大语言模型
    target_model = model or lm_config.llm_model or _DEFAULT_LLM_MODEL
    # 缓存键：模型名+JSON 模式，唯一标识不同配置的客户端
    cache_key = (target_model, json_mode)

    # 2. 缓存命中：直接返回已初始化的实例，避免重复创建
    if cache_key in _llm_client_cache:
        logger.debug(f"[LLM 客户端] 缓存命中，直接返回实例：模型={target_model}，JSON 模式={json_mode}")
        return _llm_client_cache[cache_key]

    # 3. 核心配置校验：拦截缺失的 API 关键配置，提前抛出明确异常
    if not lm_config.api_key:
        raise ValueError("[LLM 客户端] 配置缺失：请在 .env 中配置 OPENAI_API_KEY（大模型 API 密钥）")
    if not lm_config.base_url:
        raise ValueError("[LLM 客户端] 配置缺失：请在 .env 中配置 OPENAI_BASE_URL（API 接口基础地址）")
    logger.info(f"[LLM 客户端] 开始初始化新实例：模型={target_model}，JSON 模式={json_mode}")

    # 4. 配置参数组装：区分「国产模型私有参数」和「OpenAI 通用参数」
    # extra_body：千问/即梦等国产模型专属私有参数（LangChain 透传至 API）
    extra_body = {"enable_thinking": False}  # 千问专属：关闭思考链输出，减少冗余内容
    # model_kwargs：OpenAI 通用参数，所有兼容 API 均支持
    model_kwargs = {}
    if json_mode:
        # 开启 JSON 标准输出模式，强制模型返回可解析的 json_object
        model_kwargs["response_format"] = {"type": "json_object"}
        logger.debug(f"[LLM 客户端] 已开启 JSON 输出模式，模型将返回标准 JSON 结构")

    # 5. 客户端初始化：捕获 LangChain 封装层异常，抛出更友好的提示
    try:
        llm_client = ChatOpenAI(
            model=target_model,  # 目标模型名
            temperature=lm_config.llm_temperature or _DEFAULT_TEMPERATURE,  # 低温度保证输出确定性（0~1）
            api_key=lm_config.api_key,  # API 密钥
            base_url=lm_config.base_url,  # API 基础地址（适配国产模型代理地址）
            extra_body=extra_body,  # 国产模型私有参数透传
            model_kwargs=model_kwargs,  # OpenAI 通用参数
        )
    except LangChainException as e:
        raise Exception(f"[LLM 客户端] 模型【{target_model}】初始化失败（LangChain 层）：{str(e)}") from e

    # 6. 新实例存入全局缓存，供后续调用复用
    _llm_client_cache[cache_key] = llm_client
    logger.info(f"[LLM 客户端] 实例初始化成功并缓存：模型={target_model}，JSON 模式={json_mode}")

    return llm_client
