"""Offline status maintenance; archive former document contents before prepending."""
import json
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[1]
MARK='2026-12-14 DeepSeek官方迁移：已暂停，待新授权'

def prepend(path,text):
    file=ROOT/path;old=file.read_text(encoding='utf-8')if file.exists()else ''
    if MARK in old:return
    if file.exists():
        dest=ROOT/'docs/archive/provider_migration_20261214'/path
        dest.parent.mkdir(parents=True,exist_ok=True)
        if not dest.exists():shutil.copy2(file,dest)
    file.parent.mkdir(parents=True,exist_ok=True)
    file.write_text('# '+MARK+'\n\n'+text.strip()+'\n\n---\n\n'+old,encoding='utf-8')

def main():
    receipt=json.loads((ROOT/'configs/formal_v1_provider_v2/preparation_receipt.json').read_text(encoding='utf-8'))
    common='''用户最新指令 `USER_PROVIDER_MIGRATION_DIRECTIVE_20261214.md` 覆盖此前自动续跑安排。原付费运行器、supervisor和离线等待进程已停止，旧授权enabled=false；不得使用下方历史恢复指令启动旧单平台实验。当前只允许离线准备，DeepSeek官方新调用与调整后正式预算均待用户确认。

暂停保全208份响应、209次网络尝试（208成功、1历史失败、0pending）；输入137185/输出23796 tokens，保守账本0.6677639元非账单。Qwen Direct/Steps各35、GLM Direct34、Kimi Direct34，共138份有效响应保留；千问DeepSeek Direct/Steps各35，共70份独立归档。官方DeepSeek两提示全量重跑2098，其他模型剩4058，新正常请求6156；旧DS不混入新组。

Benchmark v1.0冻结保持，44个原冻结唯一路径哈希通过，2419题/1049正式选择/284完整对照组/Prompt/评分/规范化/SAP/Gold全部不变。任务书1—3维持验收，4暂停未完成，第一阶段未结束；没有新的模型能力结论或CGPR工作。

新配置 `configs/formal_v1_provider_v2/`（disabled/pending）、官方开发验证 `configs/deepseek_official_compat_v1/`（disabled/pending）。建议先24正常/30尝试/1元开发验证；迁移后正式6156正常/6772尝试，官方40元+千问105元=145元建议帽，均未批准。分服务商预期5.26423/15.32685元，保守9.39915/50.91366元，非账单。新增15项离线工程测试通过，真实新增模型调用0。

恢复必读 `deepseek_provider_migration.md`、`provider_migration_budget.md`、`provider_migration_resume.md`；安全暂停证据 `results/formal_v1_pause_20261214/pause_audit.json`，准备/测试证据 `results/provider_migration_preflight/`。旧结果与状态正文作为历史保留，不覆盖。'''
    for path in ('docs/PROJECT_STATE.md','docs/PHASE1_STATUS.md','docs/formal_experiment_execution_report.md'):
        prepend(path,common)
    prepend('AGENTS.md','''最新用户约束见 `docs/USER_PROVIDER_MIGRATION_DIRECTIVE_20261214.md`：已安全暂停全部旧正式运行；仅允许官方公共文档核验和离线迁移准备。旧自动续跑授权安排被本轮“恢复前等待确认”覆盖。未经新确认不得调用官方API或恢复任何正式组；不扩数据、不改Benchmark v1.0冻结、不开展CGPR，默认单Agent。新入口与预算见 `docs/provider_migration_resume.md` 和 `docs/provider_migration_budget.md`，勿运行历史supervisor --run。''')
    prepend('docs/NEXT_STEPS.md','''1. 用户仅在本机独立 `.env.deepseek` 或操作系统环境变量填写 `DEEPSEEK_API_KEY`；旧 `.env` 的千问设置保留。不要通过对话传密钥。
2. 用户确认官方开发验证24正常/30尝试/1元后，代理按精确plan哈希启用compat批准；此前只允许dry-run。
3. 执行开发验证，单独离线评分与在线一致性验收；未过门保留失败，不自动改协议、换模型或动正式题。
4. 依据官方实际usage/延迟复核预算和账户币种；用户确认迁移后正式预算后才启用formal新批准。
5. 新首批120（86官方/34千问）最多132尝试/5元，工程通过再跑6036；正式总6156/6772，建议官方40+千问105元。使用新runner，保留138，排除旧DS70。
6. 全量后用新组装器导出并应用原冻结评分/SAP，明确服务商差异；部分数据不出排名、不验收任务4。具体命令 `provider_migration_resume.md`。''')
    prepend('docs/DECISIONS.md','''D055：遵循用户迁移指令，先关闭旧执行许可并在无在途请求边界安全暂停；保留全部原始证据、SQLite一致性备份与日志，旧授权不转用于新服务商。

D056：官方当前请求ID为deepseek-flash，公开对应1017版本与原平台命名版本相同；不据名称证明部署等价。只迁移DeepSeek，2098全重跑；旧70另存，其他三模型138直接保留。

D057：仅新增操作层adapter与provider-v2配置，不修改v1冻结文件、Prompt、答案语义、评分或SAP。新缓存/账本显式区分provider、base、版本和配置。

D058：24开发验证/30尝试/1元先行提案；正式6156/6772/145元另行批准，官方40与千问105子帽均为建议。两阶段现均disabled/pending。预算采用原72真实usage逐请求缩放，5000仅旧参考场景。

D059：同版本命名不保证等价，四模型比较须注明“模型+服务商”；原SAP主要比较结构与8项Holm族不变，不在正式样本调参。CGPR仍延后，无新科研结论。''')
    prepend('docs/EXPERIMENT_LOG.md','''操作批次 provider-migration-preflight-20261214：停止旧3个进程，暂停点2026-12-14T09:59:00.218573+08:00；208响应/209尝试/0pending。新增真实API调用0（只有公开文档浏览与fixture传输测试）。

归档70份旧平台DS；创建138保留响应和6156新请求、24开发请求。44个旧冻结唯一路径一致。15项新增离线测试通过；首次测试有一个测试自身SQLite句柄未关闭导致Windows临时文件清理失败，使用closing修正后通过，未修改冻结客户端。

真实官方兼容性和新正式实验尚未开始，无结果可报告。文件 `results/provider_migration_preflight/test_report.json`、`completed_counts_and_costs.json`、`configs/formal_v1_provider_v2/preparation_receipt.json`。''')
    prepend('docs/ISSUES.md','''当前阻塞：新官方Key/账户访问和结算币种未实测；官方开发验证预算与迁移后正式预算尚未确认。所有新执行批准均关闭。相同1017标注不保证部署等价；模型API别名可能漂移，须记录response.model/fingerprint/时间，身份变化停机。

原一次请求实际超时3075秒，90秒socket参数未形成端到端硬截止；时间预测非SLA。未知/中断请求保留预算预留并要求人工核对，不自动重放。新增15测试只验证工程，不是官方模型兼容性证据。''')
    prepend('docs/CLAIMS_AND_EVIDENCE.md','''主张：已安全暂停、证据完整。支持：pause_audit、raw/job快照、一致性SQLite备份，208成功prediction对应208success、209attempt、0pending；原raw哈希一致，进程复查为空。局限：平台实际账单不等于本地保守估算。

主张：新实验不会混用服务商DS响应。支持：70旧DS归档；请求与保留集合互斥且并集完整覆盖6294；新队列2098官方+4058千问；预检测试通过。状态：离线成立，尚无官方真实模型验证。

主张：官方ID deepseek-flash对应公开1017版本。支持：2026-12-14官方接入/价格与原平台快照文档。反证/限制：没有权重、量化、后端及别名不可变承诺；不能宣称两服务商完全等价。

主张：Benchmark冻结未改。支持：44个冻结唯一路径哈希核对。状态：通过；没有用部分正式响应挑题、改Prompt或评分。无CGPR或模型能力新结论。''')
    prepend('docs/TASKBOOK_TRACEABILITY.md','''任务1—3：原v1.0范围验收保持，迁移只新增服务操作层，数据/标准答案/协议/评分/SAP不变；原冻结报告不改。

任务4：正式实验安全暂停；原208响应保留，但70旧DS不进入新主实验。新完整队列保留138并待6156新请求，不以部分成绩宣布验收。

任务5：继续延后，无增强研究。任务6：待全量正式结果后按原SAP统计；迁移比较的服务商混杂局限单独披露。''')
    prepend('docs/NOVELTY_STATUS.md','''本轮仅服务商迁移、安全暂停、预算和操作层适配；没有新增CGPR研究、算法创新或模型能力结论。Benchmark v1.0冻结保持，任务4尚未完成。此前创新性风险与第二阶段延后决定不变。''')
    prepend('docs/formal_experiment_plan.md','''新增实验操作版本formal-provider-v2-20261214，仅DeepSeek改用官方deepseek-flash；原平台DS70份另存，官方两提示各1049全重跑；Qwen/GLM/Kimi138份保留，新千问请求4058，合计新6156。首批120/余6036，六组最终各1049不变；首批86官方/34千问，最多132尝试/5元总子帽。

v1.0原清单与冻结记录不改，新manifest和计划哈希在 `configs/formal_v1_provider_v2/preparation_receipt.json`；Prompt消息逐条复用。当前全部新批准disabled，官方开发24/30/1元与正式6156/6772/145元须分别确认。详见deepseek_provider_migration、provider_migration_resume；下方单平台计划为历史，不用于当前恢复。''')
    prepend('docs/formal_experiment_budget.md','''迁移后正式建议6156正常/6772尝试，官方2098/2308/40元+千问4058/4464/105元，总帽145元；开发验证独立24/30/1元，建议新增总帽146元，当前均未授权。正式预期20.59108元（官方5.26423、千问15.32685），保守60.31282元；旧5000情景103.87361元，不是实测均值。

原已发生账本0.6677639元另列，不转新额度、不因归档消除。官方缓存/闲时折扣和美元币种说明、调用与时间分解详见provider_migration_budget.md及配置budget.json。''')
    prepend('docs/api_setup.md','''官方DeepSeek使用独立DEEPSEEK_API_KEY，只从操作系统或本地被忽略的.env.deepseek读取；模板.env.deepseek.example。Qwen/GLM/Kimi继续原.env和LLM_API_KEY，不更换其服务商。官方base=https://api.deepseek.com，model=deepseek-flash，thinking.type=disabled；原平台enable_thinking参数不能原样发给官方。

当前新runner双阶段批准均disabled/pending，不能仅靠填入Key启用。官方真实权限/usage仍待授权开发验证，不把本地fixture测试称为连通成功。详细恢复命令provider_migration_resume.md。''')
    prepend('docs/model_compatibility_report.md','''原72次千问开发验证仍是原服务商的历史证据，不等同官方端验证。官方deepseek-flash文档对应1017，与原平台标注版本同名但部署等价未证实。当前官方真实调用0。

新开发验证固定12旧开发题×两提示=24，最多30尝试/1元，逐提示至少11/12可提取，无同任务两个不同样本重复不可提取，在线离线一致，身份/Thinking/usage/finish正常，语义准确率不作门。配置configs/deepseek_official_compat_v1/plan.json，当前disabled/pending。''')
    target=ROOT/'results/provider_migration_preflight/configuration_hashes.json'
    target.write_text(json.dumps(dict(formal_plan_sha256=receipt['formal_plan_sha256'],compat_plan_sha256=receipt['compat_plan_sha256'],
        status='disabled_pending_user_approval',source='configs/formal_v1_provider_v2/preparation_receipt.json'),indent=2),encoding='utf-8')
    print(json.dumps(dict(status='migration documents updated',new_api_calls=0,formal_plan_sha256=receipt['formal_plan_sha256'])))

if __name__=='__main__':main()
