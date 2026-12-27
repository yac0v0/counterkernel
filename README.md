# CounterKernel 对攻内核

Network-security research: protecting servers and websites when they are under attack — and after they are breached.

Dual-line isolated counter-attack architecture:

- **Defense line** (always on): monitor, block, patch, audit — and guard the bottom line of the offense line (scope lock, intensity cap, full audit trail, kill switch).
- **Offense line** (starts after human confirmation): counter-attack the opponent while defending. Race to breach first.
- **Isolation**: independent credentials, network, and data. One line being exploited must not compromise the other.

Lab only. This project provides practical tests and thinking; it never attacks real opponents.

## Measured results (2026-12-27, local isolated lab, real HTTP)

200 matches, 4 groups of 50:

| group | wins | losses | ties | first breach |
|---|---|---|---|---|
| baseline | 7 | 35 | 8 | 3/50 |
| pre-patch | 14 | 26 | 10 | 7/50 |
| pre-aim | 27 | 10 | 13 | 14/50 |
| both | 29 | 13 | 8 | 17/50 |

Finding: human confirmation guards the bottom line but loses the first move. Pre-aiming the offense (ready to fire the moment confirmation lands) is the biggest single win; pre-patching known weaknesses adds more.

Honest limits: attackers are rule-based adaptive agents, not LLMs yet; weak endpoints are self-built, not a real vulnerable app; network isolation is not yet container-level on the test host. Next: real vulnerable-app range, LLM agents on both sides, dual-container retest in CI.

See `思路文档.md` (thinking) and `SPEC.md` (decisions).
