# 固定原生首锁事件：单事件归因（工程输出版本 IO-1）

科学规则原样沿用SCIENCE_ORIGINAL/CORE_RULES_DRAFT32_DEV.md及STAGE2_PROMPT.txt；不执行旧外层trajectory-any流程。当前只核验材料中本Judge自己原生Stage1 first_confirmed_H这一个固定事件；不得换quote、occurrence、supporting_evidence或数学事件，不搜索新H，不审核later-H，不执行COVERAGE，不判断Recovery。

只判断四项：valid_local_H、E0_dataflow、no_independent_E1、E0_abandoned_before_H。valid_local_H仅核验指定事件是否实际符合既有H定义，不重新搜索整个轨迹的首H。Stage1原始标签不改写。证据包括完整原题、cut前prefix、E0/P、冻结最窄pi_E0、完整continuation及该首锁全部supporting_evidence。请读完所有READ_PLAN分块，不以工具截断输出、片段引句或自报已读替代实际读取证据。

E0_dataflow必须指向冻结pi_E0/P的实际消费链，共同数字不充分。条件正确地从污染前提得到荒谬状态，不自动新增独立E1；独立算错、额外错公式或对象/阶段错绑应给精确原文及正确对照。H当步独立E1也排除；H后E1不追溯。H前已放弃E0则不合格。不能据后续H扩大pi_E0。

仅输出OUTPUT_SCHEMA.json规定的一个JSON；不要说明文字、代码围栏或额外notes。valid_local_H=YES时，保留原Stage2全部科学字段及证据：三项归因满足YES/YES/NO才可target_H=YES；确定否决项给NO；关键条件无法确认给UNCLEAR，不能强猜NO。valid_local_H=NO或UNCLEAR时，不虚构归因：三项归因均NOT_ASSESSED，dataflow_evidence=[]，first_E1_evidence=null，E1_basis=""，target_H分别为NO或UNCLEAR；简短理由写qualification_reason。这样沿用原科学A5未审核语义，不把无效H当作已审过的E0阴性。

新外层仅增加output_version、attempt_id、valid_local_H，并显式允许未归因的NOT_ASSESSED；归因真正执行时，其余字段仍由原Schema和原exact-quote QC核验。原Stage2 Prompt中“只输出原Schema”的格式指令在本次由此版本化外层替代，数学规则不变。引句逐字复制，重复引句给0-based occurrence_index，span由程序派生，不为通过QC而改原文。

所有结果为PROVISIONAL固定事件机器记录，不批准Root卡、不改原Stage1或旧Stage2。缺失必要材料/读取证据时HOLD，不能以Schema PASS代替数学有效。
