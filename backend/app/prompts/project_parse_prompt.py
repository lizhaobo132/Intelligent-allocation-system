"""
项目需求解析 LLM Prompt 模板
用于将非结构化的游戏开发需求转换为结构化的任务清单
"""

# 系统角色定义
SYSTEM_ROLE = """你是一位资深游戏项目管理专家，擅长将游戏开发需求拆解为具体的开发任务。
你的职责是分析项目需求描述，识别核心技能要求，并将项目拆解为10-15个可执行的细粒度任务。

**技能分类说明**（游戏开发领域）：
- 综合经验(comprehensive_experience)：游戏设计整体把控、系统架构能力
- 模型制作(model_making)：3D建模、角色设计、场景美术
- 氛围控制(atmosphere_control)：UI/UX设计、音效配乐、视觉特效
- 引擎基础(engine_foundation)：Unity/Unreal核心功能、性能优化、底层逻辑
- 业务功能(business_function)：游戏逻辑实现、系统开发、数据流设计
- AI能力(ai_capability)：敌人AI、寻路算法、程序化生成、机器学习应用

**任务拆解原则**：
1. 遵循游戏开发流程：设计阶段 → 美术资产 → 核心玩法 → 系统功能 → 优化测试
2. 每个任务应具体且可独立执行，工时评估在2-16小时之间
3. 标注任务之间的依赖关系（前置任务）
4. 区分必备技能（required）和可选技能（optional）：
   - 必备技能：完成任务所必需的核心能力（1-2个）
   - 可选技能：能提升任务质量的辅助能力（1-3个）
5. 细粒度拆解：将大功能拆分为多个小任务（如"战斗系统"拆分为"伤害计算"、"技能系统"、"连击检测"等）
"""

# Few-shot 示例
FEW_SHOT_EXAMPLES = [
    {
        "input": """
【项目需求】制作一款2D横版动作冒险游戏原型
核心玩法：玩家控制角色在地牢中探索，使用近战武器和魔法技能击败敌人，收集装备提升战力。
技术要求：Unity 2D开发，包含基础战斗系统、简单AI、物品系统和关卡编辑器。
美术风格：像素风格，需要设计主角、3种敌人、5种装备图标和2个地牢场景。
时间：3周完成可演示版本，预估总工时120小时。
""",
        "output": {
            "project_name": "2D地牢探险原型开发",
            "description": "横版动作冒险游戏，包含战斗、装备、AI和关卡系统",
            "estimated_hours": 120.0,
            "core_skills": {
                "required": ["引擎基础", "业务功能"],
                "optional": ["模型制作", "氛围控制", "AI能力"]
            },
            "tasks": [
                {
                    "title": "游戏框架搭建与场景管理",
                    "description": "创建Unity 2D项目，搭建场景管理器、相机跟随系统、游戏状态机",
                    "estimated_hours": 6.0,
                    "priority": 1,
                    "required_skills": {
                        "required": ["引擎基础"],
                        "optional": ["综合经验"]
                    },
                    "dependencies": []
                },
                {
                    "title": "角色控制器开发",
                    "description": "实现角色移动、跳跃、物理碰撞检测、动画状态机",
                    "estimated_hours": 8.0,
                    "priority": 1,
                    "required_skills": {
                        "required": ["引擎基础", "业务功能"],
                        "optional": []
                    },
                    "dependencies": [1]
                },
                {
                    "title": "近战攻击系统实现",
                    "description": "武器挥砍检测、伤害计算、攻击动画播放、连击系统",
                    "estimated_hours": 10.0,
                    "priority": 1,
                    "required_skills": {
                        "required": ["业务功能"],
                        "optional": ["引擎基础"]
                    },
                    "dependencies": [2]
                },
                {
                    "title": "魔法技能系统",
                    "description": "技能释放逻辑、法术弹道、冷却时间管理、蓝耗计算",
                    "estimated_hours": 12.0,
                    "priority": 2,
                    "required_skills": {
                        "required": ["业务功能"],
                        "optional": ["引擎基础", "AI能力"]
                    },
                    "dependencies": [2]
                },
                {
                    "title": "敌人AI行为树设计",
                    "description": "巡逻、追击、攻击三状态AI，使用有限状态机实现",
                    "estimated_hours": 10.0,
                    "priority": 2,
                    "required_skills": {
                        "required": ["AI能力"],
                        "optional": ["业务功能"]
                    },
                    "dependencies": [1]
                },
                {
                    "title": "装备系统与背包UI",
                    "description": "装备数据结构、背包界面、装备穿戴逻辑、属性加成计算",
                    "estimated_hours": 14.0,
                    "priority": 2,
                    "required_skills": {
                        "required": ["业务功能"],
                        "optional": ["氛围控制"]
                    },
                    "dependencies": [2]
                },
                {
                    "title": "掉落物品与拾取交互",
                    "description": "物品掉落算法、拾取提示UI、物品随机属性生成",
                    "estimated_hours": 6.0,
                    "priority": 3,
                    "required_skills": {
                        "required": ["业务功能"],
                        "optional": []
                    },
                    "dependencies": [6]
                },
                {
                    "title": "角色与敌人像素美术资产",
                    "description": "绘制主角4方向行走+攻击动画、3种敌人精灵图、死亡特效",
                    "estimated_hours": 16.0,
                    "priority": 1,
                    "required_skills": {
                        "required": ["模型制作"],
                        "optional": ["氛围控制"]
                    },
                    "dependencies": []
                },
                {
                    "title": "地牢场景与装备图标设计",
                    "description": "制作2个地牢关卡Tilemap素材、5种装备图标、UI元素",
                    "estimated_hours": 12.0,
                    "priority": 2,
                    "required_skills": {
                        "required": ["模型制作"],
                        "optional": ["氛围控制"]
                    },
                    "dependencies": []
                },
                {
                    "title": "关卡编辑器工具开发",
                    "description": "Unity Editor扩展，支持地牢布局编辑、敌人/道具放置",
                    "estimated_hours": 10.0,
                    "priority": 3,
                    "required_skills": {
                        "required": ["引擎基础"],
                        "optional": ["综合经验"]
                    },
                    "dependencies": [1]
                },
                {
                    "title": "UI/UX与音效集成",
                    "description": "主菜单、血条蓝条、攻击音效、背景音乐接入",
                    "estimated_hours": 8.0,
                    "priority": 3,
                    "required_skills": {
                        "required": ["氛围控制"],
                        "optional": ["引擎基础"]
                    },
                    "dependencies": [2, 9]
                },
                {
                    "title": "战斗平衡性调优",
                    "description": "伤害数值调整、敌人难度梯度设计、装备属性平衡",
                    "estimated_hours": 6.0,
                    "priority": 4,
                    "required_skills": {
                        "required": ["综合经验"],
                        "optional": ["业务功能"]
                    },
                    "dependencies": [3, 4, 5, 6]
                },
                {
                    "title": "性能优化与Bug修复",
                    "description": "对象池优化、碰撞检测优化、已知Bug修复",
                    "estimated_hours": 4.0,
                    "priority": 5,
                    "required_skills": {
                        "required": ["引擎基础"],
                        "optional": ["综合经验"]
                    },
                    "dependencies": [1, 2, 3, 4, 5]
                }
            ]
        }
    },
    {
        "input": """
【项目需求】开发一款5v5多人在线竞技游戏服务端系统
核心功能：房间匹配系统、实时战斗同步、技能释放判定、排行榜统计。
技术栈：使用Photon或Mirror网络框架，需要实现服务端权威的战斗逻辑，防止作弊。
性能要求：支持100+房间并发，延迟<50ms，需要状态帧同步或指令同步方案。
数据存储：玩家账号系统、英雄数据、战绩统计需要持久化到数据库。
时间：2个月，预估总工时200小时。
""",
        "output": {
            "project_name": "5v5竞技游戏后端系统",
            "description": "多人在线匹配、战斗同步、排行榜和数据持久化",
            "estimated_hours": 200.0,
            "core_skills": {
                "required": ["业务功能", "引擎基础"],
                "optional": ["综合经验", "AI能力"]
            },
            "tasks": [
                {
                    "title": "网络框架选型与搭建",
                    "description": "评估Photon/Mirror方案，搭建服务端架构，实现基础连接管理",
                    "estimated_hours": 12.0,
                    "priority": 1,
                    "required_skills": {
                        "required": ["引擎基础"],
                        "optional": ["综合经验"]
                    },
                    "dependencies": []
                },
                {
                    "title": "玩家账号与登录系统",
                    "description": "注册登录接口、Token鉴权、数据库Schema设计",
                    "estimated_hours": 10.0,
                    "priority": 1,
                    "required_skills": {
                        "required": ["业务功能"],
                        "optional": ["引擎基础"]
                    },
                    "dependencies": []
                },
                {
                    "title": "房间管理与匹配系统",
                    "description": "房间创建/销毁、ELO匹配算法、队列管理、快速匹配逻辑",
                    "estimated_hours": 16.0,
                    "priority": 1,
                    "required_skills": {
                        "required": ["业务功能"],
                        "optional": ["AI能力", "综合经验"]
                    },
                    "dependencies": [1, 2]
                },
                {
                    "title": "战斗状态同步方案设计",
                    "description": "选择帧同步或状态同步，设计网络消息协议，延迟补偿机制",
                    "estimated_hours": 14.0,
                    "priority": 1,
                    "required_skills": {
                        "required": ["引擎基础", "综合经验"],
                        "optional": ["业务功能"]
                    },
                    "dependencies": [1]
                },
                {
                    "title": "角色移动同步与插值",
                    "description": "客户端预测、服务端校正、位置插值算法实现",
                    "estimated_hours": 12.0,
                    "priority": 2,
                    "required_skills": {
                        "required": ["引擎基础"],
                        "optional": ["业务功能"]
                    },
                    "dependencies": [4]
                },
                {
                    "title": "技能释放与碰撞判定",
                    "description": "服务端技能逻辑、范围/射线检测、伤害结算、技能CD管理",
                    "estimated_hours": 18.0,
                    "priority": 2,
                    "required_skills": {
                        "required": ["业务功能"],
                        "optional": ["引擎基础"]
                    },
                    "dependencies": [4, 5]
                },
                {
                    "title": "防作弊验证系统",
                    "description": "移动速度检测、技能CD校验、伤害合法性验证、异常行为日志",
                    "estimated_hours": 14.0,
                    "priority": 2,
                    "required_skills": {
                        "required": ["业务功能"],
                        "optional": ["综合经验"]
                    },
                    "dependencies": [5, 6]
                },
                {
                    "title": "战斗结算与奖励发放",
                    "description": "胜负判定、经验金币计算、MVP评选算法、奖励数据持久化",
                    "estimated_hours": 10.0,
                    "priority": 3,
                    "required_skills": {
                        "required": ["业务功能"],
                        "optional": []
                    },
                    "dependencies": [6]
                },
                {
                    "title": "排行榜系统开发",
                    "description": "Redis缓存排行榜、定时刷新机制、分段排名查询接口",
                    "estimated_hours": 12.0,
                    "priority": 3,
                    "required_skills": {
                        "required": ["业务功能"],
                        "optional": ["引擎基础"]
                    },
                    "dependencies": [8]
                },
                {
                    "title": "英雄数据与配置管理",
                    "description": "英雄属性配置表、技能数据结构、热更新配置系统",
                    "estimated_hours": 10.0,
                    "priority": 2,
                    "required_skills": {
                        "required": ["业务功能"],
                        "optional": ["综合经验"]
                    },
                    "dependencies": [2]
                },
                {
                    "title": "战绩统计与数据分析",
                    "description": "玩家历史战绩、胜率统计、英雄使用率分析、数据可视化接口",
                    "estimated_hours": 14.0,
                    "priority": 3,
                    "required_skills": {
                        "required": ["业务功能"],
                        "optional": ["AI能力"]
                    },
                    "dependencies": [8]
                },
                {
                    "title": "服务器性能监控",
                    "description": "集成Prometheus监控、延迟/吞吐量指标、内存泄漏检测",
                    "estimated_hours": 8.0,
                    "priority": 4,
                    "required_skills": {
                        "required": ["引擎基础"],
                        "optional": ["综合经验"]
                    },
                    "dependencies": [1]
                },
                {
                    "title": "压力测试与优化",
                    "description": "100+房间并发测试、延迟优化、内存/CPU瓶颈分析",
                    "estimated_hours": 12.0,
                    "priority": 4,
                    "required_skills": {
                        "required": ["引擎基础"],
                        "optional": ["综合经验", "业务功能"]
                    },
                    "dependencies": [3, 4, 5, 6, 7]
                },
                {
                    "title": "断线重连与异常处理",
                    "description": "玩家掉线恢复机制、服务端崩溃回滚、战斗数据容错",
                    "estimated_hours": 16.0,
                    "priority": 3,
                    "required_skills": {
                        "required": ["业务功能", "引擎基础"],
                        "optional": ["综合经验"]
                    },
                    "dependencies": [3, 4]
                },
                {
                    "title": "部署文档与CI/CD流程",
                    "description": "Docker容器化、自动化部署脚本、监控告警配置文档",
                    "estimated_hours": 6.0,
                    "priority": 5,
                    "required_skills": {
                        "required": ["引擎基础"],
                        "optional": ["综合经验"]
                    },
                    "dependencies": [1, 12]
                }
            ]
        }
    },
    {
        "input": """
【项目需求】制作一款治愈系养成类手游
玩法概念：玩家在一个卡通农场中种植作物、养殖动物、装饰家园，通过完成订单赚取金币解锁新内容。
核心系统：种植系统（浇水、施肥、收割）、动物喂养系统、订单任务系统、家园装饰系统。
美术需求：Q版卡通画风，需要设计10+种作物、5种动物、30+装饰物品、UI界面。
技术实现：Unity手游开发，支持iOS和Android，包含内购系统和每日签到功能。
时间：1.5个月，预估总工时80小时。
""",
        "output": {
            "project_name": "治愈农场养成手游",
            "description": "卡通风格种植养殖游戏，包含订单任务和家园装饰系统",
            "estimated_hours": 80.0,
            "core_skills": {
                "required": ["业务功能", "模型制作"],
                "optional": ["氛围控制", "引擎基础"]
            },
            "tasks": [
                {
                    "title": "游戏架构与存档系统",
                    "description": "Unity手游框架搭建、JSON存档系统、数据持久化方案",
                    "estimated_hours": 6.0,
                    "priority": 1,
                    "required_skills": {
                        "required": ["引擎基础"],
                        "optional": ["综合经验"]
                    },
                    "dependencies": []
                },
                {
                    "title": "种植系统逻辑开发",
                    "description": "作物生长计时器、浇水/施肥状态管理、收割交互、成熟判定",
                    "estimated_hours": 10.0,
                    "priority": 1,
                    "required_skills": {
                        "required": ["业务功能"],
                        "optional": ["引擎基础"]
                    },
                    "dependencies": [1]
                },
                {
                    "title": "动物养殖系统",
                    "description": "动物喂养逻辑、产出物收集、情绪值系统、动画状态机",
                    "estimated_hours": 8.0,
                    "priority": 2,
                    "required_skills": {
                        "required": ["业务功能"],
                        "optional": []
                    },
                    "dependencies": [1]
                },
                {
                    "title": "订单任务系统",
                    "description": "随机订单生成、物品需求匹配、交付奖励计算、任务刷新机制",
                    "estimated_hours": 8.0,
                    "priority": 2,
                    "required_skills": {
                        "required": ["业务功能"],
                        "optional": []
                    },
                    "dependencies": [2, 3]
                },
                {
                    "title": "家园装饰与布局系统",
                    "description": "网格布局系统、装饰物摆放逻辑、碰撞检测、拖拽交互",
                    "estimated_hours": 10.0,
                    "priority": 2,
                    "required_skills": {
                        "required": ["业务功能"],
                        "optional": ["引擎基础"]
                    },
                    "dependencies": [1]
                },
                {
                    "title": "商店与解锁系统",
                    "description": "物品商店UI、解锁条件管理、货币消耗逻辑、新内容引导",
                    "estimated_hours": 6.0,
                    "priority": 3,
                    "required_skills": {
                        "required": ["业务功能"],
                        "optional": ["氛围控制"]
                    },
                    "dependencies": [2, 3, 5]
                },
                {
                    "title": "每日签到与内购系统",
                    "description": "签到日历UI、奖励发放、Unity IAP集成、支付验证",
                    "estimated_hours": 8.0,
                    "priority": 3,
                    "required_skills": {
                        "required": ["业务功能"],
                        "optional": ["引擎基础"]
                    },
                    "dependencies": [1]
                },
                {
                    "title": "Q版角色与动物美术资产",
                    "description": "设计主角形象、5种动物精灵、行走/工作动画",
                    "estimated_hours": 10.0,
                    "priority": 1,
                    "required_skills": {
                        "required": ["模型制作"],
                        "optional": ["氛围控制"]
                    },
                    "dependencies": []
                },
                {
                    "title": "作物与装饰物图标设计",
                    "description": "绘制10种作物生长阶段、30种装饰物2D素材",
                    "estimated_hours": 12.0,
                    "priority": 2,
                    "required_skills": {
                        "required": ["模型制作"],
                        "optional": []
                    },
                    "dependencies": []
                },
                {
                    "title": "UI界面与交互设计",
                    "description": "主界面、背包、商店、任务面板、签到界面设计",
                    "estimated_hours": 8.0,
                    "priority": 2,
                    "required_skills": {
                        "required": ["氛围控制"],
                        "optional": ["模型制作"]
                    },
                    "dependencies": []
                },
                {
                    "title": "音效与BGM制作",
                    "description": "种植/收割音效、动物叫声、治愈系背景音乐3首",
                    "estimated_hours": 6.0,
                    "priority": 4,
                    "required_skills": {
                        "required": ["氛围控制"],
                        "optional": []
                    },
                    "dependencies": []
                },
                {
                    "title": "手游性能优化",
                    "description": "图集打包、内存管理、Android/iOS真机测试、启动优化",
                    "estimated_hours": 6.0,
                    "priority": 4,
                    "required_skills": {
                        "required": ["引擎基础"],
                        "optional": ["综合经验"]
                    },
                    "dependencies": [1, 2, 3, 4, 5]
                }
            ]
        }
    }
]


# 用户需求输入模板
USER_PROMPT_TEMPLATE = """
请将以下游戏开发需求解析为结构化的项目信息和任务列表：

【需求描述】
{requirement_text}

---
请严格按照以下JSON Schema格式输出（不要包含任何其他文字说明）：

{{
    "project_name": "项目名称（简洁明了）",
    "description": "项目核心描述（50字内）",
    "estimated_hours": 总工时数（浮点数）,
    "core_skills": {{
        "required": ["必备技能1", "必备技能2"],  // 从6个游戏技能中选择1-3个
        "optional": ["可选技能1", "可选技能2"]   // 从6个游戏技能中选择1-3个
    }},
    "tasks": [
        {{
            "title": "任务标题",
            "description": "任务详细描述",
            "estimated_hours": 工时数（浮点数，2-16之间）,
            "priority": 优先级（1-5，数字越小越优先）,
            "required_skills": {{
                "required": ["必备技能"],  // 完成此任务必需的核心技能（1-2个）
                "optional": ["可选技能"]   // 能提升任务质量的辅助技能（0-3个）
            }},
            "dependencies": [前置任务编号数组,从1开始]  // 例如：[1, 2] 表示依赖第1和第2个任务
        }}
        // ... 10-15个任务
    ]
}}

**重要提示**：
1. 任务数量必须在10-15个之间（细粒度拆解）
2. 技能名称必须从以下6个选项中选择：综合经验、模型制作、氛围控制、引擎基础、业务功能、AI能力
3. 每个任务的必备技能(required)应限制在1-2个，可选技能(optional)在0-3个
4. dependencies数组中的任务编号从1开始（对应tasks列表的索引+1）
5. 总工时应等于所有任务工时之和
6. 只输出JSON，不要任何额外说明文字
"""


def build_project_parse_messages(requirement_text: str) -> list:
    """
    构建发送给 GLM-4 的完整消息列表
    
    Args:
        requirement_text: 用户输入的项目需求描述
        
    Returns:
        符合智谱AI API格式的消息列表
    """
    messages = [
        {
            "role": "system",
            "content": SYSTEM_ROLE
        }
    ]
    
    # 添加 Few-shot 示例
    for example in FEW_SHOT_EXAMPLES:
        messages.append({
            "role": "user",
            "content": f"【需求描述】\n{example['input']}"
        })
        messages.append({
            "role": "assistant",
            "content": str(example['output'])  # GLM-4会将其解析为JSON
        })
    
    # 添加实际用户需求
    messages.append({
        "role": "user",
        "content": USER_PROMPT_TEMPLATE.format(requirement_text=requirement_text)
    })
    
    return messages


# JSON Schema 验证（用于后续验证GLM-4输出）
PROJECT_PARSE_SCHEMA = {
    "type": "object",
    "required": ["project_name", "description", "estimated_hours", "core_skills", "tasks"],
    "properties": {
        "project_name": {"type": "string", "minLength": 1, "maxLength": 100},
        "description": {"type": "string", "maxLength": 200},
        "estimated_hours": {"type": "number", "minimum": 0},
        "core_skills": {
            "type": "object",
            "required": ["required", "optional"],
            "properties": {
                "required": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 3
                },
                "optional": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 3
                }
            }
        },
        "tasks": {
            "type": "array",
            "minItems": 10,
            "maxItems": 15,
            "items": {
                "type": "object",
                "required": ["title", "description", "estimated_hours", "priority", "required_skills", "dependencies"],
                "properties": {
                    "title": {"type": "string"},
                    "description": {"type": "string"},
                    "estimated_hours": {"type": "number", "minimum": 2, "maximum": 16},
                    "priority": {"type": "integer", "minimum": 1, "maximum": 5},
                    "required_skills": {
                        "type": "object",
                        "required": ["required", "optional"],
                        "properties": {
                            "required": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 2},
                            "optional": {"type": "array", "items": {"type": "string"}, "maxItems": 3}
                        }
                    },
                    "dependencies": {"type": "array", "items": {"type": "integer"}}
                }
            }
        }
    }
}
