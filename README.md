# Mass Crossing

从两个离散分布的坐标与质量构建运输问题，求有收敛证据的熵正则耦合，对已收敛计划执行属性转移与重心映射。

面向分布对齐和小规模表征分析。将正质量支持交给对数域 Sinkhorn 标定，返回完整坐标上的稠密耦合、边际残差、原运输代价和带熵正则的目标。输入质量各自归一到 1，可使用平方欧氏距离或显式非负代价矩阵。

除上述归一化对称/定向配对外，还提供**原始质量的最低总成本部分配对**（`masscrossing.partial`）：两侧质量使用同一原始单位且总量可以不同，每个来源的送出量不超过其原质量、每个目标的实收量不超过其原质量，来源留余与目标缺量可同时存在；路线运价、来源留余费率、目标缺量费率均按单位质量计费，实际配对块沿用同一套对数域熵正则口径。

## Python API

```python
from masscrossing import Cloud, SolverConfig, from_clouds, project, solve

source = Cloud(((0,), (2,)), (1, 1))
target = Cloud(((0,), (1,)), (1, 1))
plan = solve(from_clouds(source, target), SolverConfig(0.8))
print(plan.progress, project(plan, (10, 30)))
```

### 原始质量部分配对

```python
from masscrossing.partial import RawCloud, PartialConfig, PartialProblem, solve_partial

# 质量是原始单位（如吨），不做归一；两侧总量 200 与 240 可以不同
sources = RawCloud(((0.0,), (4.0,)), (120.0, 80.0))
targets = RawCloud(((0.0,), (4.0,), (8.0,)), (90.0, 110.0, 40.0))
problem = PartialProblem.from_raw_clouds(
    sources, targets,
    retention_rates=(0.5, 0.8),      # 每个来源每单位留余的费用（标量或逐点）
    shortage_rates=(1.0, 1.2, 0.7),  # 每个目标每单位缺量的费用（标量或逐点）
)
plan = solve_partial(problem, PartialConfig(epsilon=0.5, tolerance=1e-9))
plan.require_converged()

# 目标方：实收、缺量、收到部分的属性均值（未收到质量为 None）
for receipt in plan.target_report((7.0, -2.0)):
    print(receipt.index, receipt.received, receipt.shortage, receipt.attribute_mean)

# 来源方：送出/留存质量与带符号属性量
for dispatch in plan.source_report((7.0, -2.0)):
    print(dispatch.index, dispatch.sent, dispatch.retained,
          dispatch.sent_attribute, dispatch.retained_attribute)
```

也可用高层入口 `partial_pair(sources, targets, attributes=..., retention_rates=..., shortage_rates=..., config=...)` 一步完成求解与属性交付；传入 `attributes` 时计划未收敛会直接拒绝。`target_report` / `source_report` 对未收敛计划抛出 `ValueError`，与归一化模式的 `project` 一致。非法质量、费率、代价矩阵或维度在构造/求解时拒绝；迭代预算耗尽只返回带 `progress.converged=False` 的诊断计划。

## Linux 运行方式

需要 Python 3.11.2，依赖均来自标准库。从仓库根目录运行以下命令，编译源码并运行全部示例。

```sh
python3 -m compileall -q masscrossing examples
python3 -B -m examples
```

也可使用 Docker。构建阶段核对 Python 版本并编译包，默认命令运行全部示例。

```sh
docker build -t masscrossing .
docker run --rm --network none masscrossing
```

| 场景 | 独立运行 | 预期结果 |
| --- | --- | --- |
| 对称耦合 | `python3 -B -m examples balanced` | 对称计划保留两个边际 |
| 零质量坐标 | `python3 -B -m examples zero` | 零质量点保持空且不会转移属性 |
| 低温大尺度 | `python3 -B -m examples scale` | 低温高成本时仍返回可用耦合 |
| 转置复验 | `python3 -B -m examples asymmetric` | 反向计划在容差内转置一致 |
| 边际容差 | `python3 -B -m examples strict` | 严格容差走更多迭代 |
| 预算耗尽 | `python3 -B -m examples bounded` | 属性转移拒绝诊断用计划 |
| 属性转移 | `python3 -B -m examples transfer` | 总属性质量在边际误差内守恒 |
| 重心投影 | `python3 -B -m examples barycentric` | 结果遵循目标质量配比 |
| 温度与边脱落 | `python3 -B -m examples sweep` | 展示温度和弱匹配边的质量 |
| 分布比较 | `python3 -B -m examples divergence` | 相同分布的去偏结果为零 |
| 原始质量部分配对 | `python3 -B -m examples partial` | 原始单位核对送达/留余/缺量与双方属性量 |

[项目规格](PROJECT_SPEC.md)
