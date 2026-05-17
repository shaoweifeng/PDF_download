import requests


def build_query(query_term, min_year=2023):
    """构建PubMed检索式"""
    query = f'({query_term}[Title/Abstract]) AND ("{min_year}/01/01"[Date - Publication] : "3000/12/31"[Date - Publication])'
    return query


def search_pubmed(query_term, min_year=2023, max_results=None):
    """
    搜索PubMed获取文献ID列表
    
    Args:
        query_term: 搜索关键词
        min_year: 最小年份
        max_results: 返回结果数量，None表示获取所有匹配文献
    
    Returns:
        list: 文献ID列表
    """
    query = build_query(query_term, min_year)
    base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    
    print(f"检索式: {query}")
    print(f"正在搜索: {query_term} (从{min_year}年至今)...")
    
    esearch_url = base_url + "esearch.fcgi"
    
    # 先获取总文献数
    params = {"db": "pubmed", "term": query, "retmax": 0, "retmode": "json"}
    response = requests.get(esearch_url, params=params)
    search_data = response.json()
    
    total_count = int(search_data.get("esearchresult", {}).get("count", 0))
    print(f"共找到 {total_count} 篇匹配文献")
    
    if total_count == 0:
        print("未找到相关文献")
        return []
    
    # 确定要获取的数量
    fetch_count = total_count if max_results is None else min(max_results, total_count)
    
    # 获取所有文献ID
    params = {"db": "pubmed", "term": query, "retmax": fetch_count, "retmode": "json"}
    response = requests.get(esearch_url, params=params)
    search_data = response.json()
    id_list = search_data.get("esearchresult", {}).get("idlist", [])
    
    print(f"已获取 {len(id_list)} 篇文献ID")
    return id_list


if __name__ == "__main__":
    # 示例：搜索osimertinib相关文献（不限制数量）
    ids = search_pubmed(
        query_term="osimertinib",
        min_year=2023,
        max_results=None  # None表示获取所有匹配文献
    )
    print(f"文献ID数量: {len(ids)}")
    if ids:
        print(f"前5个文献ID: {ids[:5]}")