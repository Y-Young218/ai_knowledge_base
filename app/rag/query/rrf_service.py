# from app.process.query.agent.nodes.node_rrf import node_rrf
from app.process.query.agent.state import QueryGraphState
from app.shared.runtime.logger import logger

# RRF 融合默认配置
# 最终返回的融合结果数量
top = 5
# RRF 公式平滑系数，避免排名过低导致分数趋近于 0
k = 60


def validate_rrf_inputs(state: dict) -> tuple[list[dict], list[dict]]:
    """
    读取 RRF 融合所需的输入数据。

    Args:
        state: 查询图当前状态。

    Returns:
        tuple[list[dict], list[dict]]: 普通向量召回结果与 HyDE 召回结果。
    """
    return state.get("embedding_chunks", []), state.get("hyde_embedding_chunks", [])


def reciprocal_rank_fusion(
        param_list: list[tuple[list[dict], float]],
        *,
        k: int = 60,
        top: int = 5,
) -> list[dict]:
    """
    对多路召回结果执行 Reciprocal Rank Fusion 融合。

    Args:
        param_list: 每一路结果及其权重组成的列表。
        k: RRF 的平滑参数。
        top: 最终保留的结果数量。

    Returns:
        list[dict]: 融合后按相关性排序的文档实体列表。
    """
    # score_dict 负责累计同一 chunk 在不同召回路中的 RRF 融合得分。
    score_dict: dict[str, float] = {}
    # 存储每个 chunk_id 对应的原始片段信息
    entity_dict: dict[str, dict] = {}
    # 遍历每一路检索结果及其权重
    for chunks_list, weight in param_list:
        # 遍历当前路的所有片段，rank 从 1 开始计数（第一名=1）
        for rank, chunk in enumerate(chunks_list, start=1):
            chunk_id = chunk.get("chunk_id")
            if not chunk_id:
                continue    # 无chunk_id则跳过，无法融合
            # RRF 核心公式：1/(k + 排名) * 权重，累加到总分
            score_dict[chunk_id] = score_dict.get(chunk_id, 0.0) + (1.0 / (k + rank)) * weight
            # 保留片段原文信息（只存一次，避免覆盖）
            entity_dict.setdefault(chunk_id, chunk)

    # 组装最终结果：把分数和原文信息合并
    document_list = []
    for chunk_id, score in score_dict.items():
        document = entity_dict.get(chunk_id, {}).copy()
        # 将计算好的 RRF 总分写入结果
        document["score"] = score
        document_list.append(document)
    # 按融合分数从高到低排序
    document_list.sort(key=lambda x: x.get("score", 0.0), reverse=True)
    final_documents = document_list[:top]
    logger.info(f"RRF融合完成，输入路数:{len(param_list)}，输出条数:{len(final_documents)}")
    return final_documents


def fuse_by_rrf(state: QueryGraphState) -> QueryGraphState:
    """
    RRF 融合服务：
    1. 合并来自不同检索源的文档列表
    2. 应用 RRF 算法消除分数差异
    3. 给出综合排名最高的文档列表（Top 10）
    4. 回写 rrf_chunks
    """
    # 当前先融合普通向量检索和 HyDE 检索两路结果，后续若扩展更多路可继续加权。
    embedding_chunks, hyde_embedding_chunks = validate_rrf_inputs(state)

    param_list = [
        (embedding_chunks, 1.0),
        (hyde_embedding_chunks, 1.0),
    ]
    return reciprocal_rank_fusion(param_list)

if __name__ == "__main__":
    mock_state = {
        "session_id": "test_rrf_session",
        "is_stream": False,
        "original_query": "HAK 180 烫金机怎么操作？",
        "rewritten_query": "HAK 180 烫金机的具体操作步骤是什么？",
        "item_names": ["HAK 180 烫金机"],
    }

    from app.process.query.agent.nodes.node_search_embedding import node_search_embedding
    from app.process.query.agent.nodes.node_search_embedding_hyde import node_search_embedding_hyde

    emb_res = node_search_embedding(mock_state)
    hyde_res = node_search_embedding_hyde(mock_state)
    mock_state["embedding_chunks"] = emb_res.get("embedding_chunks") or []
    mock_state["hyde_embedding_chunks"] = hyde_res.get("hyde_embedding_chunks") or []

    result = fuse_by_rrf(mock_state)
    print(result)
