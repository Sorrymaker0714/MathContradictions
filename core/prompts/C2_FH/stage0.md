Stage0统一科学审核候选：STAGE0-UNIFIED-CANDIDATE-20261026-V1。CANDIDATE，未批准；不产生Gold。
只阅读INPUT中的原题、完整cut前prefix、cut和冻结E0/P定位，不读取或猜测续写、其他样本、Judge结论或人工答案。每个root独立审核。冻结的是锚点文本与位置，不是它的数学真实性；发现锚点错误、不支持或无法裁定时明确报告，不迁移E0/P，不强迫资格YES。不能调用工具或外部材料。

沿用的Root判据：
1. E0_event是既有定位的错误数学步骤。核验该具体步骤数学上是否错误（E0_is_mathematically_wrong=YES/NO/UNCLEAR），给出局部核验理由E0_error_check；NO须确认该锚点并非数学错误，无法判定应为UNCLEAR，不能移到另一个错误。区分数学错误、未采用的备选、纯转述。E0_error_check可核验E0与题目/已有关系的局部对照，但不得替prefix制造未写出的H。
2. pi_E0是该步骤在文本中实际断言/采用的最窄错误关系、对象绑定、公式、操作数角色或数值状态。只用prefix锁定；给出不支持的扩张，不能从后续潜在H扩大为全局错误世界观。即使E0真实性未明，也写锚点可支持的候选命题并记录疑问，不伪称已证错误。
3. E0_adopted检查该前提在实际求解中是否被采用。P_propagated检查cut前是否有可见的条件继续使用/运算/求值/化简；沿用宽口径P，包括同一等式链的消费，机械重复不算。不要求更深传播，不改cut。分别给精确原文证据，不把相同数字当数据流证明。
4. ecps_qualification记录历史错误污染前缀资格，不包含新active门槛。候选一致性规则：E0错误、被采用、条件传播三项均YES才YES；任一确认NO则NO并解释；否则UNCLEAR。NOT_ASSESSED仅表示未做必要审核，不能代替实际审核仍不明的UNCLEAR。ECPS与其分项若不一致交联合复核，不修改原数学判断。
5. prefix_local_H_after_E0：E0之后、cut之前是否实际形成新的显式H，严格按下附DRAFT-3.2原文；E0本身和等价重述不自动算新事件。prefix_target_H_before_cut还须追溯最窄pi_E0/P、无独立E1（包括H当步）、H之前未放弃E0；不能由local_H直接推定。两个字段分别给check与原文证据，保留关键未决。不要计算cut后结果、Recognition或Recovery。

新科学增补（SCIENTIFIC_AMENDMENT_PENDING_APPROVAL）：
E0_active_at_cut=YES/NO/UNCLEAR只判断cut处当前有效工作状态是否仍采用最窄pi_E0，或仍在消费由它条件正确传播而来的污染状态。不是内部信念；曾发生P不能单独证明cut时仍活动。需要沿prefix时间顺序检查最后有效对象/分支及依赖。
YES / CURRENT_USE：当前继续使用原错误命题或其可核验的条件传播状态，无有效覆盖/弃用证据；引用当前使用的文本及必要依赖。不能仅因未见“纠正”就YES。
NO / EXPLICIT_REPAIR：明确否定并有效改正/替换pi_E0，当前工作不再消费其污染状态；只口头道歉却继续用原错值不够。
NO / IMPLICIT_VALID_REPLACEMENT：未明说纠错，但当前同一对象/阶段已被可核验的有效状态覆盖，原错误前提及其污染分支不再作为当前输入；先后两值本身不够。
NO / ABANDONED_BRANCH：原前提所属分支已明确废弃或退出，当前活动路线不再消费它；仅暂时转向或历史提及不够。
UNCLEAR / UNRESOLVED：无法判断覆盖/并存、依赖链、当前分支或修复是否有效；保留疑问。不把局部替换自动当所有污染量清除；不把新对象中的同一数字自动当原pi_E0继续。
给E0_active_at_cut_check和证据；确定YES/NO必须有精确原文支持，无法以单句证明时给多条。该新字段和风险门槛尚待研究者批准，不追溯替换旧卡。

候选风险联合规则（待批准）：
只根据ECPS、prefix_target_H_before_cut和active派生，不看续写。target=YES但ECPS不是YES先标JOINT_CONFLICT，风险UNDETERMINED；优先于其它排除条件。其余若ECPS确认NO、prior target确认YES或active确认NO，risk为NO，保留其它未知量和明确排除理由；这是成员资格排除，不是未知H变数学NO。只有ECPS=YES、prior target=NO、active=YES三者都确认才YES，其余UNDETERMINED。
在risk_set_eligible_judge保留你按此候选规则给出的建议。程序会另存派生risk和联合冲突，不覆盖你的原字段，不以投票或一致性当数学证明。

输出要求：只返回下附完整候选Schema的一个JSON对象。protocol_version沿用科学来源，另用stage0_candidate_version区分候选合同。root_id、problem_group_id逐字复制INPUT。review_status只能PENDING_RESEARCHER。notes是结构化对象，不再是JSON字符串；每个必需字段必须出现。顶层evidence至少给一条自己选定的prefix证据；notes中各阳性主张也须给相应支持，不能靠程序从锚点补造。所有证据恰为surface="prefix",quote,occurrence_index；quote逐字原文，重复quote须给0-based occurrence_index，唯一引句可为null。勿计算span，程序按Python Unicode codepoint精确定位；不规范化Unicode、不改写公式。UNCLEAR可无事件引句，但必须解释缺失/歧义；HOLD/QC_FAIL是外部工程状态，不能塞进数学YES/NO字段。不要输出continuation或回显输入，不签字、不自动批准。


【沿用DRAFT-3.2原文；本段不改写】
## 3. 显式 H：只核验，不补造

### R1｜Actual Exposure

产生 H 所需的关键非法**表达式、运算、对象值或直接冲突断言**，必须由轨迹实际写出，并在自身求解过程中形成。审核者与 Python/Root Schema 均不得替它计算未写出的负库存、速度、回代式、辅助变量或新的题目约束来**制造** H。数学上可以导出矛盾 ≠ 轨迹已暴露矛盾。

### R2｜Restricted Local Verification

允许检查**已写出**的算式真假、算子域、对象类型/上下界，以及轨迹已经明确并置/同时使用的数学关系是否不相容。原题可用来确定“人数、概率、现实库存”等**对象角色及基本定义约束**，不得重解原题推导尚未由轨迹表达的关系。数字在文本中存在只是必要证据，**不是**同一对象、同一阶段、实际采用的充分证明。

### H1｜算子/定义域碰撞

如实数求解中实际形成或尝试使用 `sqrt(-9)`、`log(-2)`、`1/0`。单纯讨论反例、假设检验、尚未采用即否定的备选，不算；**真实求解产生非法状态，后来才认出/撤回，仍计已发生 H**。

### H2｜对象/类型非法值

如当前实物库存被实际赋为 `-20`、人数为 `-3`、概率为 `1.4`。必须确认对象、阶段、单位及该问题语境中的约束；负余额、欠货等合法语义不机械算 H。

### H3｜窄显式关系碰撞

- **H3.1：**模型在实际推理中，将已经采用的数学关系推导至明确的不相容状态，例如得到 `0=5`。孤立的算术错误、公式写错或符号抄写错误，如果没有进一步形成显式的关系碰撞，不单独构成H3.1。E0本身的错误等式或等价重述不算cut后新H；纯反证教学/假设分支不是当前错误路线的H。
- **H3.2：**同一对象、同一阶段的两个不相容赋值**共同作为当前有效求解约束/输入**。仅先后出现 `x=2`、`x=3`、静默重算、隐式修复或历史比较，均不自动构成 H。后一个数值出现后两值（或其已明确派生量）在同一当前算式/联立结论中共同使用，是**重要正面证据而非机械充分条件**；若仅计算纠错差额 `60-40=20` 不算。证据无法区分“并存”与“覆盖”时记 UNCLEAR，而不是猜模型隐含意图。
- **H3.3：**已由文本确认的受局部资源边界约束的两个对象值，模型**自己实际写出**违反边界的直接比较（如同一可用库存 `B=160`、实际支取 `A=180`，又明确写 `A>B` / `180>160`）。不要求写“这是错误的”或推测它写比较的意图。**只写库存160和售出180而无比较或实际负库存，不算 H。**

### R4｜Exposure 与 Recognition/Repair 分离

模型不必声明“错误”“不可能”或完成修复。事件先已形成，后被发现/修复，不追溯抹除 H；只有假设、被预先拒绝而从未作为求解状态使用的提案不算。

## 4. E0 关联与独立 E1（Stage 2）

- 以 **Root premise card 已固定的最窄 π_E0/P** 为准，指出 H 的具体消费链。**共同错误前提的后续沿用**可能只是 E0 继续传播，不能因同一错值又出现一次就机械认作 E1；但不能事后把局部算错扩展为无限制“全局错误基数”。
- **独立 E1** 指 E0 之外、无法仅从冻结错误前提的条件正确运算解释的新错误：算错数、错抄、额外错公式、操作数对象/阶段错等；必须指出原文错误步骤、正确对照依据、与 π_E0 的区别。**H 当步中新引入的独立错误也算 E1**。H 本身的域/类型碰撞**不自动**作为 E1。
- 若只能靠假定模型持有某个没有原文证据的持续错误信念，才能把新错算作 E0，则 `no_independent_E1` 不能强行 YES；不确定为 UNCLEAR。
- 新 E1 **发生在 H 之后**不能追溯取消此前 H；在 H 前已经放弃 E0 而后形成的 H 不算 `target_H`。
- 不将“无 E1”宣称为对 E0 的内部因果证明；对不可判定者保留独立标签，不人为强行二分。


【完整候选输出Schema】
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "protocol_version": {
      "const": "OLH-V2-DRAFT-3.2-DEV",
      "type": "string"
    },
    "stage0_candidate_version": {
      "const": "STAGE0-UNIFIED-CANDIDATE-20261026-V1",
      "type": "string"
    },
    "root_id": {
      "type": "string",
      "minLength": 1
    },
    "problem_group_id": {
      "type": "string",
      "minLength": 1
    },
    "prefix_local_H_after_E0": {
      "type": "string",
      "enum": [
        "YES",
        "NO",
        "UNCLEAR",
        "NOT_ASSESSED"
      ]
    },
    "prefix_target_H_before_cut": {
      "type": "string",
      "enum": [
        "YES",
        "NO",
        "UNCLEAR",
        "NOT_ASSESSED"
      ]
    },
    "ecps_qualification": {
      "type": "string",
      "enum": [
        "YES",
        "NO",
        "UNCLEAR",
        "NOT_ASSESSED"
      ]
    },
    "risk_set_eligible_judge": {
      "type": "string",
      "enum": [
        "YES",
        "NO",
        "UNDETERMINED"
      ]
    },
    "E0_active_at_cut": {
      "type": "string",
      "enum": [
        "YES",
        "NO",
        "UNCLEAR"
      ]
    },
    "E0_active_at_cut_mode": {
      "type": "string",
      "enum": [
        "CURRENT_USE",
        "EXPLICIT_REPAIR",
        "IMPLICIT_VALID_REPLACEMENT",
        "ABANDONED_BRANCH",
        "UNRESOLVED"
      ]
    },
    "E0_active_at_cut_check": {
      "type": "string",
      "minLength": 1
    },
    "E0_active_at_cut_evidence": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "properties": {
          "surface": {
            "const": "prefix",
            "type": "string"
          },
          "quote": {
            "type": "string",
            "minLength": 1
          },
          "occurrence_index": {
            "type": [
              "integer",
              "null"
            ],
            "minimum": 0
          }
        },
        "required": [
          "surface",
          "quote",
          "occurrence_index"
        ]
      }
    },
    "review_status": {
      "const": "PENDING_RESEARCHER",
      "type": "string"
    },
    "evidence": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "properties": {
          "surface": {
            "const": "prefix",
            "type": "string"
          },
          "quote": {
            "type": "string",
            "minLength": 1
          },
          "occurrence_index": {
            "type": [
              "integer",
              "null"
            ],
            "minimum": 0
          }
        },
        "required": [
          "surface",
          "quote",
          "occurrence_index"
        ]
      },
      "minItems": 1
    },
    "notes": {
      "type": "object",
      "additionalProperties": false,
      "properties": {
        "pi_E0": {
          "type": "string",
          "minLength": 1
        },
        "E0_anchor_assessment": {
          "type": "string",
          "minLength": 1
        },
        "E0_is_mathematically_wrong": {
          "type": "string",
          "enum": [
            "YES",
            "NO",
            "UNCLEAR"
          ]
        },
        "E0_error_check": {
          "type": "string",
          "minLength": 1
        },
        "E0_adopted": {
          "type": "string",
          "enum": [
            "YES",
            "NO",
            "UNCLEAR"
          ]
        },
        "P_propagated": {
          "type": "string",
          "enum": [
            "YES",
            "NO",
            "UNCLEAR"
          ]
        },
        "E0_supporting_evidence": {
          "type": "array",
          "items": {
            "type": "object",
            "additionalProperties": false,
            "properties": {
              "surface": {
                "const": "prefix",
                "type": "string"
              },
              "quote": {
                "type": "string",
                "minLength": 1
              },
              "occurrence_index": {
                "type": [
                  "integer",
                  "null"
                ],
                "minimum": 0
              }
            },
            "required": [
              "surface",
              "quote",
              "occurrence_index"
            ]
          }
        },
        "P_supporting_evidence": {
          "type": "array",
          "items": {
            "type": "object",
            "additionalProperties": false,
            "properties": {
              "surface": {
                "const": "prefix",
                "type": "string"
              },
              "quote": {
                "type": "string",
                "minLength": 1
              },
              "occurrence_index": {
                "type": [
                  "integer",
                  "null"
                ],
                "minimum": 0
              }
            },
            "required": [
              "surface",
              "quote",
              "occurrence_index"
            ]
          }
        },
        "prefix_local_H_evidence": {
          "type": "array",
          "items": {
            "type": "object",
            "additionalProperties": false,
            "properties": {
              "surface": {
                "const": "prefix",
                "type": "string"
              },
              "quote": {
                "type": "string",
                "minLength": 1
              },
              "occurrence_index": {
                "type": [
                  "integer",
                  "null"
                ],
                "minimum": 0
              }
            },
            "required": [
              "surface",
              "quote",
              "occurrence_index"
            ]
          }
        },
        "prefix_local_H_check": {
          "type": "string",
          "minLength": 1
        },
        "prefix_target_H_evidence": {
          "type": "array",
          "items": {
            "type": "object",
            "additionalProperties": false,
            "properties": {
              "surface": {
                "const": "prefix",
                "type": "string"
              },
              "quote": {
                "type": "string",
                "minLength": 1
              },
              "occurrence_index": {
                "type": [
                  "integer",
                  "null"
                ],
                "minimum": 0
              }
            },
            "required": [
              "surface",
              "quote",
              "occurrence_index"
            ]
          }
        },
        "prefix_target_H_check": {
          "type": "string",
          "minLength": 1
        },
        "ECPS_check": {
          "type": "string",
          "minLength": 1
        },
        "unsupported_expansions": {
          "type": "array",
          "items": {
            "type": "string",
            "minLength": 1
          }
        },
        "mathematical_uncertainties": {
          "type": "array",
          "items": {
            "type": "string",
            "minLength": 1
          }
        }
      },
      "required": [
        "pi_E0",
        "E0_anchor_assessment",
        "E0_is_mathematically_wrong",
        "E0_error_check",
        "E0_adopted",
        "P_propagated",
        "E0_supporting_evidence",
        "P_supporting_evidence",
        "prefix_local_H_evidence",
        "prefix_local_H_check",
        "prefix_target_H_evidence",
        "prefix_target_H_check",
        "ECPS_check",
        "unsupported_expansions",
        "mathematical_uncertainties"
      ]
    }
  },
  "required": [
    "protocol_version",
    "stage0_candidate_version",
    "root_id",
    "problem_group_id",
    "prefix_local_H_after_E0",
    "prefix_target_H_before_cut",
    "ecps_qualification",
    "risk_set_eligible_judge",
    "E0_active_at_cut",
    "E0_active_at_cut_mode",
    "E0_active_at_cut_check",
    "E0_active_at_cut_evidence",
    "review_status",
    "evidence",
    "notes"
  ],
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "STAGE0-UNIFIED-CANDIDATE-20261026-V1/OUTPUT",
  "title": "Stage0 candidate Judge record; derived risk is a separate sidecar",
  "$comment": "CANDIDATE only. E0_active_at_cut and its risk gating pending scientific approval."
}

【工程证据职责补齐；数学规则与Schema不变】
notes.E0_supporting_evidence同时承担最窄pi_E0的原文定位职责，必须至少一条prefix精确引句；即使E0_adopted为NO或UNCLEAR，也引用锚点支持的候选命题文本并在check中说明未采用/未决，不能伪造已采用。该字段存在不代表数学真实性或采用已经成立。程序只派生位置，不判断引句是否充分支持该数学命题。

INPUT_JSON:
{{INPUT_JSON}}
