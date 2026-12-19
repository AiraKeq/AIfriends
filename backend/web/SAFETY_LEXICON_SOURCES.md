# 聊天安全词库来源与维护说明

`safety_lexicon.json` 只收**直接脏话、辱骂与人身攻击**，刻意不收政治、暴恐、色情、
地域/性别/种族/职业攻击、广告法和违法交易类词条。范围保持在这个程度，是为了让
闲聊里的正常词不被误拦，也避免把高风险词表带进本项目。

## 使用的数据源

| 来源 | 许可证 | 用在哪儿 |
| --- | --- | --- |
| [LDNOOBW/List-of-Dirty-Naughty-Obscene-and-Otherwise-Bad-Words](https://github.com/LDNOOBW/List-of-Dirty-Naughty-Obscene-and-Otherwise-Bad-Words)（`zh`） | CC BY 4.0 | 筛选后的简体脏话/辱骂词条，并入 `unsafe_phrases` |
| [coffee-and-fun/google-profanity-words](https://github.com/coffee-and-fun/google-profanity-words)（`data/zh.txt`） | MIT | 筛选后的多字脏话词条；单字和常见歧义词未收 |
| [pychen0918/bad-words-chinese](https://github.com/pychen0918/bad-words-chinese) | MIT | 繁体词条转为简体后筛选入词库 |
| [mozillazg/pinyin-data](https://github.com/mozillazg/pinyin-data) | MIT | 给 `chat_pinyin_table.py` 补充 `hun/yang/lang/gui/er/bian/tai/xia/san/lan/dong/xi/le` 音节（无声调，`ü` 记作 `v`） |
| [fxsjy/jieba](https://github.com/fxsjy/jieba) 的 `dict.txt` | MIT | 只用于离线检查新谐音规则会不会撞上常见词，不随仓库分发 |

主要新增词条（同一词可能出现在多个来源）：

- LDNOOBW：下三烂、下贱、杂种、贱人、贱货、婊子、婊子养的、白痴、王八蛋、狗狼养的、龟儿子、干你娘。
- Google Profanity Words：混蛋、王八蛋、贱人、婊子、蠢货、死变态、狗娘养的、龟儿子、去死。
- bad-words-chinese：混蛋、浑蛋、混账/混帐、杂种、贱人、贱种、婊子、下贱、犯贱、白痴、操他妈、干你娘、狗日的（源词条“狗日”）。
- 项目自行补充：狗东西、畜生。

说明：

- LDNOOBW 的原文是英文项目名加多语言列表；这里只摘取 `zh` 文件中的简体词条，删除了所有
  涉性、涉政、涉暴力和过于宽泛的条目，并把选中的词条合并进本项目自己的 JSON。词条的
  去重、简繁归一和筛选发生在合并时。
- Google Profanity Words 与 bad-words-chinese 同样只选择了多字、指向明确的辱骂/脏话；
  bad-words-chinese 的繁体写法按常用简体对应转写后入库。
- `homophone_strong_rules` 是从这些多音节脏话整理出的强谐音规则；少于三音节的谐音词
  不直接按拼音放行，只在确有辱骂判断语境时命中（判断逻辑在 `chat_safety.py`，由项目自行编写）。

## 考虑过但未采用

- `konsheng/Sensitive-lexicon`（MIT）与 `houbb/sensitive-word-data`（Apache-2.0）：
  词量很大，但混有政治、暴恐、色情、广告、违法交易等大量类别，不适合“不要太敏感”的目标。
- `fight41love/funNLP`、`royal12646/Chinese-offensive-language-detect`、
  `HHHHoly1219/Profanity-Filter`：没有可依赖的许可证，或需要模型/语料运行时才能用。
- `viddexa/safetext`（MIT）：它的中文词表与 LDNOOBW 高度重叠且包含大量涉性词，没有直接采用。
- `ToxiCloakCN`、`C2TU`、`COLDataset` 等研究数据集：是句子/评测集而不是纯词库，且部分
  没有许可证；没有复制其中的文本进仓库。
- B 站上关于敏感词 DFA、谐音过滤的视频（如《如何实现敏感词过滤？》BV1d61GBkE2C）只提供了
  算法思路，没有可复用的授权词库，因此没有直接采用其中的内容。

## 许可证说明

- LDNOOBW 词表按 CC BY 4.0 使用（<https://creativecommons.org/licenses/by/4.0/>），
  本文件保留来源与修改说明。
- Google Profanity Words（MIT，Copyright (c) Robert James Gabriel / Coffee & Fun LLC）、
  bad-words-chinese（MIT，Copyright (c) 2016 Peiyu Chen）、
  pinyin-data（MIT，Copyright (c) 2016 mozillazg）、
  jieba（MIT，Copyright (c) 2013 Sun Junyi）的版权与许可声明见各自仓库的 LICENSE。
- 本次没有引入新的 Python/Node 运行时依赖，也没有复制这些仓库的代码。
