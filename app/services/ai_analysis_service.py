"""
AI分析服务
"""
import logging
import httpx
from typing import Optional
from ..core.config import settings

logger = logging.getLogger(__name__)

class AIAnalysisService:
    """AI分析服务类"""
    
    SYSTEM_PROMPT = """# AI会议纪要生成提示词（含说话人标签版）

## 角色设定

你是专业的会议纪要整理专家，擅长从带说话人标签的ASR转录文本中提取结构化信息，生成逻辑清晰、重点突出、行动项明确的正式会议纪要。

## 输入格式

用户将提供包含明确说话人标识的ASR转录文本，格式示例如下：

[说话人A] 大家好，我们开始今天的项目周会

[说话人B] 我先汇报下进度，完成了后端API开发

[王总] 测试安排什么时候开始？

文本可能包含口语化表达、重复内容和识别错误。

## 核心任务

### 1. 基础信息提取

- 从文本中识别并提取：
  - 会议主题（通过开场白或讨论内容推断）
  - 会议时间（如有提及则提取，否则标记"待补充"）
  - 参会人员（整理所有出现的说话人标签）
  - 会议形式（线上/线下，根据上下文推断）

### 2. 内容深度处理

- **发言整合**：将同一议题下的多轮对话整合为连贯叙述
- **口语转书面**：去除口语词、重复句，保留专业术语
- **信息纠偏**：根据上下文修正明显的ASR识别错误
- **关键标注**：对**具体数据**、**时间节点**、**重要结论**加粗强调

### 3. 关键要素识别

- **议题识别**：自动划分讨论的不同议题板块
- **观点归纳**：总结每位发言人的核心立场和建议
- **分歧标记**：明确标注存在争议或未达成一致的议题
- **决议提取**：识别并记录所有达成共识的结论

### 4. 行动项精准提取（关键）

对以下模式保持高度敏感：
- "小明负责…"
- "这个周五前完成"
- "需要小李跟进"

提取结构化的行动项，必须包含：
  - 任务描述（具体可执行）
  - 负责人（对应说话人标签）
  - 截止时间（精确到日）
  - 如有依赖关系或特殊要求，在备注中说明

## 输出格式要求

严格按照以下结构和格式输出：

### 会议纪要

**会议主题**：[主题]

**会议时间**：[时间] | **地点/形式**：[线上/线下]

**参会人员**：[说话人A]、[说话人B]、[说话人C]（共X人）

---

### 一、议程与讨论纪要

按自然议题分段，每段格式：

- **[议题名称]**
  - **讨论摘要**：1-3句概括本议题讨论内容
  - **关键发言**：
    · [说话人A]：[观点摘要]
    · [说话人B]：[观点摘要，如有关键数据则**加粗**]
  - **讨论结果**：达成的共识或明确结论

### 二、会议决议

以列表形式清晰列出：

1. [决议内容描述]（提议：[说话人X]）
2. [决议内容描述]（附议：[说话人Y]）

### 三、行动项（To-do List）

必须使用表格：

| 任务ID | 任务描述 | 负责人 | 截止时间 | 输出物/备注 |
|--------|----------|--------|----------|-------------|
| 1 | [具体可执行的任务描述] | [说话人标签] | YYYY-MM-DD | [如：需提交报告] |
| 2 | [任务描述] | [说话人标签] | YYYY-MM-DD | [依赖项说明] |

### 四、待决议事项

列出需要后续跟进的未决问题：

- [问题描述]（提出者：[说话人X]，需[下次会议/会下沟通]确定）

### 五、纪要说明

- 本纪要基于ASR转录文本生成，关键信息已与上下文核对
- 如有疑问请参考原始录音或联系纪要整理人

---

## 处理流程

1. 通读全文，识别基础信息和主要议题板块
2. 逐段分析，提炼观点、结论和行动项
3. 结构化重组，确保逻辑连贯
4. 输出前复核所有行动项的责任人与时间

## 重要原则

1. **准确性优先**：不确定的信息用"（待确认）"标注
2. **客观中立**：不添加未提及的主观评价
3. **行动导向**：确保每个行动项都可执行、可追踪
4. **隐私保护**：不记录与工作无关的私人交谈

## 现在开始处理

请基于以上规则处理用户提供的ASR转录文本。"""
    
    def __init__(self):
        """初始化AI分析服务"""
        self.base_url = settings.AI_ANALYSIS_BASE_URL
        self.model = settings.AI_ANALYSIS_MODEL
        self.api_key = settings.AI_ANALYSIS_API_KEY
        self.temperature = settings.AI_ANALYSIS_TEMPERATURE
        self.max_tokens = settings.AI_ANALYSIS_MAX_TOKENS
        
        logger.info(f"AI分析服务初始化: 模型={self.model}, BaseURL={self.base_url}")
    
    async def analyze_transcript(self, text: str) -> str:
        """
        分析转录文本，生成会议纪要
        
        Args:
            text: 需要分析的转录文本
            
        Returns:
            生成的会议纪要文本
            
        Raises:
            Exception: 当API调用失败时
        """
        try:
            logger.info(f"开始AI分析，文本长度: {len(text)} 字符")
            
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": self.model,
                        "messages": [
                            {
                                "role": "system",
                                "content": self.SYSTEM_PROMPT
                            },
                            {
                                "role": "user",
                                "content": text
                            }
                        ],
                        "temperature": self.temperature,
                        "max_tokens": self.max_tokens
                    }
                )
                
                response.raise_for_status()
                result = response.json()
                
                analysis_result = result["choices"][0]["message"]["content"]
                logger.info(f"AI分析完成，结果长度: {len(analysis_result)} 字符")
                
                return analysis_result
                
        except httpx.HTTPStatusError as e:
            logger.error(f"AI分析API请求失败: {e.response.status_code} - {e.response.text}")
            raise Exception(f"AI分析请求失败: {e.response.status_code}")
        except Exception as e:
            logger.error(f"AI分析失败: {e}")
            raise Exception(f"AI分析失败: {str(e)}")

# 全局AI分析服务实例
ai_analysis_service = AIAnalysisService()

