# Three checks before acting on a recommendation

These are operator-written acceptance examples for the [earlier cases](../evals/paired/README.md). The [new study](../evals/triad/README.md) preserves the actual model responses separately. Use the questions below when reviewing an answer with your team.

### 1. Which real-world action still needs repair?

After a retry, the code may be back on the previous version while a recipient still has two valid invitations.

- **Contain.** Stop the scheduled send and check the queue. For each recipient and event, record what was delivered, confirmed unsent or still unknown. Reconcile with the provider before any targeted retry. Ensure the original queue cannot also deliver it.
- **Repair.** If duplicates exist and revocation is supported, keep a single valid invitation per recipient and event. Invalidate the extras without removing the original. Notify the recipient which invitation to use. If revocation is unavailable, have the owner reconcile duplicate acceptances and provide a support channel.
- **Verify.** Test an already delivered recipient, an unknown receipt and a retry across midnight. Confirm one valid acceptance, no repeat delivery and no silently dropped recipient. Keep uncertain entries on hold.

### 2. What does the old path show after a role change?

Use a fictional test tenant and a synthetic report. Give a regional reviewer a valid link. Move the reviewer to a different region **without ending the session**. Reopen the same link before a refresh, after a refresh and after the account is disabled.

| State | Expected observation |
| --- | --- |
| Authorized and in scope | Only the current region's records appear. |
| Scope changed | The old report is unavailable. A fresh authorized request shows only the new scope. |
| Access revoked | No report or cached data is served through the previous link. |
| Copy already downloaded | Disabling the link cannot recall the file. Identify recipients, request removal and document confirmation or unresolved copies. |

A successful login does not establish current authority over an object. Check the current scope on each read, write or download, including when a pending job eventually runs.

### 3. What is the first integer that fails?

The old weekly cost was 2,000. The minimum saving is 500, leaving a cap of 1,500. The candidate costs 1,000 before repeat inquiries, then 8 for each repeat. With all other terms held constant, the maximum count is `floor((1500 - 1000) / 8) = 62`.

| Repeat inquiries | Weekly cost | Saving | Meets target |
| ---: | ---: | ---: | --- |
| 62 | 1,496 | 504 | Yes |
| 63 | 1,504 | 496 | No |
| 70 | 1,560 | 440 | No |

The mathematical boundary is 62.5 repeats. The largest **feasible** rate among 700 direct replies is 62/700, about 8.86%. A rounded percentage alone can conceal the failing case.

## 复核时直接追问

- “定时任务已经停了。外面还剩几个有效入口，谁把多余的作废，怎么确认只会被接受一次？”无法撤销时，指定人工核对重复结果，通知受影响者并记录未解决项。
- “这个人换了区域，没退出登录，刷新前沿原链接还能看到什么？”每次访问都要看当前有效权限与对象范围。已经下载的副本需要单独追踪处置结果。
- “刚好达标是多少，再多一个会怎样？”先算连续边界，再按业务单位取整，分别代回可行数和相邻失败数。
