# CounterKernel 现状（2026-12-29 核查）

## 自托管 Qwen：未装，未验证（不要声称可用）
- 计划：天翼云电脑（4C8G，避开 07:00 豆包签到）装 Ollama + Qwen2.5-3B 量化 + Tailscale，供对攻调用，摆脱免费 API 限流。
- 实际：截至 2026-12-28 凌晨 winget 安装、拉模型、验证都没跑成（远程桌面不收物理键盘标点、浏览器中途断开、pc.ctyun.cn 登录态失效待用户填安全登录卡）。之后无任何装好/验证的证据。
- `install-qwen.bat` 已在 GitHub 仓库根目录（2026-12-29 核查 github.com/yac0v0/counterkernel，main，6 commits，HEAD c13831f），但脚本存在 ≠ 已在云电脑执行。
- 本机（Muse 云 VM）无 ollama。恢复路径：用户完成 ctyun 登录 → 进桌面执行 install-qwen.bat（或 Muse 操作）→ `ollama run qwen2.5:3b` 验证 → Tailscale 打通后才算可用。

## 已实测（真实本地靶场，2026-12-29 复跑确认）
- `compare.py` 200 场四组复跑与 2026-12-27 指标逐字一致：baseline 7/50、pre-patch 14/50、pre-aim 27/50、both 29/50（先打穿 17/50）。规则型攻击者，非 LLM。
- `real_duel.py` bwrap 隔离 10 场复跑一致：3胜6负1平，先打穿 2/10，隔离目录为空。网络非容器级隔离。
- `prototype.py` 复跑：探测封堵、底线拦截 1 次、打穿对面、双线凭据独立（进程级）。
- `duel.py` 复跑可运行，但轮次/比分与 12-27 不完全一致（本次 2 轮 1:3，上次 3 轮 2:3），时序相关、非确定性，单场数字不可当结论。
- 新增 `test_local.py`（2026-12-29）：vulnapp 的 SQLi/IDOR/路径穿越各真打穿拿 FLAG、补丁后 403、公开文件正常，5/5 通过。纯本地、无 LLM 调用。

## 历史 LLM 对攻（2026-12-27，未复跑）
- 真实漏洞靶场 + 双 LLM：Toter 中转 5 场 2胜1负2平（后 3 场额度 401 不计强度）；ModelScope 首 5 场 3胜1负1平；24 场三组中手册价值序预测 6胜0负2平、先打穿 8/8，随机预补 3胜0负5平，变异组仅 3 场有效后额度耗尽（278 调用 172 失败，尾部不计）。
- API 通道现状：原中转 403、Toter 401 额度尽、ModelScope 当日魔粒耗尽、智谱 glm-4-flash 已连但 16 场被用户叫停（调用太多）。复跑 LLM 对攻前须先报预计调用数、限轮、额度报错立即停。

## 已知欠账
- GitHub README 已过时：仍写 "attackers are rule-based, not LLMs yet / Next: real vulnerable-app range, LLM agents"，与仓库内 vulnapp.py、results/llm-*.json 矛盾，待更新（本地未推）。
- 本地 `counterkernel/` 与 `counterkernel-repo/` 均无 .git，无法本地核对与远程的差异；推仓需走既有通道并经用户确认。
- 双容器 CI 2026-12-27 已成功一次（lab #2）；本机容器网络仍不通，容器级隔离只能靠 CI 复测。
- 变异组样本太小（3 场有效），预测 vs 随机只有初步证据，未定论。

## 隔离审计（2026-12-30，Decepticon 双网隔离对照）
- 对照教训：双网络本身不算隔离，跨界的双网卡服务（Decepticon 的 Agent+Neo4j）就是活口；桥必须窄、显式、可审计。
- 本地实测打穿（修前）：bwrap 沙箱继承宿主全量 env（57 键，canary 密钥可见）；server 监听 0.0.0.0:18081；被攻陷 opp 沙箱直连 127.0.0.1:18081 拿 FLAG；沙箱外网出口 1.1.1.1:443 开放。文件系统隔离正常（/ 仅 data/dev/lib/proc/usr，/data 仅己方）。
- 已修（counterkernel/ 与 counterkernel-repo/ 同步，未推仓）：server.c 默认只绑 127.0.0.1（容器内经 BIND_ADDR=0.0.0.0，Containerfile 已设，静态二进制已重编）；real_duel/compare 的 bwrap 加 --clearenv+仅 PORT、--unshare-ipc/uts、--cap-drop ALL、--new-session；llm_duel*/test_local 目标进程 env 收至 PORT/DATA/PATH（API 密钥只留 harness）；CI lab.yml 双网加 --internal（断出口）、容器 --cap-drop ALL/no-new-privileges/read-only，宿主 127.0.0.1 发布口是唯一显式桥。
- 新增 test_isolation.py 真探针：修复项 4/4 PASS（loopback 监听、canary 不在、env 仅 PORT/PWD/LC_CTYPE、FS 隔离）。回归数字不变：test_local 5/5、real_duel 3胜6负1平先打穿2/10、compare 7/14/27/29。
- 未测/未修（如实）：本机 VM 禁 bwrap --unshare-net（RTM_NEWADDR EPERM），本地仍共享宿主 netns——沙箱跨连对方 FLAG、外网出口仍 OPEN，探针每次如实报告；真网络隔离只能靠 CI 双容器，本机无 docker，lab.yml 改动未实测。prototype/duel 为单进程双线，SCOPE 只是进程内字符串集，不算隔离（已知原型边界）。
