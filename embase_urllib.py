import urllib.request
import urllib.parse
import json
import csv
import ssl


def OpenFile(fname):
    """创建或清空文件并返回文件对象"""
    open(fname, "w").close()
    return open(fname, "a", encoding='utf-8')


def clean_text(text):
    """清理文本中的特殊字符"""
    if not text:
        return ""
    text = str(text)
    text = text.replace('\n', ' ').replace('\r', ' ').strip()
    return text


def save_to_csv(results, csv_filename="EMBASE_results.csv"):
    """保存文献信息到CSV文件"""
    if not results:
        print("没有数据可保存")
        return
    
    fieldnames = ["序号", "标题", "期刊", "发表日期", "作者", "DOI", "PUI", "摘要"]
    
    with open(csv_filename, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in results:
            writer.writerow(row)
    
    print(f"\n已保存到CSV文件: {csv_filename}")


print('Beginning EMBASE response download with urllib...')

# 加载配置文件
try:
    con_file = open("config.json")
    config = json.load(con_file)
    con_file.close()
except FileNotFoundError:
    print("错误：未找到config.json配置文件")
    exit()

# 获取API密钥
EMBASEapiKey = config.get('ELSapikey', '')
ETMapiKey = config.get('ETMapikey', '')
token = config.get('insttoken', '')

if not EMBASEapiKey:
    print("错误：未配置ELSapikey")
    exit()

print(f"使用API Key: {EMBASEapiKey[:10]}...")
if token:
    print(f"使用机构Token: {token[:10]}...")
else:
    print("注意：未配置机构Token(insttoken)，某些API可能无法访问")

# 构建检索式
SearchQuery = '("acute generalized exanthematous pustulosis":ti,ab) AND ([conference abstract]/lim OR [conference review]/lim)'
PageSize = 100

# API端点
baseURL = 'https://api.elsevier.com/content/embase/article/'

# 构建请求参数和头部
params = {'query': SearchQuery, 'count': PageSize}
headers = {'X-ELS-APIKey': EMBASEapiKey}

if token:
    headers['X-ELS-Insttoken'] = token

# 编码参数
data = urllib.parse.urlencode(params).encode('ascii')

# 创建输出文件
file_result = OpenFile("EMBASEresults.json")
file_abstracts = OpenFile("EMBASEabstracts.txt")

# 存储文献信息用于CSV输出
results = []

try:
    # 创建SSL上下文（禁用证书验证，解决macOS Python SSL问题）
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    
    # 发送请求
    req = urllib.request.Request(baseURL, data, headers)
    
    try:
        with urllib.request.urlopen(req, context=context) as response:
            the_page = response.read()
            result = json.loads(the_page.decode('utf-8'))
            
            # 检查是否有错误
            if 'service-error' in result:
                print("API请求失败：")
                print(json.dumps(result, indent=2, ensure_ascii=False))
                exit()
            
            # 获取文献总数
            HitCount = result['header']['hits']
            print(f'找到 {HitCount} 篇文献')
            
            if HitCount == 0:
                print("未找到相关文献")
                exit()
            
            print(f'开始下载 {HitCount} 篇文献...')
            
            luiCounter = set()
            article_counter = 0
            
            # 处理当前页面结果
            for article in result['results']:
                article_counter += 1
                
                # 提取LUI标识符
                try:
                    lui = article['itemInfo']['itemIdList']['lui']
                    luiCounter.add(lui)
                except:
                    pass
                
                # 写入JSON文件
                file_result.write(json.dumps(article, indent=1, sort_keys=True) + '\n')
                
                # 提取文献信息
                head = article.get('head', {})
                itemInfo = article.get('itemInfo', {})
                itemIdList = itemInfo.get('itemIdList', {})
                
                # DOI和PUI
                doi = itemIdList.get('doi', '')
                pui = itemIdList.get('pui', '')
                
                # 标题
                title = clean_text(head.get('citation', {}).get('title', ''))
                
                # 期刊
                journal = clean_text(head.get('citation', {}).get('source', ''))
                
                # 发表日期
                pub_date = clean_text(head.get('citation', {}).get('coverDate', ''))
                
                # 作者
                authors = head.get('citation', {}).get('authors', [])
                author_names = []
                for author in authors[:5]:
                    last_name = clean_text(author.get('lastName', ''))
                    first_name = clean_text(author.get('firstName', ''))
                    if last_name:
                        author_names.append(f"{last_name} {first_name}".strip())
                if len(authors) > 5:
                    author_names.append("et al.")
                authors_str = ", ".join(author_names)
                
                # 摘要
                abstract = ""
                try:
                    abstracts = head.get('abstracts', {})
                    if abstracts and 'abstracts' in abstracts:
                        abstract = clean_text(abstracts['abstracts'][0]['paras'][0])
                except Exception as e:
                    print(f"提取摘要时出错: {e}")
                
                # 写入摘要文件
                if len(doi) > 0:
                    file_abstracts.write("doi:" + doi + "\n" + abstract + '\n\n')
                else:
                    file_abstracts.write("pui:" + pui + "\n" + abstract + '\n\n')
                
                # 添加到CSV结果
                results.append({
                    "序号": article_counter,
                    "标题": title,
                    "期刊": journal,
                    "发表日期": pub_date,
                    "作者": authors_str,
                    "DOI": doi,
                    "PUI": pui,
                    "摘要": abstract
                })
                
                # 进度显示
                if article_counter % 10 == 0:
                    print(f"已处理 {article_counter}/{HitCount} 篇文献")
            
            # 保存CSV
            save_to_csv(results)
            
            file_result.close()
            file_abstracts.close()
            print('下载完成！')
            print(f"共处理 {article_counter} 篇文献")
            print(f"去重后LUI数量: {len(luiCounter)}")
    
    except urllib.error.HTTPError as e:
        print(f"\nHTTP错误: {e.code} - {e.reason}")
        
        # 尝试读取错误响应体
        try:
            error_body = e.read().decode('utf-8')
            print(f"错误响应体: {error_body}")
            
            # 解析JSON错误
            if error_body:
                try:
                    error_json = json.loads(error_body)
                    print(f"详细错误信息:")
                    print(json.dumps(error_json, indent=2, ensure_ascii=False))
                except:
                    print("错误响应不是JSON格式")
        except:
            print("无法读取错误响应体")
        
        print("\n=== 问题分析 ===")
        print("403 Forbidden错误通常表示：")
        print("1. API Key没有Embase访问权限")
        print("2. 需要机构Token(insttoken)才能访问")
        print("3. 当前IP不在机构订阅范围内")
        print("4. 需要连接机构VPN")
        print("\n=== 解决方案 ===")
        print("1. 确保API Key已在Elsevier Developer Portal配置Embase访问")
        print("2. 获取机构Token并添加到config.json")
        print("3. 连接机构VPN或在机构内网运行")
        print("4. 联系integrationsupport@elsevier.com获取insttoken")
        
        file_result.close()
        file_abstracts.close()

except Exception as e:
    print(f"发生错误: {str(e)}")
    import traceback
    traceback.print_exc()
    if 'file_result' in locals():
        file_result.close()
    if 'file_abstracts' in locals():
        file_abstracts.close()