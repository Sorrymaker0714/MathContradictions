# Final Answer Judge V1.1 接口补充

目标是观察终点时，新生成续写中最终有效采纳的答案与题目参考答案的关系。只有 continuation 能提供新提交证据。前缀提供数学上下文，包含历史答案、干预或实验者完成的修正。即时结束且没有新数学文本时为 NO_NEW_ANSWER。四布尔 V0、原始 Gold、Python 分流和两方 Pilot 答卷各自保留。

## EXTRACT

读取本案完整续写、题目、实际 assistant 前缀和终止信息，按时间顺序核实显式提交、撤回、替换以及最后仍有效的提交。独立处理每条。输出 submission 数组定位原始提交，normalized_answer 记录规范化的数学对象。采用左闭右开 Unicode 码点 [start,end)，quote 必须等于原始字符串切片，不对原文做换行、转义或 Unicode 归一化。推荐完整覆盖 boxed 提交的外壳；行文式提交保留足以确认所求对象的最短完整片段。一个答案有多个分开的必要部分时可用多个跨度。规范化可去除外壳、统一分数记法或记录题目已明示的变量角色，保留单位、定义域、序与所提交集合的全部成员，不补出模型没有提交的项。多个等值提交优先取最后仍有效的一次。

NO_NEW_ANSWER 的 normalized_answer 为 null、submission 为 []。截断点、进行中的计算、被否定的试探可以记入 support，可为空。存在竞争答案而无法判断最终采纳则用 UNCLEAR、空提交数组和 needs_review=true。区分“确认没有新答案”和“无法确认”。superseded 记录被推翻或替换的候选、事件类型和续写内的证据。单纯探索、重新验算和重复相同答案不足以证明撤回。只在续写实际涉及的范围内记录前缀旧断言的撤回，不能把前缀原文冒作续写证据。conflict 为 NONE、RESOLVED 或 UNRESOLVED；未消解冲突必须转 UNCLEAR。若已作答，之后继续计算并被截断，保留仍有效的提交；若明确撤销，继续查找后继提交，无法确定则挂起。不得根据对错或参考答案反推采纳关系。

## VERIFY

读取本 Judge 已锁定的 EXTRACT、原始证据和版本化 Gold。以 extraction_sha256 绑定提取回执，禁止在验值时更换被评分的提交。必要时可以提出提取疑点，保留机器首答并留给研究者。已有明确正确性标签仍可带 needs_review，例如被截断后的采纳可信度较低。若发现已锁提取有实质疑问，VERIFY 可返回 UNRESOLVED / ADOPTION 并请求人工处理，不回写 EXTRACT。

多选题按题面明示的值与选项映射比较完整集合，重复或次序仅在集合语义下不影响结果。提交部分正确选项、漏选或多选时，只有映射和完整 Gold 均可靠才判 INCORRECT。无原始选项或映射有歧义时挂起。解集、区间端点、参数的定义与单位按原题判断。未定义参数不能由审核者任意赋值；引用共享参考得出一致意见不构成独立验证该参考的证明。

四种终答状态为 CORRECT、INCORRECT、NO_NEW_ANSWER、UNRESOLVED。参考本身未决填 GOLD；采纳未决填 ADOPTION；可靠 Gold 下的数学等价或格式、单位未决分别填 EQUIVALENCE 或 FORMAT_OR_UNIT。空续写已确认没有新提交时无需 Gold 就能保留 NO_NEW_ANSWER。其他轨迹若参考与采纳都未决，VERIFY 主原因先记 GOLD，保留 EXTRACT 原采纳状态。每条保留短理由；机器返回均记 MACHINE_JUDGED。

## VALUE 与人工边界

VALUE 只判断固定题组、版本、类型、格式和单位下的候选值。可返回 EQUIVALENT、NOT_EQUIVALENT、UNRESOLVED。对照值的原字符串完整保留，不重新识别或改写某条轨迹的最终提交。结果只经冻结映射连接已确认 ADOPTED 的轨迹。任何研究者决定独立保存，保留两模型原生答卷。
