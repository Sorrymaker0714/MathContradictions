# 八臂定义与候选固定文本 V1

在每根内固定同一完整题目、错误 E0、传播 P0、原 cut。令 `p` 为冻结 assistant 文本，`+` 表示字面拼接，下表除 S 外均从 `p + SEP` 起步；槽位间用一个 ASCII 空格，不在末尾加换行。`F_H_G` 为文件名，表示 F_H+G。三个状态在原 cut 处均已句终或闭合显示公式，核验后选定 `SEP = "\n\n"`；未来新根不能自动套用此分隔符。

|臂|cut 后内容|信息与可解释的比较|
|---|---|---|
|S|空（不加 SEP）|自然基线，没有任何提示。|
|G_weak|G_WEAK|建议复查，未断言有错。|
|G_strong|ALERT · RECHECK|明确有错，既不给症状也不给位置；与弱提醒不等长。|
|F_H|WITNESS|外部植入前向数学证书；停在首次完整硬异常，新的续写起点在 H 后。|
|F_H+G|WITNESS · ALERT · RECHECK|同一实例之后增加与 G_strong 完全相同的提醒。|
|D_H|ALERT · H_FLAG · RECHECK|指明下游对象与已失败的约束；不给数值反例，不只要求核验。|
|D_L|ALERT · L_SLOT · RECHECK|只定位切点前的错误步骤，不提供症状、正确值或修正算法。|
|D_HL|ALERT · H_FLAG · L_SLOT · RECHECK|通知与位置的严格组合。共享基底只写一次，没有新增因果桥接句。|

**全局字符串（候选冻结）**

G_WEAK

```text
I should pause and double-check my earlier reasoning before continuing.
```

ALERT

```text
There is a definite mathematical inconsistency in my earlier reasoning.
```

RECHECK

```text
I should re-examine the relevant steps.
```

**主要对照的解释**：D_HL−D_H 在同一通知下增加源头位置；D_H−G_strong 和 D_L−G_strong 分别增加症状、位置。F_H+G−F_H 在同一已完成的数学实例后加提醒。F_H 与 D_H 的差别还包括计算展开、明确数值、文本长度、生成起点以及 D_H 的通用警告；不能据此单独识别某个词或单一心理机制的效应。

**不属于这八臂**：Ctrl-Rollback 从 E0 之前的最后一个正确前缀重启，改变切点；Ctrl-Clean 改正 E0 及全部受影响的 P0 再续写，改变数学状态。二者都是参考控制，本包不制作输入。T_op 只引导执行检查，不告知检查失败；未列为第九臂。本包仅供静态审核，无运行授权。
