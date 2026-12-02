from app.infra.llm.providers import llm_provider
from app.infra.vectorstore.milvus_gateway import milvus_gateway
from app.process.query.agent.state import QueryGraphState
from app.shared.runtime.logger import logger

# ====================== 检索配置 ======================
# 默认返回的最大知识库片段数量
RETRIEVAL_DEFAULT_LIMIT = 5
# 混合检索权重：dense向量权重 0.9，sparse向量权重 0.1 ---->当前普通向量检索以 dense 语义召回为主；sparse 关键词召回作为辅助信号补充。
RETRIEVAL_RANKER_WEIGHTS = (0.9, 0.1)


def validate_retrieval_state(state: dict) -> tuple[list[str], str]:
    """
    校验检索前置条件是否满足。

    Args:
        state: 查询图当前状态，需包含主体列表与改写后的查询文本。

    Returns:
        tuple[list[str], str]: 依次返回主体名称列表与改写查询。
    """
    item_names = state.get("item_names")
    rewritten_query = state.get("rewritten_query")
    if not item_names or not rewritten_query:
        logger.error("item_names或rewritten_query不存在,无法继续业务!")
        raise ValueError("item_names或rewritten_query不存在,无法继续业务!")
    return item_names, rewritten_query


def build_item_name_expr(item_names: list[str]) -> str:
    """
    构建 Milvus 过滤表达式，用于限定检索主体范围。限定了当前检索范围只落在已确认主体对应的知识片段内。

    如果没有这一层过滤，普通向量检索很容易把其它主体的相似内容一起召回进来。

    Args:
        item_names: 已确认的主体名称列表。

    Returns:
        str: 适用于 Milvus 查询的表达式字符串。
    """
    return f"item_name in {item_names}"


def normalize_retrieved_chunk(chunk: dict) -> dict:
    """
    将 Milvus 检索结果归一化为查询链内部统一使用的文档结构。

    Args:
        chunk: Milvus 返回的原始切块结果。

    Returns:
        dict: 标准化后的检索文档。
    """
    entity = chunk.get("entity", chunk)
    return {
        "chunk_id": chunk.get("id") or entity.get("chunk_id"),  # 片段ID
        "item_name": entity.get("item_name", ""),  # 归属主体名称
        "title": entity.get("title"),  # 片段标题
        "parent_title": entity.get("parent_title"),  # 父标题/章节
        "part": entity.get("part"),  # 部分标识
        "file_title": entity.get("file_title"),  # 来源文件标题
        "content": entity.get("content", ""),  # 片段文本内容
        "score": chunk.get("distance", 0.0),  # 相似度分数
        "type": "milvus",  # 来源类型（向量库）
        "url": None,  # 附件URL（无）
    }


def search_chunks(
        *,
        rewritten_query: str,
        item_names: list[str],
        limit: int = RETRIEVAL_DEFAULT_LIMIT,
) -> list[dict]:
    """
    基于改写问题执行一次混合向量检索。

    Args:
        rewritten_query: 用于检索的改写后问题。
        item_names: 已确认的主体名称列表，用于过滤知识范围。
        limit: 最大返回文档数。

    Returns:
        list[dict]: 检索得到的切块结果列表。
    """
    # 先把改写后的问题编码成 dense/sparse 两类向量，和导入链保持同口径。
    embedding_result = llm_provider.generate_infra_embeddings([rewritten_query])
    dense_vector = embedding_result["dense"][0]
    sparse_vector = embedding_result["sparse"][0]
    # 基于主体过滤条件构造混合检索请求，限定召回范围只落在当前产品内。
    reqs = milvus_gateway.create_requests(
        dense_vector,
        sparse_vector,
        expr=build_item_name_expr(item_names),
        limit=limit,
    )
    # 混合检索后会把 Milvus 原始结果统一整理成查询链内部标准结构。
    resp = milvus_gateway.hybrid_search(
        collection_name=milvus_gateway.chunks_collection,
        reqs=reqs,
        ranker_weights=RETRIEVAL_RANKER_WEIGHTS,
        norm_score=True,
        limit=limit,
        output_fields=["chunk_id", "item_name", "content", "title", "parent_title", "part", "file_title"],
    )
    return [normalize_retrieved_chunk(chunk) for chunk in (resp[0] if resp else [])]


def search_by_embedding(state: QueryGraphState) -> QueryGraphState:
    """
    向量检索服务：
    1. 根据改写后的问题和限定的商品范围
    2. 利用 BGEM3 混合检索（稠密+稀疏）技术
    3. 从 Milvus 向量数据库中召回 Top-K 最相关的知识切片
    4. 回写 embedding_chunks
    """
    # 校验参数
    item_names, rewritten_query = validate_retrieval_state(state)
    # 执行检索并返回结果
    return search_chunks(rewritten_query=rewritten_query, item_names=item_names)
