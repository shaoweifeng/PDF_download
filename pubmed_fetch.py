import xmltodict
import requests
import csv
import re


def clean_text(text):
    """清理文本中的特殊字符"""
    if not text:
        return ""
    if isinstance(text, dict):
        text = text.get("#text", str(text))
    text = str(text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def fetch_pubmed_details(id_list):
    """
    根据文献ID获取详细题录信息
    
    Args:
        id_list: 文献ID列表
    
    Returns:
        list: 题录信息列表
    """
    if not id_list:
        return []
    
    base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    efetch_url = base_url + "efetch.fcgi"
    params = {"db": "pubmed", "id": ",".join(id_list), "retmode": "xml"}
    response = requests.get(efetch_url, params=params)
    data = xmltodict.parse(response.content)
    
    articles = data.get("PubmedArticleSet", {}).get("PubmedArticle", [])
    if not isinstance(articles, list):
        articles = [articles]
    
    high_if_journals = [
        "Nature Plants", "Nature Communications", "Plant Cell",
        "New Phytologist", "Plant Biotechnology Journal",
        "Plant Physiology", "The Plant Journal", "Molecular Plant",
        "Plant Cell Reports", "Molecular Plant Pathology"
    ]
    
    results = []
    for idx, article in enumerate(articles, 1):
        medline = article.get("MedlineCitation", {})
        article_data = medline.get("Article", {})
        journal = article_data.get("Journal", {})
        
        title = clean_text(article_data.get("ArticleTitle", ""))
        journal_name = clean_text(journal.get("Title", ""))
        
        pub_date = journal.get("JournalIssue", {}).get("PubDate", {})
        year = pub_date.get("Year", "")
        month = pub_date.get("Month", "")
        date_str = f"{year}-{month}" if year else ""
        
        pmid = medline.get("PMID", {}).get("#text", "") if isinstance(medline.get("PMID"), dict) else medline.get("PMID", "")
        pmid = str(pmid)
        
        abstract = ""
        abstract_data = article_data.get("Abstract", {})
        if abstract_data:
            abs_text = abstract_data.get("AbstractText", "")
            if isinstance(abs_text, list):
                abstract_parts = []
                for part in abs_text:
                    if isinstance(part, dict):
                        label = part.get("@Label", "")
                        text = clean_text(part.get("#text", ""))
                        if label:
                            abstract_parts.append(f"{label}: {text}")
                        else:
                            abstract_parts.append(text)
                    else:
                        abstract_parts.append(clean_text(part))
                abstract = " ".join(abstract_parts)
            elif isinstance(abs_text, dict):
                abstract = clean_text(abs_text.get("#text", ""))
            else:
                abstract = clean_text(abs_text)
        
        authors = ""
        author_list = article_data.get("AuthorList", {}).get("Author", [])
        if isinstance(author_list, list):
            author_names = []
            for a in author_list[:5]:
                last = a.get("LastName", "")
                initials = a.get("Initials", "")
                if last:
                    author_names.append(f"{last} {initials}")
            if len(author_list) > 5:
                author_names.append("et al.")
            authors = ", ".join(author_names)
        elif isinstance(author_list, dict):
            authors = f"{author_list.get('LastName', '')} {author_list.get('Initials', '')}"
        
        journal_upper = journal_name.lower()
        is_high_if = any(hif.lower() in journal_upper for hif in high_if_journals)
        high_if_flag = "是" if is_high_if else "否"
        
        url = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
        
        results.append({
            "序号": idx,
            "标题": title,
            "期刊": journal_name,
            "发表日期": date_str,
            "作者": authors,
            "PMID": pmid,
            "链接": url,
            "摘要": abstract,
            "高影响因子期刊": high_if_flag
        })
    
    return results


def save_to_csv(results, csv_filename="pubmed_results.csv"):
    """
    保存题录信息到CSV文件
    
    Args:
        results: 题录信息列表
        csv_filename: 输出文件名
    """
    if not results:
        print("没有数据可保存")
        return
    
    fieldnames = ["序号", "标题", "期刊", "发表日期", "作者", "PMID", "链接", "摘要", "高影响因子期刊"]
    
    with open(csv_filename, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in results:
            writer.writerow(row)
    
    high_if_results = [r for r in results if r["高影响因子期刊"] == "是"]
    if high_if_results:
        high_if_filename = csv_filename.replace(".csv", "_高影响因子.csv")
        with open(high_if_filename, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for row in high_if_results:
                writer.writerow(row)
        print(f"高影响因子文献已保存到: {high_if_filename}")
    
    print(f"\n完成！共检索到 {len(results)} 篇文献")
    print(f"已保存到: {csv_filename}")
    print(f"其中高影响因子期刊: {len(high_if_results)} 篇")


if __name__ == "__main__":
    from pubmed_search import search_pubmed
    
    # 示例：搜索并获取题录（不限制数量）
    ids = search_pubmed(
        query_term="osimertinib",
        min_year=2023,
        max_results=None  # None表示获取所有匹配文献
    )
    
    if ids:
        results = fetch_pubmed_details(ids)
        save_to_csv(results, csv_filename="osimertinib文献.csv")