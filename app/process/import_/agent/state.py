import copy

from typing_extensions import TypedDict, Any


class ImportGraphState(TypedDict):
    # 12 个属性
    # 任务标识 -> context_state -> task_id
    task_id: str

    # 输入文件和输出文件夹
    local_file_path: str  # 输入的文件地址  start -> local_file_path -> node_entry
    local_dir: str  # 输出文件的文件夹地址 output

    # 标记文件类型
    is_md_read_enabled: bool  # 是不是 Markdown
    is_pdf_read_enabled: bool  # 是不是 PDF

    # 存储对应类型的文件地址
    md_path: str  # 专门存储 Markdown 文件地址
    pdf_path: str  # 专门存储 PDF 文件地址

    # 存储数据内容
    md_content: str  # Markdown 的文本内容 后续用于切割
    item_name: str  # 文件的唯一标识
    file_title: str  # 文件名 去掉后缀名 xx.txt -> xx

    # 切片后的数据
    chunks: list[dict[str, Any]]  # 切片内容 content item_name title... {content: x, item_name: x}
    embeddings_content: list[dict[str, Any]]  # 装生成向量的切片内容 稠密和稀疏


# 定义了一个对象模板 赋予少量的默认值
graph_default_state: ImportGraphState = {
    "task_id": "",
    "is_pdf_read_enabled": False,
    "is_md_read_enabled": False,
    "local_dir": "",
    "local_file_path": "",
    "pdf_path": "",
    "md_path": "",
    "file_title": "",
    "md_content": "",
    "chunks": [],
    "item_name": "",
    "embeddings_content": [],
}


# 提供了两个快速创建对象的方法
def create_default_state(**kwargs) -> ImportGraphState:
    """快速创建一个指定属性的 state 对象，并返回新的对象"""
    # **kwargs -> 动态 -> key=value 传递参数 -> 要求 key = 属性名 -> kwargs 字典
    new_state: ImportGraphState = copy.deepcopy(graph_default_state)
    # for key, value in kwargs.items():
    # for key in kwargs:
    new_state.update(kwargs)  # dict.update(dict) 相同的字段自动更新
    return new_state


# create_default_state -> 指定赋值属性 -> state

def get_default_state() -> ImportGraphState:
    """快速返回模板对象，不修改属性，返回都是新的对象"""
    new_state: ImportGraphState = copy.deepcopy(graph_default_state)
    return new_state

# get_default_state -> state -> 模板 state 对象 其他的属性后续再修改

# copy
# import copy
# 浅 copy：第一层属性  新的对象 = copy.copy(模板对象)
# 深 copy：嵌套属性   新的对象 = copy.deep_copy(模板对象)
